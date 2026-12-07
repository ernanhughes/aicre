import hashlib
import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from uuid import uuid4


GENESIS = "0" * 64
SCHEMA = """
CREATE TABLE IF NOT EXISTS use_cases (id TEXT PRIMARY KEY, name TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS assessments (
    id TEXT PRIMARY KEY, use_case_id TEXT NOT NULL REFERENCES use_cases(id),
    revision INTEGER NOT NULL, previous_id TEXT REFERENCES assessments(id),
    dossier TEXT NOT NULL, state TEXT NOT NULL, result TEXT, run_id TEXT, lease_until REAL,
    UNIQUE (use_case_id, revision)
);
CREATE TABLE IF NOT EXISTS audit (
    seq INTEGER PRIMARY KEY, previous_hash TEXT NOT NULL, payload TEXT NOT NULL, digest TEXT NOT NULL
);
CREATE TRIGGER IF NOT EXISTS audit_no_update BEFORE UPDATE ON audit
BEGIN SELECT RAISE(ABORT, 'audit is append-only'); END;
CREATE TRIGGER IF NOT EXISTS audit_no_delete BEFORE DELETE ON audit
BEGIN SELECT RAISE(ABORT, 'audit is append-only'); END;
"""


class WorkflowError(Exception):
    def __init__(self, status, message):
        self.status = status
        super().__init__(message)


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def fingerprint(value):
    return hashlib.sha256(canonical(value).encode("utf-8")).hexdigest()


def state_fingerprint(row):
    return fingerprint({key: row[key] for key in
                        ("id", "use_case_id", "revision", "previous_id", "dossier", "state", "result")})


def read_assessment(db, assessment_id):
    row = db.execute("SELECT * FROM assessments WHERE id = ?", (assessment_id,)).fetchone()
    if row is None:
        raise WorkflowError(404, "Assessment not found")
    return row


def assessment_events(db, assessment_id, action):
    rows = db.execute(
        "SELECT payload FROM audit WHERE json_extract(payload, '$.assessment_id')=? "
        "AND json_extract(payload, '$.action')=? ORDER BY seq", (assessment_id, action),
    )
    return [json.loads(row["payload"]) for row in rows]


class Store:
    def __init__(self, path):
        self.path = path
        with self.transaction() as db:
            db.executescript(SCHEMA)

    @contextmanager
    def transaction(self, *, write=False):
        db = sqlite3.connect(self.path, isolation_level=None, timeout=5)
        db.row_factory = sqlite3.Row
        try:
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield db
            db.commit()
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()

    def append(self, db, actor, action, *, row=None, use_case_id=None, details=None):
        last = db.execute("SELECT seq, digest FROM audit ORDER BY seq DESC LIMIT 1").fetchone()
        seq, previous = (last["seq"] + 1, last["digest"]) if last else (1, GENESIS)
        payload = {
            "seq": seq, "previous_hash": previous, "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "actor": actor, "action": action, "use_case_id": use_case_id, "details": details or {},
        }
        if row is not None:
            payload.update({
                "use_case_id": row["use_case_id"], "assessment_id": row["id"], "revision": row["revision"],
                "state": row["state"], "assessment_fingerprint": state_fingerprint(row),
            })
        db.execute("INSERT INTO audit VALUES (?, ?, ?, ?)", (seq, previous, canonical(payload), fingerprint(payload)))

    def create_use_case(self, name, actor):
        use_case_id = uuid4().hex
        with self.transaction(write=True) as db:
            db.execute("INSERT INTO use_cases VALUES (?, ?)", (use_case_id, name))
            self.append(db, actor, "USE_CASE_CREATED", use_case_id=use_case_id, details={"name_sha256": fingerprint(name)})
        return {"id": use_case_id, "name": name}

    def list_use_cases(self):
        with self.transaction() as db:
            rows = db.execute(
                "SELECT u.id, u.name, count(a.id) AS assessment_count, "
                "(SELECT latest.state FROM assessments AS latest WHERE latest.use_case_id=u.id "
                "ORDER BY latest.revision DESC LIMIT 1) AS latest_assessment_state "
                "FROM use_cases AS u LEFT JOIN assessments AS a ON a.use_case_id=u.id "
                "GROUP BY u.id, u.name ORDER BY u.name COLLATE NOCASE, u.id"
            )
            return [dict(row) for row in rows]

    def list_assessments(self):
        with self.transaction() as db:
            rows = db.execute(
                "SELECT id, use_case_id, revision, state, result FROM assessments "
                "ORDER BY use_case_id, revision DESC"
            )
            summaries = []
            for row in rows:
                result = json.loads(row["result"]) if row["result"] else None
                summaries.append({
                    "id": row["id"],
                    "use_case_id": row["use_case_id"],
                    "revision": row["revision"],
                    "state": row["state"],
                    "proposed_outcome": result.get("outcome") if result else None,
                    "classification_deferred": (
                        bool(result.get("classification_deferred", False)) if result else None
                    ),
                    "approved_outcome": (
                        result.get("outcome") if result and row["state"] == "APPROVED" else None
                    ),
                })
            return summaries

    def selected_provider(self):
        with self.transaction() as db:
            if not self.verify_in_transaction(db)["valid"]:
                raise WorkflowError(409, "Audit verification failed. Investigate before provider selection.")
            row = db.execute(
                "SELECT json_extract(payload, '$.details.profile') AS profile FROM audit "
                "WHERE json_extract(payload, '$.action')='PROVIDER_PROFILE_SELECTED' ORDER BY seq DESC LIMIT 1"
            ).fetchone()
            return row["profile"] if row else "default"

    def select_provider(self, profile, actor):
        with self.transaction(write=True) as db:
            if not self.verify_in_transaction(db)["valid"]:
                raise WorkflowError(409, "Audit verification failed. Investigate before provider selection.")
            self.append(db, actor, "PROVIDER_PROFILE_SELECTED", details={"profile": profile})

    def create_draft(self, use_case_id, draft, actor):
        assessment_id = uuid4().hex
        dossier = draft.dossier.model_dump(mode="json")
        parent = draft.previous_assessment_id
        with self.transaction(write=True) as db:
            if not db.execute("SELECT 1 FROM use_cases WHERE id=?", (use_case_id,)).fetchone():
                raise WorkflowError(404, "Use case not found")
            latest = db.execute(
                "SELECT * FROM assessments WHERE use_case_id=? ORDER BY revision DESC LIMIT 1", (use_case_id,)
            ).fetchone()
            if latest and (parent != latest["id"] or latest["state"] not in {"AWAITING_EVIDENCE", "APPROVED", "REJECTED"}):
                raise WorkflowError(409, "Reference the latest completed or evidence-requested revision")
            if not latest and parent:
                raise WorkflowError(409, "An initial assessment has no predecessor")
            revision = latest["revision"] + 1 if latest else 1
            db.execute("INSERT INTO assessments VALUES (?, ?, ?, ?, ?, 'DRAFT', NULL, NULL, NULL)",
                       (assessment_id, use_case_id, revision, parent, canonical(dossier)))
            row = read_assessment(db, assessment_id)
            self.append(db, actor, "DRAFT_CREATED", row=row, details={
                "input_sha256": fingerprint(dossier), "evidence_sha256": fingerprint(dossier["evidence"]),
                "previous_assessment_id": parent,
            })
            return self.public(row)

    @staticmethod
    def public(row):
        result = json.loads(row["result"]) if row["result"] else None
        if result is not None:
            result["review_status"] = row["state"]
        return {key: row[key] for key in ("id", "use_case_id", "revision", "previous_id", "state")} | {
            "dossier": json.loads(row["dossier"]), "result": result,
            "approved_outcome": result["outcome"] if row["state"] == "APPROVED" else None,
        }

    @staticmethod
    def fact_decisions(db, assessment_id):
        return {event["details"]["proposal_id"]: {
            "decision": event["details"]["decision"], "rationale": event["details"]["rationale"],
            "actor": event["actor"], "timestamp_utc": event["timestamp_utc"],
        } for event in assessment_events(db, assessment_id, "FACT_PROPOSAL_REVIEWED")}

    def proposals(self, assessment_id):
        with self.transaction() as db:
            row = read_assessment(db, assessment_id)
            if not self.verify_in_transaction(db)["valid"]:
                raise WorkflowError(409, "Audit verification failed. Investigate before verification.")
            result = json.loads(row["result"]) if row["result"] else {}
            decisions = self.fact_decisions(db, assessment_id)
        return [proposal | {"verification": decisions.get(proposal["id"])}
                for proposal in result.get("model_suggestions", []) if "id" in proposal]

    def get(self, assessment_id):
        with self.transaction() as db:
            return self.get_in_transaction(db, assessment_id)

    def get_in_transaction(self, db, assessment_id):
        return self.public(read_assessment(db, assessment_id))

    def start(self, assessment_id, actor, now, include_verified=False, lease_seconds=60):
        run_id = uuid4().hex
        with self.transaction(write=True) as db:
            row = read_assessment(db, assessment_id)
            if row["state"] == "ASSESSING" and row["lease_until"] <= now:
                self.append(db, actor, "ASSESSMENT_LEASE_EXPIRED", row=row)
            elif row["state"] != "DRAFT":
                raise WorkflowError(409, "Assessment cannot be started in its current state")
            verified = None
            if include_verified:
                if not self.verify_in_transaction(db)["valid"]:
                    raise WorkflowError(409, "Audit verification failed. Investigate before classification.")
                creation = assessment_events(db, assessment_id, "DRAFT_CREATED")
                if creation and creation[0]["details"].get("verified_from"):
                    verified = self.verified_facts(db, creation[0]["details"]["verified_from"])
            db.execute("UPDATE assessments SET state='ASSESSING', run_id=?, lease_until=? WHERE id=?",
                       (run_id, now + lease_seconds, assessment_id))
            self.append(db, actor, "ASSESSING", row=read_assessment(db, assessment_id))
            payload = json.loads(row["dossier"])
            return (run_id, payload, verified) if include_verified else (run_id, payload)

    def verified_facts(self, db, source_assessment_id):
        original = read_assessment(db, source_assessment_id)
        result = json.loads(original["result"])
        decisions = self.fact_decisions(db, source_assessment_id)
        return [
            proposal | {"accepted_by": decisions[proposal["id"]]["actor"],
                        "source_assessment_id": source_assessment_id}
            for proposal in result["model_suggestions"]
            if decisions[proposal["id"]]["decision"] == "ACCEPTED"
        ]

    def finish(self, assessment_id, run_id, result, actor):
        with self.transaction(write=True) as db:
            row = read_assessment(db, assessment_id)
            if row["run_id"] != run_id or row["state"] != "ASSESSING":
                raise WorkflowError(409, "Assessment run has been superseded")
            if result.get("classification_deferred"):
                result = result | {"model_suggestions": [
                    proposal | {"id": fingerprint({"assessment_id": row["id"], "revision": row["revision"],
                                                   "input_sha256": result["execution"]["input_sha256"],
                                                   "proposal": proposal})}
                    for proposal in result["model_suggestions"]
                ]}
            changed = db.execute(
                "UPDATE assessments SET state=?, result=?, run_id=NULL, lease_until=NULL "
                "WHERE id=? AND run_id=? AND state='ASSESSING'",
                (result["review_status"], canonical(result), assessment_id, run_id),
            ).rowcount
            if changed != 1:
                raise WorkflowError(409, "Assessment run has been superseded")
            row = read_assessment(db, assessment_id)
            self.append(db, actor, "ASSESSMENT_COMPLETED", row=row, details={
                "outcome": result["outcome"], "decision_trace": result["decision_trace"],
                "rule_version": result["rule_version"], "regulatory_version": result["regulatory_version"],
                "snapshot_sha256": result["snapshot_sha256"], **result["execution"],
            })
            return self.public(row)

    def review_fact(self, assessment_id, proposal_id, actor, decision, rationale):
        with self.transaction(write=True) as db:
            row = read_assessment(db, assessment_id)
            if row["state"] != "PENDING_FACT_VERIFICATION":
                raise WorkflowError(409, "Assessment is not awaiting fact verification")
            if not self.verify_in_transaction(db)["valid"]:
                raise WorkflowError(409, "Audit verification failed. Investigate before verification.")
            suggestions = json.loads(row["result"])["model_suggestions"]
            if not any(proposal["id"] == proposal_id for proposal in suggestions):
                raise WorkflowError(404, "Fact proposal not found on this revision")
            if proposal_id in self.fact_decisions(db, assessment_id):
                raise WorkflowError(409, "Fact proposal already decided")
            self.append(db, actor, "FACT_PROPOSAL_REVIEWED", row=row, details={
                "proposal_id": proposal_id, "decision": decision, "rationale": rationale,
            })
            return {"proposal_id": proposal_id, "decision": decision}

    def complete_verification(self, assessment_id, actor):
        with self.transaction(write=True) as db:
            row = read_assessment(db, assessment_id)
            if row["state"] != "PENDING_FACT_VERIFICATION":
                raise WorkflowError(409, "Assessment is not awaiting fact verification")
            if not self.verify_in_transaction(db)["valid"]:
                raise WorkflowError(409, "Audit verification failed. Investigate before verification.")
            suggestions = json.loads(row["result"])["model_suggestions"]
            if len(self.fact_decisions(db, assessment_id)) != len(suggestions):
                raise WorkflowError(409, "Every fact proposal requires a decision before completion")
            revision_id = uuid4().hex
            db.execute("UPDATE assessments SET state='FACTS_VERIFIED' WHERE id=?", (assessment_id,))
            self.append(db, actor, "FACT_VERIFICATION_COMPLETED", row=read_assessment(db, assessment_id),
                        details={"verified_revision_id": revision_id})
            db.execute("INSERT INTO assessments VALUES (?, ?, ?, ?, ?, 'DRAFT', NULL, NULL, NULL)",
                       (revision_id, row["use_case_id"], row["revision"] + 1, assessment_id, row["dossier"]))
            child = read_assessment(db, revision_id)
            self.append(db, actor, "DRAFT_CREATED", row=child, details={
                "verified_from": assessment_id,
                "input_sha256": fingerprint(json.loads(row["dossier"])),
            })
            return self.public(child)

    def review_contributors(self, db, assessment_id):
        created = assessment_events(db, assessment_id, "DRAFT_CREATED")
        if not created:
            return set()
        subjects = {created[0]["actor"]}
        original = created[0]["details"].get("verified_from")
        if original:
            subjects.update(event["actor"] for event in assessment_events(db, original, "DRAFT_CREATED"))
            subjects.update(decision["actor"] for decision in self.fact_decisions(db, original).values())
        return subjects

    def review_transition(self, assessment_id, actor, state, rationale, requested_outcome=None, approval_release=None):
        with self.transaction(write=True) as db:
            row = read_assessment(db, assessment_id)
            if row["state"] != "PENDING_REVIEW":
                raise WorkflowError(409, "Assessment is not pending review")
            if not self.verify_in_transaction(db)["valid"]:
                raise WorkflowError(409, "Audit verification failed. Investigate before review.")
            if actor in self.review_contributors(db, assessment_id):
                raise WorkflowError(403, "Review requires a subject independent of draft creation and fact verification")
            proposal = json.loads(row["result"])
            if state == "APPROVED" and approval_release != (proposal["snapshot_sha256"], proposal["rule_version"]):
                raise WorkflowError(409, "The proposal requires reassessment against the active release")
            if requested_outcome and requested_outcome == proposal["outcome"]:
                raise WorkflowError(422, "A requested alternative must differ from the current proposal")
            db.execute("UPDATE assessments SET state=? WHERE id=?", (state, assessment_id))
            updated = read_assessment(db, assessment_id)
            self.append(db, actor, state, row=updated, details={
                "rationale": rationale, "requested_outcome_for_revision": requested_outcome,
            })
            return self.public(updated)

    def history(self, use_case_id):
        with self.transaction() as db:
            if not db.execute("SELECT 1 FROM use_cases WHERE id=?", (use_case_id,)).fetchone():
                raise WorkflowError(404, "Use case not found")
            events = (
                {"digest": row["digest"], **json.loads(row["payload"])}
                for row in db.execute("SELECT digest, payload FROM audit ORDER BY seq")
            )
            return [event for event in events if event["use_case_id"] == use_case_id]

    def verify_audit(self):
        with self.transaction() as db:
            return self.verify_in_transaction(db)

    @staticmethod
    def verify_in_transaction(db):
        previous = GENESIS
        latest_fingerprints = {}
        seq = 0
        for seq, row in enumerate(db.execute("SELECT * FROM audit ORDER BY seq"), start=1):
            try:
                event = json.loads(row["payload"])
                valid = (
                    row["seq"] == event["seq"] == seq
                    and row["previous_hash"] == event["previous_hash"] == previous
                    and row["digest"] == fingerprint(event)
                )
                if "assessment_id" in event:
                    latest_fingerprints[event["assessment_id"]] = event["assessment_fingerprint"]
            except (KeyError, ValueError, TypeError):
                valid = False
            if not valid:
                return {"valid": False, "first_invalid_sequence": seq}
            previous = row["digest"]
        actual_fingerprints = {
            row["id"]: state_fingerprint(row) for row in db.execute("SELECT * FROM assessments")
        }
        return {"valid": actual_fingerprints == latest_fingerprints, "events": seq, "head": previous}

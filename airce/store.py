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

    def get(self, assessment_id):
        with self.transaction() as db:
            return self.get_in_transaction(db, assessment_id)

    def get_in_transaction(self, db, assessment_id):
        return self.public(read_assessment(db, assessment_id))

    def start(self, assessment_id, actor, now):
        run_id = uuid4().hex
        with self.transaction(write=True) as db:
            row = read_assessment(db, assessment_id)
            if row["state"] == "ASSESSING" and row["lease_until"] <= now:
                self.append(db, actor, "ASSESSMENT_LEASE_EXPIRED", row=row)
            elif row["state"] != "DRAFT":
                raise WorkflowError(409, "Assessment cannot be started in its current state")
            db.execute("UPDATE assessments SET state='ASSESSING', run_id=?, lease_until=? WHERE id=?",
                       (run_id, now + 60, assessment_id))
            self.append(db, actor, "ASSESSING", row=read_assessment(db, assessment_id))
            return run_id, json.loads(row["dossier"])

    def finish(self, assessment_id, run_id, result, actor):
        with self.transaction(write=True) as db:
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

    def review_transition(self, assessment_id, actor, state, rationale, requested_outcome=None, approval_release=None):
        with self.transaction(write=True) as db:
            row = read_assessment(db, assessment_id)
            if row["state"] != "PENDING_REVIEW":
                raise WorkflowError(409, "Assessment is not pending review")
            if not self.verify_in_transaction(db)["valid"]:
                raise WorkflowError(409, "Audit verification failed. Investigate before review.")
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

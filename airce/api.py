import json
import os
import time
from collections import Counter
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from starlette.concurrency import run_in_threadpool

from .contracts import Dossier, Draft, EvidenceRequest, Review, UseCase
from .extraction import FixtureProvider, OpenAIProvider, assess
from .knowledge import Knowledge, KnowledgeError, RULES_VERSION
from .metrics import summarize
from .rules import classify
from .store import Store, WorkflowError, fingerprint


@dataclass(frozen=True)
class Actor:
    subject: str
    role: str


def configured_identities():
    identities = json.loads(os.getenv("AIRCE_IDENTITIES", "{}"))
    tokens = {}
    for subject, identity in identities.items():
        token = identity["token"]
        role = identity["role"]
        if role not in {"editor", "reviewer"} or len(token) < 32 or token in tokens or not subject:
            raise ValueError("Configure distinct editor/reviewer bearer tokens of at least 32 characters")
        tokens[token] = Actor(subject, role)
    return tokens


def create_app(path=None, *, identities=None, provider=None, knowledge=None):
    store = Store(path or os.getenv("AIRCE_DB", "airce.sqlite3"))
    provider = provider or FixtureProvider()
    knowledge = knowledge or Knowledge()
    identities = configured_identities() if identities is None else identities
    credentials = {fingerprint(token): actor for token, actor in identities.items()}
    app = FastAPI(title="AI Risk Classification Engine", version="1.0")
    bearer = HTTPBearer(auto_error=False)

    def authenticated(token: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]):
        actor = credentials.get(fingerprint(token.credentials)) if token else None
        if actor is None:
            raise HTTPException(401, "Valid credentials required", headers={"WWW-Authenticate": "Bearer"})
        return actor

    def editor(actor: Annotated[Actor, Depends(authenticated)]):
        if actor.role != "editor":
            raise HTTPException(403, "Editor authority required")
        return actor

    def reviewer(actor: Annotated[Actor, Depends(authenticated)]):
        if actor.role != "reviewer":
            raise HTTPException(403, "Reviewer authority required")
        return actor

    @app.exception_handler(WorkflowError)
    def workflow_error(request: Request, error: WorkflowError):
        return JSONResponse({"detail": str(error)}, status_code=error.status)

    @app.post("/use-cases", status_code=201)
    def new_use_case(body: UseCase, actor: Annotated[Actor, Depends(editor)]):
        return store.create_use_case(body.name, actor.subject)

    @app.post("/use-cases/{use_case_id}/assessments", status_code=201)
    def new_assessment(use_case_id: str, body: Draft, actor: Annotated[Actor, Depends(editor)]):
        return store.create_draft(use_case_id, body, actor.subject)

    @app.post("/assessments/{assessment_id}/run")
    async def run(assessment_id: str, actor: Annotated[Actor, Depends(editor)]):
        run_id, payload = await run_in_threadpool(store.start, assessment_id, actor.subject, time.time())
        result = await assess(Dossier.model_validate(payload), knowledge, provider)
        return await run_in_threadpool(store.finish, assessment_id, run_id, result, actor.subject)

    @app.get("/assessments/{assessment_id}")
    def get_assessment(assessment_id: str, actor: Annotated[Actor, Depends(authenticated)]):
        return store.get(assessment_id)

    @app.post("/assessments/{assessment_id}/replay")
    def replay(assessment_id: str, actor: Annotated[Actor, Depends(reviewer)]):
        with store.transaction() as db:
            if not store.verify_in_transaction(db)["valid"]:
                raise HTTPException(409, "Audit verification failed. Investigate before replay.")
            assessment = store.get_in_transaction(db, assessment_id)
        previous = assessment["result"]
        if previous is None:
            raise HTTPException(409, "A completed result is required for replay")
        try:
            snapshot = knowledge.load()
        except KnowledgeError as error:
            raise HTTPException(503, "Replay requires the approved regulatory snapshot") from error
        if previous["snapshot_sha256"] != snapshot["sha256"] or previous["rule_version"] != RULES_VERSION:
            raise HTTPException(409, "Replay requires the original rule release and regulatory snapshot")
        current = classify(Dossier.model_validate(assessment["dossier"]), previous["established_facts"],
                           previous["disputed_facts"], previous["issues"], snapshot)
        differences = sorted(key for key, value in current.items()
                             if key != "review_status" and value != previous[key])
        return {"assessment_id": assessment_id, "matched": not differences, "different_fields": differences,
                "rule_version": RULES_VERSION, "snapshot_sha256": snapshot["sha256"]}

    @app.post("/assessments/{assessment_id}/evidence-requests")
    def request_evidence(assessment_id: str, body: EvidenceRequest, actor: Annotated[Actor, Depends(reviewer)]):
        return store.review_transition(assessment_id, actor.subject, "AWAITING_EVIDENCE", body.rationale)

    @app.post("/assessments/{assessment_id}/reviews")
    def review(assessment_id: str, body: Review, actor: Annotated[Actor, Depends(reviewer)]):
        approval_release = None
        if body.decision == "APPROVED":
            try:
                approval_release = (knowledge.load()["sha256"], RULES_VERSION)
            except KnowledgeError as error:
                raise HTTPException(503, "Approval requires the approved regulatory snapshot") from error
        return store.review_transition(
            assessment_id, actor.subject, body.decision, body.rationale,
            body.requested_outcome_for_revision, approval_release,
        )

    @app.get("/use-cases/{use_case_id}/history")
    def history(use_case_id: str, actor: Annotated[Actor, Depends(authenticated)]):
        return store.history(use_case_id)

    @app.get("/audit/verify")
    def verify(actor: Annotated[Actor, Depends(reviewer)]):
        return store.verify_audit()

    @app.get("/metrics")
    def metrics(actor: Annotated[Actor, Depends(reviewer)]):
        try:
            active_sha = knowledge.load()["sha256"]
        except KnowledgeError:
            active_sha = None
        with store.transaction() as db:
            rows = db.execute("SELECT id, use_case_id, revision, state, result FROM assessments")
            assessments = [dict(row) | {"result": json.loads(row["result"]) if row["result"] else None}
                           for row in rows]
            events = Counter({row["action"]: row["count"] for row in db.execute(
                "SELECT json_extract(payload, '$.action') AS action, count(*) AS count FROM audit GROUP BY action"
            )})
            events["ALTERNATIVE_OUTCOME_REQUESTED"] = db.execute(
                "SELECT count(*) FROM audit WHERE json_extract(payload, '$.details.requested_outcome_for_revision') IS NOT NULL"
            ).fetchone()[0]
        return summarize(assessments, events, active_sha)

    return app


def app_factory():
    mode = os.getenv("AIRCE_PROVIDER", "fixture")
    if mode == "fixture":
        return create_app()
    if mode == "openai":
        if os.getenv("AIRCE_AUTHORIZE_PAID_CALLS") != "yes":
            raise RuntimeError("Explicit operator authorisation is required to enable paid extraction")
        provider = OpenAIProvider(os.environ["AIRCE_OPENAI_API_KEY"], os.environ["AIRCE_OPENAI_MODEL"])
        return create_app(provider=provider)
    raise RuntimeError("AIRCE_PROVIDER must be fixture or openai")

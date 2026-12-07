import asyncio
import json
import os
import time
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool

from .contracts import Dossier, Draft, EvidenceRequest, ProviderSelection, Review, UseCase
from .demo import demo_db_path, generate_demo_identities, is_demo_mode, is_loopback_host, seed_demo_data
from .extraction import FixtureProvider, assess
from .knowledge import Knowledge, KnowledgeError, RULES_VERSION
from .metrics import summarize
from .providers import UnsupportedProvider
from .rules import classify
from .settings import load_profiles, settings_view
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
        if role not in {"editor", "analyst", "reviewer", "admin"} or len(token) < 32 or token in tokens or not subject:
            raise ValueError("Configure distinct bearer tokens of at least 32 characters for declared roles")
        tokens[token] = Actor(subject, role)
    return tokens


def create_app(path=None, *, identities=None, provider=None, knowledge=None, profiles=None):
    demo = is_demo_mode()
    demo_tokens = None
    if demo:
        path = path or demo_db_path()
        # Demo mode is offline-only: fixture provider, isolated database.
        profiles = {"default": FixtureProvider()}
        knowledge = knowledge or Knowledge()
        if identities is None and not os.getenv("AIRCE_IDENTITIES"):
            generated, demo_tokens = generate_demo_identities()
            identities = {
                token: Actor(identity["subject"], identity["role"])
                for token, identity in generated.items()
            }
        else:
            identities = configured_identities() if identities is None else identities
    else:
        profiles = profiles or {"default": provider or FixtureProvider()}
        knowledge = knowledge or Knowledge()
        identities = configured_identities() if identities is None else identities
    store = Store(path or os.getenv("AIRCE_DB", "airce.sqlite3"))
    if demo:
        print(f"AIRCE demo mode: isolated database at {store.path}; paid inference disabled.")
    credentials = {fingerprint(token): actor for token, actor in identities.items()}
    app = FastAPI(title="AIRCE · AI Risk Classification & Evidence Workbench", version="1.1")
    bearer = HTTPBearer(auto_error=False)

    def selected_provider():
        selected = store.selected_provider()
        return profiles.get(selected) or UnsupportedProvider(selected, "provider_profile_unavailable")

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

    def analyst(actor: Annotated[Actor, Depends(authenticated)]):
        if actor.role != "analyst":
            raise HTTPException(403, "Analyst authority required")
        return actor

    def admin(actor: Annotated[Actor, Depends(authenticated)]):
        if actor.role != "admin":
            raise HTTPException(403, "Administrator authority required")
        return actor

    @app.exception_handler(WorkflowError)
    def workflow_error(request: Request, error: WorkflowError):
        return JSONResponse({"detail": str(error)}, status_code=error.status)

    @app.post("/use-cases", status_code=201)
    def new_use_case(body: UseCase, actor: Annotated[Actor, Depends(editor)]):
        return store.create_use_case(body.name, actor.subject)

    @app.get("/use-cases")
    def list_use_cases(actor: Annotated[Actor, Depends(authenticated)]):
        return store.list_use_cases()

    @app.get("/assessments")
    def list_assessments(actor: Annotated[Actor, Depends(authenticated)]):
        return store.list_assessments()

    @app.post("/use-cases/{use_case_id}/assessments", status_code=201)
    def new_assessment(use_case_id: str, body: Draft, actor: Annotated[Actor, Depends(editor)]):
        return store.create_draft(use_case_id, body, actor.subject)

    @app.post("/assessments/{assessment_id}/run")
    async def run(assessment_id: str, actor: Annotated[Actor, Depends(editor)]):
        provider = await run_in_threadpool(selected_provider)
        configured_window = getattr(provider, "timeout", 8) * getattr(provider, "max_attempts", 2)
        lease = max(60, configured_window + 15)
        run_id, payload, verified = await run_in_threadpool(
            store.start, assessment_id, actor.subject, time.time(), True, lease,
        )
        result = await assess(Dossier.model_validate(payload), knowledge, provider, verified=verified, bind_proposals=True)
        return await run_in_threadpool(store.finish, assessment_id, run_id, result, actor.subject)

    @app.get("/settings/provider")
    def provider_status(actor: Annotated[Actor, Depends(authenticated)]):
        return settings_view(profiles, store.selected_provider())

    @app.put("/settings/provider")
    def select_provider(body: ProviderSelection, actor: Annotated[Actor, Depends(admin)]):
        provider = profiles.get(body.profile)
        if provider is None or isinstance(provider, UnsupportedProvider):
            raise HTTPException(422, "Select an enabled, owner-configured profile")
        store.select_provider(body.profile, actor.subject)
        return settings_view(profiles, body.profile)

    @app.post("/settings/provider/connection-test")
    async def probe_provider(actor: Annotated[Actor, Depends(admin)]):
        provider = await run_in_threadpool(selected_provider)
        details = {"provider": provider.version, "model": getattr(provider, "model", None),
                   "generation_attempted": False}
        probe = getattr(provider, "probe", None)
        if probe is None:
            return details | {"status": "unsupported", "reason": "connection_test_unavailable"}
        try:
            return details | await asyncio.wait_for(probe(), timeout=5)
        except TimeoutError:
            return details | {"status": "unavailable", "reason": "timeout"}

    @app.get("/assessments/{assessment_id}")
    def get_assessment(assessment_id: str, actor: Annotated[Actor, Depends(authenticated)]):
        return store.get(assessment_id)

    @app.get("/assessments/{assessment_id}/proposals")
    def get_proposals(assessment_id: str, actor: Annotated[Actor, Depends(authenticated)]):
        return store.proposals(assessment_id)

    @app.post("/assessments/{assessment_id}/proposals/{proposal_id}/accept")
    def accept_fact(assessment_id: str, proposal_id: str, body: EvidenceRequest,
                    actor: Annotated[Actor, Depends(analyst)]):
        return store.review_fact(assessment_id, proposal_id, actor.subject, "ACCEPTED", body.rationale)

    @app.post("/assessments/{assessment_id}/proposals/{proposal_id}/reject")
    def reject_fact(assessment_id: str, proposal_id: str, body: EvidenceRequest,
                    actor: Annotated[Actor, Depends(analyst)]):
        return store.review_fact(assessment_id, proposal_id, actor.subject, "REJECTED", body.rationale)

    @app.post("/assessments/{assessment_id}/fact-verification/complete", status_code=201)
    def complete_verification(assessment_id: str, actor: Annotated[Actor, Depends(analyst)]):
        return store.complete_verification(assessment_id, actor.subject)

    @app.post("/assessments/{assessment_id}/replay")
    def replay(assessment_id: str, actor: Annotated[Actor, Depends(reviewer)]):
        with store.transaction() as db:
            if not store.verify_in_transaction(db)["valid"]:
                raise HTTPException(409, "Audit verification failed. Investigate before replay.")
            assessment = store.get_in_transaction(db, assessment_id)
        previous = assessment["result"]
        if previous is None or previous.get("classification_deferred"):
            raise HTTPException(409, "A completed classification result is required for replay")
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

    @app.get("/healthz", include_in_schema=False)
    def healthz():
        return {"status": "ok", "mode": "demo" if demo else "standard"}

    def demo_guard(request: Request):
        if not demo:
            raise HTTPException(404, "Demonstration mode is not enabled")
        host = (request.client.host if request.client else "") or ""
        if not is_loopback_host(host):
            raise HTTPException(403, "Demonstration endpoints require loopback access")
        return True

    @app.get("/demo/status")
    def demo_status():
        if not demo:
            raise HTTPException(404, "Demonstration mode is not enabled")
        with store.transaction() as db:
            count = db.execute("SELECT count(*) FROM use_cases").fetchone()[0]
        return {
            "mode": "demo",
            "demo": True,
            "provider": "fixture/offline-recorded",
            "paid_inference_enabled": False,
            "database_isolated": True,
            "use_cases": count,
            "identities_generated": demo_tokens is not None,
        }

    @app.post("/demo/bootstrap", status_code=201)
    def demo_bootstrap(request: Request):
        demo_guard(request)
        if demo_tokens is None:
            raise HTTPException(409, "Demonstration identities were server-configured; bootstrap is unavailable")
        cases = seed_demo_data(store)
        roles = {
            actor.role: {"subject": actor.subject, "token": token}
            for token, actor in identities.items()
        }
        return {"mode": "demo", "roles": roles, "cases": cases}

    @app.post("/demo/reset")
    def demo_reset(request: Request):
        demo_guard(request)
        database = Path(store.path)
        for suffix in ("", "-wal", "-shm"):
            try:
                (database.parent / (database.name + suffix)).unlink(missing_ok=True)
            except OSError:
                pass
        Store(store.path)  # recreate schema on the isolated demo database
        cases = seed_demo_data(store)
        return {"mode": "demo", "reset": True, "cases": cases}

    frontend_dist = Path(__file__).resolve().parent.parent / "frontend" / "dist"
    frontend_index = frontend_dist / "index.html"
    repository_root = Path(__file__).resolve().parent.parent
    documentation = repository_root / "docs"
    r01b_evidence = repository_root / "evaluation" / "r01b"
    if documentation.is_dir():
        app.mount(
            "/reference/docs",
            StaticFiles(directory=documentation),
            name="reference-docs",
        )
    if r01b_evidence.is_dir():
        app.mount(
            "/reference/r01b",
            StaticFiles(directory=r01b_evidence),
            name="r01b-evidence",
        )

    if frontend_index.is_file():
        frontend_assets = frontend_dist / "assets"
        if frontend_assets.is_dir():
            app.mount(
                "/app/assets",
                StaticFiles(directory=frontend_assets),
                name="frontend-assets",
            )

        @app.get("/", include_in_schema=False)
        def frontend_root():
            return RedirectResponse("/app/")

        @app.get("/app", include_in_schema=False)
        def frontend_redirect():
            return RedirectResponse("/app/")

        @app.get("/app/", include_in_schema=False)
        def frontend_index_page():
            return FileResponse(frontend_index)

        @app.get("/app/{full_path:path}", include_in_schema=False)
        def frontend_route(full_path: str):
            return FileResponse(frontend_index)

    return app


def app_factory():
    if is_demo_mode():
        # Demo mode always uses an isolated database and the offline fixture
        # provider, regardless of standard-mode environment variables.
        return create_app()
    mode = os.getenv("AIRCE_PROVIDER", "fixture")
    path = os.getenv("AIRCE_DB", "airce.sqlite3")
    return create_app(path, profiles=load_profiles(path, mode))

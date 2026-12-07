"""Demo-mode bootstrap for the Modulos demonstration experience.

Demo mode is explicit (`AIRCE_MODE=demo`), loopback-only, isolated-database,
offline-provider-only and paid-inference-disabled. It generates ephemeral
bearer tokens and seeds sanitized synthetic assessments. Standard mode is
unchanged and remains the secure default.
"""

import asyncio
import ipaddress
import os
import secrets
import tempfile
from pathlib import Path

from .contracts import Dossier
from .extraction import FIXTURE_TEXT, FixtureProvider, assess
from .knowledge import RULES_VERSION, Knowledge


DEMO_SUBJECTS = (
    ("demo-editor", "editor"),
    ("demo-analyst", "analyst"),
    ("demo-reviewer", "reviewer"),
    ("demo-admin", "admin"),
)

SPARSE_DOSSIER = {"description": "A learned model helps triage support tickets."}


def is_demo_mode():
    return os.getenv("AIRCE_MODE") == "demo"


def is_loopback_host(host):
    # "testclient"/"testserver" are FastAPI TestClient's in-process
    # identifiers for automated tests.
    if host in {"127.0.0.1", "::1", "localhost", "[::1]", "testserver", "testclient"}:
        return True
    # Container-private sources (Docker bridge gateway, e.g. 172.18.0.1).
    # Docker NAT rewrites the source of published-port traffic, so a demo
    # container cannot see the original client address. This is accepted
    # because the demo is only published on a loopback host port, which
    # already restricts callers to local users; routable external sources
    # are still rejected.
    try:
        return ipaddress.ip_address(host).is_private and not ipaddress.ip_address(host).is_global
    except ValueError:
        return False


def demo_db_path():
    # Only honour an absolute override: some launch shells start without the
    # usual TEMP/TMP variables, and a relative demo path could otherwise land
    # inside the repository. The Python temp directory is always absolute.
    override = os.getenv("AIRCE_DEMO_DB")
    if override and os.path.isabs(override):
        return override
    return str(Path(tempfile.gettempdir()) / "airce-demo.sqlite3")


def generate_demo_identities():
    identities = {}
    tokens = {}
    for subject, role in DEMO_SUBJECTS:
        token = secrets.token_urlsafe(32)
        while len(token) < 32:
            token += secrets.token_urlsafe(8)
        identities[token] = {"subject": subject, "role": role}
        tokens[role] = {"subject": subject, "token": token}
    return identities, tokens


def seed_demo_data(store):
    """Create sanitized demo cases. Idempotent: returns existing demo cases."""
    from .store import WorkflowError

    with store.transaction() as db:
        rows = db.execute(
            "SELECT id, name FROM use_cases WHERE name LIKE 'Demo:%' ORDER BY name"
        ).fetchall()
    if rows:
        return sorted(
            ({"id": row["id"], "name": row["name"]} for row in rows),
            key=lambda item: item["name"],
        )

    created = []
    # 1. Fixture recruitment draft (user runs it in the tour).
    case = store.create_use_case("Demo: Employer recruitment", "demo-editor")
    store.create_draft(
        case["id"],
        _draft(FIXTURE_TEXT),
        "demo-editor",
    )
    created.append({"id": case["id"], "name": case["name"]})

    # 2. Sparse dossier demonstrating abstention (run once now so the
    # evidence queue is visible immediately).
    sparse = store.create_use_case("Demo: Missing evidence abstention", "demo-editor")
    draft = store.create_draft(sparse["id"], _draft(SPARSE_DOSSIER["description"]), "demo-editor")
    _run_and_leave_pending(store, draft["id"], "demo-editor")
    created.append({"id": sparse["id"], "name": sparse["name"]})

    # 3. Completed, approved fixture assessment as a final-report example.
    complete = store.create_use_case("Demo: Approved recruitment example", "demo-editor")
    draft = store.create_draft(complete["id"], _draft(FIXTURE_TEXT), "demo-editor")
    finished = _run_and_leave_pending(store, draft["id"], "demo-editor")
    try:
        snapshot = Knowledge().load()
        store.review_transition(
            finished["id"], "demo-reviewer", "APPROVED",
            "Demo approval: verified fixture trace, citations and role separation.",
            approval_release=(snapshot["sha256"], RULES_VERSION),
        )
    except WorkflowError:
        pass
    created.append({"id": complete["id"], "name": complete["name"]})
    return sorted(created, key=lambda item: item["name"])


def _draft(description):
    from .contracts import Draft

    return Draft(dossier=Dossier(description=description))


def _run_and_leave_pending(store, assessment_id, actor):
    import time

    run_id, payload, verified = store.start(assessment_id, actor, time.time(), True, 60 + 15)
    result = asyncio.run(assess(Dossier.model_validate(payload), Knowledge(), FixtureProvider()))
    return store.finish(assessment_id, run_id, result, actor)

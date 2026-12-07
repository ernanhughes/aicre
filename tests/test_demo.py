import os

from fastapi.testclient import TestClient

from airce.api import create_app
from airce.demo import is_demo_mode


def test_standard_mode_has_no_demo_endpoints(tmp_path, monkeypatch):
    monkeypatch.delenv("AIRCE_MODE", raising=False)
    monkeypatch.setenv("AIRCE_DB", str(tmp_path / "standard.sqlite3"))
    monkeypatch.setenv("AIRCE_IDENTITIES", "{}")
    with TestClient(create_app()) as client:
        assert client.get("/demo/status").status_code == 404
        assert client.post("/demo/bootstrap").status_code == 404
        assert client.post("/demo/reset").status_code == 404


def test_demo_bootstrap_seeds_isolated_roles_and_cases(tmp_path, monkeypatch):
    monkeypatch.setenv("AIRCE_MODE", "demo")
    monkeypatch.setenv("AIRCE_DEMO_DB", str(tmp_path / "demo.sqlite3"))
    monkeypatch.delenv("AIRCE_IDENTITIES", raising=False)
    assert is_demo_mode()
    with TestClient(create_app()) as client:
        status = client.get("/demo/status")
        assert status.status_code == 200
        body = status.json()
        assert body["mode"] == "demo" and body["paid_inference_enabled"] is False
        assert body["database_isolated"] is True

        first = client.post("/demo/bootstrap")
        assert first.status_code == 201
        payload = first.json()
        assert set(payload["roles"]) == {"editor", "analyst", "reviewer", "admin"}
        tokens = {role: entry["token"] for role, entry in payload["roles"].items()}
        assert len(set(tokens.values())) == 4 and all(len(token) >= 32 for token in tokens.values())
        assert len(payload["cases"]) == 3

        # Idempotent: reseeding does not duplicate demo cases.
        second = client.post("/demo/bootstrap")
        assert second.status_code == 201
        assert second.json()["cases"] == payload["cases"]

        editor = {"Authorization": f"Bearer {tokens['editor']}"}
        reviewer = {"Authorization": f"Bearer {tokens['reviewer']}"}
        analyst = {"Authorization": f"Bearer {tokens['analyst']}"}

        # Real backend enforcement still applies to demo tokens.
        assert client.get("/use-cases", headers=editor).status_code == 200
        assert client.get("/use-cases").status_code == 401
        assert client.get("/metrics", headers=editor).status_code == 403
        assert client.get("/metrics", headers=reviewer).status_code == 200

        # Analyst cannot approve; reviewer can.
        drafts = [item for item in client.get("/assessments", headers=reviewer).json()
                  if item["state"] == "DRAFT"]
        assert drafts, "demo seed must include a runnable draft"
        run = client.post(f"/assessments/{drafts[0]['id']}/run", headers=editor)
        assert run.status_code == 200 and run.json()["state"] == "PENDING_REVIEW"
        target = run.json()["id"]
        assert client.post(
            f"/assessments/{target}/reviews", headers=analyst,
            json={"decision": "APPROVED", "rationale": "analyst must not approve"},
        ).status_code == 403
        approval = client.post(
            f"/assessments/{target}/reviews", headers=reviewer,
            json={"decision": "APPROVED", "rationale": "demo reviewer approval"},
        )
        assert approval.status_code == 200
        assert approval.json()["result"]["review_status"] == "APPROVED"


def test_demo_reset_only_touches_isolated_database(tmp_path, monkeypatch):
    monkeypatch.setenv("AIRCE_MODE", "demo")
    demo_db = tmp_path / "demo.sqlite3"
    monkeypatch.setenv("AIRCE_DEMO_DB", str(demo_db))
    monkeypatch.delenv("AIRCE_IDENTITIES", raising=False)
    with TestClient(create_app()) as client:
        client.post("/demo/bootstrap")
        assert demo_db.is_file()
        reset = client.post("/demo/reset")
        assert reset.status_code == 200 and reset.json()["reset"] is True
        assert len(reset.json()["cases"]) == 3

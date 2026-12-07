import asyncio
import json

import httpx
import pytest
from fastapi.testclient import TestClient

from airce.api import app_factory
from airce.contracts import Dossier
from airce.extraction import assess
from airce.knowledge import Knowledge
from airce.providers import configured_provider


@pytest.fixture
def settings_env(monkeypatch, tmp_path):
    actors = {
        "settings-admin": {"role": "admin", "token": "admin-settings-test-token-000000000"},
        "settings-editor": {"role": "editor", "token": "editor-settings-test-token-00000000"},
        "settings-reviewer": {"role": "reviewer", "token": "reviewer-settings-test-token-000000"},
    }
    for key in ("AIRCE_LLM_BASE_URL", "AIRCE_LLM_API_KEY", "AIRCE_LLM_LOCAL_API_KEY", "AIRCE_LLM_MODEL",
                "AIRCE_LLM_PRICE_IN", "AIRCE_LLM_PRICE_OUT", "AIRCE_LLM_RUN_BUDGET_USD",
                "AIRCE_LLM_TOTAL_BUDGET_USD", "AIRCE_LLM_PROVIDER_NAME", "AIRCE_LLM_BILLING_MODE",
                "AIRCE_RECORD_CASSETTES"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("AIRCE_PROVIDER", "fixture")
    monkeypatch.setenv("AIRCE_IDENTITIES", json.dumps(actors))
    monkeypatch.setenv("AIRCE_DB", str(tmp_path / "settings.sqlite3"))
    monkeypatch.setenv("AIRCE_MODEL_PROFILES", json.dumps({
        "ollama-dev": {"mode": "ollama", "model": "qwen-test"},
        "llama-dev": {"mode": "llama.cpp", "model": "llama-test"},
        "pi-preview": {"mode": "pi"},
    }))
    return {entry["role"]: {"Authorization": f"Bearer {entry['token']}"} for entry in actors.values()}


def test_only_admin_switches_owner_profiles_and_connection_probe_uses_no_generation(monkeypatch, settings_env):
    requests = []

    def respond(request):
        requests.append(request)
        model = {11434: "qwen-test", 8080: "llama-test"}[request.url.port]
        return httpx.Response(200, json={"data": [{"id": model}]})

    original = httpx.AsyncClient
    monkeypatch.setattr(httpx, "AsyncClient",
                        lambda **opts: original(transport=httpx.MockTransport(respond), **opts))
    editor, admin = settings_env["editor"], settings_env["admin"]
    with TestClient(app_factory()) as client:
        endpoint = "/settings/provider"
        assert client.get(endpoint, headers=editor).json()["selected_profile"] == "default"
        assert client.put(endpoint, headers=editor, json={"profile": "ollama-dev"}).status_code == 403
        assert client.put(endpoint, headers=admin, json={"profile": "pi-preview"}).status_code == 422
        assert client.put(endpoint, headers=admin, json={"profile": "arbitrary"}).status_code == 422
        assert client.put(endpoint, headers=admin, json={"profile": "ollama-dev", "base_url": "irrelevant"}).status_code == 422
        assert client.post(f"{endpoint}/connection-test", headers=editor).status_code == 403
        for profile in ("ollama-dev", "llama-dev"):
            assert client.put(endpoint, headers=admin, json={"profile": profile}).json()["selected_profile"] == profile
            response = client.post(f"{endpoint}/connection-test", headers=admin).json()
            assert response["status"] == "reachable"
            assert response["configured_model_listed"] and not response["generation_attempted"]
    assert [(req.method, req.url.path) for req in requests] == [("GET", "/v1/models")] * 2
    assert all(not req.content for req in requests)
    with TestClient(app_factory()) as client:
        assert client.get("/settings/provider", headers=editor).json()["selected_profile"] == "llama-dev"
    monkeypatch.setenv("AIRCE_MODEL_PROFILES", "{}")
    with TestClient(app_factory()) as client:
        assert client.get("/settings/provider", headers=editor).json()["selection_status"] == "unavailable"
        assert client.post("/settings/provider/connection-test", headers=admin).json()["status"] == "unsupported"


def test_external_subscription_uses_separate_billing_basis(monkeypatch, tmp_path):
    def respond(request):
        return httpx.Response(200, json={
            "choices": [{"message": {"content": '{"claims":[],"uncertainties":[]}'}}],
            "usage": {"prompt_tokens": 400, "completion_tokens": 20},
        })

    original = httpx.AsyncClient
    monkeypatch.setattr(httpx, "AsyncClient",
                        lambda **opts: original(transport=httpx.MockTransport(respond), **opts))
    for key, value in {
        "AIRCE_LLM_BASE_URL": "https://models.example.org/v1", "AIRCE_LLM_MODEL": "test-sub-model",
        "AIRCE_AUTHORIZE_PAID_CALLS": "yes", "AIRCE_LLM_PRICE_IN": "1", "AIRCE_LLM_PRICE_OUT": "1",
        "AIRCE_LLM_RUN_BUDGET_USD": "1", "AIRCE_LLM_TOTAL_BUDGET_USD": "1",
        "AIRCE_LLM_BILLING_MODE": "subscription",
    }.items():
        monkeypatch.setenv(key, value)
    runtime = asyncio.run(assess(
        Dossier(description="Synthetic input.", model_data_policy="sanitized_external"),
        Knowledge(), configured_provider("external", tmp_path / "sub.sqlite3"),
    ))["execution"]
    assert runtime["cost_basis"] == "subscription_usage_value"
    assert runtime["cost_usd"] > 0 and runtime["incremental_api_charge_usd"] is None


def test_external_profile_never_borrows_a_key_for_another_origin(monkeypatch, tmp_path):
    seen = []

    def respond(request):
        seen.append((request.url.host, request.headers.get("Authorization")))
        return httpx.Response(200, json={"data": []})

    original = httpx.AsyncClient
    monkeypatch.setattr(httpx, "AsyncClient",
                        lambda **opts: original(transport=httpx.MockTransport(respond), **opts))
    for key, value in {
        "AIRCE_LLM_BASE_URL": "https://first.example/v1", "AIRCE_LLM_MODEL": "test-model",
        "AIRCE_AUTHORIZE_PAID_CALLS": "yes", "AIRCE_LLM_PRICE_IN": "1", "AIRCE_LLM_PRICE_OUT": "1",
        "AIRCE_LLM_RUN_BUDGET_USD": "1", "AIRCE_LLM_TOTAL_BUDGET_USD": "1",
        "AIRCE_LLM_API_KEY": "test-primary", "AIRCE_PROVIDER_KEY_SECOND": "test-other",
    }.items():
        monkeypatch.setenv(key, value)
    database = tmp_path / "scoped.sqlite3"
    first = configured_provider("external", database)
    with pytest.raises(ValueError, match="requires its own named API key"):
        configured_provider("external", database, {"base_url": "https://other.example/v1"})
    second = configured_provider("external", database, {
        "base_url": "https://other.example/v1", "api_key_env": "AIRCE_PROVIDER_KEY_SECOND",
    })
    asyncio.run(first.probe())
    asyncio.run(second.probe())
    assert seen == [("first.example", "Bearer test-primary"), ("other.example", "Bearer test-other")]

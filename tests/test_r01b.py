import asyncio
import json
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory

import httpx
from fastapi.testclient import TestClient

from airce.api import create_app
from airce.contracts import Dossier
from airce.extraction import assess
from airce.knowledge import Knowledge
from airce.model_records import BudgetLedger
from airce.providers import CassetteProvider, ChatCompletionsProvider, SOURCE_BOUND_PROMPT_VERSION, request_payload
from evaluation.demo_workflow import ROLES
from evaluation.replay_r01b import CASSETTES, PREFERRED_MODEL, replay


def test_source_bound_prompt_exposes_exact_source_ids_without_changing_legacy_request():
    evidence = [{"id": "rollout", "source": "private label", "text": "Rollout in France."}]
    old = request_payload("local-model", "A product description.", evidence, 800,
                          response_format="json_schema")
    new = request_payload("local-model", "A product description.", evidence, 800,
                          response_format="json_schema", prompt_version=SOURCE_BOUND_PROMPT_VERSION)
    assert "sources" not in json.loads(old["messages"][1]["content"])
    assert json.loads(new["messages"][1]["content"])["sources"] == [
        {"id": "description", "text": "A product description."},
        {"id": "rollout", "text": "Rollout in France."},
    ]
    assert new["response_format"]["json_schema"]["schema"]["$defs"]["Claim"]["properties"]["evidence_id"][
        "enum"
    ] == ["description", "rollout"]
    assert "private label" not in json.dumps(new) and "tools" not in new


def test_source_bound_response_does_not_repair_a_wrong_source_id(monkeypatch):
    def handle(request):
        body = json.loads(request.content)
        assert body["reasoning_effort"] == "none"
        assert body["temperature"] == 0
        claims = [{"evidence_id": "description", "quote": "Deployer based in France.",
                   "key": "scope", "value": "eu_deployer"}]
        return httpx.Response(200, json={
            "choices": [{"message": {"content": json.dumps({"claims": claims, "uncertainties": []})}}],
            "usage": {"prompt_tokens": 40, "completion_tokens": 30},
        })

    original = httpx.AsyncClient
    monkeypatch.setattr(httpx, "AsyncClient",
                        lambda **opts: original(transport=httpx.MockTransport(handle), **opts))
    dossier = Dossier(description="Applicant interviews.", evidence=[
        {"id": "rollout", "source": "rollout", "text": "Deployer based in France."},
    ])
    provider = ChatCompletionsProvider("http://127.0.0.1:8080/v1", None, "test-model", local=True,
                                       prompt_version=SOURCE_BOUND_PROMPT_VERSION, response_format="json_schema",
                                       reasoning_effort="none", temperature=0)
    result = asyncio.run(assess(dossier, Knowledge(), provider, bind_proposals=True))
    assert result["invalid_model_proposals"] == [{"key": "scope", "reason": "invalid_source_or_value"}]
    assert result["model_suggestions"] == [] and result["established_facts"] == {}
    assert result["execution"]["prompt_version"] == SOURCE_BOUND_PROMPT_VERSION


def test_recorded_live_workflow_replays_without_model_traffic(monkeypatch):
    def forbid_network(**kwargs):
        raise AssertionError("Offline replay must not contact a model")

    monkeypatch.setattr(httpx, "AsyncClient", forbid_network)
    provider = CassetteProvider(CASSETTES, PREFERRED_MODEL, prompt_version=SOURCE_BOUND_PROMPT_VERSION,
                                output_limit=4000, output_field="max_tokens", response_format="json_schema",
                                api_protocol="responses")
    with TemporaryDirectory() as temp:
        with TestClient(create_app(Path(temp) / "recorded.sqlite3", identities=ROLES, provider=provider)) as client:
            result = replay(client)
    assert result["response_origin"] == "recorded_http"
    assert not result["live_model_called"]
    workflow = result["workflow"]
    assert workflow["status"] == "completed" and workflow["audit_verified"]
    assert {"annex_iii_use", "material_influence"} <= set(workflow["live_model_fact_keys_used"])
    assert workflow["approval"]["approved_outcome"] == "HIGH_RISK"


def test_opencode_native_responses_incomplete_status_is_diagnostic(monkeypatch, tmp_path):
    def handle(request):
        body = json.loads(request.content)
        assert request.url.path == "/inference/go/openai/v1/responses"
        assert request.headers.get("x-opencode-session")
        assert "AIRCE" in request.headers["User-Agent"]
        assert body["text"]["format"]["type"] == "json_schema"
        assert not {"tools", "mcp", "previous_response_id"} & body.keys()
        return httpx.Response(200, json={
            "status": "incomplete", "incomplete_details": {"reason": "max_output_tokens"},
            "usage": {"input_tokens": 30, "output_tokens": 100}, "output": [],
        })

    original = httpx.AsyncClient
    monkeypatch.setattr(httpx, "AsyncClient",
                        lambda **opts: original(transport=httpx.MockTransport(handle), **opts))
    provider = ChatCompletionsProvider(
        "https://opencode.ai/inference/go/openai/v1", None, "test-model", local=False,
        paid_authorized=True, price_in=Decimal(0), price_out=Decimal(0), run_budget=0,
        ledger=BudgetLedger(tmp_path / "budget.sqlite3", 0), retries=0, api_protocol="responses",
        response_format="json_schema",
    )
    dossier = Dossier(description="Synthetic test.", model_data_policy="sanitized_external")
    result = asyncio.run(assess(dossier, Knowledge(), provider, bind_proposals=True))
    execution = result["execution"]
    assert execution["attempt_details"][0]["provider_diagnostic"] == {
        "response_status": "incomplete", "incomplete_reason": "max_output_tokens",
    }
    assert execution["output_tokens"] == 100
    assert result["outcome"] == "INSUFFICIENT_EVIDENCE" and not result["established_facts"]

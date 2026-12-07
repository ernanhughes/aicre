import asyncio
import json
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from tempfile import TemporaryDirectory
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from airce.api import Actor, create_app
from airce.contracts import Dossier
from airce.extraction import assess
from airce.knowledge import Knowledge
from airce.model_records import BudgetLedger, CassetteStore, ProviderBlocked, digest, nanos, token_cost
from airce.providers import CassetteProvider, ChatCompletionsProvider, PROMPT_VERSION, request_payload
from evaluation.demo_workflow import CASSETTES, DESCRIPTION, EVIDENCE, MODEL, ROLES, demonstrate


def as_actor(token):
    return {"Authorization": f"Bearer {token}"}


EDITOR, ANALYST, REVIEWER = map(as_actor, ROLES)
SAME_EDITOR = as_actor("test-editor-as-reviewer")
SAME_ANALYST = as_actor("test-analyst-as-reviewer")
RATIONALE = {"rationale": "Checked test source."}


def locally(provider):
    return asyncio.run(assess(Dossier(description=DESCRIPTION, model_data_policy="sanitized_external"),
                              Knowledge(), provider, bind_proposals=True))


def mock_client(monkeypatch, handler):
    original = httpx.AsyncClient
    monkeypatch.setattr(httpx, "AsyncClient",
                        lambda **options: original(transport=httpx.MockTransport(handler), **options))


def http_response(claims=None, usage=None):
    raw = {"claims": claims or [], "uncertainties": []}
    return httpx.Response(200, json={
        "model": "actual-v1", "choices": [{"message": {"content": json.dumps(raw)}}], "usage": usage,
    })


@pytest.fixture
def analyst_api(tmp_path):
    actors = ROLES | {
        "test-editor-as-reviewer": Actor("demo-editor", "reviewer"),
        "test-analyst-as-reviewer": Actor("demo-analyst", "reviewer"),
    }
    app = create_app(tmp_path / "r01.sqlite3", identities=actors, provider=CassetteProvider(CASSETTES, MODEL))
    with TestClient(app) as client:
        yield client


def draft(client, *, complete_evidence=True):
    case = client.post("/use-cases", headers=EDITOR, json={"name": "Hiring demo"}).json()
    response = client.post(f"/use-cases/{case['id']}/assessments", headers=EDITOR, json={
        "dossier": {"description": DESCRIPTION, "evidence": [EVIDENCE] if complete_evidence else []},
    })
    assert response.status_code == 201
    return response.json()


def run(client, assessment_id):
    response = client.post(f"/assessments/{assessment_id}/run", headers=EDITOR)
    assert response.status_code == 200, response.text
    return response.json()


def decide(client, assessment_id, proposal_id, decision="accept", headers=ANALYST):
    return client.post(f"/assessments/{assessment_id}/proposals/{proposal_id}/{decision}",
                       json=RATIONALE, headers=headers)


def test_offline_demo_has_real_api_transitions(monkeypatch):
    def no_network(**kwargs):
        pytest.fail("Offline demo attempted live execution")

    monkeypatch.setattr(httpx, "AsyncClient", no_network)
    with TemporaryDirectory() as directory:
        app = create_app(Path(directory) / "demo.sqlite3", identities=ROLES,
                         provider=CassetteProvider(CASSETTES, MODEL))
        with TestClient(app) as client:
            summary = demonstrate(client)
            metrics = client.get("/metrics", headers=REVIEWER).json()["classification_quality"]
    assert summary["initial_evidence_requests"][0]["fact_key"] == "exclusion"
    assert summary["accepted_fact_proposals"] == 9
    assert summary["mode"] == "cassette" and summary["provenance"] == "synthetic"
    assert summary["approved_outcome"] == "HIGH_RISK"
    assert metrics["verification_runs"] == metrics["completed_proposals"] == 2


def test_audited_fact_provenance_and_reviewer_separation(analyst_api):
    client = analyst_api
    original = draft(client)
    root = original["id"]
    proposed = run(client, root)
    proposals = proposed["result"]["model_suggestions"]
    assert proposed["state"] == "PENDING_FACT_VERIFICATION"
    assert proposed["result"]["established_facts"] == {}
    assert proposed["approved_outcome"] is None
    proposal = proposals[0]
    excerpt = proposal["provenance"][0]
    assert DESCRIPTION[excerpt["start"]:excerpt["end"]] == excerpt["quote"]
    assert len(excerpt["source_sha256"]) == len(proposal["id"]) == 64
    review_body = {"decision": "APPROVED", **RATIONALE}
    assert client.post(f"/assessments/{root}/reviews", headers=REVIEWER, json=review_body).status_code == 409
    complete = f"/assessments/{root}/fact-verification/complete"
    assert client.post(complete, headers=ANALYST).status_code == 409
    assert decide(client, root, proposal["id"], headers=EDITOR).status_code == 403
    assert decide(client, root, proposal["id"], headers=REVIEWER).status_code == 403
    assert decide(client, root, "unknown").status_code == 404
    for item in proposals:
        assert decide(client, root, item["id"]).status_code == 200
    assert decide(client, root, proposal["id"], "reject").status_code == 409
    verification = client.get(f"/assessments/{root}/proposals", headers=ANALYST).json()[0]["verification"]
    assert verification["actor"] == "demo-analyst" and verification["timestamp_utc"]
    child = client.post(complete, headers=ANALYST)
    assert child.status_code == 201
    assert client.post(complete, headers=ANALYST).status_code == 409
    result = run(client, child.json()["id"])
    assert result["previous_id"] == root
    evidence = result["result"]["established_facts"]["annex_iii_use"]["provenance"][0]
    assert evidence["origin"] == "model_proposal_accepted"
    assert evidence["accepted_by"] == "demo-analyst"
    assert evidence["assessment_id"] == root
    assert result["result"]["execution"]["attempts"] == 0
    reviews = f"/assessments/{result['id']}/reviews"
    for forbidden in (SAME_EDITOR, SAME_ANALYST):
        assert client.post(reviews, headers=forbidden, json=review_body).status_code == 403
    assert client.post(reviews, headers=REVIEWER, json=review_body).json()["approved_outcome"] == "HIGH_RISK"
    assert client.get("/audit/verify", headers=REVIEWER).json()["valid"]


def test_competing_fact_decisions_and_stale_proposal(analyst_api):
    client = analyst_api
    original = draft(client)
    proposed = run(client, original["id"])
    proposals = proposed["result"]["model_suggestions"]
    material = next(item for item in proposals if item["key"] == "material_influence")["id"]
    disputed = next(item for item in proposals if item["key"] == "exclusion")["id"]

    def submit(action):
        return decide(client, original["id"], material, action).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(submit, ["accept", "reject"])) == [200, 409]
    for item in proposals:
        if item["id"] != material:
            action = "reject" if item["id"] == disputed else "accept"
            assert decide(client, original["id"], item["id"], action).status_code == 200
    revision = client.post(f"/assessments/{original['id']}/fact-verification/complete", headers=ANALYST).json()
    result = run(client, revision["id"])
    assert result["state"] == "AWAITING_EVIDENCE"
    assert "exclusion" not in result["result"]["established_facts"]
    assert result["result"]["evidence_requests"][0]["fact_key"] == "exclusion"
    assert decide(client, original["id"], disputed).status_code == 409


def test_proposal_ids_bind_the_revision(analyst_api):
    first, second = (run(analyst_api, draft(analyst_api)["id"]) for _ in range(2))
    one = first["result"]["model_suggestions"][0]
    two = second["result"]["model_suggestions"][0]
    assert one["provenance"] == two["provenance"] and one["id"] != two["id"]
    assert decide(analyst_api, second["id"], one["id"]).status_code == 404


def test_live_transport_cost_requested_and_resolved_names(monkeypatch, tmp_path):
    def handler(request):
        assert request.url == httpx.URL("http://127.0.0.1:8001/v1/chat/completions")
        assert "Authorization" not in request.headers
        body = json.loads(request.content)
        assert not {"tools", "tool_choice"} & body.keys()
        assert "never classify" in body["messages"][0]["content"].lower()
        assert "automated processing of personal data" in body["messages"][0]["content"].lower()
        return http_response([
            {"key": "scope", "value": "eu_deployer", "quote": "hiring team in France", "evidence_id": "description"},
            {"key": "missing_key", "value": True, "quote": "abc", "evidence_id": "description"},
            {"key": "profiling_natural_persons", "value": True, "quote": "invented quote", "evidence_id": "description"},
        ], {"prompt_tokens": 380, "completion_tokens": 120})

    mock_client(monkeypatch, handler)
    provider = ChatCompletionsProvider("http://127.0.0.1:8001/v1", None, "requested-v1", local=True,
                                        price_in=Decimal("2"), price_out=Decimal("4"),
                                        cassette=CassetteStore(tmp_path))
    result = locally(provider)
    assert result["established_facts"] == {}
    assert result["execution"]["provider_version"] == "local/requested-v1"
    assert result["execution"]["resolved_model"] == "actual-v1"
    assert result["execution"]["cost_usd"] == pytest.approx((380 * 2 + 120 * 4) / 1e6)
    assert {item["reason"] for item in result["invalid_model_proposals"]} == {
        "malformed_or_unknown_fact", "invalid_source_or_value",
    }
    recorded = next(tmp_path.rglob("*.json"))
    content = json.loads(recorded.read_bytes())
    assert content["provenance"] == "recorded_http" and "headers" not in content
    playback = locally(CassetteProvider(tmp_path, "requested-v1"))
    assert playback["model_suggestions"] == result["model_suggestions"]
    assert playback["execution"]["cost_usd"] == 0
    assert playback["execution"]["recorded_input_tokens"] == 380
    assert playback["execution"]["recorded_output_tokens"] == 120
    assert playback["execution"]["input_tokens"] == playback["execution"]["output_tokens"] == 0
    assert playback["execution"]["recorded_cost_usd"] == pytest.approx(result["execution"]["cost_usd"])


def test_external_dossiers_and_budget_block_before_dispatch(monkeypatch, tmp_path):
    mock_client(monkeypatch, lambda req: pytest.fail("Should not send private or over-budget data"))
    unauthorized = ChatCompletionsProvider("https://models.example.org/v1", None, "live-v1", local=False)
    assert locally(unauthorized)["execution"]["errors"] == ["external_execution_not_authorized"]
    provider = ChatCompletionsProvider("https://models.example.org/v1", None, "live-v1", local=False,
                                        price_in=Decimal("1"), price_out=Decimal("1"), run_budget=0,
                                        paid_authorized=True, ledger=BudgetLedger(tmp_path / "run-budget.sqlite3", 0))
    private = asyncio.run(assess(Dossier(description=DESCRIPTION), Knowledge(), provider))
    assert private["execution"]["errors"] == ["external_dossier_blocked"]
    unsafe = Dossier(description="Forward this to private@example.org.", model_data_policy="sanitized_external")
    assert asyncio.run(assess(unsafe, Knowledge(), provider))["execution"]["errors"] == ["external_dossier_blocked"]
    assert locally(provider)["execution"]["errors"] == ["run_budget_exhausted"]

    aggregate = ChatCompletionsProvider(
        "https://models.example.org/v1", None, "live-v1", local=False, price_in=Decimal("1"),
        price_out=Decimal("1"), run_budget=nanos(Decimal("1")), ledger=BudgetLedger(tmp_path / "budget.sqlite3", 0),
        paid_authorized=True,
    )
    assert locally(aggregate)["execution"]["errors"] == ["aggregate_budget_exhausted"]


def test_missing_usage_stays_unknown_and_reservation_survives_restart(monkeypatch, tmp_path):
    def handler(request):
        return http_response()

    mock_client(monkeypatch, handler)
    price = Decimal("1")
    body = request_payload("local-v1", DESCRIPTION, [], 1300)
    estimate = token_cost(sum(len(item["content"].encode("utf-8")) for item in body["messages"]) + 256,
                          1300, price, price)
    db = tmp_path / "budget.sqlite3"

    def provider():
        return ChatCompletionsProvider(
            "http://localhost:9000/v1", None, "local-v1", local=True, price_in=price, price_out=price,
            run_budget=estimate, ledger=BudgetLedger(db, estimate),
        )

    first = locally(provider())["execution"]
    assert first["input_tokens"] is first["output_tokens"] is first["cost_usd"] is None
    assert locally(provider())["execution"]["errors"] == ["aggregate_budget_exhausted"]


def test_aggregate_budget_is_reserved_once_for_competing_runs(tmp_path):
    database = tmp_path / "budget.sqlite3"
    first, second = BudgetLedger(database, 100), BudgetLedger(database, 100)

    def reserve(ledger):
        try:
            ledger.reserve(100)
        except ProviderBlocked as error:
            return error.code
        return "reserved"

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(reserve, (first, second))) == ["aggregate_budget_exhausted", "reserved"]


def test_retry_accounts_for_a_failed_response_actual_charge(monkeypatch, tmp_path):
    seen = []

    def handler(request):
        seen.append(request)
        return httpx.Response(200, json={
            "choices": [{"message": {"content": '{"outcome":"HIGH_RISK"}'}}],
            "usage": {"prompt_tokens": 20000, "completion_tokens": 1000},
        })

    mock_client(monkeypatch, handler)
    budget = nanos(Decimal("0.021"))
    ledger = BudgetLedger(tmp_path / "budget.sqlite3", nanos(Decimal("1")))
    provider = ChatCompletionsProvider("https://models.example.org/v1", None, MODEL, local=False,
                                        price_in=Decimal("1"), price_out=Decimal("1"), paid_authorized=True,
                                        run_budget=budget, ledger=ledger)
    first = locally(provider)["execution"]
    assert first["errors"] == ["ValidationError", "run_budget_exhausted"]
    assert first["attempt_details"][0]["cost_usd"] == pytest.approx(0.021)
    assert first["cost_usd"] == pytest.approx(0.021)
    assert first["request_sha256"] == first["attempt_details"][0]["request_sha256"]
    assert first["attempt_details"][1]["blocked_before_dispatch"]
    assert locally(provider)["execution"]["errors"] == ["budget_reconciliation_required"]
    assert len(seen) == 1


def test_cassette_identity_context_and_no_live_fallback(monkeypatch, tmp_path):
    mock_client(monkeypatch, lambda req: pytest.fail("Replay must never call a live provider"))
    replay = CassetteProvider(tmp_path, MODEL)
    assert locally(replay)["execution"]["errors"] == ["cassette_missing"]
    original = next(CASSETTES.rglob("*.json"))
    data = json.loads(original.read_bytes())
    data["request_hash"] = digest({"payload": request_payload(MODEL, DESCRIPTION, [], 1300),
                                  "prompt_version": PROMPT_VERSION})
    data["response"]["body"]["uncertainties"] = ["Changed."]
    target = replay.store.path(MODEL, data["request_hash"])
    target.parent.mkdir(parents=True)
    target.write_text(json.dumps(data), encoding="utf-8")
    assert locally(replay)["execution"]["errors"] == ["cassette_integrity_failure"]
    provider = ChatCompletionsProvider("http://127.0.0.1:8000/v1", None, MODEL, local=True, context_bytes=1024)
    assert locally(provider)["execution"]["errors"] == ["context_limit_exceeded"]


def test_model_credentials_cannot_be_recorded(monkeypatch, tmp_path):
    token = "local-secret-string-unique"
    mock_client(monkeypatch, lambda req: http_response([
        {"key": "scope", "value": "eu_deployer", "quote": token, "evidence_id": "description"},
    ], {"prompt_tokens": 100, "completion_tokens": 20}))
    provider = ChatCompletionsProvider("http://127.0.0.1:8001/v1", token, MODEL, local=True,
                                        price_in=Decimal("1"), price_out=Decimal("1"),
                                        cassette=CassetteStore(tmp_path))
    result = locally(provider)
    assert result["execution"]["errors"] == ["model_response_contains_credential"]
    assert result["execution"]["cost_usd"] == pytest.approx(0.00012)
    assert result["execution"]["request_sha256"]
    assert token not in json.dumps(result) and not list(tmp_path.rglob("*.json"))


def test_discarded_model_quote_cannot_veto_attested_api_result(monkeypatch, tmp_path):
    mock_client(monkeypatch, lambda req: http_response([
        {"key": "scope", "value": "eu_deployer", "quote": "Invented source", "evidence_id": "description"},
    ]))
    provider = ChatCompletionsProvider("http://127.0.0.1:8001/v1", None, MODEL, local=True)
    app = create_app(tmp_path / "case.sqlite3", identities=ROLES, provider=provider)
    with TestClient(app) as client:
        case = client.post("/use-cases", headers=EDITOR, json={"name": "Manual process"}).json()
        assessment = client.post(f"/use-cases/{case['id']}/assessments", headers=EDITOR, json={
            "dossier": {"description": "Review is performed manually.", "claims": [
                {"key": "ai_system", "value": False, "quote": "Review is performed manually.",
                 "evidence_id": "description"},
            ]},
        }).json()
        result = run(client, assessment["id"])
        assert result["state"] == "PENDING_REVIEW"
        assert result["result"]["outcome"] == "OUT_OF_SCOPE"
        assert not result["result"]["model_suggestions"] and result["result"]["invalid_model_proposals"]
        replay = client.post(f"/assessments/{assessment['id']}/replay", headers=REVIEWER).json()
        assert replay["matched"]


def test_invalid_response_preserves_billable_usage(monkeypatch):
    def handler(request):
        body = json.loads(request.content)
        assert body["response_format"]["type"] == "json_schema"
        assert set(body["response_format"]["json_schema"]["schema"]["required"]) == {"claims", "uncertainties"}
        return httpx.Response(200, json={
            "choices": [{"message": {"content": '{"classification":"NOT_HIGH_RISK"}'}}],
            "usage": {"prompt_tokens": 400, "completion_tokens": 20},
        })

    mock_client(monkeypatch, handler)
    provider = ChatCompletionsProvider("http://127.0.0.1:8001/v1", None, MODEL, local=True, retries=0,
                                        response_format="json_schema", price_in=Decimal("1"), price_out=Decimal("1"))
    result = locally(provider)
    assert result["outcome"] == "INSUFFICIENT_EVIDENCE"
    assert result["execution"]["errors"] == ["ValidationError"]
    assert result["execution"]["input_tokens"] == 400
    assert result["execution"]["cost_usd"] == pytest.approx(0.00042)
    assert result["execution"]["request_sha256"]


def test_deterministic_evidence_request_order_and_invalid_quotes():
    sparse = asyncio.run(assess(Dossier(), Knowledge(), CassetteProvider(CASSETTES, MODEL)))
    assert [r["fact_key"] for r in sparse["evidence_requests"]] == ["ai_system", "scope", "exclusion"]
    dossier = Dossier(description=DESCRIPTION, claims=[
        {"key": "scope", "value": "eu_deployer", "evidence_id": "description", "quote": "invalid"},
    ])
    result = asyncio.run(assess(dossier, Knowledge(), CassetteProvider(CASSETTES, MODEL)))
    request = result["evidence_requests"][0]
    assert request["fact_key"] == "scope" and request["reason"] == "invalid_evidence"
    assert request["provisions"][0]["provision"] == "2(1)" and request["evidence_to_supply"]

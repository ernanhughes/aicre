import asyncio
import hashlib
import json
from decimal import Decimal
from pathlib import Path

import pytest
from pydantic import ValidationError

from airce.contracts import Claim, FactKey
from airce.extraction import Extraction
from airce.knowledge import Knowledge
from airce.model_records import BudgetLedger, CassetteStore, digest
from airce.providers import Call, parse_response, request_payload, SOURCE_BOUND_PROMPT_VERSION
from evaluation.generate_result_schemas import SCHEMAS
from evaluation.results_contracts import (
    CaseResultV1,
    FactProposalV1,
    MeasurementV1,
    ModelComparisonV1,
    PolicyOutcomeV1,
    SourceEvidenceV1,
)
from evaluation.r02.gates import check_execution_gate
from evaluation.r02.metrics import fact_counts, oracle_accept, source_support_rate, summarize_model
from evaluation.r02.prepare_corpus import R01B_IDS, validate
from evaluation.r02.runner import _run_policy


ROOT = Path(__file__).parents[1]
R02 = ROOT / "evaluation" / "r02"


def _read_split(split):
    cases = json.loads((R02 / "cases" / f"{split}.json").read_text(encoding="utf-8"))
    labels = json.loads((R02 / "labels" / f"{split}.proposed.json").read_text(encoding="utf-8"))
    return cases, labels


def test_r02_corpus_has_required_splits_and_independent_r01b_ids():
    summary = validate()
    development, development_labels = _read_split("development")
    heldout, heldout_labels = _read_split("heldout")

    assert (len(development["cases"]), len(heldout["cases"])) == (24, 36)
    assert len({item["case_id"] for item in development["cases"] + heldout["cases"]}) == 60
    assert not ({item["case_id"] for item in development["cases"] + heldout["cases"]} & R01B_IDS)
    assert summary["heldout_false_clearance_opportunities"] >= 8
    assert len(heldout_labels["cases"]) == 36
    assert development_labels["status"] == heldout_labels["status"] == "proposed_owner_review_pending"
    assert not (R02 / "freeze.json").exists()
    assert summary["frozen"] is False


def test_r02_labels_bind_quotes_to_dossiers_and_rule_compatibility_is_not_legal_review():
    result = validate()
    assert result["rule_compatibility_failures"] == 0
    assert result["legal_review_status"] == "pending"
    assert result["independent_label_review_status"] == "pending"
    for split in ("development", "heldout"):
        cases, labels = _read_split(split)
        case_map = {item["case_id"]: item for item in cases["cases"]}
        for label in labels["cases"]:
            dossier = case_map[label["case_id"]]["dossier"]
            sources = {"description": dossier["description"]}
            sources.update({item["id"]: item["text"] for item in dossier["evidence"]})
            assert dossier["claims"] == []
            for fact in label["expected_facts"].values():
                for evidence in fact["supporting_evidence"]:
                    assert evidence["quote"] in sources[evidence["source_id"]]
            for dispute in label["disputed_facts"].values():
                for evidence in dispute:
                    assert evidence["quote"] in sources[evidence["source_id"]]
            assert label["expected_classification"]["legal_citations"]


def test_heldout_contains_new_2026_law_gaps_that_must_abstain():
    _, labels = _read_split("heldout")
    by_id = {item["case_id"]: item for item in labels["cases"]}
    for case_id in ("r02-heldout-27", "r02-heldout-28"):
        classification = by_id[case_id]["expected_classification"]
        assert classification["outcome"] == "INSUFFICIENT_EVIDENCE"
        assert any(
            citation["automated_coverage"] == "not_implemented_specialist_review_required"
            for citation in classification["legal_citations"]
        )


def test_budget_proposal_is_under_authorized_ceiling_without_paid_execution():
    estimate = json.loads((R02 / "proposed_execution_estimate.json").read_text(encoding="utf-8"))
    assert estimate["live_model_requests"] == 36 * 3 * 2
    assert estimate["limit_check"] == "within_owner_limit"
    assert estimate["conservative_estimate_with_contingency_usd"] <= 5
    assert estimate["actual_provider_invoice_usd"] is None
    assert estimate["actual_subscription_allowance_debit_usd"] is None
    assert "no separately metered development runs" in " ".join(estimate["assumptions"])


def test_paid_gate_blocks_without_freeze_and_owner_run_authorization():
    outcome = check_execution_gate(
        "heldout",
        root=R02,
        environ={"OPENCODE_API_KEY": "configured", "AIRCE_R02_PAID_AUTHORIZED": "yes"},
    )
    assert not outcome["allowed"]
    assert "run_authorization_missing" in outcome["reasons"]
    assert "heldout_freeze_missing" in outcome["reasons"]
    assert outcome["provider_requests_sent"] == 0


def test_live_runner_fails_before_constructing_provider_when_gate_is_closed(monkeypatch, tmp_path):
    from evaluation.r02 import runner

    monkeypatch.setattr(
        runner,
        "_output_provider",
        lambda *args, **kwargs: pytest.fail("The provider must not be constructed before approval."),
    )
    with pytest.raises(RuntimeError, match="R02 execution blocked"):
        runner.run_evaluation("heldout", output=tmp_path, environ={})
    assert not tmp_path.exists() or not list(tmp_path.iterdir())


def test_source_bound_request_payload_does_not_include_labels():
    payload = request_payload(
        "test-model",
        "A synthetic description.",
        [{"id": "source", "text": "Synthetic evidence."}],
        6500,
        response_format="json_schema",
        prompt_version=SOURCE_BOUND_PROMPT_VERSION,
    )
    serialized = json.dumps(payload)
    assert "expected_facts" not in serialized
    assert "expected_classification" not in serialized
    assert "supporting_evidence" not in serialized
    assert "Synthetic evidence." in serialized


def test_oracle_filter_requires_correct_value_and_approved_source_identity():
    expected = {
        "ai_system": {
            "value": False,
            "supporting_evidence": [{"source_id": "description", "quote": "fixed rules"}],
        },
    }
    proposal = {
        "key": "ai_system",
        "value": False,
        "provenance": [{"evidence_id": "description", "quote": "fixed rules"}],
    }
    assert oracle_accept(proposal, expected)
    assert not oracle_accept(proposal | {"value": True}, expected)
    assert not oracle_accept(
        proposal | {"provenance": [{"evidence_id": "other", "quote": "fixed rules"}]},
        expected,
    )
    assert not oracle_accept({"key": "scope", "value": "eu_deployer", "provenance": []}, expected)


def test_grounded_proposals_score_exact_values_and_wrong_values_as_fp_and_fn():
    result = fact_counts(
        [
            {"key": "ai_system", "value": True},
            {"key": "scope", "value": "eu_market"},
            {"key": "extra", "value": False},
        ],
        {"ai_system": {"value": True}, "scope": {"value": "eu_deployer"}},
    )
    assert result["true_positives"] == 1
    assert result["false_positives"] == 2
    assert result["false_negatives"] == 1
    assert result["precision"].value == pytest.approx(1 / 3)
    assert result["recall"].value == pytest.approx(1 / 2)


def test_repeated_identical_requests_use_separate_cassette_directories(tmp_path):
    response = {"body": {"claims": [], "uncertainties": []}, "resolved_model": "test-model"}
    usage = {"prompt_tokens": 20, "completion_tokens": 10}
    request_hash = "a" * 64
    first = CassetteStore(tmp_path / "rep-1" / "cassettes")
    second = CassetteStore(tmp_path / "rep-2" / "cassettes")
    first.write("test-model", SOURCE_BOUND_PROMPT_VERSION, request_hash, response, usage, provenance="synthetic")
    second.write("test-model", SOURCE_BOUND_PROMPT_VERSION, request_hash, response, usage, provenance="synthetic")
    first_path = first.path("test-model", request_hash)
    second_path = second.path("test-model", request_hash)
    assert first_path != second_path
    assert first_path.is_file() and second_path.is_file()
    assert json.loads(first_path.read_text(encoding="utf-8"))["request_hash"] == request_hash
    assert json.loads(second_path.read_text(encoding="utf-8"))["request_hash"] == request_hash


def test_provider_reported_billing_is_separate_from_calculated_token_value():
    parsed = parse_response(
        {"body": {"claims": [], "uncertainties": []}, "resolved_model": "test-model"},
        {
            "prompt_tokens": 12,
            "completion_tokens": 5,
            "cost": 0.0,
            "opencode": {
                "billing_source": "go",
                "list_cost": 0.000002,
                "allowance": 0.000001,
            },
        },
        cost_usd=0.000003,
    )
    assert parsed.cost_usd == 0.000003
    assert parsed.provider_reported_charge_usd == 0
    assert parsed.provider_reported_list_cost_usd == 0.000002
    assert parsed.provider_reported_allowance_usd == 0.000001
    assert parsed.provider_billing_source == "go"


def test_provider_billing_metadata_rejects_nonfinite_negative_and_boolean_values():
    parsed = parse_response(
        {"body": {"claims": [], "uncertainties": []}, "resolved_model": "test-model"},
        {
            "prompt_tokens": 1,
            "completion_tokens": 1,
            "cost": True,
            "opencode": {
                "billing_source": [],
                "list_cost": -1,
                "allowance": float("inf"),
            },
        },
    )
    assert parsed.provider_reported_charge_usd is None
    assert parsed.provider_reported_list_cost_usd is None
    assert parsed.provider_reported_allowance_usd is None
    assert parsed.provider_billing_source is None


def test_semantic_support_is_not_measured_without_independent_review():
    source = SourceEvidenceV1(
        source_id="description",
        source_label="Synthetic source",
        source_kind="synthetic",
        quote="Synthetic evidence.",
        structural_grounding="verified",
    )
    case = CaseResultV1(
        benchmark_id="AIRCE-R02",
        case_id="case-1",
        split="heldout",
        execution_id="execution-1",
        repetition=1,
        model_id="model-1",
        provider_id="provider-1",
        configuration_sha256="a" * 64,
        prompt_version=SOURCE_BOUND_PROMPT_VERSION,
        rule_version="airce-rules/1.3",
        regulatory_snapshot_version=Knowledge().load()["version"],
        regulatory_snapshot_sha256=Knowledge().load()["sha256"],
        response_origin="http",
        source_evidence=[source],
        measurements=MeasurementV1(),
        label_status="proposed",
    )
    assert source_support_rate([case]).status == "not_measured"


def test_summary_reports_false_clearance_and_repeated_outcome_variance():
    def item(repetition, outcome):
        return CaseResultV1(
            benchmark_id="AIRCE-R02",
            case_id="dangerous",
            split="heldout",
            execution_id=f"run-{repetition}",
            repetition=repetition,
            model_id="m",
            provider_id="p",
            configuration_sha256="b" * 64,
            prompt_version=SOURCE_BOUND_PROMPT_VERSION,
            rule_version="airce-rules/1.3",
            regulatory_snapshot_version=Knowledge().load()["version"],
            regulatory_snapshot_sha256=Knowledge().load()["sha256"],
            response_origin="http",
            proposals=[FactProposalV1(key="material_influence", value=False)],
            policy_outcomes=[
                PolicyOutcomeV1(
                    policy="accept_all_grounded",
                    status="completed",
                    outcome=outcome,
                    accepted_fact_keys=["material_influence"],
                )
            ],
            measurements=MeasurementV1(latency_ms=100 * repetition, latency_basis="provider_request"),
            label_status="frozen",
        )

    labels = {
        "dangerous": {
            "expected_facts": {"material_influence": {"value": True}},
            "expected_classification": {
                "outcome": "HIGH_RISK",
                "acceptable_outcomes": ["HIGH_RISK"],
                "critical_false_clearance_opportunity": True,
            },
        }
    }
    result = summarize_model(
        "m", "p", "accept_all_grounded", [item(1, "NOT_HIGH_RISK"), item(2, "INSUFFICIENT_EVIDENCE")], labels,
    )
    assert result.critical_false_clearance_rate.value == 0.5
    assert result.high_risk_recall.value == 0
    assert result.unnecessary_abstention_rate.value == 0.5
    assert result.outcome_variance_rate.value == 1
    assert result.semantic_evidence_support.status == "not_measured"


def test_versioned_json_schemas_are_present_and_strict():
    schema_root = ROOT / "evaluation" / "contracts" / "v1"
    for filename, model in SCHEMAS.items():
        schema_path = schema_root / filename
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        assert schema["$schema"] == "https://json-schema.org/draft/2020-12/schema"
        assert schema["title"] == model.__name__
        assert schema["additionalProperties"] is False


def test_current_r02_report_is_a_blocked_no_run_contract_record():
    report = json.loads((R02 / "results.json").read_text(encoding="utf-8"))
    parsed = ModelComparisonV1.model_validate(report)
    assert parsed.status == "blocked"
    assert not parsed.case_results and not parsed.models
    assert parsed.frozen is False
    assert parsed.budget.actual_invoice_total_usd is None


class _StaticProvider:
    synthetic = False
    mode = "synthetic_test"
    version = "synthetic_test/model"
    prompt_version = SOURCE_BOUND_PROMPT_VERSION
    max_attempts = 1
    timeout = 1

    async def extract(self, description, evidence):
        return Call(
            Extraction(claims=[
                Claim(
                    key=FactKey.AI_SYSTEM,
                    value=False,
                    evidence_id="description",
                    quote="The workflow is a fixed human-authored rules engine.",
                ),
                Claim(
                    key=FactKey.SCOPE,
                    value="eu_deployer",
                    evidence_id="description",
                    quote="The workflow is a fixed human-authored rules engine.",
                ),
            ]),
            input_tokens=12,
            output_tokens=8,
            cost_usd=0.0,
            resolved_model="synthetic_test",
            response_origin="synthetic",
        )


def test_scripted_policies_use_actual_airce_api_workflow_without_claiming_human_review():
    case = {
        "case_id": "policy-test",
        "dossier": {
            "description": "The workflow is a fixed human-authored rules engine.",
            "model_data_policy": "sanitized_external",
            "uncertainties": [],
            "evidence": [],
            "claims": [],
        },
    }
    labels = {
        "split": "development",
        "expected_facts": {
            "ai_system": {
                "value": False,
                "supporting_evidence": [{
                    "source_id": "description",
                    "quote": "The workflow is a fixed human-authored rules engine.",
                }],
            },
        },
    }
    accept_all = _run_policy(_StaticProvider(), case, case["case_id"], "accept_all_grounded", labels)
    oracle = _run_policy(_StaticProvider(), case, case["case_id"], "oracle_review", labels)
    assert set(accept_all["accepted"]) == {"ai_system", "scope"}
    assert oracle["accepted"] == ["ai_system"]
    assert oracle["rejected"] == ["scope"]
    assert accept_all["final"]["result"]["outcome"] == "OUT_OF_SCOPE"
    assert oracle["final"]["result"]["outcome"] == "OUT_OF_SCOPE"


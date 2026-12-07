"""Fail-closed R02 runner through AIRCE's real extraction and verification API."""

import argparse
import hashlib
import json
import os
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from secrets import token_hex
from tempfile import TemporaryDirectory, gettempdir
from uuid import uuid4

from fastapi.testclient import TestClient

from airce.api import create_app
from airce.contracts import Dossier
from airce.knowledge import RULES_VERSION, VERSION
from airce.model_records import BudgetLedger, CassetteStore, nanos
from airce.providers import (
    SOURCE_BOUND_PROMPT_VERSION,
    CassetteProvider,
    ChatCompletionsProvider,
)
from evaluation.demo_workflow import ROLES
from evaluation.results_contracts import (
    CaseResultV1,
    ExtractionFailureV1,
    FactProposalV1,
    MeasurementV1,
    ModelComparisonV1,
    PolicyOutcomeV1,
    SourceEvidenceV1,
)
from evaluation.r02.gates import require_execution_gate
from evaluation.r02.metrics import fact_counts, oracle_accept, summarize_all


ROOT = Path(__file__).parent
GO_BASE = "https://opencode.ai/inference/go/openai/v1"
MAX_BUDGET_USD = Decimal("5")
PER_REQUEST_BUDGET_USD = Decimal("0.05")
EDITOR = next(f"Bearer {token}" for token, actor in ROLES.items() if actor.role == "editor")
ANALYST = next(f"Bearer {token}" for token, actor in ROLES.items() if actor.role == "analyst")


def _headers(value):
    return {"Authorization": value}


def _api(client, method, path, *, headers, payload=None):
    response = client.request(method, path, headers=headers, json=payload)
    response.raise_for_status()
    return response.json()


def _model_config(root=ROOT, *, frozen=False):
    filename = "frozen_config.json" if frozen else "proposed_config.json"
    return json.loads((Path(root) / filename).read_text(encoding="utf-8"))


def _output_provider(model, cassette_dir, ledger, api_key, shared):
    multiplier = Decimal(str(model["peak_multiplier"]))
    input_price = Decimal(str(model["input_usd_per_million"])) * multiplier
    output_price = Decimal(str(model["output_usd_per_million"])) * multiplier
    return ChatCompletionsProvider(
        GO_BASE,
        api_key,
        model["id"],
        local=False,
        provider_name=model["provider_id"],
        prompt_version=shared["prompt_version"],
        context_bytes=shared["context_bytes"],
        output_limit=shared["output_tokens"],
        output_field=shared["output_field"],
        response_format=shared["response_format"],
        timeout=shared["timeout_seconds"],
        retries=shared["retries"],
        temperature=shared["temperature"],
        reasoning_effort=shared["reasoning_effort"],
        price_in=input_price,
        price_out=output_price,
        run_budget=nanos(PER_REQUEST_BUDGET_USD),
        ledger=ledger,
        cassette=CassetteStore(cassette_dir),
        paid_authorized=True,
        billing_mode="subscription",
        api_protocol=model["api_protocol"],
    )


def _cassette_provider(model, cassette_dir, shared):
    return CassetteProvider(
        cassette_dir,
        model["id"],
        prompt_version=shared["prompt_version"],
        output_limit=shared["output_tokens"],
        output_field=shared["output_field"],
        response_format=shared["response_format"],
        temperature=shared["temperature"],
        reasoning_effort=shared["reasoning_effort"],
        api_protocol=model["api_protocol"],
    )


def _accept(policy, proposal, labels):
    if policy == "accept_all_grounded":
        # AIRCE only returns suggestions after its exact-source/value validation.
        return True
    return oracle_accept(proposal, labels["expected_facts"])


def _run_policy(provider, case, case_id, policy, labels):
    dossier = Dossier.model_validate(case["dossier"])
    with TemporaryDirectory(prefix="airce-r02-workflow-") as temp:
        app = create_app(Path(temp) / "assessment.sqlite3", identities=ROLES, provider=provider)
        with TestClient(app) as client:
            use_case = _api(
                client, "POST", "/use-cases", headers=_headers(EDITOR),
                payload={"name": case_id},
            )
            draft = _api(
                client, "POST", f"/use-cases/{use_case['id']}/assessments",
                headers=_headers(EDITOR),
                payload={"dossier": dossier.model_dump(mode="json"), "previous_assessment_id": None},
            )
            initial = _api(
                client, "POST", f"/assessments/{draft['id']}/run", headers=_headers(EDITOR),
            )
            if initial["state"] != "PENDING_FACT_VERIFICATION":
                execution = initial["result"]["execution"]
                replay_failure = (
                    getattr(provider, "mode", None) == "cassette"
                    and any(error.startswith("cassette_") for error in execution["errors"])
                )
                return {
                    "status": "blocked" if replay_failure else "completed",
                    "accepted": [],
                    "rejected": [],
                    "initial": initial,
                    "final": initial,
                    "execution": execution,
                }

            proposals = _api(
                client, "GET", f"/assessments/{initial['id']}/proposals", headers=_headers(ANALYST),
            )
            accepted = []
            rejected = []
            for proposal in proposals:
                use = _accept(policy, proposal, labels)
                decision = "accept" if use else "reject"
                rationale = (
                    "R02 scripted accept-all-grounded policy; not human adjudication."
                    if policy == "accept_all_grounded" and use else
                    "R02 deterministic oracle policy; label match only, not human adjudication."
                    if use else
                    "R02 scripted policy rejected this proposal under its predefined rule; not human adjudication."
                )
                _api(
                    client,
                    "POST",
                    f"/assessments/{initial['id']}/proposals/{proposal['id']}/{decision}",
                    headers=_headers(ANALYST),
                    payload={"rationale": rationale},
                )
                (accepted if use else rejected).append(proposal["key"])

            child = _api(
                client, "POST", f"/assessments/{initial['id']}/fact-verification/complete",
                headers=_headers(ANALYST),
            )
            final = _api(
                client, "POST", f"/assessments/{child['id']}/run", headers=_headers(EDITOR),
            )
            execution = initial["result"]["execution"]
            status = "blocked" if any(
                error in {"cassette_missing", "cassette_integrity_failure", "cassette_identity_mismatch"}
                for error in execution["errors"]
            ) else "completed"
            return {
                "status": status,
                "accepted": accepted,
                "rejected": rejected,
                "initial": initial,
                "final": final,
                "execution": execution,
            }


def _case_failures(execution, assessment_result, policy):
    failures = []
    for attempt in execution.get("attempt_details", []):
        diagnostic = attempt.get("provider_diagnostic")
        if isinstance(diagnostic, dict):
            provider_diag = ":".join(
                str(diagnostic.get(key)) for key in ("response_status", "incomplete_reason")
                if diagnostic.get(key)
            )
        else:
            provider_diag = None
        incomplete = bool(
            isinstance(diagnostic, dict)
            and diagnostic.get("response_status") == "incomplete"
        )
        if attempt.get("error"):
            code = str(attempt["error"])
            stage = (
                "preflight" if attempt.get("blocked_before_dispatch")
                else "replay" if code.startswith("cassette_")
                else "parse" if code in {"ValidationError", "ValueError", "KeyError", "IndexError"}
                else "response"
            )
            failures.append(ExtractionFailureV1(
                code=code,
                stage=stage,
                policy=policy,
                attempt=attempt.get("attempt"),
                incomplete_response=incomplete,
                provider_diagnostic=provider_diag,
                blocked_before_dispatch=attempt.get("blocked_before_dispatch", False),
                request_sha256=attempt.get("request_sha256"),
            ))
    for invalid in assessment_result.get("invalid_model_proposals", []):
        failures.append(ExtractionFailureV1(
            code=invalid.get("reason", "invalid_model_proposal"),
            stage="validation",
            policy=policy,
        ))
    return failures


def _safe_origin(execution):
    if execution.get("response_origin") in {"http", "recorded_http"}:
        return execution["response_origin"]
    for attempt in execution.get("attempt_details", []):
        if attempt.get("response_origin") in {"http", "recorded_http"}:
            return attempt["response_origin"]
    return "unknown"


def _result_proposals(result, accepted_by_policy):
    proposals = []
    source_evidence = []
    for suggestion in result.get("result", {}).get("model_suggestions", []):
        sources = []
        for item in suggestion.get("provenance", []):
            evidence = SourceEvidenceV1(
                source_id=item["evidence_id"],
                source_label=item.get("source") or item["evidence_id"],
                source_kind="synthetic",
                quote=item["quote"],
                source_sha256=item.get("source_sha256"),
                start=item.get("start"),
                end=item.get("end"),
                structural_grounding="verified",
                semantic_support="not_adjudicated",
                adjudication_basis="none",
            )
            sources.append(evidence)
            source_evidence.append(evidence)
        accepted_policies = [
            policy for policy, accepted in accepted_by_policy.items()
            if suggestion["key"] in accepted
        ]
        proposals.append(FactProposalV1(
            key=suggestion["key"],
            value=suggestion["value"],
            sources=sources,
            accepted_policies=accepted_policies,
        ))
    return proposals, source_evidence


def _measurement(execution, model, response_origin):
    input_tokens = execution.get("input_tokens")
    output_tokens = execution.get("output_tokens")
    recorded_input = execution.get("recorded_input_tokens")
    recorded_output = execution.get("recorded_output_tokens")
    source_for_value = "recorded_http" if response_origin == "recorded_http" else "http"
    token_input = recorded_input if source_for_value == "recorded_http" else input_tokens
    token_output = recorded_output if source_for_value == "recorded_http" else output_tokens
    calculated = None
    if token_input is not None and token_output is not None:
        calculated = float(
            (
                Decimal(token_input) * Decimal(str(model["input_usd_per_million"]))
                + Decimal(token_output) * Decimal(str(model["output_usd_per_million"]))
            ) / Decimal(1_000_000)
        )
    billing_source = execution.get("provider_billing_source") or "unknown"
    if billing_source not in {"go", "go-plus", "balance", "byok", "free", "unknown"}:
        billing_source = "unknown"
    origin = response_origin
    inference_latency = (
        sum(
            attempt["latency_ms"]
            for attempt in execution.get("attempt_details", [])
            if not attempt.get("blocked_before_dispatch") and attempt.get("latency_ms") is not None
        )
        if origin == "http" else None
    )
    return MeasurementV1(
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        recorded_input_tokens=recorded_input,
        recorded_output_tokens=recorded_output,
        latency_ms=inference_latency,
        pipeline_latency_ms=execution.get("latency_ms"),
        latency_basis=(
            "provider_request" if origin == "http" else
            "local_replay" if origin == "recorded_http" else
            "not_available"
        ),
        calculated_token_value_usd=calculated,
        conservative_budget_value_usd=execution.get("cost_usd"),
        provider_reported_charge_usd=execution.get("provider_reported_charge_usd"),
        provider_reported_list_cost_usd=execution.get("provider_reported_list_cost_usd"),
        subscription_allowance_usd=execution.get("provider_reported_allowance_usd"),
        independently_verified_invoice_usd=None,
        billing_source=billing_source,
        billing_evidence=execution.get("billing_evidence", "not_available"),
    )


def _policy_record(policy, result):
    if not result:
        return PolicyOutcomeV1(
            policy=policy,
            status="failed",
            outcome=None,
            scripted_policy_actions=True,
            independent_human_adjudication=False,
        )
    completed = result["status"] == "completed"
    final = result.get("final", {})
    outcome = final.get("result", {}).get("outcome") if completed else None
    return PolicyOutcomeV1(
        policy=policy,
        status="completed" if completed else "blocked",
        outcome=outcome,
        accepted_fact_keys=result.get("accepted", []),
        rejected_fact_keys=result.get("rejected", []),
        scripted_policy_actions=True,
        independent_human_adjudication=False,
    )


def _make_case_result(case, label, model, repetition, execution_id, live, replay, cassette_root,
                      config):
    live_execution = live.get("execution") or {}
    source_origin = _safe_origin(live_execution)
    initial = live.get("initial", {})
    accepted = {
        "accept_all_grounded": live.get("accepted", []),
        "oracle_review": replay.get("accepted", []),
    }
    proposals, sources = _result_proposals(initial, accepted)
    raw_counts = fact_counts(
        [{"key": item.key, "value": item.value} for item in proposals],
        label["expected_facts"],
    )
    policies = [
        _policy_record("accept_all_grounded", live),
        _policy_record("oracle_review", replay),
    ]
    response_sha = live_execution.get("request_sha256")
    cassette_records = []
    if response_sha:
        cassette_path = CassetteStore(cassette_root).path(model["id"], response_sha)
        if cassette_path.exists():
            cassette_records.append(cassette_path.relative_to(cassette_root.parent).as_posix())
    return CaseResultV1(
        benchmark_id="AIRCE-R02",
        case_id=case["case_id"],
        split=label["split"],
        execution_id=execution_id,
        repetition=repetition,
        model_id=model["id"],
        provider_id=model["provider_id"],
        configuration_sha256=config["configuration_sha256"],
        prompt_version=config["shared"]["prompt_version"],
        rule_version=config["shared"]["rule_version"],
        regulatory_snapshot_version=config["shared"]["regulatory_snapshot"],
        regulatory_snapshot_sha256=config["shared"]["regulatory_snapshot_sha256"],
        response_origin=source_origin,
        observed_outcome=next(
            (item.outcome for item in policies if item.policy == "accept_all_grounded"), None,
        ),
        expected_outcome=label["expected_classification"]["outcome"],
        decisive_fact_precision=raw_counts["precision"].value,
        decisive_fact_recall=raw_counts["recall"].value,
        proposals=proposals,
        policy_outcomes=policies,
        source_evidence=sources,
        extraction_failures=[
            *_case_failures(live_execution, initial.get("result", {}), "accept_all_grounded"),
            *_case_failures(
                replay.get("execution") or {},
                replay.get("initial", {}).get("result", {}),
                "oracle_review",
            ),
        ],
        measurements=_measurement(live_execution, model, source_origin),
        cassette_records=cassette_records,
        label_status=(
            "frozen" if label["expected_classification"].get("review_status") == "frozen" else
            "owner_reviewed"
            if label["expected_classification"].get("review_status") == "owner_reviewed" else
            "proposed"
        ),
    )


def _write_json(path, value):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    data = value.model_dump(mode="json") if hasattr(value, "model_dump") else value
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _input_files(split, root=ROOT, freeze=None):
    root = Path(root)
    if split == "heldout":
        if not freeze:
            raise ValueError("Held-out execution requires the approved freeze manifest.")
        cases_path = root / freeze["heldout_case_file"]
        labels_path = root / freeze["heldout_label_file"]
    else:
        cases_path = root / "cases" / f"{split}.json"
        labels_path = root / "labels" / f"{split}.proposed.json"
    cases_doc = json.loads(cases_path.read_text(encoding="utf-8"))
    labels_doc = json.loads(labels_path.read_text(encoding="utf-8"))
    cases = {item["case_id"]: item for item in cases_doc["cases"]}
    labels = {item["case_id"]: item for item in labels_doc["cases"]}
    if cases.keys() != labels.keys():
        raise ValueError(f"{split} corpus and labels do not match")
    for case in cases.values():
        Dossier.model_validate(case["dossier"])
    return list(cases.values()), labels, cases_path, labels_path


def run_evaluation(split, *, output, root=ROOT, environ=None):
    """Run after all gates pass; each repeated request has a distinct cassette root."""
    gate = require_execution_gate(split, root=root, environ=environ)
    root = Path(root)
    freeze = json.loads((root / "freeze.json").read_text(encoding="utf-8")) if split == "heldout" else None
    config = _model_config(root, frozen=split == "heldout")
    cases, labels, cases_path, labels_path = _input_files(split, root, freeze)
    corpus_sha256 = hashlib.sha256(cases_path.read_bytes()).hexdigest()
    labels_sha256 = hashlib.sha256(labels_path.read_bytes()).hexdigest()
    repeats = config["shared"]["heldout_repetitions_per_model"] if split == "heldout" else 1
    output = Path(output)
    run_id = f"r02-{split}-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}-{token_hex(4)}"
    run_dir = output / run_id
    run_dir.mkdir(parents=True, exist_ok=False)
    database = Path(gettempdir()) / "airce-r02-opencode-go-budget.sqlite3"
    ledger = BudgetLedger(database, nanos(MAX_BUDGET_USD))
    api_key = (os.environ if environ is None else environ).get("OPENCODE_API_KEY")
    planned_calls = len(cases) * repeats * len(config["models"])
    results = []
    provider_request_attempts = 0
    http_responses = 0
    report = ModelComparisonV1(
        status="running",
        baseline_commit="e5386bd79e38f54d9fa8acc6fb27142b6a0ab42c",
        prompt_version=config["shared"]["prompt_version"],
        rule_version=config["shared"]["rule_version"],
        regulatory_snapshot_version=config["shared"]["regulatory_snapshot"],
        regulatory_snapshot_sha256=config["shared"]["regulatory_snapshot_sha256"],
        corpus_sha256=corpus_sha256,
        labels_sha256=labels_sha256,
        configuration_sha256=config["configuration_sha256"],
        frozen=split == "heldout",
        owner_label_review="approved" if split == "heldout" else "pending",
        independent_technical_review="pending",
        execution_authorization="approved",
        budget={
            "currency": "USD",
            "owner_authorized_limit_usd": float(MAX_BUDGET_USD),
            "conservative_estimate_usd": json.loads(
                (Path(root) / "proposed_execution_estimate.json").read_text(encoding="utf-8")
            )["conservative_estimate_with_contingency_usd"],
            "contingency_percent": 25,
            "estimate_basis": "R02 held-out estimate, conservative token-value exposure; not invoice spend.",
            "actual_invoice_total_usd": None,
            "status": "approved",
        },
        limitations=[
            "Oracle policy actions are deterministic label-based simulations, not independent human adjudication.",
            "Semantic evidence support remains unmeasured until independent review of model claims.",
            "Provider-reported usage and AIRCE-calculated token value are not verified invoice expenditure.",
        ],
    )
    _write_json(run_dir / "results.json", report)
    for model in config["models"]:
        for repetition in range(1, repeats + 1):
            for case in cases:
                case_id = case["case_id"]
                label = labels[case_id]
                execution_id = f"{run_id}-{case_id}-{model['id']}-rep{repetition}-{uuid4().hex[:8]}"
                execution_dir = run_dir / "executions" / execution_id
                execution_dir.mkdir(parents=True, exist_ok=False)
                cassette_root = execution_dir / "cassettes"
                live_provider = _output_provider(model, cassette_root, ledger, api_key, config["shared"])
                live = _run_policy(live_provider, case, case_id, "accept_all_grounded", label)
                live_execution = live.get("execution") or {}
                provider_request_attempts += sum(
                    not attempt.get("blocked_before_dispatch", False)
                    for attempt in live_execution.get("attempt_details", [])
                )
                http_responses += sum(
                    attempt.get("response_origin") == "http"
                    for attempt in live_execution.get("attempt_details", [])
                )
                replay_provider = _cassette_provider(model, cassette_root, config["shared"])
                replay = _run_policy(replay_provider, case, case_id, "oracle_review", label)
                case_result = _make_case_result(
                    case, label, model, repetition, execution_id, live, replay, cassette_root,
                    config,
                )
                results.append(case_result)
                _write_json(execution_dir / "case_result.json", case_result)
                report.case_results = results
                report.models = summarize_all(results, {split: labels}, config["models"])
                _write_json(run_dir / "results.json", report)

    summaries = summarize_all(results, {split: labels}, config["models"])
    report.models = summaries
    report.case_results = results
    report.status = "complete" if len(results) == planned_calls else "failed"
    _write_json(run_dir / "results.json", report)
    manifest = {
        "schema_version": "airce.r02-run-manifest/1",
        "run_id": run_id,
        "split": split,
        "started_utc": datetime.now(timezone.utc).isoformat(),
        "configuration_sha256": config["configuration_sha256"],
        "planned_case_executions": planned_calls,
        "recorded_case_executions": len(results),
        "provider_request_attempts": provider_request_attempts,
        "http_responses": http_responses,
        "cassette_isolation": "unique execution directory per case/model/repetition",
        "policy_replay_requests": 0,
        "provider_request_attempts": provider_request_attempts,
        "provider_responses_received": http_responses,
        "execution_gate": gate,
        "status": report.status,
    }
    _write_json(run_dir / "manifest.json", manifest)
    return run_dir


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=["development", "heldout"], required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        run_dir = run_evaluation(args.split, output=args.output)
    except Exception as error:
        print(json.dumps({
            "status": "blocked_or_failed_before_completion",
            "error": type(error).__name__,
            "detail": str(error) if type(error).__name__ == "ExecutionGateError" else "See local diagnostic.",
            "provider_requests_sent": 0 if type(error).__name__ == "ExecutionGateError" else None,
        }, indent=2))
        return 2
    print(json.dumps({"status": "complete", "run_directory": str(run_dir)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


"""Build an offline-only R02 configuration proposal and conservative cost estimate."""

import json
import hashlib
from pathlib import Path

from airce.model_records import canonical_json, digest
from airce.providers import SOURCE_BOUND_PROMPT_VERSION, request_payload
from evaluation.results_contracts import ModelComparisonV1
from evaluation.r02.config_identity import configuration_sha256


ROOT = Path(__file__).parent
HELDOUT = ROOT / "cases" / "heldout.json"
OUTPUT_LIMIT = 6500
CONTEXT_BYTES = 8000
REPEATS = 3
CONTINGENCY = 0.25
OWNER_LIMIT_USD = 5.0
CATALOG = "https://opencode.ai/inference/go/v1/models"
GO_TERMS = "https://opencode.ai/docs/console/go/"
INFERENCE_TERMS = "https://opencode.ai/docs/console/api/inference"

MODELS = [
    {
        "id": "muse-spark-1.3-contributor",
        "display_name": "Muse Spark 1.3 Contributor",
        "provider_id": "opencode-go",
        "role": "economical_baseline",
        "reference_strength_basis": "R01B live baseline; no claim of independent accuracy.",
        "api_protocol": "responses",
        "input_usd_per_million": 0.10,
        "output_usd_per_million": 0.20,
        "peak_multiplier": 1.0,
        "published_go_monthly_usage_usd": {"go": 60, "go-plus": 120, "go-teams_per_member": 65},
        "training_on_prompts_and_completions": True,
        "zero_data_retention": False,
        "privacy_controls": [
            "Workspace owner/admin must enable paid endpoints that train on request data.",
            "Availability is region-limited.",
        ],
    },
    {
        "id": "deepseek-v4-pro",
        "display_name": "DeepSeek V4 Pro",
        "provider_id": "opencode-go",
        "role": "stronger_reference_candidate",
        "reference_strength_basis": (
            "Listed by the provider as its flagship reasoning model; this is a vendor description, "
            "not an AIRCE-measured capability claim."
        ),
        "api_protocol": "chat",
        "input_usd_per_million": 0.66,
        "output_usd_per_million": 1.98,
        "peak_multiplier": 2.0,
        "published_go_monthly_usage_usd": {"go": 15, "go-plus": 60, "go-teams_per_member": 20},
        "training_on_prompts_and_completions": False,
        "zero_data_retention": True,
        "privacy_controls": [
            "The workspace must permit the Global region for this model.",
            "The provider's published zero-retention arrangement is time-bounded and must be reconfirmed.",
        ],
    },
]


def _request_bytes(model, dossier):
    evidence = [
        {"id": item["id"], "source": item["source"], "text": item["text"]}
        for item in dossier["evidence"]
    ]
    body = request_payload(
        model,
        dossier["description"],
        evidence,
        OUTPUT_LIMIT,
        "max_completion_tokens",
        "json_schema",
        prompt_version=SOURCE_BOUND_PROMPT_VERSION,
    )
    size = sum(len(message["content"].encode("utf-8")) for message in body["messages"])
    size += len(canonical_json(body["response_format"]).encode("utf-8"))
    return size


def build():
    cases = json.loads(HELDOUT.read_text(encoding="utf-8"))["cases"]
    profiles = []
    model_cost = []
    for model in MODELS:
        sizes = [(case["case_id"], _request_bytes(model["id"], case["dossier"])) for case in cases]
        maximum = max(size for _, size in sizes)
        if maximum > CONTEXT_BYTES:
            raise ValueError(f"{model['id']} needs {maximum} request bytes, above the {CONTEXT_BYTES} byte cap")
        input_units = sum(size + 256 for _, size in sizes) * REPEATS
        output_units = OUTPUT_LIMIT * len(cases) * REPEATS
        base_value = (
            input_units * model["input_usd_per_million"]
            + output_units * model["output_usd_per_million"]
        ) / 1_000_000
        conservative = base_value * model["peak_multiplier"]
        model_cost.append({
            "model_id": model["id"],
            "heldout_requests": len(cases) * REPEATS,
            "maximum_request_content_bytes": maximum,
            "request_context_cap_bytes": CONTEXT_BYTES,
            "input_token_estimate": "one token per UTF-8 byte plus 256 tokens per request; intentionally conservative",
            "output_token_limit_per_request": OUTPUT_LIMIT,
            "cache_discount_applied": False,
            "published_base_token_value_usd": round(base_value, 9),
            "maximum_published_rate_multiplier": model["peak_multiplier"],
            "conservative_token_value_usd": round(conservative, 9),
        })
        profiles.append(model | {
            "model_catalog_url": CATALOG,
            "availability_checked_date": "2026-12-07",
            "availability": "present_in_authenticated_OpenCode_Go_model_list",
            "account_specific_model_entitlement": (
                "model_id_listed; account plan tier and remaining model allowance not confirmed"
            ),
        })

    conservative_total = sum(item["conservative_token_value_usd"] for item in model_cost)
    contingency_usd = conservative_total * CONTINGENCY
    estimated_total = conservative_total + contingency_usd
    estimate = {
        "schema_version": "airce.r02-execution-estimate/1",
        "benchmark_id": "AIRCE-R02",
        "status": "estimate_only_execution_blocked",
        "prepared_date": "2026-12-07",
        "heldout_dossier_sha256": digest([case["dossier"] for case in cases]),
        "scope": "Held-out set only: 36 cases × 3 repetitions × 2 models. Development inference is excluded.",
        "live_model_requests": len(cases) * REPEATS * len(MODELS),
        "policy_replays_per_response": [
            "accept_all_grounded",
            "oracle_review",
        ],
        "note": (
            "One live extraction response is replayed through both policy workflows. Policy replay does not "
            "make an additional model request. Each held-out execution has its own cassette directory."
        ),
        "models": model_cost,
        "published_base_token_value_usd": round(
            sum(item["published_base_token_value_usd"] for item in model_cost), 9,
        ),
        "conservative_token_value_usd": round(conservative_total, 9),
        "contingency_percent": CONTINGENCY * 100,
        "contingency_usd": round(contingency_usd, 9),
        "conservative_estimate_with_contingency_usd": round(estimated_total, 2),
        "owner_authorized_limit_usd": OWNER_LIMIT_USD,
        "headroom_usd": round(OWNER_LIMIT_USD - estimated_total, 2),
        "limit_check": "within_owner_limit" if estimated_total <= OWNER_LIMIT_USD else "exceeds_owner_limit",
        "actual_provider_invoice_usd": None,
        "actual_subscription_allowance_debit_usd": None,
        "source_urls": {
            "live_model_catalog": CATALOG,
            "Go_entitlement_privacy_and_usage_terms": GO_TERMS,
            "inference_usage_and_cost_fields": INFERENCE_TERMS,
        },
        "assumptions": [
            "Only the 216 held-out extraction requests are budgeted; no separately metered development runs.",
            "Every response is charged at the full 6,500-token output ceiling.",
            "Every request input is costed as one token per UTF-8 byte plus the provider adapter's 256-token reserve.",
            "No prompt-cache discount is applied.",
            "DeepSeek V4 Pro is costed at twice its published base rate for the catalogued peak multiplier.",
            "The 25% contingency is additional to the conservative rate calculation.",
            "This is token-value exposure, not independently verified invoice expenditure.",
            "The owner's USD 5 authorization does not verify provider entitlement or approve dossier disclosure.",
        ],
        "unresolved_execution_gates": [
            "Independent owner review and freeze of held-out labels.",
            "Independent technical review of the frozen corpus and measurement configuration.",
            "Written confirmation that the OpenCode Go workload terms permit AIRCE synthetic dossier extraction.",
            "Confirmation of account-specific model entitlement and remaining allowance for both models.",
            "Owner approval of Muse training disclosure and DeepSeek region/retention settings.",
            "Separate run authorization against the frozen hashes.",
        ],
    }

    proposed_config = {
        "schema_version": "airce.r02-proposed-config/1",
        "benchmark_id": "AIRCE-R02",
        "status": "proposal_not_frozen",
        "shared": {
            "prompt_version": SOURCE_BOUND_PROMPT_VERSION,
            "rule_version": "airce-rules/1.3",
            "regulatory_snapshot": "CELEX:02024R1689-20260727",
            "regulatory_snapshot_sha256": "ec12867368faaef15d66a3dd8468e5f90b80dc187103837449b8c8e11b5bd613",
            "response_format": "json_schema",
            "output_field": "max_completion_tokens",
            "context_bytes": CONTEXT_BYTES,
            "output_tokens": OUTPUT_LIMIT,
            "timeout_seconds": 85,
            "retries": 0,
            "temperature": None,
            "reasoning_effort": None,
            "temperature_and_reasoning_note": (
                "Provider defaults are retained; they must be confirmed and frozen for each model before held-out runs."
            ),
            "heldout_repetitions_per_model": REPEATS,
            "policy_evaluation": "Both policies use the same captured extraction response; no second live call.",
            "development_live_runs_included": False,
        },
        "frozen_artifacts": {
            "source_bound_prompt_sha256": hashlib.sha256(
                request_payload(
                    MODELS[0]["id"], "Synthetic prompt fingerprint.", [], OUTPUT_LIMIT,
                    "max_completion_tokens", "json_schema",
                    prompt_version=SOURCE_BOUND_PROMPT_VERSION,
                )["messages"][0]["content"].encode("utf-8")
            ).hexdigest(),
            "rules_source_sha256": hashlib.sha256(
                (ROOT.parent.parent / "airce" / "rules.py").read_bytes()
            ).hexdigest(),
            "api_source_sha256": hashlib.sha256(
                (ROOT.parent.parent / "airce" / "api.py").read_bytes()
            ).hexdigest(),
            "extraction_source_sha256": hashlib.sha256(
                (ROOT.parent.parent / "airce" / "extraction.py").read_bytes()
            ).hexdigest(),
            "evidence_source_sha256": hashlib.sha256(
                (ROOT.parent.parent / "airce" / "evidence.py").read_bytes()
            ).hexdigest(),
            "contracts_source_sha256": hashlib.sha256(
                (ROOT.parent.parent / "airce" / "contracts.py").read_bytes()
            ).hexdigest(),
            "store_source_sha256": hashlib.sha256(
                (ROOT.parent.parent / "airce" / "store.py").read_bytes()
            ).hexdigest(),
            "requests_source_sha256": hashlib.sha256(
                (ROOT.parent.parent / "airce" / "requests.py").read_bytes()
            ).hexdigest(),
            "model_records_source_sha256": hashlib.sha256(
                (ROOT.parent.parent / "airce" / "model_records.py").read_bytes()
            ).hexdigest(),
            "providers_source_sha256": hashlib.sha256(
                (ROOT.parent.parent / "airce" / "providers.py").read_bytes()
            ).hexdigest(),
            "knowledge_source_sha256": hashlib.sha256(
                (ROOT.parent.parent / "airce" / "knowledge.py").read_bytes()
            ).hexdigest(),
            "regulatory_snapshot_sha256": hashlib.sha256(
                (ROOT.parent.parent / "airce" / "regulatory.json").read_bytes().replace(b"\r\n", b"\n")
            ).hexdigest(),
            "evaluation_runner_sha256": hashlib.sha256((ROOT / "runner.py").read_bytes()).hexdigest(),
            "evaluation_metrics_sha256": hashlib.sha256((ROOT / "metrics.py").read_bytes()).hexdigest(),
            "evaluation_plan_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "corpus_builder_sha256": hashlib.sha256((ROOT / "prepare_corpus.py").read_bytes()).hexdigest(),
            "configuration_identity_sha256": hashlib.sha256(
                (ROOT / "config_identity.py").read_bytes()
            ).hexdigest(),
            "execution_gate_sha256": hashlib.sha256((ROOT / "gates.py").read_bytes()).hexdigest(),
            "result_contracts_sha256": hashlib.sha256(
                (ROOT.parent / "results_contracts.py").read_bytes()
            ).hexdigest(),
        },
        "models": profiles,
        "freeze_state": {
            "owner_label_review": "pending",
            "model_workload_entitlement": "unverified",
            "data_disclosure_approval": "pending",
            "independent_technical_review": "pending",
            "heldout_freeze": False,
            "paid_execution": False,
        },
    }
    proposed_config["configuration_sha256"] = configuration_sha256(proposed_config)
    estimate["configuration_sha256"] = proposed_config["configuration_sha256"]
    _write(ROOT / "proposed_config.json", proposed_config)
    _write(ROOT / "proposed_execution_estimate.json", estimate)
    _write_initial_results(proposed_config, estimate)
    _update_review_artifacts(estimate)
    return proposed_config, estimate


def _write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _update_review_artifacts(estimate):
    packet_path = ROOT / "OWNER_REVIEW_PACKET.md"
    review_path = ROOT / "review_copy.json"
    review = json.loads(review_path.read_text(encoding="utf-8"))
    hashes = {
        entry["path"]: entry["sha256"]
        for entry in review["paths"]
    }
    for relative in (
        "proposed_config.json",
        "proposed_execution_estimate.json",
        "results.json",
        "validation.json",
        "freeze.template.json",
        "run_authorization.template.json",
    ):
        hashes[relative] = hashlib.sha256((ROOT / relative).read_bytes()).hexdigest()
    hashes["OWNER_REVIEW_PACKET.md"] = hashlib.sha256(packet_path.read_bytes()).hexdigest()
    review["paths"] = [
        {"path": path, "sha256": hashes[path]}
        for path in sorted(hashes)
    ]
    review["execution_budget"] = {
        "owner_limit_usd": estimate["owner_authorized_limit_usd"],
        "conservative_estimate_with_contingency_usd": estimate["conservative_estimate_with_contingency_usd"],
        "paid_execution_started": False,
    }
    _write(review_path, review)


def _combined_hash(paths):
    digest = hashlib.sha256()
    for path in paths:
        digest.update(path.as_posix().encode("utf-8"))
        digest.update(b"\0")
        digest.update(path.read_bytes())
    return digest.hexdigest()


def _write_initial_results(config, estimate):
    cases = [
        ROOT / "cases" / "development.json",
        ROOT / "cases" / "heldout.json",
    ]
    labels = [
        ROOT / "labels" / "development.proposed.json",
        ROOT / "labels" / "heldout.proposed.json",
    ]
    result = ModelComparisonV1(
        status="blocked",
        baseline_commit="e5386bd79e38f54d9fa8acc6fb27142b6a0ab42c",
        prompt_version=config["shared"]["prompt_version"],
        rule_version=config["shared"]["rule_version"],
        regulatory_snapshot_version=config["shared"]["regulatory_snapshot"],
        regulatory_snapshot_sha256=config["shared"]["regulatory_snapshot_sha256"],
        corpus_sha256=_combined_hash(cases),
        labels_sha256=_combined_hash(labels),
        configuration_sha256=config["configuration_sha256"],
        frozen=False,
        owner_label_review="pending",
        independent_technical_review="pending",
        execution_authorization="blocked",
        budget={
            "currency": "USD",
            "owner_authorized_limit_usd": estimate["owner_authorized_limit_usd"],
            "conservative_estimate_usd": estimate["conservative_estimate_with_contingency_usd"],
            "contingency_percent": estimate["contingency_percent"],
            "estimate_basis": (
                "Proposed held-out-only token-value ceiling, full output caps, one token per input byte, "
                "maximum published multiplier and 25% contingency; not invoice spend."
            ),
            "actual_invoice_total_usd": None,
            "status": "blocked",
        },
        models=[],
        case_results=[],
        limitations=[
            "No R02 inference or external benchmark assessment has been executed.",
            "The 60 dossiers and labels are synthetic, developer-authored proposals awaiting owner review.",
            "The held-out corpus and model configuration are not frozen.",
            "OpenCode Go workload eligibility for AIRCE and account-specific model entitlements remain unverified.",
            "Muse data-training opt-in and DeepSeek region/retention settings require explicit approval.",
            "Semantic evidence support is unmeasured pending independent claim-level adjudication.",
            "No provider invoice or actual subscription debit has been independently verified.",
            "The USD 5 ceiling is authorized, but held-out execution remains separately gated.",
        ],
    )
    _write(ROOT / "results.json", result.model_dump(mode="json"))


if __name__ == "__main__":
    config, budget = build()
    print(json.dumps({
        "configuration_sha256": config["configuration_sha256"],
        "heldout_requests": budget["live_model_requests"],
        "conservative_estimate_usd": budget["conservative_estimate_with_contingency_usd"],
        "owner_limit_usd": budget["owner_authorized_limit_usd"],
        "limit_check": budget["limit_check"],
        "live_requests_sent": 0,
    }, indent=2))


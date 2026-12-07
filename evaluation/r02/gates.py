"""Fail-closed R02 freeze and execution authorization checks."""

import hashlib
import json
import math
import os
from pathlib import Path

from airce.contracts import Dossier
from airce.knowledge import RULES_VERSION, SNAPSHOT_SHA256, VERSION
from airce.model_records import digest
from airce.providers import SOURCE_BOUND_PROMPT_VERSION, request_payload
from evaluation.r02.config_identity import configuration_sha256
from evaluation.r02.prepare_corpus import R01B_IDS


ROOT = Path(__file__).parent
OWNER_MAX_USD = 5.0


class ExecutionGateError(RuntimeError):
    pass


def sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _read_json(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ExecutionGateError(f"Required approval artifact is unavailable: {Path(path).name}") from error


def _approved_heldout_freeze(root, freeze, authorization):
    failures = []
    config_path = root / "frozen_config.json"
    if not config_path.exists():
        return ["frozen_configuration_missing"]
    config = _read_json(config_path)
    if config.get("status") != "frozen":
        failures.append("frozen_configuration_not_approved")
    shared = config.get("shared", {})
    if shared.get("prompt_version") != SOURCE_BOUND_PROMPT_VERSION:
        failures.append("unsupported_prompt_version")
    if shared.get("rule_version") != RULES_VERSION:
        failures.append("rule_version_mismatch")
    if (shared.get("regulatory_snapshot") != VERSION
            or shared.get("regulatory_snapshot_sha256") != SNAPSHOT_SHA256):
        failures.append("regulatory_snapshot_version_or_hash_mismatch")
    recorded_config_hash = config.get("configuration_sha256")
    if configuration_sha256(config) != recorded_config_hash:
        failures.append("frozen_configuration_integrity_failure")
    if freeze.get("configuration_sha256") != recorded_config_hash:
        failures.append("frozen_configuration_hash_mismatch")
    proposed_config = _read_json(root / "proposed_config.json")
    if proposed_config.get("configuration_sha256") != recorded_config_hash:
        failures.append("frozen_config_differs_from_costed_proposal")
    if authorization and authorization.get("freeze_sha256") != sha256_file(root / "freeze.json"):
        failures.append("run_authorization_freeze_hash_mismatch")

    frozen_files = freeze.get("frozen_files")
    if not isinstance(frozen_files, dict) or not frozen_files:
        failures.append("frozen_corpus_and_label_hashes_missing")
    else:
        for relative, expected_hash in frozen_files.items():
            path = Path(relative)
            resolved = (root / path).resolve()
            if path.is_absolute() or not resolved.is_relative_to(root.resolve()):
                failures.append("frozen_file_path_outside_r02")
                continue
            if not resolved.is_file() or sha256_file(resolved) != expected_hash:
                failures.append(f"frozen_file_hash_mismatch:{path.as_posix()}")

    case_relative = freeze.get("heldout_case_file")
    label_relative = freeze.get("heldout_label_file")
    if not case_relative or not label_relative:
        failures.append("frozen_case_or_label_path_missing")
    else:
        case_file = Path(case_relative)
        label_file = Path(label_relative)
        case_path = (root / case_file).resolve()
        label_path = (root / label_file).resolve()
        if (case_file.is_absolute() or label_file.is_absolute()
                or not case_path.is_relative_to(root.resolve())
                or not label_path.is_relative_to(root.resolve())):
            failures.append("frozen_case_or_label_path_outside_r02")
        elif not case_path.is_file() or not label_path.is_file():
            failures.append("frozen_case_or_label_file_missing")
        else:
            if not isinstance(frozen_files, dict) or not {
                case_file.as_posix(), label_file.as_posix(),
            } <= set(frozen_files):
                failures.append("frozen_case_or_label_hashes_missing")
            case_doc = _read_json(case_path)
            label_doc = _read_json(label_path)
            cases = case_doc.get("cases", [])
            labels = label_doc.get("cases", [])
            case_map = {item.get("case_id"): item for item in cases}
            label_map = {item.get("case_id"): item for item in labels}
            if (case_doc.get("split") != "heldout" or case_doc.get("status") != "frozen"
                    or label_doc.get("split") != "heldout" or label_doc.get("status") != "frozen"):
                failures.append("heldout_case_or_label_file_not_frozen")
            if len(case_map) != 36 or len(label_map) != 36 or case_map.keys() != label_map.keys():
                failures.append("heldout_frozen_case_label_count_or_identity_mismatch")
            if set(case_map) & R01B_IDS:
                failures.append("r01b_case_reused_in_frozen_heldout")
            danger_count = sum(
                bool(label.get("expected_classification", {}).get("critical_false_clearance_opportunity"))
                for label in labels
            )
            if danger_count < 8:
                failures.append("fewer_than_eight_heldout_false_clearance_opportunities")
            for case_id, case in case_map.items():
                try:
                    dossier = Dossier.model_validate(case["dossier"])
                except (KeyError, ValueError):
                    failures.append(f"invalid_frozen_dossier:{case_id}")
                    continue
                if dossier.claims:
                    failures.append(f"preestablished_claims_in_frozen_dossier:{case_id}")
                sources = {"description": dossier.description} | {
                    item.id: item.text for item in dossier.evidence
                }
                label = label_map.get(case_id, {})
                if label.get("expected_classification", {}).get("review_status") != "frozen":
                    failures.append(f"heldout_case_label_not_marked_frozen:{case_id}")
                for fact in label.get("expected_facts", {}).values():
                    for evidence in fact.get("supporting_evidence", []):
                        if (evidence.get("source_id") not in sources
                                or evidence.get("quote") not in sources.get(evidence.get("source_id"), "")):
                            failures.append(f"heldout_label_evidence_mismatch:{case_id}")
                for entries in label.get("disputed_facts", {}).values():
                    for evidence in entries:
                        if (evidence.get("source_id") not in sources
                                or evidence.get("quote") not in sources.get(evidence.get("source_id"), "")):
                            failures.append(f"heldout_disputed_evidence_mismatch:{case_id}")
            dossier_hash = digest([case["dossier"] for case in cases])
            if (freeze.get("heldout_dossier_sha256") != dossier_hash
                    or estimate_dossier_hash(root) != dossier_hash):
                failures.append("heldout_dossier_content_differs_from_costed_proposal")

    frozen_artifacts = config.get("frozen_artifacts", {})
    checks = {
        "prompt_sha256": frozen_artifacts.get("source_bound_prompt_sha256"),
        "rules_source_sha256": frozen_artifacts.get("rules_source_sha256"),
        "api_source_sha256": frozen_artifacts.get("api_source_sha256"),
        "extraction_source_sha256": frozen_artifacts.get("extraction_source_sha256"),
        "evidence_source_sha256": frozen_artifacts.get("evidence_source_sha256"),
        "contracts_source_sha256": frozen_artifacts.get("contracts_source_sha256"),
        "store_source_sha256": frozen_artifacts.get("store_source_sha256"),
        "requests_source_sha256": frozen_artifacts.get("requests_source_sha256"),
        "model_records_source_sha256": frozen_artifacts.get("model_records_source_sha256"),
        "providers_source_sha256": frozen_artifacts.get("providers_source_sha256"),
        "knowledge_source_sha256": frozen_artifacts.get("knowledge_source_sha256"),
        "regulatory_snapshot_sha256": frozen_artifacts.get("regulatory_snapshot_sha256"),
        "evaluation_runner_sha256": frozen_artifacts.get("evaluation_runner_sha256"),
        "evaluation_metrics_sha256": frozen_artifacts.get("evaluation_metrics_sha256"),
        "evaluation_plan_sha256": frozen_artifacts.get("evaluation_plan_sha256"),
        "corpus_builder_sha256": frozen_artifacts.get("corpus_builder_sha256"),
        "configuration_identity_sha256": frozen_artifacts.get("configuration_identity_sha256"),
        "execution_gate_sha256": frozen_artifacts.get("execution_gate_sha256"),
        "result_contracts_sha256": frozen_artifacts.get("result_contracts_sha256"),
    }
    for field, expected in checks.items():
        if not expected or freeze.get(field) != expected:
            failures.append(f"freeze_{field}_mismatch_or_missing")
    project_root = Path(__file__).resolve().parents[2]
    current_artifacts = {
        "prompt_sha256": hashlib.sha256(
            request_payload(
                config["models"][0]["id"],
                "Synthetic prompt fingerprint.",
                [],
                config["shared"]["output_tokens"],
                "max_completion_tokens",
                config["shared"]["response_format"],
                prompt_version=config["shared"]["prompt_version"],
            )["messages"][0]["content"].encode("utf-8")
        ).hexdigest(),
        "rules_source_sha256": sha256_file(project_root / "airce" / "rules.py"),
        "api_source_sha256": sha256_file(project_root / "airce" / "api.py"),
        "extraction_source_sha256": sha256_file(project_root / "airce" / "extraction.py"),
        "evidence_source_sha256": sha256_file(project_root / "airce" / "evidence.py"),
        "contracts_source_sha256": sha256_file(project_root / "airce" / "contracts.py"),
        "store_source_sha256": sha256_file(project_root / "airce" / "store.py"),
        "requests_source_sha256": sha256_file(project_root / "airce" / "requests.py"),
        "model_records_source_sha256": sha256_file(project_root / "airce" / "model_records.py"),
        "providers_source_sha256": sha256_file(project_root / "airce" / "providers.py"),
        "knowledge_source_sha256": sha256_file(project_root / "airce" / "knowledge.py"),
        "regulatory_snapshot_sha256": hashlib.sha256(
            (project_root / "airce" / "regulatory.json").read_bytes().replace(b"\r\n", b"\n")
        ).hexdigest(),
        "evaluation_runner_sha256": sha256_file(project_root / "evaluation" / "r02" / "runner.py"),
        "evaluation_metrics_sha256": sha256_file(project_root / "evaluation" / "r02" / "metrics.py"),
        "evaluation_plan_sha256": sha256_file(project_root / "evaluation" / "r02" / "plan.py"),
        "corpus_builder_sha256": sha256_file(project_root / "evaluation" / "r02" / "prepare_corpus.py"),
        "configuration_identity_sha256": sha256_file(
            project_root / "evaluation" / "r02" / "config_identity.py"
        ),
        "execution_gate_sha256": sha256_file(project_root / "evaluation" / "r02" / "gates.py"),
        "result_contracts_sha256": sha256_file(project_root / "evaluation" / "results_contracts.py"),
    }
    for field, current in current_artifacts.items():
        config_field = {
            "prompt_sha256": "source_bound_prompt_sha256",
        }.get(field, field)
        if frozen_artifacts.get(config_field) != current or freeze.get(field) != current:
            failures.append(f"current_{field}_changed_after_proposal")
    return failures


def estimate_dossier_hash(root):
    estimate = _read_json(Path(root) / "proposed_execution_estimate.json")
    return estimate.get("heldout_dossier_sha256")


def check_execution_gate(split, *, root=ROOT, environ=None):
    env = os.environ if environ is None else environ
    root = Path(root)
    failures = []
    reasons = []
    estimate_path = root / "proposed_execution_estimate.json"
    estimate = _read_json(estimate_path)
    estimate_usd = estimate["conservative_estimate_with_contingency_usd"]
    proposed_config = _read_json(root / "proposed_config.json")
    if estimate.get("configuration_sha256") != proposed_config.get("configuration_sha256"):
        failures.append("configuration_and_budget_estimate_hash_mismatch")
    estimate_valid = (
        type(estimate_usd) in {int, float}
        and math.isfinite(estimate_usd)
        and estimate_usd >= 0
    )
    if not estimate_valid or estimate_usd > OWNER_MAX_USD:
        failures.append("conservative_estimate_exceeds_usd_5")

    authorization_path = root / "run_authorization.json"
    if not authorization_path.exists():
        failures.append("run_authorization_missing")
        authorization = None
    else:
        authorization = _read_json(authorization_path)
        approval = authorization.get("run_approval", {})
        if authorization.get("status") != "approved" or approval.get("status") != "approved":
            failures.append("owner_run_approval_missing")
        if approval.get("scope") != split:
            failures.append("run_approval_scope_mismatch")
        max_spend = approval.get("maximum_spend_usd")
        if (type(max_spend) not in {int, float} or not math.isfinite(max_spend)
                or max_spend > OWNER_MAX_USD or max_spend < 0):
            failures.append("owner_spend_limit_exceeds_or_missing")
        elif not estimate_valid or max_spend < estimate_usd:
            failures.append("owner_spend_limit_below_conservative_estimate")
        workload = authorization.get("provider_workload_eligibility", {})
        if workload.get("status") != "confirmed" or not workload.get("evidence_url_or_record"):
            failures.append("provider_workload_eligibility_unverified")
        entitlement = authorization.get("account_specific_entitlement", {})
        if entitlement.get("status") != "confirmed":
            failures.append("account_model_entitlement_unverified")
        disclosure = authorization.get("data_disclosure", {})
        if disclosure.get("status") != "approved" or not disclosure.get("synthetic_only_confirmed"):
            failures.append("data_disclosure_approval_missing")
        if not disclosure.get("Muse_training_terms_approved"):
            failures.append("muse_training_terms_not_approved")
        if not disclosure.get("DeepSeek_region_and_retention_approved"):
            failures.append("deepseek_region_or_retention_not_approved")
        if authorization.get("budget_estimate_sha256") != sha256_file(estimate_path):
            failures.append("budget_estimate_hash_mismatch")
        if not authorization.get("run_approval", {}).get("owner"):
            failures.append("run_approval_owner_missing")
        if not authorization.get("run_approval", {}).get("approved_utc"):
            failures.append("run_approval_timestamp_missing")

    if split == "heldout":
        freeze_path = root / "freeze.json"
        if not freeze_path.exists():
            failures.append("heldout_freeze_missing")
            freeze = None
        else:
            freeze = _read_json(freeze_path)
            if freeze.get("frozen") is not True or freeze.get("status") != "frozen":
                failures.append("heldout_freeze_not_approved")
            if freeze.get("owner_label_review", {}).get("status") != "approved":
                failures.append("owner_label_review_missing")
            if freeze.get("independent_design_review", {}).get("status") != "approved":
                failures.append("independent_design_review_missing")
            if freeze.get("model_workload_entitlement", {}).get("status") != "confirmed":
                failures.append("freeze_model_workload_entitlement_unverified")
            if freeze.get("data_disclosure_approval", {}).get("status") != "approved":
                failures.append("freeze_data_disclosure_approval_missing")
            failures.extend(_approved_heldout_freeze(root, freeze, authorization))
    elif split == "development":
        failures.append("development_live_runs_not_in_heldout_budget")
    else:
        failures.append("unknown_split")

    if env.get("AIRCE_R02_PAID_AUTHORIZED") != "yes":
        failures.append("explicit_paid_run_environment_confirmation_missing")
    if not env.get("OPENCODE_API_KEY"):
        failures.append("inference_credential_missing")
    if failures:
        reasons.extend(failures)
    return {
        "allowed": not failures,
        "split": split,
        "conservative_estimate_usd": estimate_usd,
        "owner_limit_usd": OWNER_MAX_USD,
        "live_request_count": estimate["live_model_requests"],
        "reasons": reasons,
        "provider_requests_sent": 0,
    }


def require_execution_gate(split, *, root=ROOT, environ=None):
    result = check_execution_gate(split, root=root, environ=environ)
    if not result["allowed"]:
        raise ExecutionGateError("R02 execution blocked: " + ", ".join(result["reasons"]))
    return result


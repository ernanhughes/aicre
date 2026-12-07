import math
from collections import Counter, defaultdict

from .contracts import FactKey as F, Outcome


def rate(numerator, denominator):
    return round(numerator / denominator, 4) if denominator else None


def summarize(assessments, events, active_sha):
    completed = [item for item in assessments if item["result"] is not None]
    results = [item["result"] for item in completed]
    determined = [result for result in results if not result.get("classification_deferred")]
    outcomes = Counter(result["outcome"] for result in determined)
    cohorts = defaultdict(Counter)
    versions = Counter()
    latency = []
    errors = Counter()
    evidence_issues = Counter()
    cost_sum = 0.0
    cost_count = 0
    cost_by_basis = defaultdict(lambda: {"recorded_cost_usd": 0.0, "observations": 0})
    tokens = Counter()
    retries = 0
    for result in results:
        facts = result["established_facts"]
        cohort = facts.get(F.ANNEX_III, {}).get("value", "annex_iii_unmapped")
        if not result.get("classification_deferred"):
            cohorts[cohort][result["outcome"]] += 1
        run = result["execution"]
        versions[(run["provider_version"], run.get("resolved_model"), run["prompt_version"], result["rule_version"],
                  result["regulatory_version"], result["snapshot_sha256"])] += 1
        latency.append(run["latency_ms"])
        retries += run["retries"]
        errors.update(run["errors"])
        evidence_issues["conflicting_facts"] += len(result["disputed_facts"])
        evidence_issues["invalid_attested_excerpts"] += sum(
            "unsupported evidence excerpt" in issue for issue in result["issues"]
        )
        evidence_issues["invalid_model_excerpts_or_values"] += run["errors"].count("model_evidence_invalid")
        evidence_issues["model_operator_disagreements"] += run["errors"].count("model_operator_disagreement")
        evidence_issues["citation_resolution_failures"] += run["errors"].count("CitationError")
        evidence_issues["missing_fact_slots"] += len(result["missing_facts"])
        for key in ("input_tokens", "output_tokens"):
            if run[key] is not None:
                tokens[key] += run[key]
                tokens[f"{key}_observations"] += 1
        if run["cost_usd"] is not None:
            cost_count += 1
            cost_sum += run["cost_usd"]
            bucket = cost_by_basis[run.get("cost_basis", "legacy_unspecified")]
            bucket["observations"] += 1
            bucket["recorded_cost_usd"] += run["cost_usd"]
    decisions = events["APPROVED"] + events["REJECTED"]
    latency.sort()
    latest = {}
    latest_approved = {}
    for item in completed:
        if item["result"].get("classification_deferred"):
            continue
        key = item["use_case_id"]
        if key not in latest or item["revision"] > latest[key]["revision"]:
            latest[key] = item
        if item["state"] == "APPROVED" and (key not in latest_approved or
                                           item["revision"] > latest_approved[key]["revision"]):
            latest_approved[key] = item
    stale = sorted(item["id"] for item in latest.values()
                   if active_sha and item["result"]["snapshot_sha256"] != active_sha)
    stale_approved = sorted(item["id"] for item in latest_approved.values()
                            if active_sha and item["result"]["snapshot_sha256"] != active_sha)
    return {
        "classification_quality": {
            "completed_proposals": len(determined), "outcomes": outcomes, "outcomes_by_annex_iii_use": dict(cohorts),
            "verification_runs": len(results) - len(determined),
            "abstention_rate": rate(outcomes[Outcome.INSUFFICIENT_EVIDENCE], len(determined)),
            "review_decisions": decisions, "review_rejections": events["REJECTED"],
            "review_rejection_rate": rate(events["REJECTED"], decisions),
            "alternative_outcome_requests": events["ALTERNATIVE_OUTCOME_REQUESTED"],
            "alternative_outcome_request_rate": rate(events["ALTERNATIVE_OUTCOME_REQUESTED"], decisions),
            "evidence_requests": events["AWAITING_EVIDENCE"],
            "independently_labelled_high_risk_recall": None, "independently_labelled_false_negative_rate": None,
        },
        "evidence_integrity": evidence_issues,
        "behavioural_regression": {
            "observed_configurations": [
                dict(zip(("provider", "resolved_model", "prompt", "rules", "regulation", "snapshot_sha256", "count"),
                         (*key, count)))
                for key, count in versions.items()
            ],
        },
        "operational_performance": {
            "states": Counter(item["state"] for item in assessments), "retries": retries,
            "execution_errors": errors, "tokens": tokens,
            "latency_p95_ms": latency[math.ceil(0.95 * len(latency)) - 1] if latency else None,
            "cost_usd_observations": cost_count,
            "average_known_cost_usd_per_assessment": cost_sum / cost_count if cost_count else None,
            "cost_by_basis": dict(cost_by_basis), "incremental_api_charge_usd": None,
        },
        "regulatory_drift": {"active_snapshot_sha256": active_sha, "reassessment_candidates": stale,
                             "stale_approved_assessments": stale_approved},
    }

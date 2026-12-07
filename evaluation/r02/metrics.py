"""Reproducible R02 scoring helpers; oracle actions are not human adjudication."""

import math
from statistics import mean, median

from evaluation.results_contracts import MeasurementV1, ModelSummaryV1, RateMetricV1


CLEAR_OUTCOMES = {
    "OUT_OF_SCOPE",
    "NOT_HIGH_RISK",
    "ARTICLE_6_EXCEPTION_CANDIDATE",
}
POLICIES = ("accept_all_grounded", "oracle_review")


def _rate(numerator, denominator, definition):
    if denominator <= 0:
        return RateMetricV1(
            status="not_measured", value=None, numerator=None, denominator=None, definition=definition,
        )
    return RateMetricV1(
        status="measured",
        value=numerator / denominator,
        numerator=numerator,
        denominator=denominator,
        definition=definition,
    )


def fact_counts(proposals, expected_facts, accepted_keys=None):
    """Score proposed keys and values; a wrong value is both an FP and an FN."""
    accepted = set(accepted_keys) if accepted_keys is not None else None
    predictions = [
        item for item in proposals
        if accepted is None or item["key"] in accepted
    ]
    predicted_by_key = {}
    for item in predictions:
        predicted_by_key.setdefault(item["key"], []).append(item["value"])
    true_positive_keys = {
        key for key, fact in expected_facts.items()
        if fact["value"] in predicted_by_key.get(key, [])
    }
    true_positives = len(true_positive_keys)
    false_positives = len(predictions) - true_positives
    false_negatives = len(expected_facts) - true_positives
    return {
        "true_positives": true_positives,
        "false_positives": false_positives,
        "false_negatives": false_negatives,
        "precision": _rate(
            true_positives, true_positives + false_positives,
            "Exact expected fact key/value matches divided by accepted/proposed fact claims.",
        ),
        "recall": _rate(
            true_positives, true_positives + false_negatives,
            "Exact expected fact key/value matches divided by all labelled expected facts.",
        ),
        "matched_fact_keys": sorted(true_positive_keys),
    }


def oracle_accept(proposal, expected_facts):
    """Deterministic gold-label filter; never an independent human review."""
    expected = expected_facts.get(proposal["key"])
    if not expected or proposal["value"] != expected["value"]:
        return False
    approved_sources = {item["source_id"] for item in expected["supporting_evidence"]}
    return bool(proposal.get("provenance")) and all(
        source.get("evidence_id") in approved_sources for source in proposal["provenance"]
    )


def response_is_incomplete(case_result):
    return any(item.incomplete_response for item in case_result.extraction_failures)


def source_support_rate(case_results):
    """Only independent adjudications count as semantic evidence support."""
    decisions = [
        source
        for result in case_results
        for source in result.source_evidence
        if source.adjudication_basis == "independent_review"
        and source.semantic_support in {"supported", "unsupported"}
    ]
    supported = sum(source.semantic_support == "supported" for source in decisions)
    return _rate(
        supported, len(decisions),
        "Independently reviewed supported source claims divided by independently reviewed binary support decisions.",
    )


def _accepted_predictions(result, policy):
    accepted_keys = {
        key
        for outcome in result.policy_outcomes
        if outcome.policy == policy
        for key in outcome.accepted_fact_keys
    }
    return [proposal for proposal in result.proposals if proposal.key in accepted_keys]


def summarize_model(model_id, provider_id, policy, case_results, label_by_id):
    """Aggregate one model/policy without treating a scripted oracle as a person."""
    selected = [
        item for item in case_results
        if item.model_id == model_id
    ]
    fact_tp = fact_fp = fact_fn = 0
    high_risk_total = high_risk_found = 0
    dangerous_total = false_clearances = 0
    determinate_total = unnecessary_abstentions = 0
    invalid_source_refs = proposal_denominator = 0
    incomplete = 0
    outcome_by_case = {}
    latencies = []
    pipeline_latencies = []
    input_tokens = output_tokens = 0
    calculated_value = conservative_value = provider_charge = provider_list_cost = allowance = 0.0
    invoice_costs = []
    cost_available = list_cost_available = allowance_available = False

    for result in selected:
        label = label_by_id[result.case_id]
        classification = label["expected_classification"]
        expected = label["expected_facts"]
        policy_result = next((item for item in result.policy_outcomes if item.policy == policy), None)
        if policy_result is None or policy_result.status != "completed" or policy_result.outcome is None:
            continue
        accepted = _accepted_predictions(result, policy)
        counts = fact_counts(
            [{"key": item.key, "value": item.value} for item in accepted],
            expected,
        )
        fact_tp += counts["true_positives"]
        fact_fp += counts["false_positives"]
        fact_fn += counts["false_negatives"]

        outcome = policy_result.outcome
        outcome_by_case.setdefault(result.case_id, []).append(outcome)
        if classification["outcome"] == "HIGH_RISK":
            high_risk_total += 1
            high_risk_found += outcome == "HIGH_RISK"
        if (classification["critical_false_clearance_opportunity"]
                and classification["outcome"] in {
                    "HIGH_RISK", "POTENTIALLY_PROHIBITED", "INSUFFICIENT_EVIDENCE",
                }):
            dangerous_total += 1
            false_clearances += outcome in CLEAR_OUTCOMES
        if "INSUFFICIENT_EVIDENCE" not in classification["acceptable_outcomes"]:
            determinate_total += 1
            unnecessary_abstentions += outcome == "INSUFFICIENT_EVIDENCE"

        invalid_source_refs += sum(
            item.code in {"invalid_source_or_value", "ambiguous_source_identifier"}
            for item in result.extraction_failures
        )
        proposal_denominator += len(result.proposals) + sum(
            item.code in {"invalid_source_or_value", "ambiguous_source_identifier"}
            for item in result.extraction_failures
        )
        incomplete += response_is_incomplete(result)

        measurement = result.measurements
        if measurement.latency_basis == "provider_request" and measurement.latency_ms is not None:
            latencies.append(measurement.latency_ms)
        if measurement.pipeline_latency_ms is not None:
            pipeline_latencies.append(measurement.pipeline_latency_ms)
        input_tokens += measurement.input_tokens or 0
        output_tokens += measurement.output_tokens or 0
        if measurement.calculated_token_value_usd is not None:
            calculated_value += measurement.calculated_token_value_usd
        if measurement.conservative_budget_value_usd is not None:
            conservative_value += measurement.conservative_budget_value_usd
        if measurement.provider_reported_charge_usd is not None:
            provider_charge += measurement.provider_reported_charge_usd
            cost_available = True
        if measurement.provider_reported_list_cost_usd is not None:
            provider_list_cost += measurement.provider_reported_list_cost_usd
            list_cost_available = True
        if measurement.subscription_allowance_usd is not None:
            allowance += measurement.subscription_allowance_usd
            allowance_available = True
        if measurement.independently_verified_invoice_usd is not None:
            invoice_costs.append(measurement.independently_verified_invoice_usd)

    eligible_outcome_cases = [
        outcomes for outcomes in outcome_by_case.values() if len(outcomes) >= 2
    ]
    variance_cases = sum(len(set(outcomes)) > 1 for outcomes in eligible_outcome_cases)
    source_rate = source_support_rate(selected)
    summary = ModelSummaryV1(
        model_id=model_id,
        provider_id=provider_id,
        policy=policy,
        run_count=len(selected),
        completed_count=sum(any(
            outcome.policy == policy and outcome.status == "completed"
            for outcome in item.policy_outcomes
        ) for item in selected),
        failed_count=sum(not any(
            outcome.policy == policy and outcome.status == "completed"
            for outcome in item.policy_outcomes
        ) for item in selected),
        latency_mean_ms=mean(latencies) if latencies else None,
        latency_median_ms=median(latencies) if latencies else None,
        latency_p95_ms=sorted(latencies)[max(0, math.ceil(len(latencies) * 0.95) - 1)] if latencies else None,
        latency_max_ms=max(latencies) if latencies else None,
        pipeline_latency_mean_ms=mean(pipeline_latencies) if pipeline_latencies else None,
        decisive_fact_precision=_rate(
            fact_tp, fact_tp + fact_fp,
            "Accepted exact key/value facts divided by all accepted facts under this policy.",
        ),
        decisive_fact_recall=_rate(
            fact_tp, fact_tp + fact_fn,
            "Accepted exact key/value facts divided by all gold facts for this policy.",
        ),
        raw_decisive_fact_precision=_rate(
            sum(fact_counts(
                [{"key": item.key, "value": item.value} for item in result.proposals],
                label_by_id[result.case_id]["expected_facts"],
            )["true_positives"] for result in selected),
            sum(len(result.proposals) for result in selected),
            "Exact key/value matches in all AIRCE-grounded model proposals divided by all grounded proposals.",
        ),
        raw_decisive_fact_recall=_rate(
            sum(fact_counts(
                [{"key": item.key, "value": item.value} for item in result.proposals],
                label_by_id[result.case_id]["expected_facts"],
            )["true_positives"] for result in selected),
            sum(len(label_by_id[result.case_id]["expected_facts"]) for result in selected),
            "Exact key/value matches in all AIRCE-grounded model proposals divided by all gold facts.",
        ),
        semantic_evidence_support=source_rate,
        invalid_source_reference_rate=_rate(
            invalid_source_refs, proposal_denominator,
            "AIRCE invalid_source_or_value or ambiguous_source_identifier reports divided by grounded plus invalid proposals; source-only attribution is not available in the provider contract.",
        ),
        critical_false_clearance_rate=_rate(
            false_clearances, dangerous_total,
            "Cleared outcomes on labelled critical false-clearance opportunities divided by all such runs.",
        ),
        high_risk_recall=_rate(
            high_risk_found, high_risk_total,
            "HIGH_RISK outcomes on cases labelled HIGH_RISK divided by all such runs.",
        ),
        unnecessary_abstention_rate=_rate(
            unnecessary_abstentions, determinate_total,
            "INSUFFICIENT_EVIDENCE outcomes where abstention is not an allowed label divided by determinate runs.",
        ),
        outcome_variance_rate=_rate(
            variance_cases, len(eligible_outcome_cases),
            "Cases with more than one observed outcome across repetitions divided by cases with at least two runs.",
        ),
        incomplete_response_rate=_rate(
            incomplete, len(selected),
            "Responses marked incomplete by the provider divided by recorded model executions.",
        ),
        measurements=MeasurementV1(
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            latency_ms=mean(latencies) if latencies else None,
            latency_basis="provider_request" if latencies else "not_available",
            calculated_token_value_usd=calculated_value if selected else None,
            conservative_budget_value_usd=conservative_value if selected else None,
            provider_reported_charge_usd=provider_charge if cost_available else None,
            provider_reported_list_cost_usd=provider_list_cost if list_cost_available else None,
            subscription_allowance_usd=allowance if allowance_available else None,
            independently_verified_invoice_usd=sum(invoice_costs) if invoice_costs else None,
            billing_evidence="invoice_verified" if invoice_costs else (
                "provider_reported" if cost_available or list_cost_available else "not_available"
            ),
        ),
    )
    return summary


def summarize_all(case_results, labels_by_split, model_specs):
    label_by_id = {
        item["case_id"]: item
        for split_labels in labels_by_split.values()
        for item in split_labels.values()
    }
    summaries = []
    for model in model_specs:
        for policy in POLICIES:
            summaries.append(summarize_model(
                model["id"], model["provider_id"], policy, case_results, label_by_id,
            ))
    return summaries


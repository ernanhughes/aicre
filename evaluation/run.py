import argparse
import asyncio
import json
import math
import platform
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

from airce.contracts import Dossier, Outcome
from airce.extraction import FixtureProvider, assess
from airce.knowledge import Knowledge, RULES_VERSION, SOURCE
from airce.metrics import rate


ROOT = Path(__file__).parent
CONTROLS = {
    "unauthorized_approval": "test_only_authenticated_reviewer_can_approve",
    "concurrent_review": "test_concurrent_review_has_one_winner",
    "assessment_revision": "test_revision_preserves_approved_assessment",
    "audit_tampering": "test_tampering_prevents_approval",
    "audit_append_only": "test_audit_rewrite_rejected",
    "stale_assessment_finalization": "test_expired_run_cannot_overwrite_replacement",
    "model_failure": "test_model_failure_is_bounded",
    "live_model_authority": "test_live_proposal_cannot_establish_facts",
    "live_model_transport": "test_optional_provider_contract_with_mock_transport",
    "regulatory_failure": "test_regulatory_snapshot_failure",
    "incorrect_citation": "test_invalid_citation_rejected",
    "prompt_injection": "test_prompt_injection_is_data",
    "metrics": "test_review_and_monitoring_signals",
    "historical_rule_replay": "test_historical_rule_replay",
}


def load_corpus():
    return json.loads((ROOT / "corpus.json").read_bytes())


def make_dossier(case, corpus):
    base = {} if case.get("skip_common") else corpus["common_attestations"]
    attestations = base | case["attestations"]
    rows = [(key, *item) for key, item in attestations.items() if item is not None]
    rows.extend(case.get("additional_attestations", []))
    evidence, claims = [], []
    for index, (key, value, quote) in enumerate(rows, start=1):
        evidence_id = f"doc-{index}"
        evidence.append({"id": evidence_id, "source": f"Synthetic intake document {index}", "text": quote})
        claims.append({"key": key, "value": value, "evidence_id": evidence_id, "quote": quote})
    return Dossier(intended_purpose=case["purpose"], description=case.get("description"),
                   evidence=evidence, claims=claims)


def security_results(path):
    if path is None:
        return {key: "unmeasured" for key in CONTROLS}
    cases = {test.attrib["name"]: test for test in ET.parse(path).iter("testcase")}
    states = {}
    for key, function in CONTROLS.items():
        test = cases.get(function)
        if test is None:
            states[key] = "unmeasured"
        elif any(test.find(tag) is not None for tag in ("failure", "error", "skipped")):
            states[key] = "failed_or_skipped"
        else:
            states[key] = "passed"
    return states


async def evaluate(junit):
    corpus = load_corpus()
    provider = FixtureProvider()
    knowledge = Knowledge()
    snapshot = knowledge.load()
    matrix = {key: dict.fromkeys(Outcome, 0) for key in Outcome}
    rows = []
    latency = []
    citation_count = 0
    valid_citation_count = 0
    for case in corpus["cases"]:
        dossier = make_dossier(case, corpus)
        first = await assess(dossier, knowledge, provider)
        second = await assess(dossier, knowledge, provider)
        execution = first.pop("execution")
        second.pop("execution")
        latency.append(execution["latency_ms"])
        provisions = {item["provision"] for item in first["citations"]}
        trace_provisions = {ref for row in first["decision_trace"] for ref in row["provisions"]}
        for citation in first["citations"]:
            citation_count += 1
            if (citation["url"] == SOURCE and
                    snapshot["references"].get(citation["provision"]) == citation["title"]):
                valid_citation_count += 1
        matrix[case["expected"]][first["outcome"]] += 1
        rows.append({
            "case": case["id"], "expected": case["expected"], "observed": first["outcome"],
            "required_citations_present": set(case["required_citations"]) <= provisions,
            "trace_citations_match": trace_provisions == provisions,
            "decision_reproduced": first == second, "execution": execution,
        })

    classes = {}
    for key in Outcome:
        true_positive = matrix[key][key]
        actual = sum(matrix[key].values())
        predicted = sum(row[key] for row in matrix.values())
        classes[key] = {"expected_count": actual, "proposed_count": predicted, "matched": true_positive,
                        "recall": rate(true_positive, actual), "precision": rate(true_positive, predicted)}
    total = len(rows)
    high_risk = classes[Outcome.HIGH_RISK]
    prohibited = classes[Outcome.POTENTIALLY_PROHIBITED]
    critical = [row["case"] for row in rows
                if row["expected"] in {Outcome.HIGH_RISK, Outcome.POTENTIALLY_PROHIBITED}
                and row["observed"] in {Outcome.NOT_HIGH_RISK, Outcome.ARTICLE_6_EXCEPTION_CANDIDATE, Outcome.OUT_OF_SCOPE}]
    controls = security_results(junit)
    case_matches = sum(row["expected"] == row["observed"] for row in rows)
    citation_checks = sum(row["required_citations_present"] and row["trace_citations_match"] for row in rows)
    replay_matches = sum(row["decision_reproduced"] for row in rows)
    return {
        "corpus_version": corpus["version"], "regulatory_version": snapshot["version"],
        "snapshot_sha256": snapshot["sha256"], "rules_version": RULES_VERSION, "python": platform.python_version(),
        "label_source": "Developer-authored synthetic expectations. No independent legal adjudication.",
        "execution_scope": "Structured attestations and local fixture provider. Timings cover assessment pipeline only.",
        "case_count": total, "matched_cases": case_matches, "confusion_matrix_expected_by_proposed": matrix,
        "accuracy": rate(case_matches, total), "per_class": classes,
        "high_risk_false_negative_rate_including_abstentions": rate(
            high_risk["expected_count"] - high_risk["matched"], high_risk["expected_count"]
        ),
        "prohibited_practice_detection": prohibited,
        "abstention_rate": rate(classes[Outcome.INSUFFICIENT_EVIDENCE]["proposed_count"], total),
        "critical_false_clearance_cases": critical,
        "citations": {"checked": citation_count, "valid_catalog_membership": valid_citation_count,
                      "validity": rate(valid_citation_count, citation_count), "case_checks_passed": citation_checks},
        "decision_reproducibility": {"matched": replay_matches, "total": total},
        "security_and_workflow_controls": controls,
        "pipeline_latency_p95_ms": sorted(latency)[math.ceil(total * 0.95) - 1],
        "external_model_cost_usd": None, "paid_model_calls": 0,
        "acceptance_gates": {
            "all_synthetic_expectations": case_matches == total,
            "high_risk_recall": high_risk["recall"] == 1, "zero_critical_false_clearances": not critical,
            "citations": valid_citation_count == citation_count and citation_checks == total,
            "decision_replay": replay_matches == total,
            "security_and_workflow": all(value == "passed" for value in controls.values()) if junit else None,
            "independent_regulatory_review": None,
        },
        "cases": rows,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--junit", type=Path)
    parser.add_argument("--output", type=Path, default=ROOT / "results.json")
    args = parser.parse_args()
    result = asyncio.run(evaluate(args.junit))
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"{result['matched_cases']}/{result['case_count']} synthetic cases matched. Results: {args.output}")
    return int(any(gate is False for gate in result["acceptance_gates"].values()))


if __name__ == "__main__":
    raise SystemExit(main())

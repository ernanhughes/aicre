from .contracts import FactKey as F
from .knowledge import resolve


QUESTIONS = {
    F.AI_SYSTEM: ("Which outputs does the system infer from its inputs?", "a technical overview or model card", ("3(1)",)),
    F.SCOPE: ("Where is the system supplied or used, where are deployers located, and where are its outputs used?",
              "a deployment and customer-location inventory", ("2(1)",)),
    F.EXCLUSION: ("Is the use exclusively defence/security, sole scientific R&D, or pre-market development outside real-world testing?",
                  "the intended-purpose record and trial or deployment plan", ("2(1)", "2(3)", "2(6)", "2(8)")),
    F.FACE_SCRAPING: ("Does the system build a facial-recognition database by scraping untargeted facial images?",
                      "dataset acquisition records and database purpose", ("5(1)(e)",)),
    F.EMOTION_CONTEXT: ("Does the system infer emotions in a workplace or education setting?",
                        "the intended-use statement and output examples", ("5(1)(f)", "3(39)")),
    F.EMOTION_EXCEPTION: ("Is the workplace or education emotion inference specifically for a medical or safety purpose?",
                          "the defined medical or safety purpose and operating safeguards", ("5(1)(f)",)),
    F.OTHER_PROHIBITIONS: ("Which other prohibited practices were screened and what evidence rules them out?",
                           "the documented Article 5 screening and its rationale", ("5",)),
    F.PRODUCT: ("Is the AI a regulated product or a safety component, including cases where failure endangers health or safety?",
                "the product description, functional architecture and hazard analysis", ("6(1)", "6(1a)-(1c)")),
    F.LEGISLATION: ("Which Annex I product law applies to the system or product?",
                    "the regulatory classification document or a signed product-law assessment", ("6(1)", "Annex I")),
    F.CONFORMITY: ("Does the applicable law require third-party conformity assessment before marketing or service?",
                   "the conformity plan and notified-body determination", ("6(1)",)),
    F.HEALTH_SAFETY_CONFORMITY: ("Is health or safety a basis for mandatory third-party conformity assessment?",
                                "the conformity basis and risk analysis", ("6(1a)-(1c)",)),
    F.ANNEX_III: ("Which decisions does the tool influence, and what steps does it perform in the described use?",
                  "the use-case specification, sample outputs and decision procedure", ("6(2)", "Annex III")),
    F.BIOMETRIC_PERMITTED: ("What applicable EU and national law permits this biometric use?",
                            "the reviewed legal basis and limits on that use", ("Annex III.1(c)",)),
    F.PROFILING: ("Does the system evaluate or predict personal aspects of natural persons using personal data?",
                  "the data inventory and model input features or scoring rules", ("6(3)", "3(52)")),
    F.SIGNIFICANT_HARM: ("Could the system significantly harm health, safety or fundamental rights?",
                         "the impact or risk assessment and incident scenarios", ("6(3)",)),
    F.MATERIAL_INFLUENCE: ("Can the output materially influence the decision?",
                           "the decision workflow and examples of how staff use or override outputs", ("6(3)",)),
    F.EXCEPTION: ("Which specific narrow, preparatory, completed-human-work or pattern-check task applies?",
                  "a process map showing exactly where the system participates", ("6(3)",)),
    F.PROPER_REVIEW: ("How is proper human review ensured before the pattern check replaces or influences an assessment?",
                      "the review procedure and actual authority or override controls", ("6(3)",)),
}

REASONS = {
    "missing": "The decision trace is blocked until this fact is established.",
    "disputed": "The submitted evidence conflicts or needs reconciliation.",
    "invalid_evidence": "Supply a valid source excerpt and an admissible value for this fact.",
    "unsupported": "The submitted value or scenario needs a supported mapping or specialist assessment.",
    "unresolved": "The current finding is insufficient to pass this decision step.",
}


def targeted_requests(snapshot, unresolved, facts, disputed, issues):
    invalid = {
        issue.partition(":")[0] for issue in issues
        if issue.endswith("invalid value or unsupported evidence excerpt")
    }
    blocked = dict.fromkeys(disputed, "disputed")
    for issue in issues:
        key, _, reason = issue.partition(": ")
        if key in QUESTIONS and reason in {"conflicting evidence", "model proposal differs from operator attestation"}:
            blocked.setdefault(key, "disputed")
    for key in QUESTIONS:
        if key in invalid:
            blocked.setdefault(key, "invalid_evidence")
    for key, reason in unresolved.items():
        blocked.setdefault(key, reason)
    for key, fact in facts.items():
        if fact["value"] == "unsupported":
            blocked.setdefault(key, "unsupported")

    requests = []
    for key, reason in blocked.items():
        question, evidence, provisions = QUESTIONS[key]
        requests.append({
            "fact_key": key, "reason": reason, "question": question, "why": REASONS[reason],
            "evidence_to_supply": evidence, "provisions": resolve(snapshot, provisions),
        })
    return requests

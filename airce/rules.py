from .contracts import FactKey as F, Outcome as O
from .knowledge import RULES_VERSION, resolve
from .requests import targeted_requests


EXCLUSIONS = {
    "exclusive_defence": "2(3)", "sole_scientific_rd": "2(6)", "pre_market_non_real_world_rd": "2(8)",
}


def classify(dossier, facts, disputed, issues, snapshot):
    trace = []
    unresolved = {}

    def get(key):
        return facts.get(key, {}).get("value")

    def step(rule, finding, *refs):
        trace.append({"rule": rule, "finding": finding, "provisions": list(refs)})

    def require(*keys):
        missing_now = [key for key in keys if get(key) is None]
        for key in missing_now:
            unresolved.setdefault(key, "missing")
        return not missing_now

    def result(outcome, *actions):
        refs = resolve(snapshot, [ref for row in trace for ref in row["provisions"]])
        return {
            "outcome": outcome, "regulatory_version": snapshot["version"], "rule_version": RULES_VERSION,
            "snapshot_sha256": snapshot["sha256"], "citations": refs, "established_facts": facts,
            "disputed_facts": disputed, "missing_facts": sorted(key for key in unresolved if get(key) is None),
            "issues": issues,
            "evidence_requests": (targeted_requests(snapshot, unresolved, facts, disputed, issues)
                                  if outcome == O.INSUFFICIENT_EVIDENCE else []),
            "reported_uncertainties": dossier.uncertainties, "decision_trace": trace,
            "next_actions": list(actions), "application_dates": snapshot["application_dates"],
            "review_status": "AWAITING_EVIDENCE" if outcome == O.INSUFFICIENT_EVIDENCE else "PENDING_REVIEW",
        }

    def abstain(reason):
        return result(O.INSUFFICIENT_EVIDENCE, reason)

    if issues or dossier.uncertainties:
        step("evidence", "Conflicts, invalid evidence or reported uncertainties block a proposal.")
        return abstain("Resolve the evidence issues and submit a revised assessment.")

    step("scope", "Check the AI system definition, territorial nexus and exclusions.", "3(1)", "2(1)")
    if get(F.AI_SYSTEM) is False:
        return result(O.OUT_OF_SCOPE, "Have the reviewer confirm the AI system definition assessment.")
    if not require(F.AI_SYSTEM, F.SCOPE, F.EXCLUSION):
        return abstain("Establish the system definition, Union nexus and applicable exclusions.")
    nexus, exclusion = get(F.SCOPE), get(F.EXCLUSION)
    if "unsupported" in {nexus, exclusion}:
        return abstain("Refer the Article 2 scope question for specialist review.")
    if exclusion in EXCLUSIONS:
        step("scope_exclusion", f"Attested exclusion: {exclusion}.", EXCLUSIONS[exclusion])
        return result(O.OUT_OF_SCOPE, "Confirm the exclusion and its factual boundaries.")
    if nexus == "no_union_nexus":
        return result(O.OUT_OF_SCOPE, "Confirm there is no relevant Union nexus under Article 2(1).")

    # Section B high-risk products have a distinct statutory scope.
    product = get(F.PRODUCT)
    legislation = get(F.LEGISLATION)
    product_refs = snapshot["coverage"]["annex_i"]
    if legislation == "2023/1230" and product is True:
        step("section_b", "Check the limited scope for the product-only Section B pathway.", "2(2)", "6(1)",
             "6(1a)-(1c)", product_refs[legislation])
        if not require(F.CONFORMITY, F.HEALTH_SAFETY_CONFORMITY, F.ANNEX_III):
            return abstain("Confirm the conformity basis and whether the system has any separate Annex III use.")
        if (get(F.CONFORMITY) and get(F.HEALTH_SAFETY_CONFORMITY)
                and get(F.ANNEX_III) == "none"):
            step("section_b_match", "Product-route conditions are met within the limited Section B scope.", "113")
            return result(O.HIGH_RISK, "Review the Section B sectoral route and applicable product-law obligations.")
        return abstain("Refer the Section B conformity or mixed-use question for specialist review.")

    step("article_5", "Screen the implemented prohibitions and require review of the remaining practices.",
         "5", "5(1)(e)", "5(1)(f)")
    if get(F.FACE_SCRAPING) is True:
        step("article_5e", "Attested untargeted facial-image scraping for a recognition database.", "5(1)(e)")
        return result(O.POTENTIALLY_PROHIBITED, "Escalate to legal review before any deployment decision.")
    if get(F.EMOTION_CONTEXT) is True and get(F.EMOTION_EXCEPTION) is False:
        step("article_5f", "Workplace or education emotion inference without a medical or safety purpose.", "5(1)(f)")
        return result(O.POTENTIALLY_PROHIBITED, "Escalate to legal review before any deployment decision.")
    ready = require(F.FACE_SCRAPING, F.EMOTION_CONTEXT, F.OTHER_PROHIBITIONS)
    if get(F.EMOTION_CONTEXT) is True:
        ready = require(F.EMOTION_EXCEPTION) and ready
    if not ready or get(F.OTHER_PROHIBITIONS) is not True:
        if get(F.OTHER_PROHIBITIONS) is False:
            unresolved[F.OTHER_PROHIBITIONS] = "unresolved"
        return abstain("Complete evidence-backed Article 5 screening, including unsupported practices.")

    step("annex_i", "Check product role, listed legislation and mandatory health/safety conformity assessment.",
         "6(1)", "6(1a)-(1c)", "Annex I")
    if not require(F.PRODUCT):
        return abstain("Establish whether the AI is itself a regulated product or a safety component.")
    if product is True:
        if not require(F.LEGISLATION) or legislation == "unsupported":
            return abstain("Verify the applicable product legislation with a specialist.")
        if legislation in product_refs:
            step("product_legislation", f"Attested product legislation: {legislation}.", product_refs[legislation])
            if not require(F.CONFORMITY):
                return abstain("Establish whether third-party conformity assessment is mandatory under that law.")
            if get(F.CONFORMITY) is True:
                if not require(F.HEALTH_SAFETY_CONFORMITY):
                    return abstain("Establish whether the conformity requirement has a health or safety basis.")
                if get(F.HEALTH_SAFETY_CONFORMITY) is True:
                    step("annex_i_match", "Product-route conditions are met.", "6(1)", "113")
                    return result(O.HIGH_RISK, "Confirm the sectoral route and applicable obligations and dates.")

    annex = get(F.ANNEX_III)
    step("annex_iii", "Check the attested use against the Annex III coverage manifest.", "6(2)", "Annex III")
    if not require(F.ANNEX_III) or annex == "unsupported":
        return abstain("Establish the Annex III use or obtain a specialist mapping.")
    if get(F.EMOTION_CONTEXT) is True and annex != "emotion_recognition":
        unresolved[F.ANNEX_III] = "disputed"
        return abstain("Reconcile the emotion-inference finding with the Annex III mapping.")
    if annex in {"none", "financial_fraud_only"}:
        if annex == "financial_fraud_only":
            step("fraud_only", "Attested fraud-only use with no other Annex III match.", "Annex III.5(b)")
        return result(O.NOT_HIGH_RISK, "Confirm the screening for the described use and assess other obligations separately.")

    step("annex_iii_match", f"Attested listed use: {annex}.", snapshot["coverage"]["annex_iii"][annex])
    if annex == "emotion_recognition":
        if not require(F.BIOMETRIC_PERMITTED) or get(F.BIOMETRIC_PERMITTED) is not True:
            if get(F.BIOMETRIC_PERMITTED) is False:
                unresolved[F.BIOMETRIC_PERMITTED] = "unresolved"
            return abstain("Establish whether the biometric use is permitted under relevant Union and national law.")
    step("article_6_3", "Check profiling, harm, influence and the statutory task conditions.", "6(3)", "3(52)")
    if get(F.PROFILING) is True:
        step("profiling_override", "Annex III profiling prevents the exception.", "6(3)", "113")
        return result(O.HIGH_RISK, "Review high-risk obligations and applicable timing.")
    if get(F.SIGNIFICANT_HARM) is True or get(F.MATERIAL_INFLUENCE) is True or get(F.EXCEPTION) == "none":
        step("exception_unavailable", "A statutory prerequisite for the exception fails.", "6(3)", "113")
        return result(O.HIGH_RISK, "Review high-risk obligations and applicable timing.")
    if not require(F.PROFILING, F.SIGNIFICANT_HARM, F.MATERIAL_INFLUENCE, F.EXCEPTION):
        return abstain("Establish the applicable Article 6(3) conditions and whether the system profiles people.")
    if get(F.EXCEPTION) == "pattern_check":
        if not require(F.PROPER_REVIEW):
            return abstain("Establish the operational safeguards for proper human review.")
        if get(F.PROPER_REVIEW) is False:
            step("pattern_review_failed", "The Article 6(3)(c) human-review condition is unmet.", "6(3)", "113")
            return result(O.HIGH_RISK, "Review the failed human-review condition and applicable obligations.")
    step("exception_candidate", f"Attested qualifying condition: {get(F.EXCEPTION)}.", "6(3)", "6(4)", "49(2)", "113")
    return result(O.ARTICLE_6_EXCEPTION_CANDIDATE,
                  "Have the provider verify, document and register its assessment as required before market placement or use.",
                  "Retain the assessment for competent authority requests.")

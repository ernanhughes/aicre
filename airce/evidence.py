import hashlib
import json
from collections import defaultdict

from .contracts import FactKey as F


ENUMS = {
    F.SCOPE: {"eu_market", "eu_deployer", "third_country_union_output", "no_union_nexus", "unsupported"},
    F.EXCLUSION: {"none", "exclusive_defence", "sole_scientific_rd", "pre_market_non_real_world_rd", "unsupported"},
    F.LEGISLATION: {"2014/53/EU", "2017/745", "2017/746", "2023/1230", "none", "unsupported"},
    F.ANNEX_III: {
        "none", "unsupported", "emotion_recognition", "education_admission", "recruitment",
        "worker_management", "personal_credit", "financial_fraud_only",
    },
    F.EXCEPTION: {"narrow_procedural", "improve_completed_human_activity", "pattern_check", "preparatory", "none"},
}


def valid_value(key, value):
    if value is None:
        return True
    if key in ENUMS:
        return isinstance(value, str) and value in ENUMS[key]
    return type(value) is bool


def evidence_source(dossier, evidence_id, quote):
    if evidence_id == "description":
        name, text = "Use-case description", dossier.description or ""
    else:
        source = next(item for item in dossier.evidence if item.id == evidence_id)
        name, text = source.source, source.text
    start = text.index(quote)
    return {"source": name, "source_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
            "start": start, "end": start + len(quote)}


def validate_evidence(dossier, claims):
    sources = {}
    duplicates = set()
    for evidence in dossier.evidence:
        if evidence.id in sources:
            duplicates.add(evidence.id)
        sources[evidence.id] = evidence.text
    # Reserved description source has well-defined provenance.
    if "description" in sources:
        duplicates.add("description")
    sources["description"] = dossier.description or ""

    grouped = defaultdict(list)
    issues = [f"Duplicate or reserved evidence identifier: {key}" for key in sorted(duplicates)]
    for claim, origin, *verification in claims:
        source = sources.get(claim.evidence_id, "")
        if (claim.evidence_id in duplicates or claim.quote not in source
                or not valid_value(claim.key, claim.value)):
            issues.append(f"{claim.key}: invalid value or unsupported evidence excerpt")
            continue
        if claim.value is not None:
            provenance = {
                "value": claim.value, "evidence_id": claim.evidence_id, "quote": claim.quote, "origin": origin,
            }
            if verification:
                provenance.update(verification[0])
            grouped[claim.key].append(provenance)
    established = {}
    disputed = {}
    for key, items in grouped.items():
        values = {json.dumps(item["value"]) for item in items}
        if len(values) > 1:
            disputed[key] = items
            issues.append(f"{key}: conflicting evidence")
        else:
            established[key] = {"value": items[0]["value"], "provenance": items}
    return established, disputed, issues

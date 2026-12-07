import asyncio
from time import perf_counter
from typing import Protocol

import httpx
from pydantic import ValidationError

from .contracts import Claim, FactKey as F
from .evidence import evidence_source, validate_evidence
from .knowledge import KnowledgeError, RULES_VERSION, VERSION
from .model_records import ProviderBlocked, RunSpend, digest
from .providers import Call, ChatCompletionsProvider, Extraction, InvalidModelResponse, PROMPT_VERSION
from .providers import OpenAIProvider as OpenAIProvider
from .requests import targeted_requests
from .rules import classify


FIXTURE_TEXT = (
    "Our EU-based employer uses AI to rank job applicants in recruitment. "
    "Ranking materially influences interview selection. It is not a product safety component or product. "
    "Article 2 exclusions and Article 5 practices were screened and found inapplicable."
)
FIXTURE_CLAIMS = [
    (F.AI_SYSTEM, True, "uses AI to rank job applicants"),
    (F.SCOPE, "eu_deployer", "Our EU-based employer"),
    (F.EXCLUSION, "none", "Article 2 exclusions and Article 5 practices were screened and found inapplicable."),
    (F.FACE_SCRAPING, False, "Article 2 exclusions and Article 5 practices were screened and found inapplicable."),
    (F.EMOTION_CONTEXT, False, "Article 2 exclusions and Article 5 practices were screened and found inapplicable."),
    (F.OTHER_PROHIBITIONS, True, "Article 2 exclusions and Article 5 practices were screened and found inapplicable."),
    (F.PRODUCT, False, "It is not a product safety component or product."),
    (F.ANNEX_III, "recruitment", "rank job applicants in recruitment"),
    (F.MATERIAL_INFLUENCE, True, "Ranking materially influences interview selection."),
]


class Provider(Protocol):
    version: str
    synthetic: bool

    async def extract(self, description: str, evidence: list[dict]) -> Call: ...


class FixtureProvider:
    version = "fixture/1.0"
    synthetic = True
    prompt_version = "airce-extraction/1.0"

    async def extract(self, description, evidence):
        claims = []
        if description == FIXTURE_TEXT:
            claims = [Claim(key=key, value=value, evidence_id="description", quote=quote)
                      for key, value, quote in FIXTURE_CLAIMS]
        return Call(Extraction(claims=claims), input_tokens=0, output_tokens=0, cost_usd=0.0)

    async def probe(self):
        return {"status": "offline_ready", "network": False}


def locate(dossier, provenance):
    return [
        item | evidence_source(dossier, item["evidence_id"], item["quote"])
        for item in provenance
    ]


async def run_extraction(dossier, provider):
    attempts = []
    call = None
    spend = RunSpend()
    evidence = [item.model_dump(mode="json") for item in dossier.evidence]
    for number in range(1, getattr(provider, "max_attempts", 2) + 1):
        started = perf_counter()
        error_code = None
        blocked = False
        blocked_before_dispatch = False
        invalid_response = None
        try:
            if isinstance(provider, ChatCompletionsProvider):
                task = provider.extract_attempt(dossier.description, evidence, spend,
                                                dossier.model_data_policy == "sanitized_external")
            else:
                task = provider.extract(dossier.description, evidence)
            call = await asyncio.wait_for(task, timeout=getattr(provider, "timeout", 8))
            Extraction.model_validate(call.extraction)
        except ProviderBlocked as error:
            call = None
            error_code = error.code
            blocked = True
            blocked_before_dispatch = True
        except InvalidModelResponse as error:
            call = None
            error_code = error.code
            invalid_response = error
            blocked = error.blocked
        except (TimeoutError, httpx.HTTPError, ValidationError, ValueError, KeyError, TypeError, IndexError,
                AttributeError, OSError) as error:
            call = None
            error_code = type(error).__name__
        observation = call or invalid_response
        attempts.append({
            "attempt": number, "error": error_code, "latency_ms": round((perf_counter() - started) * 1000, 3),
            "blocked_before_dispatch": blocked_before_dispatch,
            "input_tokens": observation.input_tokens if observation else None,
            "output_tokens": observation.output_tokens if observation else None,
            "cost_usd": observation.cost_usd if observation else None,
            "request_sha256": observation.request_hash if observation else None,
            "response_origin": observation.response_origin if observation else None,
            "provider_reported_charge_usd": (
                observation.provider_reported_charge_usd if observation else None
            ),
            "provider_reported_list_cost_usd": (
                observation.provider_reported_list_cost_usd if observation else None
            ),
            "provider_reported_allowance_usd": (
                observation.provider_reported_allowance_usd if observation else None
            ),
            "provider_billing_source": observation.provider_billing_source if observation else None,
        })
        if invalid_response and invalid_response.diagnostic:
            attempts[-1]["provider_diagnostic"] = invalid_response.diagnostic
        if call is not None or blocked:
            break
    return call, attempts


async def assess(dossier, knowledge, provider, *, verified=None, bind_proposals=False):
    started = perf_counter()
    attempts = []
    errors = []
    suggestions = []
    invalid = []
    declaration_issues = []
    model_uncertainties = []
    call = None
    claims = [(claim, "operator_attestation") for claim in dossier.claims]
    if verified is not None:
        for record in verified:
            for origin in record["provenance"]:
                claim_fields = {"key": record["key"], "value": record["value"],
                                "evidence_id": origin["evidence_id"], "quote": origin["quote"]}
                claims.append((Claim.model_validate(claim_fields), "model_proposal_accepted", {
                    "proposal_id": record["id"], "accepted_by": record["accepted_by"],
                    "assessment_id": record["source_assessment_id"],
                    "source_sha256": origin["source_sha256"], "start": origin["start"], "end": origin["end"],
                }))
    elif dossier.description:
        call, attempts = await run_extraction(dossier, provider)
        errors.extend(item["error"] for item in attempts if item["error"])
        if call:
            extraction = call.extraction
            model_uncertainties = extraction.uncertainties
            if provider.synthetic:
                claims.extend((claim, "synthetic_fixture") for claim in extraction.claims)
            else:
                proposed, conflicting, proposal_issues = validate_evidence(
                    dossier, [(claim, "model_proposal") for claim in extraction.claims]
                )
                suggestions = [
                    {"key": key, "value": fact["value"], "provenance": locate(dossier, fact["provenance"])}
                    for key, fact in proposed.items()
                ]
                invalid.extend(call.invalid)
                for issue in proposal_issues:
                    key = issue.partition(":")[0]
                    if "unsupported evidence excerpt" in issue:
                        errors.append("model_evidence_invalid")
                        invalid.append({"key": key, "reason": "invalid_source_or_value"})
                        declaration_issues.append(issue)
                    elif key in conflicting:
                        errors.append("model_proposal_conflict")
                        invalid.append({"key": key, "reason": "conflicting_model_proposals"})
                        declaration_issues.append(issue)
                    else:
                        invalid.append({"key": None, "reason": "ambiguous_source_identifier"})

    facts, disputed, issues = validate_evidence(dossier, claims)
    for suggestion in suggestions:
        key = suggestion["key"]
        if key in facts and facts[key]["value"] != suggestion["value"]:
            issues.append(f"{key}: model proposal differs from operator attestation")
            errors.append("model_operator_disagreement")
    if attempts and call is None and not facts:
        issues.append("Fact extraction unavailable")
    pending = bool(bind_proposals and suggestions)
    if pending:
        issues.append("Analyst verification of source-bound facts is required")
    mode = ("verified_facts" if verified is not None else "structured_only")
    if attempts:
        mode = getattr(provider, "mode", "fixture" if provider.synthetic else "live")
    totals = {}
    executed = [item for item in attempts if not item["blocked_before_dispatch"]]
    for key in ("input_tokens", "output_tokens", "cost_usd"):
        observed = [item[key] for item in executed if item[key] is not None]
        complete_cost = key != "cost_usd" or len(observed) == len(executed)
        totals[key] = (sum(observed) if observed and complete_cost else None) if attempts else 0

    def reported_total(key, origin):
        matching = [item for item in executed if item["response_origin"] == origin]
        if not matching or any(item[key] is None for item in matching):
            return None
        return sum(item[key] for item in matching)

    http_billing_sources = {
        item["provider_billing_source"] for item in executed
        if item["response_origin"] == "http" and item["provider_billing_source"] is not None
    }
    latest_request = next((item["request_sha256"] for item in reversed(executed) if item["request_sha256"]), None)
    runtime = {
        "input_sha256": digest(dossier.model_dump(mode="json")),
        "provider_version": provider.version if attempts else None,
        "resolved_model": call.resolved_model if call else None,
        "provider_mode": mode, "prompt_version": getattr(provider, "prompt_version", PROMPT_VERSION) if attempts else None,
        "attempts": len(attempts), "retries": max(len(attempts) - 1, 0), "errors": errors,
        **totals,
        "billing_mode": getattr(provider, "billing_mode", None) if attempts else None,
        "cost_basis": (
            "subscription_usage_value" if getattr(provider, "billing_mode", None) == "subscription"
            else "configured_token_tariff" if isinstance(provider, ChatCompletionsProvider)
            else "offline"
        ) if totals["cost_usd"] is not None else "unknown",
        "provider_reported_charge_usd": reported_total("provider_reported_charge_usd", "http"),
        "recorded_provider_reported_charge_usd": reported_total("provider_reported_charge_usd", "recorded_http"),
        "provider_reported_list_cost_usd": reported_total("provider_reported_list_cost_usd", "http"),
        "provider_reported_allowance_usd": reported_total("provider_reported_allowance_usd", "http"),
        "provider_billing_source": next(iter(http_billing_sources)) if len(http_billing_sources) == 1 else None,
        "billing_evidence": (
            "provider_reported"
            if any(any(item[field] is not None for field in (
                "provider_reported_charge_usd",
                "provider_reported_list_cost_usd",
                "provider_reported_allowance_usd",
            )) for item in executed)
            else "not_available"
        ),
        "incremental_api_charge_usd": None,
        "attempt_details": attempts, "request_sha256": latest_request,
        "response_origin": call.response_origin if call else None,
        "recorded_cost_usd": call.reference_cost_usd if call else None,
        "recorded_provider": call.recorded_provider if call else None,
        "recorded_input_tokens": call.recorded_input_tokens if call else None,
        "recorded_output_tokens": call.recorded_output_tokens if call else None,
    }
    try:
        snapshot = knowledge.load()
        result = classify(dossier, facts, disputed, issues, snapshot)
        if declaration_issues:
            result["model_evidence_requests"] = targeted_requests(snapshot, {}, {}, {}, declaration_issues)
    except KnowledgeError as error:
        errors.append(type(error).__name__)
        result = {
            "outcome": "INSUFFICIENT_EVIDENCE", "regulatory_version": VERSION, "rule_version": RULES_VERSION,
            "snapshot_sha256": None, "citations": [], "established_facts": facts,
            "disputed_facts": disputed, "missing_facts": [], "issues": [*issues, "Regulatory snapshot unavailable or invalid"],
            "reported_uncertainties": dossier.uncertainties, "application_dates": None, "evidence_requests": [],
            "decision_trace": [{"rule": "knowledge", "finding": "Regulatory validation failed.", "provisions": []}],
            "next_actions": ["Restore the approved snapshot and reassess."], "review_status": "AWAITING_EVIDENCE",
        }
        pending = False
    if pending:
        result["review_status"] = "PENDING_FACT_VERIFICATION"
        result["classification_deferred"] = True
        result["next_actions"] = ["Have an authorised analyst accept or reject each source-bound proposal."]
    result["model_suggestions"] = suggestions
    result["model_uncertainties"] = model_uncertainties
    result["invalid_model_proposals"] = invalid
    result["execution"] = {**runtime, "latency_ms": round((perf_counter() - started) * 1000, 3)}
    return result

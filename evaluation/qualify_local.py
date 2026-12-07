"""Run the six R01B development cases through AIRCE and the local Ollama HTTP API."""

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

import httpx
from fastapi.testclient import TestClient

from airce.api import create_app
from airce.model_records import CassetteStore
from airce.providers import ChatCompletionsProvider, SOURCE_BOUND_PROMPT_VERSION
from evaluation.demo_workflow import ROLES


CORPUS = Path(__file__).with_name("r01b") / "development.json"
OLLAMA = "http://127.0.0.1:11434"
EDITOR, ANALYST, REVIEWER = ({"Authorization": f"Bearer {token}"} for token in ROLES)
MODEL_CRITICAL = {"annex_iii_use", "material_influence"}

# These quotations are reviewed synthetic demonstration inputs. Supply only those
# the first rule evaluation requests. Never send these reference labels to the model.
CHECKLIST = {
    "scope": ("eu_deployer", "The deployer is the company's French subsidiary, established in France."),
    "exclusion": ("none", "The workflow was screened for scope exclusions and none applies."),
    "untargeted_facial_image_scraping_for_recognition_database": (
        False, "It never uses facial-image scraping to build a face-recognition database.",
    ),
    "workplace_or_education_emotion_inference": (False, "It never infers emotions in workplaces or schools."),
    "other_prohibitions_screened_absent": (
        True, "The review screened the remaining prohibited practices and found that none applies.",
    ),
    "ai_is_product_or_safety_component": (False, "The software is neither a regulated product nor a product safety component."),
}
QUOTE_CUES = {
    "ai_system": ("learned text model", "estimates"),
    "scope": ("french", "france"),
    "exclusion": ("none applies",),
    "untargeted_facial_image_scraping_for_recognition_database": ("never", "scraping"),
    "workplace_or_education_emotion_inference": ("never", "emotions"),
    "other_prohibitions_screened_absent": ("screened", "none applies"),
    "ai_is_product_or_safety_component": ("neither", "product"),
    "annex_iii_use": ("hiring", "applicant", "recruiter", "interview"),
    "material_influence": ("decide", "invite", "ranking"),
}


def prepare_model(model, preload_timeout):
    lookup = httpx.Client(timeout=6, trust_env=False)
    with lookup:
        available = lookup.get(f"{OLLAMA}/v1/models")
        available.raise_for_status()
        ids = {option["id"] for option in available.json()["data"]}
        if model not in ids or "cloud" in model.lower():
            raise ValueError("Select an already-installed local model")
        details = lookup.post(f"{OLLAMA}/api/show", json={"model": model})
        details.raise_for_status()
    started = perf_counter()
    with httpx.Client(timeout=preload_timeout, trust_env=False) as local:
        loaded = local.post(f"{OLLAMA}/api/generate", json={"model": model, "prompt": "", "keep_alive": "10m"})
        loaded.raise_for_status()
        state = local.get(f"{OLLAMA}/api/ps")
        state.raise_for_status()
    found = next((entry for entry in state.json()["models"] if entry["name"] == model), {})
    return {
        "elapsed_ms": round((perf_counter() - started) * 1000, 3),
        "server_load_duration_ns": loaded.json().get("load_duration"),
        "resident_size_bytes": found.get("size"),
        "resident_vram_bytes": found.get("size_vram"),
        "context_length": found.get("context_length"),
        "model_details": details.json().get("details", {}),
    }


def call(client, method, url, headers, body=None):
    response = client.request(method, url, headers=headers, json=body)
    response.raise_for_status()
    return response.json()


def draft(client, case_id, dossier, previous=None):
    return call(client, "POST", f"/use-cases/{case_id}/assessments", EDITOR,
                {"dossier": dossier, "previous_assessment_id": previous})


def run(client, assessment_id):
    return call(client, "POST", f"/assessments/{assessment_id}/run", EDITOR)


def compare(case, assessed):
    expected = case["development_expectations"]
    proposed = assessed["result"]["model_suggestions"]
    by_key = {item["key"]: item["value"] for item in proposed}
    return {
        "id": case["id"], "assessment": assessed,
        "decisive_value_matches": sorted(key for key, value in expected["facts"].items()
                                         if key in by_key and by_key[key] == value),
        "expected_facts_missed": sorted(set(expected["facts"]) - set(by_key)),
        "different_decisive_values": sorted(key for key, value in expected["facts"].items()
                                            if key in by_key and by_key[key] != value),
        "unresolved_facts_proposed": sorted(set(expected["unresolved"]) & set(by_key)),
    }


def demonstration_acceptance(proposal, expected):
    key = proposal["key"]
    if key not in expected or proposal["value"] != expected[key]:
        return False
    cues = QUOTE_CUES[key]
    return any(sum(cue in entry["quote"].casefold() for cue in cues) >= min(2, len(cues))
               for entry in proposal["provenance"])


def verify(client, assessment, expected):
    root = f"/assessments/{assessment['id']}"
    proposals = call(client, "GET", f"{root}/proposals", ANALYST)
    accepted = []
    for proposal in proposals:
        use = demonstration_acceptance(proposal, expected)
        decision = "accept" if use else "reject"
        rationale = (
            "Scripted analyst demonstration: quote matches the reviewed synthetic evidence."
            if use else "Scripted analyst demonstration: proposition or excerpt does not meet the demonstration checklist."
        )
        call(client, "POST", f"{root}/proposals/{proposal['id']}/{decision}", ANALYST, {"rationale": rationale})
        if use:
            accepted.append(proposal["key"])
    child = call(client, "POST", f"{root}/fact-verification/complete", ANALYST)
    return run(client, child["id"]), accepted


def demonstration(client, case, initial):
    expected = case["development_expectations"]["facts"]
    if initial["state"] != "PENDING_FACT_VERIFICATION":
        return {"status": "blocked_no_grounded_proposals", "initial_id": initial["id"]}

    determined, accepted = verify(client, initial, expected)
    stages = [{"extraction": initial, "accepted_keys": accepted, "determination": determined}]
    dossier = case["dossier"] | {"model_data_policy": "sanitized_external"}
    supplied = {}
    while determined["state"] == "AWAITING_EVIDENCE":
        # A skipped checklist key is introduced only when the rule engine explicitly requests it.
        present = determined["result"]["established_facts"]
        needed = {entry["fact_key"] for entry in determined["result"]["evidence_requests"]}
        extra = (needed & CHECKLIST.keys()) - supplied.keys() - present.keys()
        if not extra:
            break
        for key in sorted(extra):
            value, quote = CHECKLIST[key]
            supplied[key] = {"key": key, "value": value, "quote": quote, "evidence_id": "review"}
        revision = draft(client, initial["use_case_id"], dossier | {"claims": list(supplied.values())}, determined["id"])
        extracted = run(client, revision["id"])
        if extracted["state"] != "PENDING_FACT_VERIFICATION":
            stages.append({"extraction": extracted})
            return {"status": "blocked_revision_extraction", "stages": stages}
        determined, accepted = verify(client, extracted, expected)
        stages.append({"extraction": extracted, "accepted_keys": accepted, "determination": determined})

    facts = determined["result"]["established_facts"]
    actual_model_facts = {key for key, fact in facts.items()
                          if any(item["origin"] == "model_proposal_accepted" for item in fact["provenance"])}
    result = {
        "status": "awaiting_evidence_or_model_confirmation", "stages": stages,
        "scripted_role_actions": True, "live_model_fact_keys_used": sorted(actual_model_facts),
        "operator_attestation_keys": sorted(supplied),
    }
    if (determined["state"] != "PENDING_REVIEW" or determined["result"]["outcome"] != "HIGH_RISK"
            or not MODEL_CRITICAL <= actual_model_facts):
        return result
    endpoint = f"/assessments/{determined['id']}"
    approval = call(client, "POST", f"{endpoint}/reviews", REVIEWER, {
        "decision": "APPROVED", "rationale": "Scripted reviewer demonstration for a synthetic recruitment dossier.",
    })
    result.update({
        "status": "completed", "approval": approval, "decision_replay": call(client, "POST", f"{endpoint}/replay", REVIEWER),
        "audit_verified": call(client, "GET", "/audit/verify", REVIEWER)["valid"],
        "history": call(client, "GET", f"/use-cases/{initial['use_case_id']}/history", REVIEWER),
    })
    return result


def write_report(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def run_suite(provider, cases, report, output, demonstrate):
    with TemporaryDirectory() as temp:
        with TestClient(create_app(Path(temp) / "r01b.sqlite3", identities=ROLES, provider=provider)) as client:
            recruitment = None
            for case in cases:
                case_id = call(client, "POST", "/use-cases", EDITOR, {"name": case["id"]})["id"]
                revision = draft(client, case_id, case["dossier"] | {"model_data_policy": "sanitized_external"})
                initial = run(client, revision["id"])
                comparison = compare(case, initial)
                report["case_results"].append(comparison)
                print(case["id"], initial["state"], comparison["decisive_value_matches"],
                      initial["result"]["execution"]["latency_ms"], flush=True)
                write_report(output, report)
                if case["id"] == "employer-recruitment":
                    recruitment = case, initial
            if demonstrate and recruitment:
                report["demonstration"] = demonstration(client, *recruitment)
                print("Demonstration", report["demonstration"]["status"], flush=True)
    write_report(output, report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default="qwen3.5:latest")
    parser.add_argument("--base-url", default=f"{OLLAMA}/v1")
    parser.add_argument("--timeout", type=float, default=85)
    parser.add_argument("--preload-timeout", type=float, default=130)
    parser.add_argument("--output-tokens", type=int, default=1100)
    parser.add_argument("--format", default="json_schema", choices=["json_object", "json_schema"])
    parser.add_argument("--case", action="append", help="Run selected development cases instead of all six")
    parser.add_argument("--demonstrate", action="store_true")
    parser.add_argument("--skip-preload", action="store_true", help="Use a warmed local model")
    parser.add_argument("--no-reasoning-option", action="store_true",
                        help="Omit the reasoning option for an inference server that does not implement it")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    raw = CORPUS.read_bytes()
    cases = json.loads(raw)["cases"]
    if args.case:
        cases = [case for case in cases if case["id"] in args.case]
        if len(cases) != len(set(args.case)):
            parser.error("Unknown case")
    if args.base_url != f"{OLLAMA}/v1" and not args.skip_preload:
        parser.error("Use --skip-preload to run against an already prepared alternative loopback server")
    runtime = "ollama" if args.base_url == f"{OLLAMA}/v1" else "loopback"
    reasoning = None if args.no_reasoning_option else "none"
    provider = ChatCompletionsProvider(
        args.base_url, None, args.model, local=True, provider_name=runtime,
        prompt_version=SOURCE_BOUND_PROMPT_VERSION, timeout=args.timeout, output_field="max_tokens",
        response_format=args.format, output_limit=args.output_tokens, retries=0,
        reasoning_effort=reasoning, temperature=0,
        cassette=CassetteStore(args.output.parent / "cassettes"),
    )
    report = {
        "scope": "Development-only extraction and scripted API workflow; no held-out or external inputs",
        "started_utc": datetime.now(timezone.utc).isoformat(),
        "development_corpus_sha256": hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest(),
        "model": args.model, "provider": runtime, "configuration": {
            "prompt_version": SOURCE_BOUND_PROMPT_VERSION, "output_tokens": args.output_tokens,
            "reasoning_effort": reasoning, "temperature": 0, "response_format": args.format,
            "inference_timeout_seconds": args.timeout, "preload_timeout_seconds": args.preload_timeout,
            "retries": 0,
        },
        "preload": None,
        "case_results": [], "demonstration": None, "paid_model_calls": 0,
        "infrastructure_cost_usd": None,
    }
    if not args.skip_preload:
        started = perf_counter()
        try:
            report["preload"] = prepare_model(args.model, args.preload_timeout)
        except (httpx.HTTPError, ValueError) as error:
            report["preload"] = {"error": type(error).__name__, "elapsed_ms": round((perf_counter() - started) * 1000, 3)}
            write_report(args.output, report)
            print("Model preparation failed", report["preload"], flush=True)
            return 2
    run_suite(provider, cases, report, args.output, args.demonstrate)


if __name__ == "__main__":
    raise SystemExit(main())

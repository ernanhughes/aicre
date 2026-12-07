"""Run R01B's synthetic development corpus on a bounded OpenCode Go route."""

import argparse
import hashlib
import json
import os
import sqlite3
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from tempfile import gettempdir

import httpx

from airce.model_records import BudgetLedger, CassetteStore, nanos
from airce.providers import ChatCompletionsProvider, SOURCE_BOUND_PROMPT_VERSION
from evaluation.qualify_local import CORPUS, run_suite, write_report


FREE_MODEL = "subq-savant-1.4-free"
PREFERRED_MODEL = "muse-spark-1.3-contributor"
CATALOG = "https://opencode.ai/inference/go/v1/models"
BASE = "https://opencode.ai/inference/go/openai/v1"


def check_model(model, budget):
    with httpx.Client(timeout=10, trust_env=False, follow_redirects=False) as client:
        response = client.get(CATALOG)
        response.raise_for_status()
        row = next(item for item in response.json()["data"] if item.get("id") == model)
    tariff = row["cost"]["text"]
    values = (tariff["input"]["price"], tariff["output"]["price"], *tariff["input"].get("cache", {}).values())
    if any(not isinstance(value, (int, float)) or not 0 <= value <= 1 for value in values):
        raise ValueError("Published tariff is outside the experiment boundary")
    if any(values) and (budget == 0 or model == FREE_MODEL):
        raise ValueError("No approval for a nonzero tariff on this route")
    if "text" not in row["modalities"]["input"] or "text" not in row["modalities"]["output"]:
        raise ValueError("Selected model does not advertise text input and output")
    return {"checked_utc": datetime.now(timezone.utc).isoformat(), "catalog": CATALOG,
            "model": model, "text_tariff": tariff}


def ledger_position(path):
    with sqlite3.connect(path) as db:
        return db.execute(
            "SELECT count(*), coalesce(sum(coalesce(actual, reserved)),0) FROM model_budget"
        ).fetchone()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", action="append")
    parser.add_argument("--demonstrate", action="store_true")
    parser.add_argument("--format", choices=["json_object", "json_schema"], default="json_schema")
    parser.add_argument("--output-tokens", type=int, default=4000)
    parser.add_argument("--model", default=FREE_MODEL, choices=[FREE_MODEL, PREFERRED_MODEL])
    parser.add_argument("--protocol", choices=["chat", "responses"], default="chat")
    parser.add_argument("--max-spend-usd", type=Decimal, default=Decimal(0))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if not args.max_spend_usd.is_finite() or not 0 <= args.max_spend_usd <= 5:
        parser.error("Use a budget between zero and the owner-authorised USD 5 ceiling")
    key = os.environ.get("OPENCODE_API_KEY")
    if not key:
        parser.error("Configure a valid OpenCode Go credential in OPENCODE_API_KEY")
    raw = CORPUS.read_bytes()
    cases = json.loads(raw)["cases"]
    if args.case:
        cases = [case for case in cases if case["id"] in args.case]
        if len(cases) != len(set(args.case)):
            parser.error("Unknown case")
    temperature = 0 if args.protocol == "chat" else None
    report = {
        "scope": "Development-only extraction and scripted API workflow; no held-out or external inputs",
        "started_utc": datetime.now(timezone.utc).isoformat(),
        "development_corpus_sha256": hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest(),
        "model": args.model, "provider": "opencode-go", "configuration": {
            "prompt_version": SOURCE_BOUND_PROMPT_VERSION, "output_tokens": args.output_tokens,
            "submitted_temperature": temperature,
            "response_format": args.format, "api_protocol": args.protocol,
            "inference_timeout_seconds": 85, "retries": 0, "aggregate_cap_usd": float(args.max_spend_usd),
        },
        "case_results": [], "demonstration": None, "metered_provider_requests": None,
        "billed_cost_usd": None, "infrastructure_cost_usd": None,
    }
    try:
        report["preflight"] = check_model(args.model, args.max_spend_usd)
    except (httpx.HTTPError, StopIteration, KeyError, TypeError, ValueError) as error:
        report["preflight"] = {"status": "blocked_before_dispatch", "error": type(error).__name__}
        write_report(args.output, report)
        return 2
    tariff = report["preflight"]["text_tariff"]
    database = Path(gettempdir()) / "airce-r01b-opencode-go-budget.sqlite3"
    ledger = BudgetLedger(database, nanos(args.max_spend_usd))
    before_attempts, before_cost = ledger_position(database)
    provider = ChatCompletionsProvider(
        BASE, key, args.model, local=False, provider_name="opencode-go", paid_authorized=True,
        billing_mode="subscription", prompt_version=SOURCE_BOUND_PROMPT_VERSION, timeout=85,
        output_field="max_tokens", response_format=args.format, output_limit=args.output_tokens, retries=0,
        temperature=temperature, price_in=Decimal(str(tariff["input"]["price"])),
        price_out=Decimal(str(tariff["output"]["price"])),
        run_budget=nanos(min(args.max_spend_usd, Decimal("0.02"))), ledger=ledger,
        cassette=CassetteStore(args.output.parent / "cassettes"), api_protocol=args.protocol,
    )
    try:
        run_suite(provider, cases, report, args.output, args.demonstrate)
    finally:
        after_attempts, after_cost = ledger_position(database)
        report["provider_requests"] = after_attempts - before_attempts
        report["metered_provider_requests"] = report["provider_requests"] if args.max_spend_usd else 0
        report["local_budget_debit_usd"] = round((after_cost - before_cost) / 1e9, 9)
        report["cumulative_budget_debit_usd"] = round(after_cost / 1e9, 9)
        write_report(args.output, report)
    if args.demonstrate:
        return int(not report["demonstration"] or report["demonstration"]["status"] != "completed")


if __name__ == "__main__":
    raise SystemExit(main())

"""Bounded offline load probe for the deterministic AIRCE API path.

Uses an isolated temporary SQLite database and the fixture provider only.
No model traffic, no paid calls, no persistent state changes.
"""

import argparse
import json
import platform
import statistics
import sqlite3
import time
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi.testclient import TestClient

from airce.api import Actor, create_app
from airce.extraction import FIXTURE_TEXT


EDITOR_TOKEN = "load_editor_" + "e" * 36
REVIEWER_TOKEN = "load_reviewer_" + "r" * 36
IDENTITIES = {
    EDITOR_TOKEN: Actor("load-editor", "editor"),
    REVIEWER_TOKEN: Actor("load-reviewer", "reviewer"),
}
EDITOR = {"Authorization": f"Bearer {EDITOR_TOKEN}"}
REVIEWER = {"Authorization": f"Bearer {REVIEWER_TOKEN}"}


def percentile(values, percent):
    if not values:
        return None
    ordered = sorted(values)
    index = max(0, min(len(ordered) - 1, int(__import__("math").ceil(len(ordered) * percent / 100) - 1)))
    return ordered[index]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assessments", type=int, default=20, help="Draft+run cycles, 1-100")
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()
    count = max(1, min(100, args.assessments))

    with TemporaryDirectory(prefix="airce-load-") as temp:
        db = Path(temp) / "load.sqlite3"
        started = time.perf_counter()
        with TestClient(create_app(db, identities=IDENTITIES)) as client:
            run_latencies = []
            errors = 0
            first_error = None
            for index in range(count):
                draft_started = time.perf_counter()
                case = client.post("/use-cases", headers=EDITOR, json={"name": f"Load probe {index + 1}"})
                if case.status_code != 201:
                    errors += 1
                    first_error = first_error or f"use-case {case.status_code}: {case.text[:300]}"
                    continue
                draft = client.post(
                    f"/use-cases/{case.json()['id']}/assessments",
                    headers=EDITOR,
                    json={"dossier": {"description": FIXTURE_TEXT}},
                )
                if draft.status_code != 201:
                    errors += 1
                    first_error = first_error or f"draft {draft.status_code}: {draft.text[:300]}"
                    continue
                run = client.post(f"/assessments/{draft.json()['id']}/run", headers=EDITOR)
                run_latencies.append((time.perf_counter() - draft_started) * 1000)
                if run.status_code != 200:
                    errors += 1
                    first_error = first_error or f"run {run.status_code}: {run.text[:500]}"
            metrics = client.get("/metrics", headers=REVIEWER)
            audit = client.get("/audit/verify", headers=REVIEWER)
        total_s = time.perf_counter() - started
        report = {
            "schema_version": "airce.load-test/1",
            "scope": "Offline deterministic API path only; fixture provider, no model traffic, no paid calls.",
            "workload": {
                "assessments": count,
                "operations_per_assessment": ["create draft", "run deterministic assessment"],
                "concurrency": 1,
                "database": f"temporary SQLite ({sqlite3.sqlite_version})",
            },
            "environment": {
                "python": platform.python_version(),
                "platform": platform.platform(),
            },
            "results": {
                "completed": len(run_latencies),
                "errors": errors,
                "draft_run_p50_ms": statistics.median(run_latencies) if run_latencies else None,
                "draft_run_p95_ms": percentile(run_latencies, 95),
                "draft_run_max_ms": max(run_latencies) if run_latencies else None,
                "total_wall_s": total_s,
            },
            "server_checks": {
                "metrics_status": metrics.status_code,
                "audit_status": audit.status_code,
                "audit_valid": audit.json().get("valid") if audit.status_code == 200 else None,
            },
            "first_error": first_error,
            "limitations": [
                "Local synthetic throughput only; do not extrapolate to production capacity.",
                "Excludes live-model latency, provider retries and external network behavior.",
            ],
        }
    text = json.dumps(report, indent=2) + "\n"
    if args.output:
        args.output.write_text(text, encoding="utf-8")
    print(text)
    return 0 if errors == 0 and report["results"]["completed"] == count else 1


if __name__ == "__main__":
    raise SystemExit(main())

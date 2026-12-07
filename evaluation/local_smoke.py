import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi.testclient import TestClient

from airce.api import create_app
from airce.model_records import CassetteStore
from airce.providers import ChatCompletionsProvider
from evaluation.demo_workflow import ROLES


DESCRIPTION = (
    "At our Lyon office, recruiters send CVs to a service that predicts how well each person fits a vacancy. "
    "It puts the applicants in order. The hiring lead normally works down that list when deciding whom to interview."
)


def main():
    parser = argparse.ArgumentParser(description="One non-metered, synthetic AIRCE extraction smoke on a loopback model.")
    parser.add_argument("--model", required=True)
    parser.add_argument("--base-url", default="http://127.0.0.1:11434/v1")
    parser.add_argument("--timeout", type=float, default=60)
    parser.add_argument("--output-tokens", type=int, default=700)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--record-directory", type=Path)
    args = parser.parse_args()
    recorder = CassetteStore(args.record_directory) if args.record_directory else None
    provider = ChatCompletionsProvider(
        args.base_url, None, args.model, local=True, provider_name="loopback", timeout=args.timeout,
        output_field="max_tokens", response_format="json_schema", output_limit=args.output_tokens,
        retries=0, cassette=recorder,
    )
    editor = {"Authorization": f"Bearer {next(iter(ROLES))}"}
    with TemporaryDirectory() as temp:
        app = create_app(Path(temp) / "smoke.sqlite3", identities=ROLES, provider=provider)
        with TestClient(app) as client:
            response = client.post("/use-cases", headers=editor, json={"name": "Synthetic local model smoke"})
            response.raise_for_status()
            case_id = response.json()["id"]
            response = client.post(f"/use-cases/{case_id}/assessments", headers=editor, json={
                "dossier": {"description": DESCRIPTION, "model_data_policy": "sanitized_external"},
            })
            response.raise_for_status()
            assessment_id = response.json()["id"]
            response = client.post(f"/assessments/{assessment_id}/run", headers=editor)
            response.raise_for_status()
            assessed = response.json()
    result = assessed["result"]
    artifact = {
        "tested_at_utc": datetime.now(timezone.utc).isoformat(),
        "scope": "One synthetic, unlabelled loopback-model smoke. No paid call or human decision.",
        "input": DESCRIPTION,
        "configuration": {"timeout_seconds": args.timeout, "output_tokens": args.output_tokens,
                          "retries": 0, "endpoint": "loopback"},
        "state": assessed["state"], "model_suggestions": result["model_suggestions"],
        "model_uncertainties": result["model_uncertainties"],
        "invalid_model_proposals": result["invalid_model_proposals"],
        "established_facts": result["established_facts"], "approved_outcome": assessed["approved_outcome"],
        "execution": result["execution"],
    }
    output = json.dumps(artifact, indent=2, ensure_ascii=True) + "\n"
    if args.output:
        args.output.write_text(output, encoding="utf-8")
    print(output, end="")
    return int(assessed["state"] != "PENDING_FACT_VERIFICATION")


if __name__ == "__main__":
    raise SystemExit(main())

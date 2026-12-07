"""Replay the preserved R01B recruitment response without a provider connection."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi.testclient import TestClient

from airce.api import create_app
from airce.providers import CassetteProvider, SOURCE_BOUND_PROMPT_VERSION
from evaluation.demo_workflow import ROLES
from evaluation.qualify_local import CORPUS, EDITOR, call, demonstration, draft, run
from evaluation.qualify_opencode import PREFERRED_MODEL


CASSETTES = CORPUS.parent / "opencode-muse" / "cassettes"


def replay(client):
    case = next(row for row in json.loads(CORPUS.read_bytes())["cases"] if row["id"] == "employer-recruitment")
    case_id = call(client, "POST", "/use-cases", EDITOR, {"name": "Recorded recruitment workflow"})["id"]
    revision = draft(client, case_id, case["dossier"] | {"model_data_policy": "sanitized_external"})
    initial = run(client, revision["id"])
    approval = demonstration(client, case, initial)
    return {
        "mode": initial["result"]["execution"]["provider_mode"],
        "response_origin": initial["result"]["execution"]["response_origin"],
        "live_model_called": False,
        "workflow": approval,
    }


def main():
    provider = CassetteProvider(CASSETTES, PREFERRED_MODEL, prompt_version=SOURCE_BOUND_PROMPT_VERSION,
                                output_limit=4000, output_field="max_tokens", response_format="json_schema",
                                api_protocol="responses")
    with TemporaryDirectory() as temp:
        with TestClient(create_app(Path(temp) / "recorded.sqlite3", identities=ROLES, provider=provider)) as client:
            value = replay(client)
    print(json.dumps(value, ensure_ascii=True, indent=2))
    workflow = value["workflow"]
    return int(workflow["status"] != "completed" or not workflow["audit_verified"])


if __name__ == "__main__":
    raise SystemExit(main())

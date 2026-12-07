import json
from pathlib import Path
from secrets import token_urlsafe
from tempfile import TemporaryDirectory

from fastapi.testclient import TestClient

from airce.api import Actor, create_app
from airce.providers import CassetteProvider


MODEL = "airce-sanitized-recruitment"
CASSETTES = Path(__file__).with_name("cassettes")
DESCRIPTION = (
    "Our hiring team in France uses a tool that infers candidate fit from résumés and job requirements. "
    "It recommends a short list interviewers use to choose whom to meet."
)
EVIDENCE = {
    "id": "screening",
    "source": "Synthetic deployment and screening memo",
    "text": (
        "The deployment is for ordinary business recruitment with no applicable scope exclusion. "
        "It does not scrape facial images or infer emotions at work or in educational institutions. "
        "The remaining prohibited uses were screened from the workflow and ruled out. "
        "It is not a product or safety component."
    ),
}
INITIAL_DOSSIER = {"description": DESCRIPTION}
SUPPORTED_DOSSIER = {"description": DESCRIPTION, "evidence": [EVIDENCE]}
ROLES = {
    token_urlsafe(32): Actor(f"demo-{role}", role) for role in ("editor", "analyst", "reviewer")
}


def demonstrate(client):
    editor, analyst, reviewer = ({"Authorization": f"Bearer {token}"} for token in ROLES)

    def call(method, url, headers, body=None):
        response = client.request(method, url, headers=headers, json=body)
        response.raise_for_status()
        return response.json()

    def verify_facts(draft):
        assessment_url = f"/assessments/{draft['id']}"
        proposed = call("POST", f"{assessment_url}/run", editor)
        if proposed["state"] != "PENDING_FACT_VERIFICATION":
            raise RuntimeError(f"Expected fact proposals; received {proposed['state']}")
        proposals = call("GET", f"{assessment_url}/proposals", analyst)
        for proposal in proposals:
            call("POST", f"{assessment_url}/proposals/{proposal['id']}/accept", analyst,
                 {"rationale": "Synthetic demonstration: verified the quoted source and its meaning."})
        verified = call("POST", f"{assessment_url}/fact-verification/complete", analyst)
        return proposed, proposals, call("POST", f"/assessments/{verified['id']}/run", editor)

    case = call("POST", "/use-cases", editor, {"name": "Synthetic recruitment shortlist"})
    cases_url = f"/use-cases/{case['id']}"
    draft = call("POST", f"{cases_url}/assessments", editor, {"dossier": INITIAL_DOSSIER})
    extracted, _, unresolved = verify_facts(draft)
    if unresolved["state"] != "AWAITING_EVIDENCE" or not unresolved["result"]["evidence_requests"]:
        raise RuntimeError("The initial dossier should generate a targeted evidence request")
    revision = call("POST", f"{cases_url}/assessments", editor, {
        "previous_assessment_id": unresolved["id"], "dossier": SUPPORTED_DOSSIER,
    })
    _, proposals, determined = verify_facts(revision)
    assessment_url = f"/assessments/{determined['id']}"
    approved = call("POST", f"{assessment_url}/reviews", reviewer, {
        "decision": "APPROVED", "rationale": "Synthetic demonstration: checked recruitment, influence and source provenance.",
    })
    if approved["approved_outcome"] != "HIGH_RISK":
        raise RuntimeError("Expected the supported recruitment case to be approved as high risk")
    replay = call("POST", f"{assessment_url}/replay", reviewer)
    audit = call("GET", "/audit/verify", reviewer)
    if not (replay["matched"] and audit["valid"]):
        raise RuntimeError("Replay or audit verification failed")
    return {
        "mode": extracted["result"]["execution"]["provider_mode"],
        "provenance": extracted["result"]["execution"]["response_origin"],
        "description": DESCRIPTION,
        "initial_evidence_requests": unresolved["result"]["evidence_requests"],
        "accepted_fact_proposals": len(proposals),
        "example_excerpt": next(item["provenance"][0] for item in proposals if item["key"] == "annex_iii_use"),
        "approved_revision": approved["revision"],
        "approved_outcome": approved["approved_outcome"],
        "citations": [item["provision"] for item in approved["result"]["citations"]],
        "decision_replay_matches": replay["matched"],
        "audit_verified": audit["valid"],
    }


def main():
    with TemporaryDirectory() as directory:
        app = create_app(Path(directory) / "demo.sqlite3", identities=ROLES,
                         provider=CassetteProvider(CASSETTES, MODEL))
        with TestClient(app) as client:
            print(json.dumps(demonstrate(client), ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()

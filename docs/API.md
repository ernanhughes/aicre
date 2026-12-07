# API examples

Run these examples in the PowerShell session where you started the server from the [README](../README.md). The server config maps the two generated tokens to actor identities and roles.

```powershell
$base = 'http://127.0.0.1:8000'
$editor = @{ Authorization = "Bearer $env:AIRCE_EDITOR_TOKEN" }
$reviewer = @{ Authorization = "Bearer $env:AIRCE_REVIEWER_TOKEN" }

$case = Invoke-RestMethod "$base/use-cases" -Method Post -Headers $editor `
  -ContentType 'application/json' -Body '{"name":"Recruitment ranking"}'

# Read-only workspace inventory (available to any authenticated role).
Invoke-RestMethod "$base/use-cases" -Headers $reviewer
Invoke-RestMethod "$base/assessments" -Headers $reviewer

$dossier = @{ description = 'Our EU-based employer uses AI to rank job applicants in recruitment. Ranking materially influences interview selection. It is not a product safety component or product. Article 2 exclusions and Article 5 practices were screened and found inapplicable.' }
$draftBody = @{ dossier = $dossier } | ConvertTo-Json -Depth 10
$draft = Invoke-RestMethod "$base/use-cases/$($case.id)/assessments" -Method Post `
  -Headers $editor -ContentType 'application/json' -Body $draftBody
$id = $draft.id
$proposal = Invoke-RestMethod "$base/assessments/$id/run" -Method Post -Headers $editor
$proposal.result | Select-Object outcome, review_status, decision_trace

Invoke-RestMethod "$base/assessments/$id" -Headers $reviewer
$review = @{ decision = 'APPROVED'; rationale = 'Checked the synthetic hiring evidence and Article 6(2) route.' }
Invoke-RestMethod "$base/assessments/$id/reviews" -Method Post -Headers $reviewer `
  -ContentType 'application/json' -Body ($review | ConvertTo-Json)
Invoke-RestMethod "$base/assessments/$id/replay" -Method Post -Headers $reviewer
Invoke-RestMethod "$base/use-cases/$($case.id)/history" -Headers $reviewer
Invoke-RestMethod "$base/audit/verify" -Headers $reviewer
Invoke-RestMethod "$base/metrics" -Headers $reviewer
```

Each assessment stores a complete, immutable dossier. For a revision, submit the replacement dossier and set `previous_assessment_id` to the latest revision. This example creates a sparse revision to demonstrate abstention.

```powershell
$revisionBody = @{
  previous_assessment_id = $id
  dossier = @{ intended_purpose = 'Review a proposed change to recruitment screening' }
} | ConvertTo-Json -Depth 10
$revision = Invoke-RestMethod "$base/use-cases/$($case.id)/assessments" -Method Post `
  -Headers $editor -ContentType 'application/json' -Body $revisionBody
Invoke-RestMethod "$base/assessments/$($revision.id)/run" -Method Post -Headers $editor
```

For a pending proposal, the reviewer can request evidence by posting a body such as `{"rationale":"Attach the scoring policy and post-review decision flow."}` to `/assessments/{id}/evidence-requests`. An abstaining assessment already awaits evidence. To disagree with a proposed classification, post a rejection and optionally include `requested_outcome_for_revision`. The next proposal still runs through the rules and review.

### Structured intake

The following example illustrates supplied evidence and an attestation. This one fact intentionally produces an incomplete assessment. Use the OpenAPI contract or the [evaluation corpus](../evaluation/corpus.json) for additional fact keys and concrete evidence examples.

```json
{
  "dossier": {
    "intended_purpose": "Help members of a creative team draft fiction",
    "jurisdiction": "France",
    "deployer_role": "Creative production team",
    "evidence": [
      {
        "id": "deployment",
        "source": "Approved deployment memo",
        "text": "The deployer is established in the Union."
      }
    ],
    "claims": [
      {
        "key": "scope",
        "value": "eu_deployer",
        "evidence_id": "deployment",
        "quote": "The deployer is established in the Union."
      }
    ]
  }
}
```

Omit an unestablished claim or use a null value. For a factual dispute, attach the conflicting excerpts as separate claims. Free-text dossier details provide review context. Claims carry the values evaluated by the rules.

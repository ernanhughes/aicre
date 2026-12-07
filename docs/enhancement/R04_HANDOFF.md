# AIRCE-R04 handoff · Standalone workbench

## Frontend contract starting point

R02 has checked-in JSON Schema contracts under [`evaluation/contracts/v1/`](../../evaluation/contracts/v1/) and a blocked, no-runs status object at [`evaluation/r02/results.json`](../../evaluation/r02/results.json). The frontend can begin against these contracts without changing frozen evaluation data. No frontend or backend API route was changed in the R02 preparation pass.

Key contracts:

- `model-comparison.schema.json` — run/freeze/review/budget state and per-model, per-policy metrics.
- `case-result.schema.json` — one case/model/repetition, both policy outcomes, facts, evidence, failures and measurements.
- `source-evidence.schema.json` and `extraction-failure.schema.json` — inspectable quotes, source hashes, structural versus semantic support, incomplete outputs and replay failures.
- `external-application-assessment.schema.json` and `controlled-comparison.schema.json` — later EXT-01 observations with public evidence, hypothetical deployment assumptions and controlled changes kept separate.
- `measurement.schema.json` — token value, conservative budget value, provider-reported costs and independently verified invoice amount are distinct nullable values.

## Required UI semantics

1. Show `prepared`, `blocked`, `running`, `complete` and `failed` states; an empty `case_results` list is not a zero-error result.
2. Distinguish developer-proposed, owner-reviewed and frozen labels. Keep held-out labels out of the model-submission workflow.
3. Display source excerpts and references beside every proposal; distinguish exact source binding from independently reviewed semantic support.
4. Show `accept_all_grounded` and `oracle_review` separately. The oracle is a deterministic label policy, not a person; scripted policy actions are never displayed as independent human adjudication.
5. Preserve every repetition and failure. Do not aggregate identical request hashes into one run or let a cassette replace another run's record.
6. Label public repository facts, hypothetical deployment assumptions and controlled synthetic variants explicitly. Missing public evidence is not an established violation.
7. Keep calculated token value, conservative budget value, provider-reported charge, subscription allowance and invoice-verified cost separate.
8. The current FastAPI application does not expose evaluation-report endpoints. For the first release, serve checked-in offline evidence as read-only data or add a separately reviewed read-only API contract.
9. Keep credentials server-side. The frontend must never execute model requests or authorize a paid run.

## Shortest defensible release path

Build the inventory, dossier/evidence verification and deterministic classification flow first; then add authorized review, report export, offline evaluation replay, monitoring and audit screens. Use the existing API contracts and sanitized cassettes. Do not block the standalone UI on Azure or ecosystem integrations, and do not claim R02/EXT-01 qualification until their independent review and execution gates pass.


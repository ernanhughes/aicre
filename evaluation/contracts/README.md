# Evaluation result contracts · v1

These JSON Schemas are the stable, versioned data boundary for the forthcoming AIRCE frontend. They describe stored evidence and measurements; they do not imply that a benchmark was executed or independently reviewed.

| Contract | Purpose |
| --- | --- |
| `model-comparison.schema.json` | Run-level status, model/policy summaries, approval state, budget and case executions. |
| `case-result.schema.json` | One case × model × repetition result, with both policy outcomes, facts, evidence, failures and measurements. |
| `source-evidence.schema.json` | Source identifier, excerpt, location/hash, structural grounding and semantic-review status. |
| `extraction-failure.schema.json` | Parse, transport, validation, incomplete-response, preflight and cassette-replay failures. |
| `measurement.schema.json` | Input/output tokens, latency, calculated token value, conservative budget value, provider-reported cost and independently verified invoice amount. |
| `external-application-assessment.schema.json` | Pinned public evidence, hypothetical deployment assumptions, extraction failures, classification and bounded readiness findings. |
| `controlled-comparison.schema.json` | Original/variant assessment links and explicitly synthetic changes; upstream code is never altered. |

Important display distinctions:

- `calculated_token_value_usd` is AIRCE's price × token calculation.
- `conservative_budget_value_usd` may include a configured worst-case multiplier used for the spend guard.
- `latency_ms` is the provider request/attempt duration when available; `pipeline_latency_ms` is the end-to-end AIRCE assessment duration.
- `provider_reported_charge_usd`, `provider_reported_list_cost_usd`, and `subscription_allowance_usd` are provider response fields.
- `independently_verified_invoice_usd` stays `null` until invoice evidence is actually checked.
- `semantic_support: not_adjudicated` is not a positive support result. Exact quote occurrence is only structural grounding.
- Scripted `oracle_review` is a deterministic label policy, not a human adjudicator.

R02 stores one `CaseResultV1` per case/model/repetition. Both acceptance policies reuse the captured extraction response; policy replay does not add another model request. The current [R02 result](../r02/results.json) is blocked and contains no measured case runs.

The two `ModelSummaryV1` policy rows for a given model share the same model executions, token usage, latency and cost. Do not sum those repeated `measurements` across policy rows.


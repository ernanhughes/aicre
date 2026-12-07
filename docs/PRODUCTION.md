# Production monitoring and release strategy

AIRCE exposes five groups of signals through the reviewer-only metrics API. The offline evaluator measures labelled synthetic outcomes. A production rollout would add independent adjudication, rolling cohorts and alerting. Monitor service health and classification quality on separate dashboards so a healthy service cannot mask deterioration in decisions.

| Dimension | Prototype evidence | Production measurement |
| --- | --- | --- |
| Classification quality | Outcome distributions by attested Annex III category, abstention, review rejection, requests for an alternative outcome, and offline synthetic recall and precision. | Sample all proposed outcomes, including abstentions and low-risk decisions. Track adjudicated high-risk false negatives, prohibited-practice misses, precision and reviewer disagreement by comparable cohort and configuration. Count abstentions as missed classifications for recall and publish them separately. Include sample size and uncertainty intervals. |
| Evidence integrity | Excerpt and value checks, disputes, missing fact slots, model/operator disagreement, citation membership and replay. | Independently assess source authenticity, semantic support, conflict detection, citation applicability and version staleness. Rejections and random samples of approvals can reveal shared reviewer/model errors. |
| Behavioural regression | Separate fixture and synthetic acceptance corpus, version inventory and deterministic replay. | Replay a versioned, independently maintained holdout and recent incident cases for changes to model, prompt, evidence pipeline, rules or catalog. Compare against production in shadow mode and by legal route. Retain the former build for exact rule replay. |
| Operational performance | Proposal latency, retry and error counts, known usage and cost with observed denominators, and reviewer intervention counts. | Add latency by stage, age of unfinished assessments, reviewer time and queue depth, availability, token usage, provider invoice reconciliation and total cost per completed review including human work. Use pseudonymous, access-controlled operational telemetry. |
| Regulatory drift | Active digest, outdated latest proposals and outdated approved revisions. | Monitor EUR-Lex Official Journal amendments, delegated acts and Commission guidance. Route a versioned impact review to legal, identify affected deployments by provisions and facts, and open new revisions for affected decisions. Track resolution and deployment consequences. |

## Reading the prototype metrics

Use the reviewer token to call `GET /metrics` after running the [API examples](API.md). The response aggregates stored proposals and review events across the local workspace. Use the [versioned evaluation report](../evaluation/results.json) for the labelled synthetic measurements.

| Response group | How to read it |
| --- | --- |
| `classification_quality` | `abstention_rate` divides insufficient-evidence proposals by completed proposals. Rejection and alternative-outcome request rates use approval and rejection decisions as their denominator. These rates are reviewer signals. Independently labelled recall and false-negative rate remain `null` pending adjudicated production data. |
| `evidence_integrity` | Counts invalid excerpts or model values, cited provision resolution failures, conflicting facts, model/operator disagreements and missing fact slots. Semantic support and source authenticity require review. |
| `behavioural_regression` | `observed_configurations` lists the provider, resolved model when available, prompt, rules, regulation and snapshot hash associated with completed proposals. Run the offline evaluator to measure changes against the corpus. |
| `operational_performance` | `latency_p95_ms` covers the assessment pipeline. Token totals and average known cost include recorded observations only. Use their observation counts to gauge coverage. Reviewer time and end-to-end service latency require separate instrumentation. |
| `regulatory_drift` | `reassessment_candidates` compares the latest completed proposal for each use case with the active snapshot. `stale_approved_assessments` checks the latest approved revision separately, so a newer pending proposal cannot hide it. A `null` active snapshot means the service could not verify the catalog. Treat empty candidate lists in that state as unassessed. |

## Release and production thresholds

Before a release, require zero critical false clearances, zero unauthorised approvals, complete valid citation coverage for adjudicated pathways, reproducible rule replay, and controlled dependency failures in the applicable suite. Require independent legal sign-off on supported boundaries and exclusions. Prototype acceptance targets include 100% high-risk recall on the bounded corpus. A production threshold must be established on a larger independently adjudicated set with enough positive cases per route to support it.

Run shadow mode alongside the existing review process, with authorised reviewers retaining approval authority. Examine disagreements and random samples of agreements using a second adjudicator. Calibrate route-specific baselines, sample sizes and alert thresholds before exposing proposals to operators.

The following are proposed pilot rules. A single verified critical false clearance, unsupported fact supporting an approval, invalid governing citation or unauthorised approval suspends the affected pathway pending investigation. Page on audit-chain mismatch or an unavailable approved regulatory snapshot. Run daily cohort comparisons after a minimum of 50 comparable cases and investigate a sustained change of 10 percentage points in abstention, rejection or outcome distribution. Set service and reviewer latency budgets from shadow results. Alert on consecutive dependency failures, a backlog exceeding the agreed service window, or rising total review cost after controlling for case mix.

## Investigation and recovery

1. Preserve the affected inputs, audit heads, configuration identifiers and decision traces with restricted access. Pause automatic proposals or approvals for the implicated pathway, and route cases to manual review.
2. Use deterministic replay to distinguish rule and catalog changes from extraction, data and workflow failures. Obtain independent labels for a sample including approvals. Reconcile monitoring with adjudicated outcomes and investigate the cause.
3. Roll back model, prompt or application releases to a still-valid approved combination. If the applicable law changed, keep the affected pathway on manual review until the current legal catalog and rules are approved.
4. Trigger new assessment revisions when intended use, deployment context, profiling behaviour, safety relevance, evidence, legal scope or rule interpretation changes materially. Keep the original decisions and related evidence accessible to reviewers.
5. Turn the incident into an adjudicated regression case. Require the corrected release to pass replay, independent review and a shadow comparison before restoring the pathway.

For production persistence, use PostgreSQL with migration-controlled schema, transactional review updates, a restricted append-only audit writer and independently anchored chain checkpoints. Add identity-provider-backed roles, tenant and case scope, secret rotation, data retention controls and recovery exercises before handling live dossiers.

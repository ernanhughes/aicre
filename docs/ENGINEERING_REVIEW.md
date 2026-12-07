# Engineering review

The initial Codex implementation is preserved in local commit `3e82612`. It includes the FastAPI endpoints, typed intake, fixture extraction and optional OpenAI transport, executable rules, reviewer workflow, SQLite audit ledger and telemetry. The read-only Modulos MCP transcript was captured live from the requested endpoint. The subsequent local commit `c2d7ad1` contains the first review fixes. The later evaluation and documentation revision extends the corrections and records the observed results.

| Finding from implementation review | Material correction | Verification |
| --- | --- | --- |
| The initial catalog read accepted changed content carrying the original version and URL. | Pin the catalog digest, tolerate checkout newline conversion, and validate citations against the published catalog. | `test_regulatory_snapshot_failure`, `test_invalid_citation_rejected` and citation replay in the evaluator. |
| The original review transaction used the stored result without checking its integrity. | Verify the audit chain and row fingerprints within the review transaction. Require the active catalog and rule release for approvals. | `test_tampering_prevents_approval`, `test_audit_rewrite_rejected`, `test_regulatory_drift_flags_old_snapshot` and `test_concurrent_review_has_one_winner`. |
| Review rejection and disagreement about the requested classification were indistinguishable. | Allow a reviewer to record an alternative outcome with a rejection. A new revision needs its own assessment and approval. | `test_review_and_monitoring_signals`, `test_only_authenticated_reviewer_can_approve` and `test_revision_preserves_approved_assessment`. |
| The original published result had provenance but no persisted-result replay entry point. | Add reviewer-only deterministic replay of stored evidence and established facts under the matching release and snapshot. | `test_historical_rule_replay` and two independent executions per synthetic case. |
| The original Section B shortcut allowed an extraneous fraud-only label and its positive trace omitted Article 113. | Limit the shortcut to the product-use route and add the timing provision. Add the supported Annex I radio-equipment mapping to test Article 6(1c) with the appropriate legislation. | `machinery-safety`, `device-safety`, `conformity-non-safety` and `missing-conformity-basis` corpus cases. |
| Snapshot monitoring could miss an older approved decision after a new pending revision was evaluated under a new digest. | Report stale approved decisions independently of the most recent completed proposal. | `test_regulatory_drift_flags_old_snapshot`. |

## Remaining limits

- Evidence validation verifies excerpt occurrence, schema and exact-value conflicts. A human must judge semantic support, source authenticity, other legal routes and case-level consequences.
- The prototype covers the routes in the catalog. Classifications with unsupported legal scenarios require a specialist. Cases and labels were authored for this exercise. Independent legal review and a genuinely held-out acceptance set remain release requirements.
- Fixture prompt-injection coverage demonstrates system boundaries and safe fixture behaviour. The optional live transport was verified with a mocked HTTP response. Robustness and accuracy with a live model, model cost and production load remain unmeasured.
- The deployment model is a trusted local workspace with static bearer tokens and no case-by-case access control. SQLite audit checks are tamper-evident under an intact ledger or independently anchored head. A sufficiently privileged operator could rewrite or truncate the ledger and state together.
- The implementation review was performed in the same coding session. The tests exercise simulated reviewer identities. Independent human or legal approval remains outstanding.

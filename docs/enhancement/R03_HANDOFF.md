# AIRCE-R03 handoff · Governance assurance

## Starting state

- Baseline: `e5386bd79e38f54d9fa8acc6fb27142b6a0ab42c`.
- R01/R01B evidence remains preserved. The original R01 verification recorded 67 passing tests; R02 preparation adds offline tests without rewriting that history.
- R02 has 60 synthetic draft cases (24 development, 36 held-out), but labels and configuration are not frozen and no R02 inference has run.
- R02 results currently say `blocked`; do not treat proposed labels or the rule-compatibility check as independently accepted legal results.
- Current rule and regulatory versions: `airce-rules/1.3`, `CELEX:02024R1689-20260727`.

## Decisions and evidence still required

1. Obtain owner and independent legal review of the Article 2(2)/Section B versus Article 5 ordering before any behavior change.
2. Resolve how 2026 Article 5 additions and unsupported Annex III categories enter the supported coverage manifest. Current expected behavior for uncovered cases is controlled abstention.
3. Use independent technical review and owner-frozen labels to qualify the R02 extraction evidence before using it as a product-performance claim.
4. Define route-specific properties and mutation tests, including scope, prohibited practices, Annex III, product conformity, profiling override, evidence conflicts and human-review conditions.
5. Add measured governance controls: incident logging, suspension/reinstatement, reassessment triggers, freshness and the five monitoring dimensions in the programme.
6. Preserve separate authorities: model proposal, analyst verification, legal assessment and reviewer approval are not interchangeable.

Do not tune against held-out failures. Any rule change requires a new version, preserved before/after evidence and independent qualification. Do not expand Mission Control or other ecosystem integrations.


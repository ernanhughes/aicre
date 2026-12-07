# Failure diagnosis and recovery

The Operations page hosts a failure laboratory: ten scenarios (provider
outage, malformed responses, invented references, output exhaustion,
budget exhaustion, contradictory evidence, snapshot tampering,
unauthorised approval, concurrent reviews, database loss) each mapped to
the expected safe response and the existing test or artifact that proves
it. Demonstrations are recorded history or isolated fixtures — never fault
injection into live data, never a paid call.

Recovery is transactional: failed runs keep full attempt detail, replay
re-derives classifications from stored facts, and the audit chain verifies
before any approval or replay is permitted.

## CI secret-scanner false positive (2026-12-07)

The GitHub Actions secret scan blocked the build on six matches that were
all the same public repository name
(`AbhayAnjaneyaReddy/credit-risk-assessment-system` in
`evaluation/external/manifest.json`). Diagnosis: the hand-rolled grep
`sk-[A-Za-z0-9_-]{12,}` matches `sk-assessment-system` inside
`credit-risk-assessment-system`. The evidence was kept; the detector was
fixed — pinned Gitleaks 8.30.1 with project-specific rules, a narrow
SHA-256-fingerprint allowlist, redacted logs, and regression tests that prove
legitimate references pass and synthetic credentials fail. Full record:
[SECRET_SCANNER_FIX](../enhancement/SECRET_SCANNER_FIX.md).

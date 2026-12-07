# Security boundaries

Enforced today: role separation (analysts cannot approve their own
verification; reviewers must be distinct subjects), provider disclosure
controls (external profiles refuse `local_only` dossiers), secret hygiene
(keys are server-side env vars, never returned by any API), untrusted
input handling (dossier text is data — embedded instructions have no
authority), and append-only audit with transactional verification.

Explicitly **unqualified**: tenant isolation (shared workspace database),
audit anchoring (no independent chain-head store), production identity
federation, backup/retention, and deployment hardening. These are release
gates (R05/R06), not hidden gaps — the Security page names each one.

Credential scanning is a CI gate, not an afterthought: pinned Gitleaks
8.30.1 (`.gitleaks.toml`) scans the working tree and git history with
redacted findings, extended by project-specific OpenCode/AIRCE-key rules.
A 2026-12-07 false positive on a public repository name was fixed by
tightening detection, never by removing evidence — see
[Failure diagnosis and recovery](failure-recovery.md).

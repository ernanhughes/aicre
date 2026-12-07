# SECRET_SCANNER_FIX — CI secret-scan false positive (2026-12-07)

Status: corrected, verified locally with the pinned scanner (Gitleaks 8.30.1)
and confirmed by a green GitHub Actions run (run 47877957392, 2026-12-07:
backend, frontend, secrets and docker jobs all success; checksum OK,
working tree and history scans report no leaks found). No evidence deleted,
no gate bypassed, no paid calls.

## 1. Original failure

The GitHub Actions `secrets` job (`.github/workflows/ci.yml`) failed on
`evaluation/external/manifest.json`. Every reported match referenced the same
public repository:

`AbhayAnjaneyaReddy/credit-risk-assessment-system`

The offending expression was a hand-rolled grep pattern:

`sk-[A-Za-z0-9_-]{12,}`

## 2. Root cause

The pattern matches the substring `sk-assessment-system` inside
`credit-risk-assessment-system`: the `sk-` straddles the `ri|sk-` boundary
(`...credit-ri` + `sk-assessment-system`), and `assessment-system` (18
characters) satisfies the `{12,}` minimum. Reproduced locally: the pattern
fires 6 times on `manifest.json`, all on that repository name and its URLs.
No credential was ever present; all matches were public assessment metadata.

## 3. Correction

Replaced the grep with pinned Gitleaks 8.30.1 (`.gitleaks.toml`,
`[extend] useDefault = true`):

- Default rules stay authoritative for OpenAI, GitHub, AWS, Azure, private
  keys, passwords, bearer tokens — their precise formats do not match the
  repository name (verified: 0 findings on the manifest).
- Two project-specific rules added with value-length gates, so bare variable
  names in docs/tests never match:
  `opencode-api-key` (`OPENCODE_API_KEY` + delimiter + 16+ value chars),
  `airce-provider-key-value` (`AIRCE_PROVIDER_KEY_*` + delimiter + 16+).
- One narrow allowlist: `*_sha256": "[0-9a-f]{64}"` lines in
  `evaluation/r02/proposed_config.json` only (SHA-256 integrity fingerprints
  that Gitleaks' generic rule otherwise flags on the `api_source_sha256`
  line; scoped to that file and that field shape, not to secrets generally).
- CI installs the binary with SHA-256 checksum verification, scans the
  working tree (`gitleaks dir`) and git history (`gitleaks git`), always
  with `--redact` so findings never print credential material into logs.
- Regression tests (`tests/test_secret_scanner.py`) use runtime-assembled
  synthetic credentials (no literal secret is committed) and assert the
  legitimate repository name passes while synthetics fail; plus an end-to-end
  binary check when `gitleaks` is on PATH.

What was explicitly NOT done: the manifest was not edited, the evaluation
directory was not excluded, scanning was not disabled, and no
`continue-on-error` conceals failures.

## 4. Verification evidence (local, 2026-12-07)

- Old grep on `manifest.json`: 6 matches, all `credit-risk-assessment-system`.
- `gitleaks dir --config .gitleaks.toml` on the full tree: **no leaks found**
  (21.75 MB scanned, includes the manifest and the new test file).
- `gitleaks git` history scan (17 commits): **no leaks found**.
- Probe with the real binary: legitimate repo name + URL file → 0 findings,
  exit 0; synthetic file (GitHub-style token, OpenCode assignment, AIRCE key
  assignment) → 3 findings, exit 1, report redacted.
- `tests/test_secret_scanner.py`: new regression tests (full suite re-run
  before push; CI runs the workflow on push).
- `gitleaks protect --staged` on the exact staged changeset: **no leaks
  found** (14.63 KB) — the definitive pre-commit proof.
- Note: `gitleaks dir` locally still reports the compiled
  `tests/__pycache__/*.pyc` (bytecode concatenates the test's runtime
  fragments). Those files are gitignored, never staged, and absent from the
  fresh CI checkout, so the gate is unaffected. A `.gitleaksignore` for them
  was tried and removed: v8.30.1 `dir` does not honor it, and shipping an
  ineffective ignore file would be worse than documenting the fact here.

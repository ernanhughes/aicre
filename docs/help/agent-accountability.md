# Coding-agent accountability

Multiple agents built AIRCE, so the process itself is evidence. The
[engineering ledger](../enhancement/ledger.json) records each finding,
the correction, and the owner review queue item. Examples:

- Catalog/citation drift hidden by version labels → digest pinning and
  membership checks (`tests/test_airce.py`).
- Source quotes misattributed → source-bound prompt 2.1 with exact-ID
  schema and rejection of mismatched references (`tests/test_r01b.py`).
- Incomplete model responses → preserved diagnostics and a bounded rerun,
  original failure kept (`evaluation/r01b/`).
- Model proposals mistaken for facts → analyst acceptance creates a new
  revision; a distinct reviewer approves (`evaluation/replay_r01b.py`,
  offline reproduction with no credentials).
- Secret scanner blocking the build on legitimate evidence → the detector
  was fixed, not the evidence removed: pinned Gitleaks with precise rules
  and regression tests (`tests/test_secret_scanner.py`,
  `docs/enhancement/SECRET_SCANNER_FIX.md`).

No authorship or review decision is fabricated; scripted identities are
labelled as scripted everywhere they appear.

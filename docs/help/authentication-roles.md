# Authentication and roles

Four server-side identities, bearer tokens of at least 32 characters,
configured via `AIRCE_IDENTITIES` (standard mode) or generated ephemerally
in demo mode:

- **Editor** — creates use cases and drafts, starts assessment runs.
- **Analyst** — accepts/rejects each fact proposal, completes verification.
- **Reviewer** — requests evidence, approves/rejects, replays rules, reads
  metrics and verifies the audit chain.
- **Admin** — selects provider profiles, runs metadata-only connection tests.

Tokens live in browser memory only, masked at entry, cleared on
disconnect; never localStorage, URLs or exports. Every endpoint re-checks
the role — the UI is display-only for authority.

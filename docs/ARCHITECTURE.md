# Architecture

AIRCE classifies one described AI system and one intended use per assessment. Each revision owns a complete dossier. The API preserves who submitted, assessed and reviewed the evidence.

```mermaid
flowchart LR
  D[Dossier and evidence] --> E[Evidence validation]
  D --> F[Fixture replay or model extraction]
  F --> S[Proposed facts and uncertainties]
  S --> E
  E --> V[Analyst fact verification]
  V --> R
  E --> R[Deterministic classification]
  K[Versioned EUR-Lex catalog] --> R
  R --> H[Authorised reviewer]
  H --> A[Approved classification or revised dossier]
  R --> L[SQLite audit ledger]
  H --> L
  L --> M[Operational metrics and replay]
```

## Interpretation

An operator can submit intended purpose, deployment and jurisdiction, operator roles, affected people, decisions and human oversight as context. Evidence-backed claims represent the decision facts. These include the Union nexus, Annex mapping, profiling, conformity assessment, harm, influence and uncertainty. Unknown fields remain unresolved. Evidence IDs must be unique, factual values must fit the schema and quoted text must occur in the claimed source. Contradictory claims and material uncertainties in the structured dossier cause abstention.

The provider interface returns bounded structured claims and uncertainties. R01 supports exact-text fixture operation, isolated cassettes, and configured loopback or external OpenAI-compatible transport without tool calls. The default model limits are 24 KB of message content, 1,300 output tokens, six seconds per attempt and one retry. Model proposals remain advisory until an analyst accepts the quoted evidence on that specific revision. Conflicts between grounded proposals and attestations are surfaced for resolution. The system verifies excerpt occurrence, source location and value shape. Humans judge document authenticity, semantic support and applicability. [Provider configuration and evidence workflow](enhancement/R01.md)

## Determination

The rule engine consumes validated attestations and the pinned catalog. It evaluates scope, Article 5, the two Article 6 routes, and the supported Article 6(3) conditions. Applicable Article 2(2) treatment is considered for the covered Section B product scenario. The result carries references, facts and provenance, uncertainty, missing or disputed facts, the rule trace and next actions.

A case that lacks a required attestation, uses an unsupported route or encounters unavailable knowledge goes to evidence or specialist review. The date metadata comes from Article 113 and does not change the classification logic. Application to an individual deployment requires the dates, transitional provisions and sectoral context to be reviewed separately.

## Authority and persistence

- An editor opens a use case and runs an assessment. An analyst accepts or rejects each source-bound proposal. Completing verification seals the proposal revision and creates a new draft based on verified facts. Only an authenticated reviewer who did not create the draft or contribute to verification can record an approved outcome. A requested alternative records disagreement and calls for a new revision.
- `DRAFT → ASSESSING → PENDING_FACT_VERIFICATION` when valid model proposals exist. Completed analyst verification seals the original as `FACTS_VERIFIED` and opens a new draft. The rules then produce `AWAITING_EVIDENCE` or `PENDING_REVIEW`. With structured input, the run can reach the rules directly. A pending classification can transition to `AWAITING_EVIDENCE`, `APPROVED` or `REJECTED`.
- Token-to-actor mappings reside in server configuration. Approval requires the active rule release and snapshot, plus a valid audit chain and matching assessment fingerprints. The database and configuration are trusted and local. The demo has one shared workspace for all authenticated actors. Production requires delegated identities and tenant- and case-scoped authorisation.
- SQLite transactions combine state updates with corresponding audit events. An immediate write transaction serialises competing review and revision operations. Extraction runs outside the transaction. An expired run can be retried, and its original execution loses authority to finalise when a replacement acquires the lease.
- The append-only event table records timestamps, actor, revision, input and evidence fingerprints, execution statistics, the decision trace and human rationale. Each event includes the preceding digest. Verification recomputes the chain and compares the current assessment rows with their latest recorded fingerprints.
- The ledger and its digests reside in the same database. A privileged actor could rewrite and rehash them, or truncate a self-consistent suffix together with its state. An independently stored periodic chain head and sequence, a suitably restricted audit broker, and backup retention are required to detect that class of change.

## Replay

The reviewer replay endpoint re-evaluates the persisted dossier, established facts, evidence issues and disputes without calling a model. It compares deterministic fields and requires the original rule release and catalog digest. The repository preserves versioned source and catalog. Across releases, replay needs the matching build and a compatible copy of the historical data. The prototype does not run multiple historical rule versions in one server.

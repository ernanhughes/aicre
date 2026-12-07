# System architecture

```mermaid
flowchart LR
    U[React workbench] -->|dossier + evidence| A[FastAPI API]
    A --> P{Provider: fixture / cassette / loopback / external}
    P -->|verbatim quotes| V[Evidence validation]
    V -->|analyst-verified facts| R[Deterministic rules]
    R -->|proposal + citations| H[Reviewer approval]
    H --> S[(SQLite audit ledger)]
    S --> M[Reviewer metrics]
```

Intelligence proposes, evidence supports, rules determine, authorised
humans approve. The browser never calls a model and never sees credentials;
all authority is enforced in transactional API transitions. Full map:
[ARCHITECTURE](../ARCHITECTURE.md); regulatory pinning:
[REGULATORY](../REGULATORY.md).

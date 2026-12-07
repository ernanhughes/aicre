# AIRCE-01 · Option B, Deep

I built a governed reference implementation for proposing EU AI Act classifications. An extraction component structures evidence and surfaces uncertainty. A deterministic, versioned rule engine evaluates established facts and produces a trace. An authorised reviewer owns the final classification. Changes to a dossier create a new revision with its own assessment and decision history.

This separation lets me evaluate extraction and rule execution independently, change the model without changing legal rules, and replay historical determinations with their original evidence and rule version. Deterministic execution gives me a reproducible decision trace. Ambiguous legal interpretations and insufficient evidence still go to review. [Architecture](docs/ARCHITECTURE.md)

## Implemented

The FastAPI and SQLite service ingests structured attestations and unstructured descriptions, checks evidence excerpts and citations, applies bounded Article 2, Article 5 and Article 6 rules, and records reviewer decisions in a hash-chained audit ledger. It distinguishes missing evidence and unresolved legal categories from positive classification findings. The active catalog is pinned to EUR-Lex CELEX `02024R1689-20260727`, including the Digital Omnibus changes. Classification and Article 113 application dates are reported separately. [Regulatory coverage](docs/REGULATORY.md)

I discovered 19 schemas at the live public Modulos MCP endpoint and successfully called `get_capabilities` and `check_fit`. The latter used a synthetic SaaS requirement covering the EU AI Act, ISO 42001 and GitHub. Both responses and their inputs are preserved. [MCP transcript](docs/modulos-mcp.json)

## Tested

| Measure | Observed result |
| --- | --- |
| Synthetic classifications | 28/28 matched, including 7 expected abstentions |
| High-risk recall and false-negative rate | 10/10 detected, 0/10 missed |
| Potential prohibition detection | 2/2 detected |
| Critical false clearances | 0 |
| Citation catalog validity and reproducibility | 284/284 citations matched the catalog, 28/28 decisions reproduced |
| Tests and service check | 46 pytest tests passed in a clean virtual environment. The documented workflow passed against a local Uvicorn server. |

The tests cover unauthorised approval, competing reviews, locked approved revisions, prompt injection, regulatory and model failures, audit tampering and reviewer-only replay. Citation membership checks reference integrity. Independent adjudication is required to establish legal applicability and real-world accuracy. [Machine-readable evaluation](evaluation/results.json) · [Engineering review](docs/ENGINEERING_REVIEW.md)

## Production strategy and unverified capabilities

The prototype exposes outcomes and review disagreement, evidence issues, execution versions, operational performance and stale approved assessments. Production would add legally adjudicated samples, a held-out regression corpus, shadow deployment, alert thresholds, an external regulatory-change feed, independent audit anchoring and a reassessment and rollback procedure. The optional OpenAI adapter was tested with mocked transport. Live-model extraction accuracy, production cost and independently reviewed legal coverage remain unverified. [Production strategy](docs/PRODUCTION.md) · [Local setup](README.md)

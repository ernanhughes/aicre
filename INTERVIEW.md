# AIRCE · Option B, Deep

I completed Option B with AIRCE, the AI Risk Classification Engine. It is ready to demonstrate in the interview. Production use for regulatory decisions requires independent qualification.

## Architecture

AIRCE accepts structured evidence and unstructured descriptions. An extraction component proposes facts and surfaces uncertainty. A deterministic, versioned rule engine evaluates established facts against a pinned EUR-Lex catalog. An authenticated reviewer owns the final classification. Changes create assessment revisions, and the audit ledger preserves the decision history and supports deterministic replay. The prototype uses Python, FastAPI, Pydantic and SQLite, with a documented path to PostgreSQL. [Architecture](docs/ARCHITECTURE.md) · [Regulatory coverage](docs/REGULATORY.md)

## Verification

| Measure | Observed result |
| --- | --- |
| Automated tests and API workflow | 46 tests passed in a clean environment. The documented workflow passed against local Uvicorn. |
| Synthetic classifications | 28/28 matched, including 7 expected abstentions |
| High-risk and potential prohibition detection | 10/10 high-risk and 2/2 potentially prohibited cases detected |
| Critical false clearances | 0 in the synthetic corpus |
| Citation integrity and decision replay | 284/284 references matched the pinned catalog. 28/28 decisions reproduced. |

The corpus used developer-authored labels. Twenty-six cases used structured inputs alone. Two entered the fixture-provider path and exercised sparse intake and instruction handling. The successful extraction fixture was exercised separately through API tests and the local workflow. The optional OpenAI adapter was tested with mocked transport. There were zero paid model calls. Live extraction accuracy, production costs and independently adjudicated legal accuracy remain unmeasured. [Evaluation results](evaluation/results.json)

## Modulos discovery

The coding agent discovered 19 schemas at the public MCP endpoint and successfully called `get_capabilities` and `check_fit`. The captured response reported 26 frameworks, 729 requirements, 958 controls and 454 shared controls. For the EU AI Act it reported 76 requirements and 128 controls. The fit check reported support for both requested frameworks, the EU AI Act and ISO/IEC 42001, plus SaaS deployment and the GitHub integration. AIRCE uses the pinned EUR-Lex catalog for classification. [Captured MCP responses](docs/modulos-mcp.json)

## Engineering accountability and production

I used AI assistance to build and review the prototype. Separate local Git revisions preserve the initial implementation and corrections. The engineering review documents the pinned catalog digest, transactional integrity checks before approval, reviewer-authorised replay and detection of stale approved assessments. Tests cover unauthorised approval, competing reviews, revisions, tampering, instruction handling and dependency failures. [Engineering review](docs/ENGINEERING_REVIEW.md)

The prototype exposes classification quality, evidence integrity, behavioural regression, operational performance and regulatory drift signals. Production gates include independent legal review, a held-out evaluation with live-model evidence, shadow deployment, tenant isolation and external audit anchoring. A confirmed critical false clearance or unsupported assertion contributing to an approval would suspend the affected pathway pending investigation. [Production strategy](docs/PRODUCTION.md) · [Local setup](README.md)

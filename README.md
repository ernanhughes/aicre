# AIRCE — AI Risk Classification & Evidence Workbench

**From unstructured evidence to defensible AI governance decisions.**

AIRCE is a standalone follow-up implementation of the Modulos Senior AI
Product Engineer practical exercise (Option B): *assess whether an AI use
case is high-risk under the EU AI Act*. You describe an AI system in plain
language; language-model intelligence proposes evidence-backed facts,
deterministic rules derive the regulatory route, and authorised humans
verify and approve — every step recorded, replayable, and auditable.

This project is an independent engineering demonstration. It is not
affiliated with or endorsed by Modulos.

> 📖 **Documentation Wiki:** https://github.com/ernanhughes/aicre/wiki — the
> product manual (same canonical source as `docs/help/`, also served offline
> in the app), organised for browsing: getting started, user guide,
> intelligence and evaluation, engineering, security, and the Modulos review.

## Product preview

![AIRCE overview — offline demonstration with one-click start](docs/screenshots/01-overview.png)

A coherent governance product, not a dashboard: natural-language dossier
intake, source-bound fact proposals, analyst verification, deterministic
regulatory classification with legal citations, independent reviewer
approval, evaluation, cost accounting, failure handling, and audit — all
visible in one workbench, all qualification limits shown honestly.

## Try it — one command, no API key

```sh
git clone https://github.com/ernanhughes/aicre.git
cd aicre
docker compose up --build
```

Then open **http://127.0.0.1:8000/app/** and press **Start Demonstration**.
The offline demo seeds itself: temporary identities (Editor, Analyst,
Reviewer, Administrator), three curated example cases, and recorded model
responses. Paid inference is disabled; no credentials leave your machine.

Without Docker: `./start-demo.sh` (or `.\start-demo.ps1` on Windows) with
Python 3.13 and Node.js 22 installed. Details: [Quick start](docs/help/quickstart.md) ·
[Docker installation](docs/help/docker.md) · [Troubleshooting](docs/help/deployment.md#troubleshooting).

## Guided walkthrough

### 1 · Register an AI system and create a use case

![Assessment inventory with three preloaded demo cases](docs/screenshots/02-assessments.png)

*Problem:* governance starts with messy reality — a deployment someone
describes in words. *AIRCE's answer:* a use-case inventory where each
revision stores an immutable natural-language dossier plus supplied
evidence. The demo ships three curated cases: a runnable draft, an
abstention awaiting evidence, and an approved HIGH_RISK example.

### 2 · Submit natural-language evidence

![Submitted dossier with data-policy boundary](docs/screenshots/03-assessment-detail.png)

*Problem:* free text hides the facts that determine the legal route.
*AIRCE's answer:* the dossier carries a data-policy boundary
(`local_only` vs reviewed `sanitized_external`). Nothing is inferred from
silence — unknown facts stay unknown.

### 3 · AI proposes source-bound facts; humans verify

![Deterministic classification trace with resolved citations](docs/screenshots/04-classification-trace.png)

*Problem:* language models hallucinate. *AIRCE's answer:* every proposal
must quote a verbatim excerpt at a declared source; mismatched sources are
rejected, and an analyst must accept or reject each proposal before any
classification runs. Exact excerpt matching is structural grounding, not
semantic proof — the UI says so explicitly.

### 4 · Deterministic regulatory reasoning

The trace above shows the versioned rule evaluation: scope → Article 5
screening → Annex I/III routing → Article 6(3) conditions, each step
resolved to pinned consolidated-regulation provisions. The model never
classifies; the rules do, reproducibly (`POST /assessments/{id}/replay`
reproduces any completed classification).

### 5 · Independent human review and audit

A reviewer subject distinct from the draft contributors approves or
rejects with a rationale; the append-only audit chain verifies end to end.
Analysts cannot approve their own verification — the API enforces it, and
the demo lets you try (it refuses with 403).

### 6 · External project assessments — prepared, not pretended

![External projects with pinned revisions and controlled variants](docs/screenshots/07-external-projects.png)

AIInterview, CandidLens and OfferPilot are pinned to exact commits with
repository evidence, hypothetical deployment assumptions and controlled
variants. Status: **prepared, awaiting owner review and freeze**. Missing
public evidence is never presented as a deficiency, and no verdicts are
invented. See [External project assessments](docs/help/external-projects.md).

### 7 · Evaluation Lab — quality measured, gaps admitted

![Evaluation Lab with regression, development matches and blocked held-out](docs/screenshots/05-evaluation-lab.png)

- Rule-engine regression: **28/28** (developer-authored structured corpus).
- Live development extraction (Muse Spark): **21/24** decisive facts; the
  contradiction failure and its bounded rerun are preserved as evidence.
- Held-out evaluation (36 cases): **blocked** — labels await independent
  review and freeze. No unmeasured accuracy is reported.
- Independent legal and production accuracy: **unmeasured**.

### 8 · Cost Explorer — intelligence economics

![Cost ledger separating calculated value from invoice spend](docs/screenshots/06-cost-explorer.png)

Seven recorded development requests total **$0.00551 of calculated token
value** — tariff arithmetic, explicitly not invoice expenditure (provider
billing was never observed; subscription allowance never verified). The
budget planner scopes the proposed 216-request held-out run ($4.86
conservative) and cannot launchInference.

### 9 · Engineering accountability

![Engineering lineage, corrections and qualifications](docs/screenshots/09-engineering.png)

Every correction links to evidence: invalid source identifiers rejected,
malformed responses contained, output exhaustion preserved as diagnostics,
budget enforcement tested, reviewer separation enforced — each with its
regression test and review record. The independent R02 label review
returned *changes requested*; its findings are tracked, not hidden.

### 10 · Operations and failure recovery

![Failure laboratory and offline load probe](docs/screenshots/10-operations.png)

A failure laboratory documents ten scenarios (provider outage, malformed
responses, invented references, budget exhaustion, contradictory evidence,
…) with the expected safe response and the existing test or artifact that
proves it. Fault injection, if ever exercised, is restricted to disposable
databases. A bounded offline load probe (`python -m evaluation.load_test`)
measures the deterministic path — local results only, never extrapolated.

### 11 · Security and human authority

![Security controls, disclosure boundary and integrity limits](docs/screenshots/08-security-audit.png)

Role matrix with server-side enforcement, separation of duties, provider
disclosure policy, secret handling (keys never reach the browser),
injection resistance (untrusted text is data, never instruction), and audit
verification — alongside explicitly unqualified controls: tenant
isolation, audit anchoring, and production identity are **not implemented**.

## Architecture

The governing principle: **intelligence proposes, evidence supports, rules
determine, authorised humans approve.**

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

The frontend never calls a model; credentials stay server-side. The
offline demo runs fixture/cassette providers only. Details:
[Architecture](docs/help/architecture.md) · [Backend and database](docs/help/backend-database.md).

## Verification results

Measured 2026-12-07 on `main`, all offline unless stated:

| Check | Result |
| --- | --- |
| Backend tests | 89 passed |
| Frontend tests | 10 passed |
| Deterministic rule regression (28 structured cases) | 28/28 |
| Browser workflow (dossier → run → approve → audit) | Verified live |
| Live development extraction (Muse Spark, 6 cases) | 21/24 decisive facts |
| Offline cassette replay | Verified, no model traffic |
| Docker image build (`airce:demo`, 235 MB) | Verified from clean context |
| Demo container (healthy, non-root, auth enforced) | Verified in-container |
| Host→container browser path | Verified after bind fix |
| External benchmark (10 scenarios) | Prepared only, 0 runs |
| Held-out evaluation (216 planned requests) | Blocked, 0 runs, $0 spent |
| Independent legal / production accuracy | Unmeasured |

Passing software tests are not presented as proof of regulatory accuracy.
Docker host-port verification initially failed in this environment due to
an app bug (uvicorn bound to container-loopback, which Docker-forwarded
traffic never reaches); after the fix, host access is verified. The
earlier Docker Desktop suspicion was incorrect — recorded here honestly.

## Engineering capability index

| Theme | Where to see it |
| --- | --- |
| End-to-end product engineering | Assessments walkthrough above; [workflow](docs/help/assessment-workflow.md) |
| LLM evaluation | [Evaluation Lab](docs/help/evaluation-lab.md); 21/24 with preserved failures |
| Intelligence economics | [Cost Explorer](docs/help/cost-explorer.md); $0.00551 measured |
| Coding-agent accountability | [Engineering](docs/help/agent-accountability.md); ledger + review queue |
| Backend architecture | [Architecture](docs/help/architecture.md); FastAPI + SQLite, versioned rules |
| Performance | Offline load probe; local p50/p95 only, never extrapolated |
| Regulatory workflows | Dossier → verification → trace → approval; [classification](docs/help/regulatory-classification.md) |
| Failure diagnosis and recovery | [Failure recovery](docs/help/failure-recovery.md); 10-scenario lab |
| Infrastructure and deployment | [Deployment](docs/help/deployment.md); Docker verified, Postgres pending |
| Security and human authority | [Security](docs/help/security-boundaries.md); enforced separation of duties |

## Known limitations

- Demo only: fixture/cassette intelligence, SQLite, no tenant isolation,
  no audit anchoring, no production identity, no Postgres backend.
- R02 held-out labels are developer-authored proposals awaiting
  independent review — the independent reviewer requested changes; nothing
  is frozen and no comparative claims are made.
- EXT-01 verdicts do not exist; public-evidence gaps are not findings.
- Calculated token values are not invoices; subscription and billing
  figures were never observed.
- No production regulatory qualification is claimed.

## Documentation

- 📖 [Documentation Wiki](https://github.com/ernanhughes/aicre/wiki) — start here for the browsable product manual.
- [Help center](docs/help/) — task-oriented product manual (also served
  in-app and packaged for the Wiki).
- [API examples](docs/API.md) · [Architecture](docs/ARCHITECTURE.md) ·
  [Regulatory coverage](docs/REGULATORY.md) · [Production strategy](docs/PRODUCTION.md)
- [R01 review packet](docs/enhancement/R01.md) · [R01B evidence](docs/enhancement/R01B.md) ·
  [R02 gate](docs/enhancement/R02.md) · [R04B qualification](docs/enhancement/R04B_PRODUCT_QUALIFICATION.md)
- [Email presentation](docs/submission/modulos-presentation.html) ·
  [PDF brochure](docs/submission/AIRCE-Product-Overview.pdf)

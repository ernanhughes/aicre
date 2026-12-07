# AIRCE — AI Risk Classification & Evidence Workbench
## Email presentation (condensed, ~600 words)

**From unstructured evidence to defensible AI governance decisions.**

AIRCE is a standalone follow-up implementation of the Senior AI Product
Engineer practical exercise (Option B). You describe an AI use case in plain
language; language-model intelligence proposes evidence-backed facts,
deterministic rules derive the EU AI Act route, and authorised humans verify
and approve — every step recorded and replayable.

Repository: https://github.com/ernanhughes/aicre

## Try it in one command — no API key needed

```sh
git clone https://github.com/ernanhughes/aicre.git
cd aicre
docker compose up --build
```

Then open http://127.0.0.1:8000/app/ and press **Start Demonstration**.
The offline demo seeds itself with temporary identities, curated example
cases and recorded model responses. Paid inference is disabled.

## What it demonstrates

**1. A real governed workflow.** The assessment inventory holds a runnable
draft, an abstention awaiting evidence, and an approved HIGH_RISK
recruitment case. Dossier → source-bound extraction → analyst verification
→ deterministic classification → independent reviewer approval, with the
audit trail to prove it.

**2. Deterministic, inspectable reasoning.** The model never classifies.
Versioned rules evaluate scope, Article 5 prohibitions, Annex I/III routing
and Article 6(3) conditions, resolving each step to pinned regulatory
citations. The full decision trace is inspectable in the app.

**3. Measured intelligence quality.** Rule-engine regression 28/28.
First live development run (Muse Spark): 21/24 decisive facts matched; the
contradiction failure and its bounded rerun are preserved as evidence. The
36-case held-out evaluation stays honestly **blocked** until labels are
independently reviewed and frozen — no unmeasured accuracy is reported.

**4. Intelligence economics.** Cost Explorer tracks the recorded development
usage: 7 requests, $0.00551 calculated token value — explicitly labelled
as tariff arithmetic, never as invoice spend. A budget planner scopes the
proposed 216-request held-out run ($4.86 conservative) without the ability
to launch it.

**5. Trust boundaries.** Analysts cannot approve their own verification;
provider keys never reach the browser; demo tokens are ephemeral and the
demo database is isolated. Unqualified controls (tenant isolation, audit
anchoring, production deployment) are stated as unqualified.

## Verified results (2026-12-07)

Backend tests 89 passed · Frontend tests 9 passed · Regression 28/28 ·
Live development extraction 21/24 · Calculated token value $0.00551 (7
requests, not invoice spend) · Held-out evaluation and external benchmark:
blocked, pending review.

Screenshots: see `docs/screenshots/` in the repository (11 captures from
the running application). Help and setup: `docs/help/`.
Known limitations are stated plainly in the README — no production,
legal-accuracy or deployment claims.

This HTML version is also available as
`docs/submission/modulos-presentation.html` for direct email use.

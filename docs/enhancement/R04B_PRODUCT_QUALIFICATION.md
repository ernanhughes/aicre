# AIRCE-R04B · Integrated Product Qualification

Revision: `e6d91af` (main, merged R02 preparation + R04A workbench)
Date: 2026-12-07
Paid inference during R04B: **none** — fixture/cassette only. The owner $5 ceiling is recorded as a spend cap only; it did not authorize held-out execution.

## 1. What was qualified

- Backend **86 passed** on `main` after merge.
- Frontend **8 passed**, production build succeeds.
- Deterministic regression **28/28**; EXT-01 local package check passes unfrozen; R01B offline replay completes with no live call.
- Live browser app at `http://127.0.0.1:8000/app/` after `npm run build`, served by FastAPI.
- Browser workflow completed with isolated demo identities on a temporary SQLite DB:
  - Editor created “R04B browser qualification”, saved immutable DRAFT, no extraction on save.
  - Fixture run produced **HIGH_RISK / PENDING_REVIEW** with `airce-rules/1.3`, $0.000000 calculated value.
  - Distinct reviewer approved → **APPROVED HIGH_RISK**; separation of duties enforced (editor could not approve).
- Screenshots captured in-session: Overview, HIGH_RISK result with reviewer-authority notice, Settings fixture profile.

Startup (fixture only):

```powershell
cd C:\Projects\aicre
cd frontend; npm ci; npm run build; cd ..
# PowerShell demo:
.\scripts\run-local.ps1
# POSIX demo:
sh scripts/run-local.sh
# Open http://127.0.0.1:8000/app/
```

Cross-platform launch scripts added as `scripts/run-local.ps1` / `scripts/run-local.sh` (fixture only, temp DB, demo bearer tokens).

## 2. Page inspection

- Overview: renders, honest unavailable-vs-zero states, R02 blocked / EXT-01 prepared visible.
- Assessments: live inventory + recorded cassette replay both work; run gate requires explicit disclosure acknowledgment; reviewer actions role-gated.
- External Projects: 3 projects, 10 scenarios (4 original + 6 controlled) shown as prepared/awaiting qualification; no inferred violations.
- Evaluation Lab: 28/28, 21/24, R02 blocked, EXT-01 prepared, evidence-quality panel structural-only, no composite score.
- Cost Explorer: R01B $0.0055083 calculated value vs invoice-unverified; R02 $4.86 proposal-only; planner cannot launch inference.
- Engineering: lineage, corrections, 67-baseline note, delivery gaps, Q1–Q9 mapped, Q10 unassigned.
- Operations: reviewer metrics when authorized, recorded traces, failure-laboratory table (recorded, no live injection), local load probe documented.
- Security & Audit: role matrix, audit verification, disclosure boundary, tenant isolation unqualified, injection case labelled diagnostic only.
- Settings: real profile metadata only; admin-gated provider change and metadata-only probe.

Defect found and fixed in this pass: evidence-ID `pattern="[a-zA-Z0-9_-]{1,60}"` is invalid under the browser `v` flag. Changed to `pattern="[-A-Za-z0-9_]{1,60}"`, rebuilt, console errors went from 1 to 0. No other code changes were required for the workflow.

## 3. Cost and evaluation integrity

- No R02 or EXT-01 inference ran in R04B. R02 runner re-checked: blocked with `provider_requests_sent: 0`.
- $5 is a ceiling only. Still missing: independent label freeze, independent technical review, frozen hashes, workload-entitlement confirmation, Muse/DeepSeek disclosure approvals, and separate run authorization.
- Independent R02/EXT-01 label review (parallel workstream) verdict: **CHANGES REQUESTED — do NOT freeze**. Required before any freeze:
  - Fix `R01B_IDS` / review-copy name `ambiguous-assessment` → `ambiguous-candidate-assessment`.
  - Correct semantic `material_influence` facts bound to the wrong sentences (dev-10, dev-16, heldout-32/33/35/14/15/26/03, dev-03) or move to unresolved.
  - Fix `acceptable_uncertainty` builder bug and spurious biometric unresolved on prohibited emotion cases.
  - Resolve determinate clearance on `not_implemented` provisions (heldout-30/31), add `Annex III.5(b)` for fraud-only, correct amendment `113` citation, address `2(8)` for heldout-34.
  - Add held-out access control and independent review attestations; freeze temperature/reasoning and entitlements separately.
- EXT-01 remains prepared only; no classifications or findings invented.

## 4. Delivery readiness (parallel infra review)

Missing for standalone release: Dockerfile, Compose, PostgreSQL support/migrations, Terraform, CI, one-command install, reproducibility lockfiles, ZIP/inventory/SHA process, secret scan. SQLite-only with same-DB audit chain; tenant isolation unqualified. No Docker/CI/Terraform claims are made in the UI. R05/R06 remain pending.

## 5. Verdicts

- Local standalone demonstration: **CONDITIONAL GO** — app runs, workflow verifies, one UI validation defect fixed; release packaging and clean-machine reinstall still unproven.
- External engineering review: **BLOCKED** — independent R02 label review returned changes requested; EXT-01 owner review/freeze outstanding.
- ZIP release: **BLOCKED** — no installer, inventory, provenance, or independent R06 reproduction.
- Production regulatory use: **BLOCKED** — no independent legal adjudication, no production accuracy, no qualified tenancy, backup, or monitoring.

## 6. Remaining blockers and handoff

- R02: apply the seven label/gate fixes above, then independent re-review, freeze, entitlement/disclosure confirmation, and separate run authorization. Do not tune extraction against held-out failures.
- R03: legal ordering (Article 2(2)/Section B vs Article 5), 2026 amendments, unsupported Annex III coverage, route properties, incidents/suspension/reassessment/freshness.
- R05: Store protocol + Postgres, migrations, non-root container + Compose, sample env, Make wrappers, offline wheel/npm mirror.
- R06: clean-room install from extracted ZIP, inventory + SHA-256, secret scan, screenshots, separate local/external/production verdicts.

No commits were pushed in R04B. Uncommitted local changes: evidence-ID pattern fix, rebuilt `frontend/dist` (ignored), launch scripts, and this document.

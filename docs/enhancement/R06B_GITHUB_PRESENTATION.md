# AIRCE-R06B · GitHub Product Presentation and Modulos Submission

Baseline: `main@51bfc20` → this pass. No paid inference. No Wiki publication,
no registry push, no release publication. R02 held-out and EXT-01 remain blocked.

## 1. What this pass delivered

- **Visual README** (rewritten): screenshot-led walkthrough — overview,
  assessments, dossier, deterministic trace with citations, evaluation,
  cost, engineering, operations, security — plus architecture diagram
  (`docs/architecture.svg`), verification table, capability index and
  honest limitations. No affiliation with Modulos is implied.
- **Docker distribution verified**: multi-stage `Dockerfile` builds
  `airce:demo` (235 MB) from a clean context; container starts healthy as
  non-root `airce`, serves `/app/`, bootstraps 4 demo roles + 3 cases,
  rejects unauthenticated API use (401), exposes no secrets.
- **Host connectivity root-caused and fixed**: the first image bound
  uvicorn to container-loopback, which Docker-forwarded traffic never
  reaches — not a Docker Desktop defect (a plain `python http.server`
  container forwards fine on 127.0.0.1). Fixed to 0.0.0.0 inside the
  container; host exposure stays loopback-only via compose. Verified
  end-to-end from the host afterwards.
- **Email package**: `docs/submission/modulos-presentation.html` (495
  words, 5 screenshots, inline CSS, 700px, no JS/fonts) verified rendering
  in-browser; `MODULOS_EMAIL_PRESENTATION.md` (~600 words, absolute URLs);
  `AIRCE-Product-Overview.pdf` (719 KB, generated with reportlab, 5
  embedded figures + results table).
- **Canonical help**: 27 pages under `docs/help/` (single source; Wiki
  sync script consumes it). In-app Help page renders them offline as
  plain text.
- **CI**: `.github/workflows/ci.yml` (backend, frontend, regression,
  replay, load smoke, build + container smoke, basic secret scan) and a
  manual-only `publish.yml` (no auto-publish; dispatch = approval).
- **Release tooling**: `scripts/build-release.sh` (versioned ZIP +
  manifest + SHA-256) and `scripts/sync-wiki.sh` (Wiki tree builder).

## 2. Verification results (this pass)

| Check | Result |
| --- | --- |
| Backend tests | 89 passed |
| Frontend tests | 10 passed (3 API + 7 workbench, incl. Help render) |
| Frontend production build | Succeeds |
| Docker build (clean context) | `airce:demo` built, 235 MB |
| Container boot + health + bootstrap + auth | Verified from host after bind fix |
| Host→container browser path | Verified working |
| Wiki enabled on `origin` | **No** (no wiki ref; sync script detects and instructs) |
| GHCR image | Not published (approval required) |
| Release ZIP published | Not published (approval required) |
| R02 / EXT-01 paid execution | 0 requests; gates untouched |

The release script was exercised to validate it (artifact removed
afterwards; releases stay out of git via `.gitignore`).

## 3. Known deltas from the commission

- **Wiki**: not enabled on the repository, so nothing was pushed. The
  sync script builds a reviewable `wiki-out/` tree and prints enablement
  instructions. `docs/help/` is linked from the README instead — the
  submission does not depend on the Wiki.
- **Postgres profile / standard mode / registry image / release ZIP**:
  implemented as labelled-pending scaffolding only; not advertised as
  working and not executed.
- **Screenshots**: 11 committed under `docs/screenshots/`; all from the
  running app. README embeds 8; the email HTML embeds 5.

## 4. Handoff

Remaining owner decisions: enable Wiki (optional), run CI on push,
approve any registry/release publication, approve the email send.
R02/EXT-01 gates unchanged. Next: R06 final release qualification against
this packaged state.

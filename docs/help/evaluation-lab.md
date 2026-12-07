# Evaluation Laboratory

Separate dimensions, separate evidence:

- **Rule regression** — 28/28 deterministic cases on structured
  attestations (`python -m evaluation.run`). Rules agreeing with rules.
- **Live development extraction** — 21/24 decisive value matches on six
  authored dossiers; the contradiction failure and its bounded rerun are
  preserved (`evaluation/r01b/`).
- **Held-out evaluation** — 36 cases × 3 repeats × 2 models, planned and
  budgeted ($4.86 conservative) but **blocked**: labels unfrozen, no runs.
- **External benchmark** — 10 prepared scenarios, 0 runs.
- **Independent adjudication / production accuracy** — unmeasured.

`accept_all_grounded` vs `oracle_review` are two deterministic acceptance
policies over the same recorded response — never additional model calls,
never human judges. An independent review returned *changes requested*
before any freeze; see `docs/enhancement/R04B_PRODUCT_QUALIFICATION.md`.

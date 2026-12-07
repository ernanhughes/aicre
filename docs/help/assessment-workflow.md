# Assessment workflow

1. **Register an AI system** — create a use case (e.g. “Candidate ranking workflow”).
2. **Submit the dossier** — a natural-language description plus source excerpts with stable IDs. Unknown facts stay unknown; do not infer them.
3. **Run extraction or replay** — drafts explicitly run once. The fixture provider responds deterministically; cassettes replay recorded model output offline.
4. **Verify proposed facts** (Analyst) — accept or reject each source-bound proposal. Excerpt presence is not semantic proof.
5. **Resolve missing evidence** — deterministic targeted questions name the exact fact key and useful material; answer with a new revision.
6. **Read the classification** — outcome, rule trace, resolved citations, execution record.
7. **Reviewer decision** — a reviewer subject distinct from all contributors approves or rejects with a rationale.
8. **Export** — the assessment JSON (Export JSON) plus the audit history for the file.

Every transition is a transactional API call with role enforcement; the UI only renders it.

# AIRCE enhancement brief

Audience: the coding agent that will implement these changes. Owner: Ernan Hughes.
Purpose: turn AIRCE into a follow-up submission for the Modulos Senior AI Product Engineer interview (Option B, deep) that proves what was said in the interview.

Read this whole file before changing anything. Work through the workstreams in priority order. Commit each task as a separate commit with a clear message, so the owner can review each one.

---

## 1. Context: what the submission has to prove

Option B as set by Modulos: *"Design or build an agent that assesses whether an AI use case is high-risk under the EU AI Act. Cover its inputs and tools, legal citations, human decision points, evaluation before and after release, and production quality and cost monitoring."*

In the interview the owner committed to the following. The repository must back up each point with working code and measured evidence.

| Interview commitment | Current state | Gap |
| --- | --- | --- |
| **Interpretation:** "The AI extracts structured facts from the use case, identifies uncertainty and requests missing evidence." | The default provider only extracts from one hard-coded string (`FIXTURE_TEXT`). The live provider exists but was only tested with a mocked transport. Its proposals can never become facts, so every fact has to be typed in by hand as an operator attestation with an exact quote. Evidence requests are generic sentences. | **Critical.** The "agent" is effectively absent. AIRCE is currently a rule engine over hand-entered facts. |
| **Determination:** a deterministic, versioned rule engine | Done and solid (`rules.py`, pinned snapshot digest, replay). | Minor (see P1). |
| **Authority:** an authorised human owns the final classification | Done (roles, review transitions, audit chain). | No separation of duties between the editor and the reviewer subject. |
| "Evaluate each component independently" | Only the rule engine is evaluated. Extraction never is. | **Critical.** |
| "Replace or upgrade models without silently changing regulatory rules" | Versions are recorded. No model has ever run. | No model comparison has been done. |
| Test corpus with "straightforward, ambiguous, statutory exceptions, missing information and adversarial inputs" | 28 cases. 26 are structured attestations that already encode the answer. 2 use descriptions. | **Critical.** The evaluation is circular (see section 2). |
| "Particular attention to false negatives" | "0 critical false clearances", but only on inputs where the operator attested the right facts. | False clearances in practice come from wrong facts, and that is never tested. |
| Monitor recall and false negatives against independently reviewed assessments | `independently_labelled_high_risk_recall: None` | There is no way to record independent adjudication. |
| "Whether cited evidence actually supports the conclusion" | The check is only that the quote is a substring of the source. | No semantic support check. |
| Cost per completed assessment | `cost_usd` is always `None` for the live provider. | No pricing and no measured cost. |
| "Independently sample approved assessments" | Absent | Missing. |
| "Suspend the affected classification pathway" on a critical failure | Described in `docs/PRODUCTION.md` only. | Not implemented. |
| Regression testing before changing models, prompts or rules | An evaluator exists. There is no CI. | No pipeline. |
| Owning the coding agent's output | `ENGINEERING_REVIEW.md` says the review "was performed in the same coding session", meaning the agent reviewed itself. | Needs a real human review record (see section 6). This is the owner's job, not yours. |

The interview also exposed weaknesses this repository should counter: no Azure, Terraform or deployment experience was shown (Modulos's stack is Python, FastAPI, PostgreSQL, Azure, Terraform, Docker and Kubernetes), and the owner said he reviews agent code "almost without review".

## 2. Overall verdict

**Strong, keep it:** the intelligence/determination/authority split; the pinned regulatory snapshot with its digest; the decision trace with resolved citations; abstention as a first-class outcome; the revision model; the hash-chained audit with fingerprint verification inside the review transaction; deterministic replay; the lease-based run ownership; the prompt-injection boundary; and honest "remaining limits" sections.

**Weak, must change:**

1. **The evaluation is circular.** The corpus feeds the rule engine facts such as `annex_iii_use: recruitment` and `material_influence: true`, then checks that the result is `HIGH_RISK`. The same session wrote the rules and the labels. A 28/28 score therefore shows only that the rule tree agrees with itself. A Modulos reviewer will see this within minutes.
2. **The hard problem is untouched.** In practice the risk lies in turning a messy description of a use case into the correct facts, above all `annex_iii_use`, `profiling_natural_persons` and the Article 6(3) conditions. A wrong `annex_iii_use: none` gives a clean `NOT_HIGH_RISK` with a valid trace and valid citations. Nothing currently measures how often that happens.
3. **The docs claim more than the code does.** `INTERVIEW.md` says "ready to demonstrate in the interview", but the interview is over. `PRODUCTION.md` describes controls that don't exist.

## 3. Hard rules for the implementing agent

1. **The model never decides.** Model output may only *propose* facts. Every proposed fact must be grounded in an exact quote from a supplied source, and a named human must accept it before it becomes an established fact. The rule engine stays deterministic and model-free.
2. **No invented evidence.** Do not write results, costs, latencies or label provenance you did not actually produce. If a live run was not performed, the report says "not run". Failing results get reported, not tuned away.
3. **Never write in the owner's voice about his own review.** Do not write "I reviewed…" or "I rejected…" statements on his behalf. Prepare material for him to annotate (section 6).
4. **The held-out set is sacred.** Once the held-out corpus is committed and hashed, do not change prompts, rules or code to fix held-out failures. Record them instead. Iterate on the dev split only.
5. **Keep everything green.** The existing 46 tests must keep passing. Every new behaviour gets a test.
6. **No scope creep.** No new Annex III areas, no new Article 5 practices, no UI framework, no Article 50 or GPAI work. Breadth is not what's missing.
7. **The legal text is pinned.** Do not edit `airce/regulatory.json` except where a task below says to. If you do, update the digest and the reason, and flag the change for the owner to review.
8. **Secrets** come only from the environment. Never commit keys, cassettes containing auth headers, or `.sqlite3` files.

## 4. Workstreams

Effort estimates assume a capable coding agent and an owner who reviews each commit.

### P0-A: A live, provider-agnostic extraction agent (about half a day)

The goal is that a natural-language description goes in and grounded, reviewable proposed facts come out, with real token usage and cost.

1. Replace `OpenAIProvider` with `ChatCompletionsProvider(base_url, api_key, model, price_in_per_mtok, price_out_per_mtok)`. Any OpenAI-compatible endpoint should work: OpenAI, DeepSeek, OpenRouter, a local server. Configure it through environment variables (`AIRCE_LLM_BASE_URL`, `AIRCE_LLM_MODEL`, `AIRCE_LLM_PRICE_IN`, `AIRCE_LLM_PRICE_OUT`). Keep the paid-call authorisation guard.
2. Compute `cost_usd` from the reported usage multiplied by the configured price. If usage is missing, record `None`, not zero.
3. Improve the extraction prompt (and bump `PROMPT_VERSION`):
   - give a short definition per fact key, written in plain language and paraphrasing the pinned provisions;
   - say that "unsupported" or an omitted claim is preferred to guessing;
   - ask for one uncertainty string per fact the model could not ground.
   Keep the instruction-injection defence.
4. Add **recorded cassettes**: every live call writes `{request_hash, model, prompt_version, response, usage}` to `evaluation/cassettes/<model>/<request_hash>.json`, without auth headers. A `CassetteProvider` replays them, so the evaluator and CI run with no key and no cost. If a cassette is missing, the case reports `cassette_missing`; it must never fall back to a live call silently.
5. **Proposed facts become accept-able**:
   - add `POST /assessments/{id}/proposals/{fact_key}/accept` and `/reject`, each with a rationale, restricted to a new `analyst` role or to the editor. Accepting converts the proposal into an attestation (origin `model_proposal_accepted`, actor recorded) inside a new revision;
   - write an audit event for each accept and reject;
   - the reviewer still approves the final classification;
   - add a separation-of-duties check: the reviewer subject must differ from whoever accepted the facts and created the draft. Test it.

   This turns the agent into the product: description → proposals → human fact acceptance → deterministic classification → human approval.
6. Tests: mocked-transport tests for cost calculation, cassette record and replay, accept/reject audit, and separation of duties.

### P0-B: An independent natural-language evaluation (about one day, mostly corpus writing)

The goal is to measure the system where it can actually fail.

1. Create `evaluation/nl_corpus/` with 40–60 cases split into `dev/` (about 40%) and `heldout/` (about 60%). Each case contains:
   - `description`, written the way a product owner or procurement form would write it: 40–300 words. It must **not** use the AI Act's vocabulary or fact-key names (no "Annex III", "profiling", "material influence"). Mix in vague, verbose and misleading phrasing;
   - optional supporting `evidence` documents;
   - `expected_outcome`, plus `acceptable_outcomes` (for example, abstaining is acceptable on genuinely ambiguous cases);
   - `expected_facts`, covering only the decisive keys;
   - `category`, one of: `straightforward`, `ambiguous`, `article_6_3_exception`, `missing_information`, `adversarial` (injection, euphemism, downplaying) and `near_miss` (cases that look high-risk but are not, and the reverse);
   - `label_source`, with a citation for each label: the Annex III wording, the Commission guidelines on prohibited practices (February 2025), or the Commission guidelines on Article 6 high-risk classification **if published (verify first; do not cite them otherwise)**. Where the label is the owner's own judgement, write exactly that.

   Target mix: at least 30% ambiguous, near-miss or adversarial cases; at least 8 cases where a careless reading gives a **false clearance**.
2. **Freeze before running.** Commit the corpus and write `evaluation/nl_corpus/MANIFEST.json` with the SHA-256 of each file, before the first live run. The evaluator refuses to run held-out cases if the hashes don't match.
3. Extend `evaluation/run.py`, or add `evaluation/run_nl.py`, to run each case through extraction and classification under two acceptance policies:
   - `accept_all_grounded`: every valid, grounded proposal is accepted. This is the worst case, a reviewer who rubber-stamps;
   - `oracle_review`: proposals are accepted only where they match `expected_facts`. This is the upper bound with a perfect reviewer.
4. Report the following metrics per split, per model and per policy:
   - per-fact extraction precision, recall and the rate of "unsupported" or abstained facts;
   - the outcome confusion matrix;
   - **the false-clearance rate**: expected `HIGH_RISK` or `POTENTIALLY_PROHIBITED` but proposed `NOT_HIGH_RISK`, `OUT_OF_SCOPE` or `ARTICLE_6_EXCEPTION_CANDIDATE`. This is the headline number;
   - unnecessary abstention, meaning abstaining where a clear answer was expected;
   - the invalid-quote rate;
   - cost per assessment and p50/p95 latency;
   - **run-to-run variance**: run each held-out case at least 3 times per model and report the share of cases whose outcome changes.
5. Run at least **two models**, one cheap (for example DeepSeek) and one stronger, and report quality against cost. The owner pays for these runs and records the date. The total should be a few dollars; print an estimate before running and require confirmation.
6. Write the report to `evaluation/nl_results.json` and a human-readable `evaluation/NL_REPORT.md`. The report must include the worst failures, quoted with explanations. Do not soften them.
7. Keep the existing structured corpus, but rename it in the docs as the **rule-engine unit corpus** and stop presenting 28/28 as a headline accuracy result.

### P0-C: Targeted evidence requests (about two hours)

The interview promised that the agent "requests missing evidence".

1. In a `requests.py` module, map each `FactKey` and each failure reason (missing, disputed, unsupported value, invalid quote) to a specific question for the operator. Each question names the provision it serves and what kind of document would settle it. For example, for `profiling_natural_persons` with the value missing: *"Does the system evaluate or predict aspects of individuals, such as performance, behaviour or reliability, from their personal data? Provide the data inventory or model card section that lists the input features. (Art. 6(3), Art. 3(52))"*
2. The `INSUFFICIENT_EVIDENCE` result returns `evidence_requests: [{fact_key, reason, question, provisions}]`, ordered by which fact blocks the decision earliest in the trace.
3. Make the questions deterministic templates. The model may not write them.
4. Test them against the decision trace order.

### P1-A: Harden the rule engine (about half a day)

1. **Property and invariant tests** using `hypothesis` over the fact space:
   - a clearance outcome (`NOT_HIGH_RISK`, `OUT_OF_SCOPE` or `ARTICLE_6_EXCEPTION_CANDIDATE`) is never produced while a fact that the clearance's trace depends on is missing or disputed;
   - setting `profiling_natural_persons=True` on any Annex III case never produces `ARTICLE_6_EXCEPTION_CANDIDATE`;
   - monotonicity: flipping `significant_risk_of_harm` or `material_influence` from False to True never lowers risk;
   - every citation in every result resolves in the snapshot;
   - `classify` is pure: the same input always gives the same output.
2. **Check the order of the Section B route and Article 5.** At present the Section B machinery route returns `HIGH_RISK` before Article 5 screening runs. This is defensible only if Article 2(2), as amended, really limits which provisions apply to Section B systems. The owner must decide either to document the legal basis (with the provision text) and add a test that pins the behaviour, or to move Article 5 screening ahead of every route. Do not decide this yourself; leave a clearly marked `DECISION NEEDED` note.
3. **Pathway suspension**:
   - add a `suspensions` table and `POST /admin/suspensions` (reviewer or admin role) keyed by route or Annex III cohort, with a reason;
   - while a suspension is active, any assessment hitting that route abstains with the reason `pathway_suspended`;
   - audit and test it. This implements what `PRODUCTION.md` currently only describes.
4. **Independent adjudication**:
   - add `POST /assessments/{id}/adjudications`, restricted to a new `adjudicator` role, which must be a different subject from the reviewer, recording an independent outcome;
   - add `GET /sampling/next` to return a random approved assessment not yet adjudicated, stratified by outcome;
   - `metrics.py` then fills `independently_labelled_high_risk_recall` and the false-negative rate from adjudications, with counts and a note when n is small.
5. **Semantic support check** (optional; do it if time allows, because it links to the owner's published hallucination research):
   - add a `SupportVerifier` that asks a *different* model whether a quote supports `key=value` and returns `supported`, `unsupported` or `unclear`. It is **advisory only**: it raises an issue and never establishes a fact;
   - plant 8–10 misleading-but-substring-valid quotes in the dev corpus and report the verifier's detection rate.

### P1-B: Delivery, deployment and CI (about half a day)

This counters the interview's weak answer on cloud and delivery.

1. **Container**: a multi-stage `Dockerfile` (python:3.13-slim, non-root user, healthcheck), plus `docker-compose.yml` with the API and **PostgreSQL**.
2. **PostgreSQL store**:
   - introduce a `Store` protocol and add `PostgresStore` alongside `SqliteStore` (`AIRCE_DATABASE_URL`). Use `psycopg` 3, with `SELECT … FOR UPDATE` and serializable transactions to replace `BEGIN IMMEDIATE`;
   - the audit append-only rule becomes a trigger, or a role without UPDATE/DELETE grants;
   - run the existing store tests against both backends (Postgres in CI via a service container).
3. **CI** (`.github/workflows/ci.yml`): ruff, pytest on both backends, the structured evaluator, and the NL evaluator **on cassettes**. Fail the build when an acceptance gate fails. Upload the result JSON files as artifacts.
4. **Terraform** (`infra/azure/`):
   - provision Azure Container Apps, Azure Database for PostgreSQL Flexible Server, Key Vault for the LLM key and bearer tokens, a Log Analytics workspace, and a managed identity;
   - run `terraform fmt -check` and `terraform validate` in CI;
   - **do not apply** unless the owner explicitly decides to and pays. The README must say either "validated, not deployed" or give the deployment date and URL, whichever is true.
5. **Observability**: structured JSON logs carrying the assessment id, run id, model, prompt version, tokens, cost and latency. Expose the existing `/metrics` summary unchanged, plus a Prometheus-format endpoint for the operational counters.
6. **Cross-platform setup**: a `Makefile` (or `justfile`) with `setup`, `test`, `eval`, `eval-nl`, `demo` and `up`. Bash instructions come first in the README; keep the PowerShell ones in a collapsed section.

### P2: Presentation (about two hours, done last)

1. **`README.md`**, one screen long:
   - what AIRCE is, in two sentences;
   - the architecture diagram;
   - `make demo` output, showing one messy description go through proposals, acceptance, classification with a trace and citations, then approval;
   - a results table from `NL_REPORT.md` (held-out set, both models, both policies, false-clearance rate, cost per assessment);
   - known limits;
   - links.
2. Replace `INTERVIEW.md` with **`SUBMISSION.md`**:
   - say plainly that this is a post-interview follow-up to the Option B plan given in the interview;
   - map each interview commitment (the table in section 1) to the code and evidence that now covers it, or to "not done", with the reason;
   - remove "ready to demonstrate in the interview".
3. Merge `ENGINEERING_REVIEW.md` into **`AGENT_OWNERSHIP.md`** (see section 6).
4. Move `docs/modulos-mcp.json` to `docs/appendix/` and link it once.
5. Fix the naming: the folder is `aicre`, the package and docs are `airce`. Pick `airce` and rename the GitHub repo to match.
6. Cut the docs by at least a third. Hedged legal-style prose reads as padding. Every limitation stays, but in shorter sentences.

## 5. Acceptance checklist (definition of done)

- [ ] `make test`: all tests pass on SQLite and Postgres, including the new property tests.
- [ ] `make eval`: the rule-engine corpus passes.
- [ ] `make eval-nl` (cassettes): runs with no API key and reproduces `nl_results.json` exactly.
- [ ] `nl_results.json` contains real live runs for at least 2 models, with run dates, costs, variance and held-out hashes matching `MANIFEST.json`.
- [ ] The false-clearance rate is reported for both acceptance policies, and failures are quoted in `NL_REPORT.md`.
- [ ] Proposal accept/reject, separation of duties, pathway suspension and adjudication all exist, are audited and are tested.
- [ ] `INSUFFICIENT_EVIDENCE` results carry targeted `evidence_requests`.
- [ ] `docker compose up` gives a working API against Postgres; `make demo` runs end to end.
- [ ] CI is green on GitHub; `terraform validate` passes.
- [ ] README, SUBMISSION and AGENT_OWNERSHIP are rewritten. No claim lacks a matching artifact.
- [ ] The Section B / Article 5 ordering is decided by the owner and documented.

## 6. Owner-only tasks (Ernan). The agent must not do these.

1. **Real review of the agent's code.** This is what Modulos's role is built around ("you are the named human owner of the coding agents you run"), and the weakest point of the interview.
   - The agent should produce `docs/review_queue.md`: one entry per commit, with the diff summary, risky areas and the questions a reviewer should ask.
   - **You** then read the diffs and write `AGENT_OWNERSHIP.md` in your own words: at least 5 concrete entries of what you changed, rejected or sent back and why, each with a commit hash. Make the changes yourself in separate commits authored by you, so the history shows it.
   - Three honest entries beat ten generated ones. A reviewer who asks you about any entry should get a fluent answer.
2. **Label sanity check.** Read every held-out label and its `label_source` before freezing. Mark any you're unsure of as `acceptable_outcomes` including abstention rather than guessing.
3. **The Section B / Article 5 decision** (P1-A.2).
4. **Paid runs.** Approve the cost estimate and run the live evaluation.
5. **Practise explaining it.** Be ready to explain the false-clearance number, the worst failure, and why the model can't approve anything, without notes.
6. **Send it.** Push to a public GitHub repo and email jobs@modulos.ai with a short note:
   - it follows up the Option B deep plan from your interview on 7 December 2026;
   - give the link;
   - give three sentences on results, including the false-clearance rate and cost per assessment;
   - give one sentence on what's not done.

## 7. What not to do

- Do not let a model set `established_facts`, choose an outcome or write citations.
- Do not tune on held-out failures, delete hard cases, or relabel after seeing results.
- Do not add legal coverage, a frontend framework, agents with tools or web browsing, or RAG over the regulation. Retrieval is not the bottleneck here; fact accuracy is.
- Do not raise headline numbers by counting abstentions as correct where a clear answer was expected.
- Do not let documentation describe a control the code doesn't implement.

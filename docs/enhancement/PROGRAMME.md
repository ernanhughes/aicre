# AIRCE standalone release programme

The target is **AIRCE — AI Risk Classification & Evidence Workbench**, a standalone Modulos post-interview follow-up. A risk analyst should be able to install the application, register an intended use, submit evidence, verify model proposals, answer targeted questions, review the deterministic trace, record authorised decisions and export an auditable report. The evaluation, monitoring and audit screens must use recorded data.

The release programme supersedes the earlier ecosystem roadmap. AIRCE ships its own frontend, backend, evidence contracts, demo data, tests and installation instructions. Mission Control, Stephanie, Worker, Writer, Check, Cultivation and other owner projects are neither dependencies nor prerequisites. Ecosystem adapters, integrations, autonomous remediation, expanded regulatory coverage and live Azure deployment are outside the submission scope.

## Commissions and acceptance

| Commission | Depends on | Acceptance evidence |
| --- | --- | --- |
| **AIRCE-02A · Preserve and reproduce** | AIRCE-01 interview revision and independent brief | Exact baseline commit, fresh archived run, implementation gap ledger and review queue. [Baseline](BASELINE.md) · [Verification](verification.json) |
| **AIRCE-R01 · Intelligence and evidence workflow** | Preserved baseline | External, local, fixture and cassette modes. Versioned prompts, source binding, deadlines, retries, prices, budgets and safe replay. Analyst acceptance creates a revision reviewed by a distinct subject. Deterministic evidence requests, end-to-end offline demonstration and a review packet. |
| **AIRCE-R01B · Live intelligence qualification** | Owner-accepted R01 engineering scope | Six development-only dossiers, actual local inference with preserved failures, correctly grounded proposals and a live-response-based walkthrough of verification, classification and distinct reviewer authority. Keep these cases out of R02 and EXT-01. |
| **AIRCE-R02 · Natural-language evaluation** | R01B intelligence evidence and R01 workflow | 24 development and 36 held-out dossiers, including at least eight dangerous false-clearance opportunities. Independent label review before freeze, separate extraction and classification metrics, accept-all-grounded and oracle policies, at least two model configurations and three held-out repeats each. Run metered experiments only after approved labels, frozen hashes and approved entitlement/data/spend gates. Preserve failures, raw results and cassettes. [Current preparation and owner gate](R02.md) |
| **AIRCE-R03 · Governance assurance** | Retained R02 qualification evidence and R01 authority controls | Route-specific properties and mutations, independent adjudication, stratified sampling, suspension/reinstatement, incidents, reassessment, freshness and five measured monitoring dimensions. Prepare the owner decision for Article 2(2)/Article 5 ordering before any behavior change. Track whether revised rules require new independent qualification. |
| **AIRCE-R04 · Standalone workbench** | Qualified R01 workflow and R02/R03 evidence interfaces | FastAPI plus React/TypeScript/Vite, or a suitable existing frontend if surfaced. Verify browser-based inventory, assessment and evidence workflow, authorised decisions, report export, evaluations, monitoring, audit and settings. Ship sanitised examples and labelled offline replay in the UI. |
| **AIRCE-R05 · Delivery and deployment** | R04 web build, R01 offline replay and R03 operational contracts | SQLite/PostgreSQL parity, migrations, non-root Docker Compose, secure sample config, cross-platform launch scripts and clean-room offline install. Local and CI results are recorded separately. Validate Azure Terraform without running apply. |
| **AIRCE-R06 · Independent release qualification** | Accepted R01–R05 | Independent reviewer reproduces clean install and actual browser assessment and export. Verify no private runtime dependencies. Produce audited versioned ZIP, inventory and SHA-256, secret and sensitive-data scan, and repeat installation from the extracted archive. Provide screenshots, concise post-interview submission and separate local demo, external review and production verdicts. |

### AIRCE-EXT-01 · External governance benchmark

Evidence acquisition can run alongside R01 in a separate file scope. Pin public sources, check licence terms, keep hypothetical deployment scenarios explicit and prepare references independently of the model inputs. The owner reviews the candidate references and freeze before any benchmark execution. Use the actual AIRCE extraction and review workflow only after the R01 gate, and apply the separate paid-run gate if needed. Keep controlled evidence variants separate from upstream observations. Preserve first-run failures before considering any changes to AIRCE.

Run EXT-01 after live-model qualification and the R02 experiment, once the owner approves and freezes its separate references. R04 includes an External Assessments section for pinned repositories, deployment assumptions, excerpts, model proposals and errors, analyst verification, legal reasoning, safeguards, evidence requests, costs, latencies, and reviewer status. Compare original and controlled variants from actual benchmark records. Ship a labelled offline replay in the standalone ZIP. Upstream projects remain read-only inputs. Reports distinguish regulatory classification from readiness, public evidence gaps from established deficiencies, and controlled remediations from upstream changes.

Each commission gets a reviewed diff, actual verification evidence, tracked residual risks and recorded acceptance before release progression. The 28 original cases remain the deterministic rule-engine unit corpus. The pinned catalog and coverage stay bounded during release qualification. Keep held-out labels out of implementation and prompt tuning. Where changes follow examination of held-out failures, preserve the original run and use fresh independent qualification data to support new performance claims. [Findings ledger](ledger.json) · [Owner review queue](../review_queue.md)

## Read-only references considered

These are design precedents from the baseline inspection. The release will carry its own implementation, configuration and fixtures.

| Local reference | Relevant pattern |
| --- | --- |
| `worker@9ff6fee` · pricing and usage records | Requested versus resolved identity, pricing provenance and missing-versus-zero cost. |
| `stephanie@69b055f3` · model routing | Explicit provider config, locality and privacy boundaries. |
| `llm-capture@f1a7827` · normalisation and redaction | Usage normalisation and sensitive-field filtering. Record cassettes directly inside AIRCE. |
| `alive@88282273` · model destination and schemas | Explicit approved destinations and canonical schema validation patterns. |
| `aitest@cb160e5` · benchmark runner | Machine-readable benchmark conventions with AIRCE-specific false-clearance metrics. |
| `mission@709b324`, `workbench@ff842a6` · evidence and capability contracts | Typed evidence, explicit unknowns and qualification status. |

No dependencies were imported or external repositories modified during the baseline inspection.

## Owner gates

- Approve label sources, final held-out labels and freeze. Determine who holds the answers independently of implementation.
- Approve provider data handling and retention, actual cost estimates and paid execution. Approve default model promotion separately.
- Decide Section B versus Article 5 ordering after the legal review packet.
- Inspect material changes and record ownership in your own words. Select a reviewer distinct from the main implementer for R06.
- Decide whether to send, publish or deploy the qualified release. The ZIP is a local deliverable. Public distribution, email and metered infrastructure require separate authority.

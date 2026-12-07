# AIRCE owner review queue

This queue gives the owner diffs and verification points to inspect. A technical finding and a recorded human acceptance are separate records. The owner writes any accountability statement and acceptance rationale.

| Commit or review item | Change and evidence | Questions for the owner |
| --- | --- | --- |
| `d85bf5f` | Repository bootstrap. The baseline prototype followed in `3e82612`. | Does the baseline refer to the correct repository and submission lineage? |
| `3e82612` | Initial FastAPI, extraction, rules, review, ledger and captured Modulos discovery. [Original engineering review](ENGINEERING_REVIEW.md) | Trace which inputs enter the rule engine and which identity can record an approval. Review the boundaries of fixture behavior. |
| `c2d7ad1` | Catalog pinning and transactional audit verification before review. [Tests](../tests/test_airce.py) | Walk through catalog corruption and stored-proposal tampering tests. Which threat still requires an external audit anchor? |
| `3b805c9` | Evaluation and replay evidence, stale approval monitoring, workflow and production docs. [Original results](../evaluation/results.json) | Which assertions are scenario regressions? Which operational signals still have no independent labels? |
| `b6c6672` | Documentation index and metrics semantics. [Production guide](PRODUCTION.md) | Can a reader distinguish an unavailable metric from observed zero cost or zero failures? |
| `9b43479` | Interview submission and precise structured/fixture evidence split. [Interview artefact](../INTERVIEW.md) | Confirm the reported operating mode and provisional claims against the dated evidence. |
| `ade44cd` · AIRCE-02A | [Source and rerun](enhancement/BASELINE.md), [ledger](enhancement/ledger.json), [standalone release programme](enhancement/PROGRAMME.md). | Confirm scope, preservation of the original evidence, documented limits, and the next R01 review checkpoint. |
| `ff65ff0` · AIRCE-R01 | [Review packet](enhancement/R01.md), [workflow evidence](enhancement/r01-demo.json), [provider qualification](enhancement/PROVIDERS.md), and [failure evidence](enhancement/r01-local-smoke.json). | Owner accepted the bounded engineering scope on 7 December 2026. Successful live extraction remains an R01B gate. |
| `2e07bc7` · AIRCE-EXT-01 | [Source, dossier and reference pack](EXTERNAL_ASSESSMENT_REPORT.md). | Review the hypothetical scenarios, source gaps, provisional outcomes and the fair-treatment criteria before freeze. |
| AIRCE-R01B · live intelligence | [Live experiment, limits and independent review packet](enhancement/R01B.md). | Inspect the live quotes and their acceptance trail, including the initial contradiction failure. Confirm that scripted reviewer actions are labelled and that R02 and EXT-01 remain gated. |
| AIRCE-R02 · comparative intelligence | [Owner label-review packet](../evaluation/r02/OWNER_REVIEW_PACKET.md), [budget and config](../evaluation/r02/proposed_execution_estimate.json), [current result status](../evaluation/r02/results.json), and [R02 handoff](enhancement/R02.md). | Review all proposed facts, legal citations, acceptable uncertainty and the 25 held-out false-clearance opportunities. Confirm provider workload entitlement and data policy. The USD 5 ceiling is authorized, but no held-out labels are frozen and no R02 inference has run. |

## Decisions awaiting owner record

- **AIRCE-02A** — Technical verdict is conditional go. Review the preserved revision and note any corrections.
- **R01B** — Review actual model proposals, development failures and the walkthrough evidence. Any metered run requires separate approval.
- **EXT-01** — Approve the candidate sources and reference assessments, then record the freeze and authorised execution mode.
- **R02** — Review the draft corpus and cost estimate. Independently approve and freeze labels/configuration, confirm provider entitlement and disclosure policy, then authorize the held-out run.
- **R03** — Decide and record the unresolved Section B and Article 5 ordering after reviewing the legal packet.
- **R06** — Record personal engineering choices, select independent release review and decide any distribution once evidence is complete.

For each completed commission, record the reviewed commit, material engineering decision, evidence checked, any requested correction, and whether to accept, reject or request another pass. Record the decision and rationale in the owner's own words.

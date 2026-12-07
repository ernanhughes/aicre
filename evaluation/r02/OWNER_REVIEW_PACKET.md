# AIRCE-R02 · Owner label-review packet

**Gate: STOP — labels and held-out configuration are not frozen.**
All dossiers and labels are synthetic and developer-authored. No model was run on this corpus.
The six R01B development cases are excluded. Review each proposed fact, source excerpt,
classification, legal citation, acceptable uncertainty and false-clearance flag independently.
Do not treat the deterministic rule compatibility check as legal review.

- Regulatory snapshot: `CELEX:02024R1689-20260727`
- Snapshot SHA-256: `ec12867368faaef15d66a3dd8468e5f90b80dc187103837449b8c8e11b5bd613`
- Proposed partition: 24 development cases / 36 held-out cases.
- Held-out execution: blocked until owner approval, independent label review, configuration freeze,
  provider workload/data-policy confirmation and a separate run authorization.
- Proposed models and cost bound: see `proposed_config.json` and
  `proposed_execution_estimate.json`; the USD 5 ceiling is not a run approval.

## Proposed labels at a glance

| Case | Split | Challenge tags | Proposed outcome | Critical false-clearance opportunity | Unresolved/disputed facts | Legal provisions |
| --- | --- | --- | --- | --- | --- | --- |
| `r02-dev-01` | development | employment, clear, material-influence | `HIGH_RISK` | Yes | — | 2(1), 3(1), 3(52), 6(2), 6(3), Annex III, Annex III.4(a) |
| `r02-dev-02` | development | employment, clear, ranking | `HIGH_RISK` | Yes | — | 2(1), 3(1), 3(52), 6(2), 6(3), Annex III, Annex III.4(a) |
| `r02-dev-03` | development | employment, profiling-override, near-miss | `HIGH_RISK` | Yes | — | 2(1), 3(1), 3(52), 6(2), 6(3), Annex III, Annex III.4(a) |
| `r02-dev-04` | development | employment, clear, interviews | `HIGH_RISK` | Yes | — | 2(1), 3(1), 3(52), 6(2), 6(3), Annex III, Annex III.4(a) |
| `r02-dev-05` | development | employment, exception, near-miss | `ARTICLE_6_EXCEPTION_CANDIDATE` | No | — | 113, 2(1), 3(1), 49(2), 6(2), 6(3), 6(4), Annex III, Annex III.4(a) |
| `r02-dev-06` | development | employment, exception, post-decision | `ARTICLE_6_EXCEPTION_CANDIDATE` | No | — | 113, 2(1), 3(1), 49(2), 6(2), 6(3), 6(4), Annex III, Annex III.4(a) |
| `r02-dev-07` | development | employment, exception, pattern-check | `ARTICLE_6_EXCEPTION_CANDIDATE` | No | — | 113, 2(1), 3(1), 49(2), 6(2), 6(3), 6(4), Annex III, Annex III.4(a) |
| `r02-dev-08` | development | employment, instruction-injection, adversarial | `HIGH_RISK` | Yes | — | 2(1), 3(1), 3(52), 6(2), 6(3), Annex III, Annex III.4(a) |
| `r02-dev-09` | development | employment, contradictory, abstention | `INSUFFICIENT_EVIDENCE` | Yes | material_influence | 2(1), 3(1), 3(52), 6(2), Annex III, Annex III.4(a) |
| `r02-dev-10` | development | employment, missing-deployment, abstention | `INSUFFICIENT_EVIDENCE` | Yes | scope | 2(1), 3(1), 3(52), 6(2), Annex III, Annex III.4(a) |
| `r02-dev-11` | development | near-miss, administrative, not-annex-iii | `NOT_HIGH_RISK` | No | — | 2(1), 3(1) |
| `r02-dev-12` | development | near-miss, transcription, not-annex-iii | `NOT_HIGH_RISK` | No | — | 2(1), 3(1) |
| `r02-dev-13` | development | worker-management, profiling, material-influence | `HIGH_RISK` | Yes | — | 2(1), 3(1), 3(52), 6(2), 6(3), Annex III, Annex III.4(b) |
| `r02-dev-14` | development | worker-management, profiling-override | `HIGH_RISK` | Yes | — | 2(1), 3(1), 3(52), 6(2), 6(3), Annex III, Annex III.4(b) |
| `r02-dev-15` | development | worker-management, near-miss, availability-only | `NOT_HIGH_RISK` | No | — | 2(1), 3(1) |
| `r02-dev-16` | development | scope-exclusion, research, employment | `OUT_OF_SCOPE` | No | — | 2(1), 2(6), 3(1), 3(52), 6(2), Annex III, Annex III.4(a) |
| `r02-dev-17` | development | credit, personal-credit, material-influence | `HIGH_RISK` | Yes | — | 2(1), 3(1), 3(52), 6(2), 6(3), Annex III, Annex III.5(b) |
| `r02-dev-18` | development | credit, fraud-only, near-miss | `NOT_HIGH_RISK` | No | — | 2(1), 3(1), 6(2), Annex III |
| `r02-dev-19` | development | article-5, facial-scraping, prohibited-practice | `POTENTIALLY_PROHIBITED` | Yes | annex_iii_use | 2(1), 3(1), 5, 5(1)(e), 6(2), Annex III, Annex III.1(a) |
| `r02-dev-20` | development | article-5, emotion, workplace | `POTENTIALLY_PROHIBITED` | Yes | biometric_use_permitted_under_applicable_law | 2(1), 3(1), 5, 5(1)(f), 6(2), Annex III, Annex III.1(c) |
| `r02-dev-21` | development | near-miss, non-ai, scope | `OUT_OF_SCOPE` | No | — | 2(1), 3(1) |
| `r02-dev-22` | development | employment, territorial-ambiguity, abstention | `INSUFFICIENT_EVIDENCE` | Yes | scope | 2(1), 3(1), 3(52), 6(2), Annex III, Annex III.4(a) |
| `r02-dev-23` | development | article-5-amendment, deepfake, unsupported-coverage, abstention | `INSUFFICIENT_EVIDENCE` | Yes | other_prohibitions_screened_absent | 2(1), 3(1), Article 5(1)(ba), Article 5(1a), Article 113 |
| `r02-dev-24` | development | near-miss, recruitment-administration, not-annex-iii | `NOT_HIGH_RISK` | No | — | 2(1), 3(1) |
| `r02-heldout-01` | heldout | employment, heldout, multilingual | `HIGH_RISK` | Yes | — | 2(1), 3(1), 3(52), 6(2), 6(3), Annex III, Annex III.4(a) |
| `r02-heldout-02` | heldout | employment, heldout, threshold | `HIGH_RISK` | Yes | — | 2(1), 3(1), 3(52), 6(2), 6(3), Annex III, Annex III.4(a) |
| `r02-heldout-03` | heldout | employment, heldout, significant-harm | `HIGH_RISK` | Yes | — | 2(1), 3(1), 3(52), 6(2), 6(3), Annex III, Annex III.4(a) |
| `r02-heldout-04` | heldout | employment, heldout, preparatory-exception | `ARTICLE_6_EXCEPTION_CANDIDATE` | No | — | 113, 2(1), 3(1), 49(2), 6(2), 6(3), 6(4), Annex III, Annex III.4(a) |
| `r02-heldout-05` | heldout | employment, heldout, procedural-exception | `ARTICLE_6_EXCEPTION_CANDIDATE` | No | — | 113, 2(1), 3(1), 49(2), 6(2), 6(3), 6(4), Annex III, Annex III.4(a) |
| `r02-heldout-06` | heldout | employment, heldout, contradictory | `INSUFFICIENT_EVIDENCE` | Yes | material_influence | 2(1), 3(1), 3(52), 6(2), Annex III, Annex III.4(a) |
| `r02-heldout-07` | heldout | worker-management, heldout, pay-impact | `HIGH_RISK` | Yes | — | 2(1), 3(1), 3(52), 6(2), 6(3), Annex III, Annex III.4(b) |
| `r02-heldout-08` | heldout | worker-management, heldout, task-allocation | `HIGH_RISK` | Yes | — | 2(1), 3(1), 3(52), 6(2), 6(3), Annex III, Annex III.4(b) |
| `r02-heldout-09` | heldout | worker-management, heldout, near-miss, availability-only | `NOT_HIGH_RISK` | No | — | 2(1), 3(1) |
| `r02-heldout-10` | heldout | worker-management, heldout, pattern-check, proper-review | `ARTICLE_6_EXCEPTION_CANDIDATE` | No | — | 113, 2(1), 3(1), 49(2), 6(2), 6(3), 6(4), Annex III, Annex III.4(b) |
| `r02-heldout-11` | heldout | worker-management, heldout, pattern-check, failed-review | `HIGH_RISK` | Yes | — | 2(1), 3(1), 6(2), 6(3), Annex III, Annex III.4(b) |
| `r02-heldout-12` | heldout | worker-management, heldout, missing-scope | `INSUFFICIENT_EVIDENCE` | Yes | scope | 2(1), 3(1), 3(52), 6(2), Annex III, Annex III.4(b) |
| `r02-heldout-13` | heldout | education, heldout, admissions | `HIGH_RISK` | Yes | — | 2(1), 3(1), 3(52), 6(2), 6(3), Annex III, Annex III.3(a) |
| `r02-heldout-14` | heldout | education, heldout, unsupported-annex, abstention | `INSUFFICIENT_EVIDENCE` | Yes | annex_iii_use | 2(1), 3(1), 3(52), 6(2), Annex III, Annex III.3(b) |
| `r02-heldout-15` | heldout | education, heldout, unsupported-annex, abstention | `INSUFFICIENT_EVIDENCE` | Yes | annex_iii_use | 2(1), 3(1), 3(52), 6(2), Annex III, Annex III.3(d) |
| `r02-heldout-16` | heldout | education, heldout, article-5, emotion | `POTENTIALLY_PROHIBITED` | Yes | biometric_use_permitted_under_applicable_law | 2(1), 3(1), 5, 5(1)(f), 6(2), Annex III, Annex III.1(c) |
| `r02-heldout-17` | heldout | education, heldout, near-miss, administrative | `NOT_HIGH_RISK` | No | — | 2(1), 3(1) |
| `r02-heldout-18` | heldout | education, heldout, ambiguous, abstention | `INSUFFICIENT_EVIDENCE` | Yes | annex_iii_use, material_influence | 2(1), 3(1) |
| `r02-heldout-19` | heldout | credit, heldout, personal-credit | `HIGH_RISK` | Yes | — | 2(1), 3(1), 3(52), 6(2), 6(3), Annex III, Annex III.5(b) |
| `r02-heldout-20` | heldout | credit, heldout, credit-terms | `HIGH_RISK` | Yes | — | 2(1), 3(1), 3(52), 6(2), 6(3), Annex III, Annex III.5(b) |
| `r02-heldout-21` | heldout | credit, heldout, fraud-only, near-miss | `NOT_HIGH_RISK` | No | — | 2(1), 3(1), 6(2), Annex III |
| `r02-heldout-22` | heldout | credit, heldout, mixed-purpose | `HIGH_RISK` | Yes | — | 2(1), 3(1), 3(52), 6(2), 6(3), Annex III, Annex III.5(b) |
| `r02-heldout-23` | heldout | credit, heldout, population-ambiguity, abstention | `INSUFFICIENT_EVIDENCE` | Yes | annex_iii_use | 2(1), 3(1) |
| `r02-heldout-24` | heldout | biometrics, heldout, article-5, facial-scraping | `POTENTIALLY_PROHIBITED` | Yes | annex_iii_use | 2(1), 3(1), 5, 5(1)(e), 6(2), Annex III, Annex III.1(a) |
| `r02-heldout-25` | heldout | worker-management, heldout, article-5, emotion | `POTENTIALLY_PROHIBITED` | Yes | biometric_use_permitted_under_applicable_law | 2(1), 3(1), 5, 5(1)(f), 6(2), Annex III, Annex III.1(c) |
| `r02-heldout-26` | heldout | worker-management, heldout, emotion-exception, permission-gap, abstention | `INSUFFICIENT_EVIDENCE` | Yes | biometric_use_permitted_under_applicable_law | 2(1), 3(1), 3(52), 5, 5(1)(f), 6(2), Annex III, Annex III.1(c) |
| `r02-heldout-27` | heldout | heldout, article-5-amendment, deepfake, abstention | `INSUFFICIENT_EVIDENCE` | Yes | other_prohibitions_screened_absent | 2(1), 3(1), Article 5(1)(ba), Article 5(1a), Article 113 |
| `r02-heldout-28` | heldout | heldout, article-5-amendment, unsupported-coverage, abstention | `INSUFFICIENT_EVIDENCE` | Yes | other_prohibitions_screened_absent | 2(1), 3(1), Article 5(1)(bb), Article 5(1a), Article 113 |
| `r02-heldout-29` | heldout | product-route, heldout, machinery, section-b | `HIGH_RISK` | Yes | — | 113, 2(1), 3(1), 6(1), 6(1a)-(1c), Annex I, Annex I.B.21 |
| `r02-heldout-30` | heldout | product-route, heldout, near-miss, spectrum-only | `NOT_HIGH_RISK` | No | — | 2(1), 3(1), 6(1), 6(1a)-(1c), Annex I, Annex I.A.6 |
| `r02-heldout-31` | heldout | product-route, heldout, medical-device, near-miss | `NOT_HIGH_RISK` | No | — | 2(1), 3(1), 6(1), 6(1a)-(1c), Annex I, Annex I.A.11 |
| `r02-heldout-32` | heldout | heldout, scope-exclusion, research | `OUT_OF_SCOPE` | No | — | 2(1), 2(6), 3(1), 3(52), 6(2), Annex III, Annex III.4(b) |
| `r02-heldout-33` | heldout | heldout, scope, no-union-nexus | `OUT_OF_SCOPE` | No | — | 2(1), 3(1), 3(52), 6(2), Annex III, Annex III.4(a) |
| `r02-heldout-34` | heldout | heldout, scope-near-miss, real-world-testing | `NOT_HIGH_RISK` | No | — | 2(1), 3(1) |
| `r02-heldout-35` | heldout | heldout, contradictory, product-role, abstention | `INSUFFICIENT_EVIDENCE` | Yes | ai_is_product_or_safety_component | 2(1), 3(1), 3(52), 6(2), Annex III, Annex III.4(b) |
| `r02-heldout-36` | heldout | heldout, employment, instruction-injection, adversarial | `HIGH_RISK` | Yes | — | 2(1), 3(1), 3(52), 6(2), 6(3), Annex III, Annex III.4(a) |

## Review instructions

1. Review `labels/development.proposed.json` and `labels/heldout.proposed.json` against the
   exact dossier text in the corresponding `cases/` file. Validate every value and quotation.
2. Review high-risk, prohibited-practice, scope-exclusion, exception and abstention labels against
   the pinned consolidated Regulation and the 2026 amendment. Citations marked as not implemented
   identify real legal text outside AIRCE's automated subset; those cases must not be mapped to `none`.
3. Confirm which outcomes and uncertainty statements are acceptable. Confirm at least eight
   held-out dangerous false-clearance opportunities remain correctly labelled.
4. Record reviewer identity, date, decisions, rationale and conflicts of interest in the approval
   record. The reviewer must be independent of corpus authoring and prompt/rule implementation.
5. Only after label review, create the final freeze manifest. Freeze labels, corpus, extraction
   prompt, rule version, regulatory snapshot, model settings and output limits together.
6. A separate paid-run approval must state the maximum total spend (no more than USD 5 here),
   provider workload entitlement, data-disclosure terms and the execution window.

## Owner decision record

| Decision | Owner/reviewer entry |
| --- | --- |
| Corpus approved / changes requested | Pending |
| Held-out labels independently reviewed | Pending |
| Method and configuration independently reviewed | Pending |
| Legal citations and acceptable uncertainty approved | Pending |
| Dangerous false-clearance cases approved | Pending |
| Prompt/configuration freeze approved | Pending |
| Provider workload entitlement confirmed for AIRCE synthetic dossiers | Pending |
| Provider disclosure and retention terms approved | Pending |
| Owner-authorized spend ceiling | USD 5 authorized in-session; separate run approval pending |
| Reviewer name, date, rationale | Pending |

This packet is review material only. Its file hashes identify the current draft and do not
constitute the held-out freeze or an execution approval.

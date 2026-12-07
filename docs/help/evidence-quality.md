# Evidence quality

Inspired by the owner's Hallucination Energy work, AIRCE measures the
claim↔evidence relationship without claiming that research programme:

- valid source attribution (exact quote at the cited source),
- invalid source references (rejected: `invalid_source_or_value`),
- unsupported proposals (never established),
- missing decisive facts, contradictory evidence, uncertainty handling.

These are kept as separate rates — there is no composite hallucination
score, and semantic support stays `not_adjudicated` until independent
claim-level review exists. An optional independent model verifier may one
day give advisory assessments; it could never establish facts or authorise
classifications, and no models are trained in this project.

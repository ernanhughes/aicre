# Evidence submission

A dossier has free-text fields (description, jurisdiction, deployer role,
affected persons, decisions influenced, human involvement) and a source
list. Each source needs a stable ID (`[-A-Za-z0-9_]{1,60}`), a label and the
exact excerpt text. Quotes in model proposals must occur verbatim at the
cited source, or AIRCE rejects them.

Data policy per dossier: `local_only` (default) or `sanitized_external`
(only after review). External profiles refuse `local_only` dossiers rather
than silently disclosing them. Operator uncertainties are recorded
alongside — they block classification until resolved, by design.

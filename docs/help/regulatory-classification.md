# Regulatory classification

Classification is executable law, not model output. The versioned rule
engine (`airce-rules/1.3`, snapshot `CELEX:02024R1689-20260727`) evaluates:
AI-system definition and Union nexus (Art. 2–3), prohibited practices
(Art. 5, implemented subset), product route (Art. 6(1), Annex I), listed
uses (Art. 6(2), Annex III), and exception conditions with the profiling
override (Art. 6(3)).

Outcomes: `OUT_OF_SCOPE`, `POTENTIALLY_PROHIBITED`, `HIGH_RISK`,
`ARTICLE_6_EXCEPTION_CANDIDATE`, `NOT_HIGH_RISK`, `INSUFFICIENT_EVIDENCE`.
Any conflict, invalid evidence or reported uncertainty blocks a proposal
and yields targeted evidence requests instead. `replay` reproduces any
completed classification deterministically.

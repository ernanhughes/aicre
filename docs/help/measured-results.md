# Measured results

Current `main`, all offline unless stated (2026-12-07):

| Check | Result |
| --- | --- |
| Backend tests | 89 passed |
| Frontend tests | 10 passed |
| Deterministic rule regression (28 structured cases) | 28/28 |
| Browser workflow (dossier → run → approve → audit) | Verified live |
| Live development extraction (Muse Spark, 6 dossiers) | 21/24 decisive facts |
| Offline cassette replay | Verified, no model traffic |
| Docker image build (`airce:demo`, ~235 MB) | Verified from clean context |
| Demo container (healthy, non-root, auth enforced) | Verified in-container |
| Host→container browser path | Verified after bind fix |
| External benchmark (10 scenarios) | Prepared only, 0 runs |
| Held-out evaluation (216 planned requests) | Blocked, 0 runs, $0 spent |
| Independent legal / production accuracy | Unmeasured |

Software tests are not presented as regulatory proof. Budgets are
token-value exposure, never invoices.

# Performance

Measured, bounded, and never extrapolated. `python -m evaluation.load_test
--assessments N` exercises the deterministic API path (create draft + run)
against an isolated temporary database with the fixture provider: no model
traffic, no persistent changes. It reports p50/p95 latency, error counts
and audit verification.

Live-model latency is a separate, unmeasured dimension here; provider
responses report their own timings per execution record. Do not present
local SQLite numbers as production capacity.

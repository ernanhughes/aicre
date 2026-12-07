# Backend and database

FastAPI + SQLite. One `Store` owns use cases, assessment revisions and an
append-only audit ledger (triggers reject updates/deletes; every row is
hash-chained and fingerprinted, verified transactionally). Budget ledgers
reserve-then-settle per request with aggregate caps.

This is a single-host prototype by design: no connection pooling, no
`FOR UPDATE`, no migrations, no Postgres backend (see [Deployment](deployment.md)).
The offline load probe (`python -m evaluation.load_test`) measures only the
deterministic path; results are local and never extrapolated.

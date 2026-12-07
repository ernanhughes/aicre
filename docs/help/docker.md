# Docker installation

## Default offline demo

```sh
docker compose up --build
# open http://127.0.0.1:8000/app/
```

This builds the `airce:demo` image (multi-stage: Node builds the React
workbench, Python serves API + UI), starts one loopback-only container as a
non-root user, and runs the fixture/cassette provider. No credentials, no
network egress for inference, no host database.

Verified 2026-12-07: image builds from a clean clone, container reports
healthy, `/healthz` returns demo mode, demo bootstrap seeds 4 roles and 3
example cases, unauthenticated API calls return 401. Host port-forwarding
could not be exercised in the verification environment (Docker Desktop
proxy limitation); in-container checks all passed.

## Profiles

- `docker compose --profile standard up --build` — standard mode layout
  (SQLite file volume). **Pending:** backend Postgres support (R05).
- `docker compose --profile postgres up --build` — Postgres service only.
  **Pending:** no AIRCE backend connects to it yet.

## Publishing

Prebuilt images (`ghcr.io/ernanhughes/airce`) are **not published**.
The publish workflow (`.github/workflows/publish.yml`) requires explicit
owner dispatch and approval. Do not treat any image tag as released.

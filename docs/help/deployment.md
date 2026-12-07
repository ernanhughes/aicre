# Deployment

## Demo (verified)

```sh
docker compose up --build   # then http://127.0.0.1:8000/app/
```

Multi-stage image (`airce:demo`, ~235 MB): Node builds the React UI from
the committed lockfile, Python serves API + UI as non-root `airce`, demo
mode forces fixture/cassette providers on an isolated database, health
check on `/healthz`. Verified: build from clean context, healthy start,
bootstrap, auth enforcement, no secret env vars. Host-port forwarding in
the verification environment required an app-side bind fix (uvicorn must
listen on 0.0.0.0 inside the container; host exposure stays loopback-only
via `127.0.0.1:8000`).

## Without Docker

`./start-demo.sh` / `.\start-demo.ps1` — same demo guarantees, Python 3.13
+ Node 22 required for the first build.

## Not yet qualified

Postgres service/profile, standard-mode volumes, TLS, CI-built registry
images, Azure/Terraform, and release-ZIP clean-room install are pending
(R05/R06). The compose file ships their shape marked pending — not as
working deployments.

## Troubleshooting

- `docker compose up` port conflict: stop any local server on 8000 first.
- Blank page at `/app/`: rebuild (`docker compose build --no-cache`) or
  run `npm run build` locally so `frontend/dist` exists for non-Docker runs.
- Demo shows old data: press **Reset demo data** (isolated database only).

# Quick start

No API key is needed for the default offline demonstration.

## Docker (recommended)

```sh
git clone https://github.com/ernanhughes/aicre.git
cd aicre
docker compose up --build
```

Then open http://127.0.0.1:8000/app/ and choose **Start Demonstration**.

## Without Docker

Prerequisites: Python 3.13 and Node.js 22 (for the first build only).

```powershell
.\start-demo.ps1
```

```sh
./start-demo.sh
```

The launcher builds the frontend once, starts the API on loopback-only
`127.0.0.1:8000`, generates temporary demo identities and seeds curated
example assessments. Paid inference is disabled in demo mode.

See [Docker installation](docker.md) and [Troubleshooting](../PRODUCTION.md).

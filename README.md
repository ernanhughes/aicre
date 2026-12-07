# AIRCE · AI Risk Classification & Evidence Workbench

AIRCE is a standalone application for preparing and reviewing evidence-backed EU AI Act classifications. The preserved [interview baseline](docs/enhancement/BASELINE.md) and current [standalone release programme](docs/enhancement/PROGRAMME.md) record the original results and the work toward the Modulos follow-up.

## Run locally

Use Python 3.13 and PowerShell from the repository root.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:AIRCE_EDITOR_TOKEN = [guid]::NewGuid().ToString('N') + [guid]::NewGuid().ToString('N')
$env:AIRCE_REVIEWER_TOKEN = [guid]::NewGuid().ToString('N') + [guid]::NewGuid().ToString('N')
$env:AIRCE_IDENTITIES = @{
  'editor-demo' = @{ role = 'editor'; token = $env:AIRCE_EDITOR_TOKEN }
  'reviewer-demo' = @{ role = 'reviewer'; token = $env:AIRCE_REVIEWER_TOKEN }
} | ConvertTo-Json -Compress
$server = Start-Job -ArgumentList $PWD.Path -ScriptBlock {
  param($repo)
  Set-Location -LiteralPath $repo
  & .\.venv\Scripts\python.exe -m uvicorn airce.api:app_factory --factory --host 127.0.0.1 --port 8000
}
```

Open [local API documentation](http://127.0.0.1:8000/docs) once startup completes. Use `Receive-Job $server -Keep` to see the startup log. The [API examples](docs/API.md) run in the same PowerShell session and cover structured intake and evidence requests. Use `Stop-Job $server` to stop the server. The default database is `airce.sqlite3`. Set `AIRCE_DB` before startup to choose another file. Without configured identities, the API denies access to data and workflow endpoints.

## Workbench UI

The React/TypeScript workbench runs separately during development and is served by FastAPI after a production build:

```powershell
cd frontend
npm ci
npm run dev
```

Open the Vite URL shown in the terminal. The development server proxies API requests to `http://127.0.0.1:8000`. To build the standalone UI into `frontend/dist` and serve it from the API, run:

```powershell
npm run build
```

Then open `http://127.0.0.1:8000/app/`. The recorded R01B cassette walk-through is available in read-only mode without an API token or provider traffic. Live workspace operations require an API token configured for an existing AIRCE role. The UI keeps that token in memory only; provider credentials remain server-side.

For a bounded offline performance check with no model traffic, run `python -m evaluation.load_test --assessments 20` from the repository root. It uses an isolated temporary database and the fixture provider only.

Run `python -m evaluation.demo_workflow` with the project environment to exercise synthetic cassette replay, source verification, a targeted evidence request, a new revision and authorised approval entirely offline. See [R01 configuration and verification](docs/enhancement/R01.md) for local and external OpenAI-compatible endpoints and the role-specific workflow.

## Evaluate

```powershell
.\.venv\Scripts\python.exe -m pytest -q --junitxml="$env:TEMP/airce-junit.xml"
.\.venv\Scripts\python.exe -m evaluation.run --junit "$env:TEMP/airce-junit.xml"
```

The evaluator writes [results.json](evaluation/results.json) and returns nonzero if a measured gate fails. Use `--output` to write a separate report. The evaluation uses a [separate synthetic corpus](evaluation/corpus.json), with developer-authored labels. Timings cover the local assessment pipeline. Real-world legal accuracy requires independent adjudication.

## Documentation and evidence

| Topic | Repository references |
| --- | --- |
| Interview submission and measured results | [Interview report](INTERVIEW.md), [evaluation results](evaluation/results.json), [synthetic corpus](evaluation/corpus.json) |
| Interpretation, determination and reviewer authority | [Architecture and replay](docs/ARCHITECTURE.md), [API examples](docs/API.md) |
| Supported legal routes and application dates | [Regulatory coverage](docs/REGULATORY.md), [pinned coverage manifest](airce/regulatory.json) |
| Metrics, release gates and incident response | [Production monitoring and strategy](docs/PRODUCTION.md) |
| Public Modulos discovery and read-only calls | [Live MCP transcript with schemas, requests and responses](docs/modulos-mcp.json) |
| Implementation corrections and remaining limits | [Engineering review](docs/ENGINEERING_REVIEW.md), [test suite](tests/test_airce.py) |
| Standalone release and current evidence | [Release programme](docs/enhancement/PROGRAMME.md), [R01 review packet](docs/enhancement/R01.md), [provider qualification](docs/enhancement/PROVIDERS.md), [owner review queue](docs/review_queue.md) |
| R02 and release handoffs | [Owner label-review packet](evaluation/r02/OWNER_REVIEW_PACKET.md), [prepared result status](evaluation/r02/results.json), [cost estimate](evaluation/r02/proposed_execution_estimate.json), [versioned result contracts](evaluation/contracts/v1/), [R02 report](docs/enhancement/R02.md), [R03 governance handoff](docs/enhancement/R03_HANDOFF.md), [R04 frontend handoff](docs/enhancement/R04_HANDOFF.md) |
| External open-source benchmark | [Prepared cases, controlled variants and execution gates](docs/EXTERNAL_ASSESSMENT_REPORT.md) |

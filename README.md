# AI Risk Classification Engine

AIRCE-01 is a reference implementation for proposing and reviewing EU AI Act classifications. It combines evidence-backed intake, a deterministic decision trace and authenticated human review. See the [interview submission](INTERVIEW.md) for the measured results and the [architecture](docs/ARCHITECTURE.md) for the decision boundaries.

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

The exact-text fixture in the API example enables a reproducible extraction demonstration. Other descriptions can be submitted with attested evidence, or queued for additional evidence. The optional OpenAI transport requires an explicitly authorised operator, `AIRCE_PROVIDER=openai`, `AIRCE_AUTHORIZE_PAID_CALLS=yes`, `AIRCE_OPENAI_API_KEY` and `AIRCE_OPENAI_MODEL`. It can transmit dossier excerpts to the provider. The default path is local and offline.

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

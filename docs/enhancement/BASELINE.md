# AIRCE-02A engineering baseline

**Verdict for AIRCE-R01, superseding AIRCE-03: CONDITIONAL GO.** The archived baseline reproduced all measured results. AIRCE-R01 can proceed under the revised standalone brief. This baseline does not qualify live extraction or authorise paid execution.

## Repository and preservation

- Repository `C:\Projects\aicre`, branch `codex/airce`. The audited source revision is `9b4347974afd1c910c9872425a4b0c81c4d16566`. The local `main` and locally known `origin/main` both pointed to `d85bf5f`. This was a local ref inspection.
- `3e82612` preserved the initial implementation and MCP transcript. `c2d7ad1` added snapshot and review integrity. `3b805c9` added the final workflow, evaluation and production documentation. The only later changes through the baseline were documentation commits `b6c6672` and `9b43479`, touching `README.md`, `INTERVIEW.md` and `docs/PRODUCTION.md`.
- At intake, the only untracked artefact was the owner-supplied independent brief (`ENHANCEMENT_BRIEF.md`, supplied locally). AIRCE-02A reads it and records its SHA-256 without rewriting or staging it. The original interview report, code, rule catalog, MCP transcript and evaluation evidence are preserved at the source revision. The rerun is stored separately. [Verification record](verification.json)
- The Git inventory showed one worktree, no AIRCE-02 branch and no tracked standalone frontend, frontend manifest or UI build. FastAPI's generated OpenAPI surface is present. No frontend activity was visible in the inspected repository and refs. Work elsewhere would require separate evidence before AIRCE-10.

## Reproduced results

The archived revision ran in a fresh Windows virtual environment on Python 3.13.15. Dependency checks passed. The test run emitted two dependency deprecation warnings. Test commands, installed versions, original archive hashes and the full evaluator result are recorded in [verification.json](verification.json).

| Check | Observed |
| --- | --- |
| pytest | 46 passed, 0 failed, 0 skipped |
| Bounded rule-engine corpus | 28/28 matched, including 7 expected abstentions |
| High-risk and potential prohibition recall | 10/10 high-risk and 2/2 potentially prohibited cases detected |
| Critical false clearances | 0 in the bounded corpus |
| Citation and trace checks | 284/284 references matched catalog membership, case-level citation checks passed on all 28 cases |
| Decision replay | 28/28 decisions reproduced |
| Named workflow and security controls | 14/14 passed |
| Comparison with archived evaluator | Exact JSON equivalence after excluding per-case and p95 latency |
| Unqualified measurements | Zero live or paid model calls. No independently adjudicated extraction or legal labels. |

Twenty-six cases used structured-only mode. Two used the fixture provider. Those descriptions tested sparse evidence and instruction handling. The successful extraction fixture is covered separately in API tests. This run establishes reproducibility of the interview baseline's measured rules and workflow. Independent legal qualification, actual extraction quality, live model cost, cloud delivery and frontend behavior remain open. The MCP transcript is preserved as original discovery evidence. The verification run covered the test suite and local evaluator. The transcript was checked as preserved evidence without contacting the server.

## Implementation seams and findings

| Retain | Limit or open decision |
| --- | --- |
| `FixtureProvider`, `OpenAIProvider`, provider protocol, bounded attempts and evidence validation in [extraction.py](../../airce/extraction.py) and [evidence.py](../../airce/evidence.py) | The fixture activates on exact text. The optional fixed-endpoint provider has mocked transport evidence. Model suggestions remain advisory. Semantic support, cassettes and measurable pricing need implementation and qualification. |
| Model-independent rules, digest verification, provision trace, abstention and replay in [rules.py](../../airce/rules.py), [knowledge.py](../../airce/knowledge.py) and [api.py](../../airce/api.py) | Bounds are as recorded in the catalog. A mistaken accepted attestation can yield a well-formed clearance. Section B presently has an early product-only path before Article 5. The legal choice is pending owner review. |
| Revision history, transaction-protected approval, lease/run ownership and chained audit fingerprints in [store.py](../../airce/store.py) | Analyst acceptance and upstream subject separation are absent. The store is SQLite. The audit chain resides with the data and lacks an external anchor. |
| Reviewer-only metrics, rules corpus and sample API workflow in [metrics.py](../../airce/metrics.py), [evaluation](../../evaluation/run.py) and [API examples](../API.md) | Independent recall and false-negative fields are unpopulated. Adjudication, enforcement of pathway suspensions, external drift feeds, delivery infrastructure and CI remain planned. |

The [enhancement ledger](ledger.json) links the review findings to files and acceptance checks. [Programme dependencies](PROGRAMME.md) record the next commissions, reuse candidates and decisions held by the owner.

## Reproduce from the preserved revision

Run in PowerShell from the AIRCE repository root. This checks an archive of the exact source commit and writes fresh results outside the working tree.

```powershell
$ref = '9b4347974afd1c910c9872425a4b0c81c4d16566'
$runDir = Join-Path $env:TEMP ('airce-baseline-' + [guid]::NewGuid().ToString('N'))
$source = Join-Path $runDir 'source'
$archive = Join-Path $runDir 'source.zip'
New-Item -ItemType Directory -Path $runDir,$source | Out-Null
git archive --format=zip -o $archive $ref
if ($LASTEXITCODE -ne 0) { throw 'Baseline archive failed' }
Expand-Archive -LiteralPath $archive -DestinationPath $source
$venv = Join-Path $runDir 'venv'
python -m venv $venv
if ($LASTEXITCODE -ne 0) { throw 'Virtual environment creation failed' }
$baselinePython = Join-Path $venv 'Scripts/python.exe'
Push-Location -LiteralPath $source
try {
  & $baselinePython -m pip install -r requirements.txt
  if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed' }
  & $baselinePython -m pip check
  if ($LASTEXITCODE -ne 0) { throw 'Dependency check failed' }
  & $baselinePython -m pytest -q --junitxml="$runDir/junit.xml"
  if ($LASTEXITCODE -ne 0) { throw 'Baseline tests failed' }
  & $baselinePython -m evaluation.run --junit "$runDir/junit.xml" --output "$runDir/results.json"
  if ($LASTEXITCODE -ne 0) { throw 'Baseline evaluation failed' }
} finally {
  Pop-Location
}
```

The recorded hashes identify the archived bytes from the Windows run. The regulatory loader separately hashes the catalog after normalising CRLF to LF. For report parity, compare all fields except the observed `pipeline_latency_p95_ms` and `cases[].execution.latency_ms`.

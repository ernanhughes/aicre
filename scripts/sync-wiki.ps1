<#
.SYNOPSIS
  Sync canonical docs/help/ pages to the AIRCE GitHub Wiki checkout.

.DESCRIPTION
  Canonical source is docs/help/ in the main repository. This script converts
  those pages for the separate Wiki git repository
  (https://github.com/ernanhughes/aicre.wiki.git):
    - copies every docs/help/*.md page (filenames preserved),
    - rewrites relative image/document links so they render inside the Wiki,
    - generates Home.md, _Sidebar.md and _Footer.md,
    - verifies internal links, screenshot references and secret hygiene.

  Default mode only updates the working tree of the Wiki checkout so changes
  can be reviewed (git status/diff) before publication. Use -CommitAndPush to
  commit and push in one step.

.PARAMETER WikiDir
  Wiki checkout directory. Defaults to the sibling ..\aicre.wiki.

.PARAMETER DryRun
  Build the Wiki tree into a temporary preview directory and verify it,
  without touching WikiDir.

.PARAMETER CommitAndPush
  Commit the synced files and push to the Wiki remote. Requires an explicit
  owner decision for every publication; never enabled by default.

.PARAMETER Message
  Commit message used with -CommitAndPush.
#>
[CmdletBinding()]
param(
  [string]$WikiDir = "",
  [switch]$DryRun,
  [switch]$CommitAndPush,
  [string]$Message = "Sync Wiki from docs/help/ canonical source"
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$SourceDir = Join-Path $RepoRoot "docs/help"
$RawBase = "https://raw.githubusercontent.com/ernanhughes/aicre/main"
$BlobBase = "https://github.com/ernanhughes/aicre/blob/main"
$WikiUrl = "https://github.com/ernanhughes/aicre/wiki"

if (-not (Test-Path $SourceDir)) { throw "Canonical source missing: $SourceDir" }
$Sources = Get-ChildItem (Join-Path $SourceDir "*.md") | Sort-Object Name
if ($Sources.Count -eq 0) { throw "No Markdown pages found in $SourceDir" }

if ([string]::IsNullOrWhiteSpace($WikiDir)) {
  $WikiDir = Join-Path (Split-Path -Parent $RepoRoot) "aicre.wiki"
}

$OutDir = $WikiDir
if ($DryRun) {
  $OutDir = Join-Path ([System.IO.Path]::GetTempPath()) "opencode/wiki-preview"
  if (Test-Path $OutDir) { Remove-Item $OutDir -Recurse -Force }
}

function Convert-WikiLinks([string]$Text) {
  $t = $Text
  # Screenshots stay in the main repo; Wiki embeds them via absolute raw URLs.
  $t = $t -replace '\]\(docs/screenshots/', "]($RawBase/docs/screenshots/"
  # Cross-links inside the help set become Wiki page links: docs/help/foo.md -> foo
  $t = $t -replace '\]\(docs/help/([A-Za-z0-9_.-]+)\.md((?:#[^)]*)?)\)', ']($1$2)'
  # Same-directory help links already work; normalise explicit ./ prefixes.
  $t = $t -replace '\]\(\./([A-Za-z0-9_.-]+)\)', ']($1)'
  # Links to deeper repo docs become absolute blob links (any extension: md, json, ...).
  $t = $t -replace '\]\(\.\./(ARCHITECTURE\.md|API\.md|REGULATORY\.md|PRODUCTION\.md|ENGINEERING_REVIEW\.md)((?:#[^)]*)?)\)', "]($BlobBase/docs/`$1`$2)"
  $t = $t -replace '\]\(\.\./enhancement/([A-Za-z0-9_./-]+?)\)', "]($BlobBase/docs/enhancement/`$1)"
  $t = $t -replace '\]\(\.\./enhancement/([A-Za-z0-9_./-]+?\.md)((?:#[^)]*)?)\)', "]($BlobBase/docs/enhancement/`$1`$2)"
  $t = $t -replace '\]\(docs/(ARCHITECTURE\.md|API\.md|REGULATORY\.md|PRODUCTION\.md|ENGINEERING_REVIEW\.md)((?:#[^)]*)?)\)', "]($BlobBase/docs/`$1`$2)"
  $t = $t -replace '\]\(docs/submission/([A-Za-z0-9_./-]+?)\)', "]($BlobBase/docs/submission/`$1)"
  # In-app served evidence paths become repo tree links in Wiki context.
  $t = $t -replace '\]\(/reference/docs/([A-Za-z0-9_./-]+?)\)', "]($BlobBase/docs/`$1)"
  $t = $t -replace '\]\(/reference/r01b/([A-Za-z0-9_./-]+?)\)', "]($BlobBase/evaluation/r01b/`$1)"
  return $t
}

$Pages = @{}
foreach ($f in $Sources) {
  $Pages[$f.BaseName] = Convert-WikiLinks (Get-Content $f.FullName -Raw -Encoding UTF8)
}

$HomeText = @'
# AIRCE · AI Risk Classification & Evidence Workbench

**From unstructured evidence to defensible AI governance decisions.**

AIRCE is a standalone follow-up implementation of the Modulos Senior AI
Product Engineer practical exercise (Option B): *assess whether an AI use
case is high-risk under the EU AI Act*. You describe an AI system in plain
language; language-model intelligence proposes evidence-backed facts,
deterministic rules derive the regulatory route, and authorised humans
verify and approve — every step recorded, replayable, and auditable.

This project is an independent engineering demonstration. It is not
affiliated with or endorsed by Modulos.

> **Try it — one command, no API key:** `git clone https://github.com/ernanhughes/aicre.git`,
> `cd aicre`, `docker compose up --build`, then open
> **http://127.0.0.1:8000/app/** and press **Start Demonstration**.
> Start with [Quick Start](quickstart) and the [Guided Demonstration](five-minute-demo).

## Product tour

![AIRCE overview with one-click offline demonstration](https://raw.githubusercontent.com/ernanhughes/aicre/main/docs/screenshots/01-overview.png)

**1 · Understand it in 30 seconds.** The Overview with a Start Demonstration
panel: temporary demo identities on an isolated database, no tokens, no setup.
A hiring manager explores real role enforcement in minutes.

![Assessment inventory with three preloaded demo cases](https://raw.githubusercontent.com/ernanhughes/aicre/main/docs/screenshots/02-assessments.png)

**2 · From dossier to decision.** A runnable draft, an abstention awaiting
evidence, and an approved HIGH_RISK recruitment case. Propose, verify,
determine, authorise — with the audit trail to prove it.
See [Assessment Workflow](assessment-workflow).

![Deterministic classification trace with resolved citations](https://raw.githubusercontent.com/ernanhughes/aicre/main/docs/screenshots/04-classification-trace.png)

**3 · Deterministic, inspectable reasoning.** The model never classifies:
versioned rules evaluate scope, prohibitions, Annex routing and exception
conditions, each step resolved to pinned regulatory provisions.
See [Regulatory Classification](regulatory-classification).

![Evaluation Lab with regression, development matches and blocked held-out](https://raw.githubusercontent.com/ernanhughes/aicre/main/docs/screenshots/05-evaluation-lab.png)

**4 · Measured intelligence.** Rule regression 28/28; first live development
run 21/24 decisive facts with preserved failures; held-out evaluation honestly
**blocked** until labels are independently reviewed and frozen.
See [Evaluation Laboratory](evaluation-lab) and [Measured Results](measured-results).

![Security and audit page with role enforcement and integrity limits](https://raw.githubusercontent.com/ernanhughes/aicre/main/docs/screenshots/08-security-audit.png)

**5 · Trust boundaries.** Role matrix, separation-of-duties enforcement,
disclosure controls and an explicit integrity boundary: tenant isolation,
audit anchoring and production identity are **not implemented**.
See [Security Boundaries](security-boundaries).

All screenshots are captured from the running application and stored in the
[main repository screenshots folder](https://github.com/ernanhughes/aicre/tree/main/docs/screenshots).

## Documentation map

- **Getting started:** [Help Index](index) · [Quick Start](quickstart) ·
  [Docker Installation](docker) · [Guided Demonstration](five-minute-demo)
- **User guide:** [Assessment Workflow](assessment-workflow) ·
  [Evidence Submission](evidence-submission) ·
  [Fact Verification](fact-verification) ·
  [Regulatory Classification](regulatory-classification) ·
  [Human Review](human-review) ·
  [External Project Assessments](external-projects)
- **Intelligence and evaluation:** [Model Providers](model-providers) ·
  [API Key Configuration](api-key-configuration) ·
  [Evaluation Laboratory](evaluation-lab) · [Evidence Quality](evidence-quality) ·
  [Cost Explorer](cost-explorer)
- **Engineering:** [Architecture](architecture) ·
  [Backend and Database](backend-database) ·
  [Coding-Agent Accountability](agent-accountability) ·
  [Performance](performance) · [Failure Recovery](failure-recovery)
- **Security and deployment:** [Authentication and Roles](authentication-roles) ·
  [Security Boundaries](security-boundaries) · [Deployment](deployment)
- **Modulos demonstration:** [Practical Exercise](practical-exercise) ·
  [Capability Index](capability-index) · [Measured Results](measured-results) ·
  [Known Limitations](limitations)

## What is demonstrated, and what is not

Completed and measurable: natural-language dossier intake, source-bound fact
proposals, analyst verification, deterministic classification with citations,
independent reviewer approval, evaluation and cost accounting, failure
handling, audit, Docker demo distribution. Pending qualification: held-out
evaluation (blocked), external benchmark verdicts (prepared only),
independent legal accuracy (unmeasured), production deployment (not qualified).
See [Known Limitations](limitations) — no production regulatory qualification
is claimed anywhere in AIRCE.

## Canonical source

These pages are generated from `docs/help/` in the
[main repository](https://github.com/ernanhughes/aicre). Do not edit them
here; propose documentation changes against the canonical source and
re-synchronise. The same pages are served offline inside the application Help
page. Screenshots render from the main repository; when the application UI
changes, re-capture them there first.
'@

$SidebarText = @'
### AIRCE Wiki

**Getting started**
- [Home](Home)
- [Help Index](index)
- [Quick Start](quickstart)
- [Docker Installation](docker)
- [Guided Demonstration](five-minute-demo)

**User guide**
- [Assessment Workflow](assessment-workflow)
- [Evidence Submission](evidence-submission)
- [Fact Verification](fact-verification)
- [Regulatory Classification](regulatory-classification)
- [Human Review](human-review)
- [External Projects](external-projects)

**Intelligence and evaluation**
- [Model Providers](model-providers)
- [API Key Configuration](api-key-configuration)
- [Evaluation Laboratory](evaluation-lab)
- [Evidence Quality](evidence-quality)
- [Cost Explorer](cost-explorer)

**Engineering**
- [Architecture](architecture)
- [Backend and Database](backend-database)
- [Coding-Agent Accountability](agent-accountability)
- [Performance](performance)
- [Failure Recovery](failure-recovery)

**Security and deployment**
- [Authentication and Roles](authentication-roles)
- [Security Boundaries](security-boundaries)
- [Deployment](deployment)

**Modulos demonstration**
- [Practical Exercise](practical-exercise)
- [Capability Index](capability-index)
- [Measured Results](measured-results)
- [Known Limitations](limitations)

---
[Main repository](https://github.com/ernanhughes/aicre) ·
[Email presentation](https://github.com/ernanhughes/aicre/blob/main/docs/submission/modulos-presentation.html)
'@

$FooterText = @'
_Built from `docs/help/` in the [main repository](https://github.com/ernanhughes/aicre). Do not edit Wiki pages directly; edit the canonical source and re-run `scripts/sync-wiki.ps1`. Screenshots are served from the main repository. Held-out evaluation stays blocked and external verdicts stay unreported until their review gates clear — the Wiki never reports unmeasured accuracy._
'@

$Pages['Home'] = $HomeText
$Pages['_Sidebar'] = $SidebarText
$Pages['_Footer'] = $FooterText

# ---- verification: internal links, screenshots, secret hygiene ----
$PageNames = @($Pages.Keys)
$Errors = @()
$LinkCount = 0
$ShotCount = 0
foreach ($name in $PageNames) {
  $text = $Pages[$name]
  foreach ($m in [regex]::Matches($text, '\[([^\]]*)\]\(([^)\s]+)(?:\s+"[^"]*")?\)')) {
    $url = $m.Groups[2].Value
    if ($url -match '^(https?://|mailto:|#)') { continue }
    $LinkCount++
    $target = ($url -split '#')[0].Trim() -replace '\.md$', ''
    $target = $target.TrimStart('./')
    if ([string]::IsNullOrWhiteSpace($target)) { continue }
    if ($PageNames -notcontains $target) {
      $Errors += "${name}: internal link target missing -> [$($m.Groups[1].Value)]($url)"
    }
  }
  foreach ($m in [regex]::Matches($text, "$RawBase/docs/screenshots/([A-Za-z0-9_.-]+\.png)")) {
    $ShotCount++
    $shot = Join-Path $RepoRoot ("docs/screenshots/" + $m.Groups[1].Value)
    if (-not (Test-Path $shot)) { $Errors += "${name}: screenshot missing in repo -> $($m.Groups[1].Value)" }
  }
}
# Secret hygiene on the generated tree (precise patterns only; the old broad
# sk-[A-Za-z0-9_-]{12,} grep is intentionally NOT used here because it
# false-positives on ordinary words such as credit-risk-assessment-system).
$SecretPatterns = @(
  'ghp_[A-Za-z0-9]{36}',
  'AKIA[0-9A-Z]{16}',
  'xox[bap]-[A-Za-z0-9-]+',
  'BEGIN (?:RSA )?PRIVATE KEY',
  'OPENCODE_API_KEY[''"]?\s*[:=]\s*[''"]?[A-Za-z0-9_\-]{16,}'
)
foreach ($name in $PageNames) {
  foreach ($p in $SecretPatterns) {
    if ($Pages[$name] -match $p) { $Errors += "${name}: possible committed secret pattern (/$p/)" }
  }
}
# Regression assertion for the CI false positive: the legitimate repository
# name must NOT match any of the precise secret patterns above.
$legit = 'AbhayAnjaneyaReddy/credit-risk-assessment-system'
foreach ($p in $SecretPatterns) {
  if ($legit -match $p) { $Errors += "regression: legitimate repo name matches /$p/" }
}

if ($Errors.Count -gt 0) {
  Write-Output 'Wiki verification FAILED:'
  $Errors | Select-Object -First 20 | ForEach-Object { Write-Output "  - $_" }
  throw "$($Errors.Count) verification error(s). Fix the canonical source or the rewrite rules."
}
Write-Output "Verified $($Pages.Count) pages, $LinkCount internal links, $ShotCount screenshot references, secret hygiene clean."

if ($DryRun) {
  if (Test-Path $OutDir) { Remove-Item $OutDir -Recurse -Force }
  New-Item -ItemType Directory $OutDir | Out-Null
  foreach ($name in $PageNames) {
    $enc = New-Object System.Text.UTF8Encoding($false)
    [System.IO.File]::WriteAllText((Join-Path $OutDir "$name.md"), $Pages[$name], $enc)
  }
  Write-Output "Dry-run preview written to $OutDir ($($Pages.Count) files). WikiDir untouched."
  Get-ChildItem (Join-Path $OutDir '*.md') | Sort-Object Name | Select-Object Name, @{n='KB';e={[math]::Round($_.Length/1KB,1)}}
  return
}

# ---- real sync into the Wiki checkout ----
if (-not (Test-Path (Join-Path $WikiDir '.git'))) { throw "Not a Wiki git checkout: $WikiDir (clone $WikiUrl.wiki.git first)" }
$remote = (git -C $WikiDir remote get-url origin) 2>$null
if ($remote -notmatch '\.wiki\.git') { throw "Safety: origin remote is not a *.wiki.git repository (got: $remote). Refusing to write." }
foreach ($name in $PageNames) {
  $enc = New-Object System.Text.UTF8Encoding($false)
  [System.IO.File]::WriteAllText((Join-Path $WikiDir "$name.md"), $Pages[$name], $enc)
}
Write-Output "Synced $($Pages.Count) pages into $WikiDir."
Write-Output '--- git status ---'
git -C $WikiDir status --short
if ($CommitAndPush) {
  git -C $WikiDir add -A
  git -C $WikiDir commit -m $Message
  git -C $WikiDir push origin HEAD
  Write-Output "Published Wiki: $WikiUrl"
} else {
  Write-Output 'Review with: git -C <WikiDir> diff. Re-run with -CommitAndPush to publish.'
}

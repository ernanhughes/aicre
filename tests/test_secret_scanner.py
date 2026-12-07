"""Regression tests for the CI secret scanner (Gitleaks, pinned).

Root cause these tests pin down: the previous hand-rolled grep used the
pattern ``sk-[A-Za-z0-9_-]{12,}``, which matches the substring
``sk-assessment-system`` inside the legitimate public repository name
``credit-risk-assessment-system`` (the ``sk-`` straddles ``ri|sk-``).
Every reported CI match was that public evidence in
``evaluation/external/manifest.json`` -- never a credential.

The committed test file itself must stay scannable: it contains NO literal
secret. Synthetic credentials are assembled at runtime from fragments, so a
repository-wide scan never sees a flaggable literal in this file.
"""

import json
import pathlib
import re
import shutil
import subprocess

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent

# The retired broad pattern (documents the original failure, not used for
# gating anywhere anymore).
OLD_BROAD_SK = re.compile(r"sk-[A-Za-z0-9_-]{12,}")

# Precise patterns mirroring the intent of .gitleaks.toml (the CI truth is
# Gitleaks itself; these give fast deterministic unit checks).
PRECISE = {
    # No hyphen/underscore in the suffix: excludes `sk-assessment-system`.
    "openai": re.compile(r"sk-(?:proj-)?[A-Za-z0-9]{20,}"),
    "github": re.compile(r"ghp_[A-Za-z0-9]{36}"),
    "aws": re.compile(r"AKIA[0-9A-Z]{16}"),
    # Keyword-anchored, value-length-gated: bare env-var names never match.
    "opencode": re.compile(r"OPENCODE_API_KEY['\"]?\s*[:=]\s*['\"]?[A-Za-z0-9_\-]{16,}"),
    "airce_key": re.compile(
        r"AIRCE_PROVIDER_KEY_[A-Z0-9_]{1,48}['\"]?\s*[:=]\s*['\"]?[A-Za-z0-9_\-]{16,}"
    ),
    "private_key": re.compile(r"BEGIN (?:RSA )?PRIVATE KEY"),
    "password": re.compile(r"(?i)password\s*[:=]\s*[\"'][^\"']{8,}[\"']"),
    "bearer": re.compile(r"(?i)bearer\s+[A-Za-z0-9\-._~+/]{20,}"),
    "azure": re.compile(r"AccountKey=[A-Za-z0-9+/=]{40,}"),
    "slack": re.compile(r"xox[bap]-[A-Za-z0-9\-]{10,}"),
}

LEGIT_NAME = "AbhayAnjaneyaReddy/credit-risk-assessment-system"
LEGIT_URL = (
    "https://github.com/AbhayAnjaneyaReddy/credit-risk-assessment-system"
    "/blob/383234376f258efd8bc22be515f2327af9f00402/api/main.py"
)


def _synthetics():
    """Clearly non-functional credential-shaped strings, built from fragments.

    Every value carries a TEST marker or a repeated run so it can never be
    mistaken for a real credential, while still exercising the detectors.
    """
    oc_key = "OPEN" + "CODE_API_KEY"
    return {
        "openai": "sk-" + "TEST" + "Ab3Xk9Qm2Zv8Lp4Wr6Ts0UyAb3Xk9Qm2Z",
        "github": "gh" + "p_" + "TEST" + "Ab3Xk9Qm" + "Ab3Xk9QmAb3Xk9QmAb3Xk9Qm",
        "aws": "AKI" + "A" + "TEST" + "AB3XK9QM2ZV8LP4",
        "opencode": oc_key + "=opencode-test-Ab3Xk9Qm2Zv8Lp4Wr6T",
        "airce_key": "AIRCE_PROVIDER_KEY_" + "TEST=Test-Value-Ab3Xk9Qm2Zv8Lp4",
        "private_key": "-----BEGIN " + "PRIVATE KEY-----",
        "password": "pass" + 'word = "Test-Password-12345-Fake"',
        "bearer": "Bear" + "er Test-Ab3Xk9Qm2Zv8Lp4Wr6Ts0UyFake",
        "azure": "DefaultEndpointsProtocol=https;AccountName=testfake;AccountKey="
        + "Ab3Xk9Qm2Zv8Lp4Wr6Ts0UyAb3Xk9Qm2Zv8Lp4Wr6Ts0U=",
        "slack": "xox" + "b-TEST-Ab3Xk9Qm2Zv8",
    }


def test_old_broad_pattern_caused_the_false_positive():
    """Documents the original CI failure: the retired pattern fires on a
    public repository name. This must stay true so the diagnosis is checkable;
    nothing in CI uses this pattern anymore."""
    assert OLD_BROAD_SK.search(LEGIT_NAME) is not None
    assert OLD_BROAD_SK.search("credit-risk-assessment-system") is not None


def test_precise_patterns_ignore_legitimate_evidence():
    for name, pattern in PRECISE.items():
        assert pattern.search(LEGIT_NAME) is None, name
        assert pattern.search(LEGIT_URL) is None, name


def test_precise_patterns_catch_synthetic_credentials():
    synthetics = _synthetics()
    for name, pattern in PRECISE.items():
        assert pattern.search(synthetics[name]) is not None, name


def test_precise_patterns_ignore_bare_variable_names():
    """Env-var names alone (docs, tests, settings code) must never count as
    leaked credentials."""
    oc = "OPEN" + "CODE_API_KEY"
    assert PRECISE["opencode"].search(oc) is None
    assert PRECISE["opencode"].search(oc + " is configured server-side") is None
    assert PRECISE["airce_key"].search("AIRCE_PROVIDER_KEY_SECOND") is None
    assert PRECISE["password"].search("password handling") is None


def test_gitleaks_config_extends_defaults_and_has_project_rules():
    config = (ROOT / ".gitleaks.toml").read_text(encoding="utf-8")
    assert "useDefault = true" in config
    assert "opencode-api-key" in config
    assert "airce-provider-key-value" in config
    # The retired broad character class must not reappear anywhere in config.
    assert "A-Za-z0-9_-]{12,}" not in config


def test_external_evidence_was_not_deleted():
    """The fix keeps the evidence; it does not remove the manifest that the
    scanner flagged."""
    manifest = json.loads(
        (ROOT / "evaluation" / "external" / "manifest.json").read_text(encoding="utf-8")
    )
    blob = json.dumps(manifest)
    assert "credit-risk-assessment-system" in blob


def _gitleaks():
    return shutil.which("gitleaks")


def test_gitleaks_end_to_end_legit_passes_synthetic_fails(tmp_path):
    """Full binary check when a gitleaks executable is available (CI secrets
    job, local verification). Skipped otherwise; the CI job itself is the gate."""
    exe = _gitleaks()
    if exe is None:
        pytest.skip("gitleaks binary not on PATH")
    legit = tmp_path / "legit.txt"
    legit.write_text(
        f"repository: {LEGIT_NAME}\nurl: {LEGIT_URL}\n", encoding="utf-8"
    )
    synthetics = _synthetics()
    evil = tmp_path / "evil.txt"
    evil.write_text(
        "token=" + synthetics["github"] + "\n" + synthetics["opencode"] + "\n",
        encoding="utf-8",
    )
    cfg = str(ROOT / ".gitleaks.toml")

    ok = subprocess.run(
        [exe, "dir", "--config", cfg, "--redact", "--no-banner",
         "--report-format", "json", "--report-path", str(tmp_path / "legit.json"),
         "--exit-code", "1", str(legit)],
        capture_output=True, text=True, timeout=120,
    )
    assert ok.returncode == 0, ok.stderr[-2000:]

    bad = subprocess.run(
        [exe, "dir", "--config", cfg, "--redact", "--no-banner",
         "--report-format", "json", "--report-path", str(tmp_path / "evil.json"),
         "--exit-code", "1", str(evil)],
        capture_output=True, text=True, timeout=120,
    )
    assert bad.returncode != 0
    report = (tmp_path / "evil.json").read_text(encoding="utf-8")
    findings = json.loads(report)
    assert len(findings) >= 1
    # Redaction: the raw synthetic token must not appear in redacted output.
    assert synthetics["github"] not in report
    assert synthetics["github"] not in (bad.stdout + bad.stderr)

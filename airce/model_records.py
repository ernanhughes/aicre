import hashlib
import json
import re
import sqlite3
from contextlib import closing
from dataclasses import dataclass, field
from decimal import Decimal, ROUND_CEILING
from pathlib import Path
from uuid import uuid4


SENSITIVE = re.compile(
    r"(?i)-----BEGIN [^-]+PRIVATE KEY-----|\bbearer\s+\S+|\b(?:sk-[a-z0-9_-]{12,}|"
    r"gh[pousr]_[a-z0-9]{12,}|AKIA[A-Z0-9]{16})\b|\b(?:password|api[_ -]?key|client_secret|authorization)"
    r"""["']?\s*[:=]\s*\S+|"""
    r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b"
)
NANOS = Decimal("1000000000")
MILLION = Decimal("1000000")


class ProviderBlocked(ValueError):
    def __init__(self, code):
        self.code = code
        super().__init__(code)


def safe_for_export(text):
    return SENSITIVE.search(text) is None


def canonical_json(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def digest(value):
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


def nanos(usd):
    return int((usd * NANOS).to_integral_value(rounding=ROUND_CEILING))


def token_cost(input_tokens, output_tokens, price_in, price_out):
    if None in (input_tokens, output_tokens, price_in, price_out):
        return None
    return nanos((input_tokens * price_in + output_tokens * price_out) / MILLION)


@dataclass
class RunSpend:
    consumed: int = 0
    session_id: str = field(default_factory=lambda: uuid4().hex)

    def check(self, estimate, limit):
        if limit is not None and (estimate is None or self.consumed + estimate > limit):
            raise ProviderBlocked("run_budget_exhausted")

    def reserve(self, estimate):
        self.consumed += estimate or 0

    def settle(self, estimate, actual):
        if actual is not None:
            self.consumed += actual - (estimate or 0)


class BudgetLedger:
    """A durable aggregate reservation, shared by processes using the same SQLite file."""

    def __init__(self, path, limit):
        self.path = path
        self.limit = limit
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS model_budget (
                    id TEXT PRIMARY KEY, reserved INTEGER NOT NULL, actual INTEGER
                )
            """)

    def reserve(self, amount):
        entry = uuid4().hex
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            used, overage = db.execute(
                "SELECT coalesce(sum(coalesce(actual,reserved)),0), max(actual > reserved) FROM model_budget"
            ).fetchone()
            if overage:
                raise ProviderBlocked("budget_reconciliation_required")
            if used + amount > self.limit:
                raise ProviderBlocked("aggregate_budget_exhausted")
            db.execute("INSERT INTO model_budget VALUES (?, ?, NULL)", (entry, amount))
        return entry

    def settle(self, entry, actual):
        if entry and actual is not None:
            with closing(sqlite3.connect(self.path)) as db, db:
                db.execute("UPDATE model_budget SET actual=? WHERE id=? AND actual IS NULL", (actual, entry))


class CassetteStore:
    """Store curated data-only payloads. Outbound headers and complete requests are never written."""

    def __init__(self, directory):
        self.directory = Path(directory)

    def path(self, model, request_hash):
        return self.directory / digest(model)[:20] / f"{request_hash}.json"

    def read(self, model, prompt_version, request_hash):
        try:
            raw = self.path(model, request_hash).read_bytes()
        except FileNotFoundError as error:
            raise ProviderBlocked("cassette_missing") from error
        if len(raw) > 160000 or not safe_for_export(raw.decode("utf-8", errors="replace")):
            raise ProviderBlocked("cassette_unsafe")
        record = json.loads(raw)
        if not isinstance(record, dict) or (
            record.get("schema"), record.get("model"), record.get("prompt_version"), record.get("request_hash")
        ) != ("airce-cassette/1", model, prompt_version, request_hash):
            raise ProviderBlocked("cassette_identity_mismatch")
        data = dict(record)
        recorded_digest = data.pop("record_sha256", None)
        if digest(data) != recorded_digest or data.get("provenance") not in {"synthetic", "recorded_http"}:
            raise ProviderBlocked("cassette_integrity_failure")
        return data

    def write(self, model, prompt_version, request_hash, response, usage, *, provenance,
              cost_usd=None, source_provider=None):
        data = {
            "schema": "airce-cassette/1", "model": model, "prompt_version": prompt_version,
            "request_hash": request_hash, "response": response, "usage": usage,
            "provenance": provenance, "cost_usd": cost_usd, "source_provider": source_provider,
        }
        serialized = canonical_json(data | {"record_sha256": digest(data)})
        if len(serialized.encode("utf-8")) > 160000 or not safe_for_export(serialized):
            raise ProviderBlocked("cassette_unsafe")
        path = self.path(model, request_hash)
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(f".{uuid4().hex}.tmp")
        try:
            temporary.write_text(serialized + "\n", encoding="utf-8")
            # Link atomically without replacing a previously recorded response.
            try:
                path.hardlink_to(temporary)
            except FileExistsError:
                # A repeat remains available for experiment evidence while replay uses the first capture.
                temporary.replace(path.with_name(f"{path.stem}.{uuid4().hex}.json"))
        finally:
            temporary.unlink(missing_ok=True)

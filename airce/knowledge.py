import hashlib
import json
from pathlib import Path


VERSION = "CELEX:02024R1689-20260727"
RULES_VERSION = "airce-rules/1.0"
SOURCE = "https://eur-lex.europa.eu/legal-content/EN/TXT/PDF/?uri=CELEX%3A02024R1689-20260727"


class KnowledgeError(Exception):
    pass


class Knowledge:
    def __init__(self, path=None):
        self.path = path or Path(__file__).with_name("regulatory.json")

    def load(self):
        try:
            raw = self.path.read_bytes()
            data = json.loads(raw)
            if data["version"] != VERSION or data["source"] != SOURCE:
                raise KnowledgeError("Regulatory snapshot mismatch")
            data["sha256"] = hashlib.sha256(raw).hexdigest()
            return data
        except (OSError, ValueError, KeyError, TypeError) as error:
            raise KnowledgeError("Regulatory snapshot unavailable") from error


def resolve(snapshot, refs):
    try:
        return [
            {"provision": ref, "title": snapshot["references"][ref], "url": SOURCE}
            for ref in dict.fromkeys(refs)
        ]
    except (KeyError, TypeError) as error:
        raise KnowledgeError("Citation absent from approved snapshot") from error

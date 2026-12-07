import hashlib
import json
from pathlib import Path

from airce.contracts import Dossier


ROOT = Path(__file__).parent.resolve()


def evidence_hash(data):
    return hashlib.sha256(data).hexdigest()


def read_package_file(relative):
    path = (ROOT / relative).resolve()
    if not path.is_relative_to(ROOT):
        raise ValueError(f"Outside the benchmark package: {relative}")
    return path.read_bytes()


def verify():
    manifest = json.loads(read_package_file("manifest.json"))
    source_ids = set(manifest["sources"])
    pinned = {}
    for entry in manifest["file_fingerprints"]:
        path = entry["path"]
        if path in pinned:
            raise ValueError(f"Duplicate manifest path: {path}")
        content = read_package_file(path).replace(b"\r\n", b"\n")
        if evidence_hash(content) != entry["sha256"]:
            raise ValueError(f"Incorrect package fingerprint: {path}")
        pinned[path] = content

    case_ids = set()
    for entry in manifest["cases"]:
        dossier_file = json.loads(pinned[entry["dossier"]])
        reference = json.loads(pinned[entry["reference"]])
        case_id = entry["id"]
        if case_id in case_ids or dossier_file["case_id"] != case_id or reference["case_id"] != case_id:
            raise ValueError(f"Case identity mismatch: {case_id}")
        case_ids.add(case_id)
        dossier = Dossier.model_validate(dossier_file["dossier"])
        if dossier.claims:
            raise ValueError(f"Extraction input contains pre-established claims: {case_id}")
        evidence = {item.id: item.text for item in dossier.evidence}
        if len(evidence) != len(dossier.evidence) or "description" in evidence:
            raise ValueError(f"Duplicate or reserved evidence ID: {case_id}")
        for mapping in dossier_file["evidence_source_map"]:
            excerpt = mapping["exact_excerpt"]
            if (mapping["source_id"] not in source_ids
                    or excerpt not in evidence[mapping["evidence_id"]]
                    or evidence_hash(excerpt.encode("utf-8")) != mapping["excerpt_sha256"]):
                raise ValueError(f"Broken evidence binding: {case_id} / {mapping['evidence_id']}")
    return {
        "cases": len(case_ids), "packaged_fingerprints": len(pinned), "upstream_source_pointers": len(source_ids),
        "status": manifest["state"], "frozen": manifest["frozen"],
    }


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))

"""Regenerate the checked-in JSON Schema files used by the standalone frontend."""

import json
from pathlib import Path

from evaluation.results_contracts import (
    CaseResultV1,
    ControlledComparisonV1,
    ExternalApplicationAssessmentV1,
    ExtractionFailureV1,
    MeasurementV1,
    ModelComparisonV1,
    SourceEvidenceV1,
)


ROOT = Path(__file__).parent / "contracts" / "v1"
SCHEMAS = {
    "model-comparison.schema.json": ModelComparisonV1,
    "case-result.schema.json": CaseResultV1,
    "source-evidence.schema.json": SourceEvidenceV1,
    "extraction-failure.schema.json": ExtractionFailureV1,
    "external-application-assessment.schema.json": ExternalApplicationAssessmentV1,
    "controlled-comparison.schema.json": ControlledComparisonV1,
    "measurement.schema.json": MeasurementV1,
}


def main():
    ROOT.mkdir(parents=True, exist_ok=True)
    for filename, model in SCHEMAS.items():
        schema = model.model_json_schema()
        schema["$schema"] = "https://json-schema.org/draft/2020-12/schema"
        (ROOT / filename).write_text(
            json.dumps(schema, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    return {"schema_version": 1, "schemas": sorted(SCHEMAS), "directory": str(ROOT)}


if __name__ == "__main__":
    print(json.dumps(main(), indent=2))


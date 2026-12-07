"""Versioned, frontend-facing contracts for AIRCE evaluation evidence."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class RateMetricV1(Record):
    status: Literal["measured", "not_measured", "not_applicable"]
    value: float | None = Field(default=None, ge=0, le=1, allow_inf_nan=False)
    numerator: int | None = Field(default=None, ge=0)
    denominator: int | None = Field(default=None, ge=0)
    definition: str


class MeasurementV1(Record):
    input_tokens: int | None = Field(default=None, ge=0)
    output_tokens: int | None = Field(default=None, ge=0)
    recorded_input_tokens: int | None = Field(default=None, ge=0)
    recorded_output_tokens: int | None = Field(default=None, ge=0)
    latency_ms: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    pipeline_latency_ms: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    latency_basis: Literal["provider_request", "local_replay", "not_available"] = "not_available"
    calculated_token_value_usd: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    conservative_budget_value_usd: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    provider_reported_charge_usd: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    provider_reported_list_cost_usd: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    subscription_allowance_usd: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    independently_verified_invoice_usd: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    billing_source: Literal["go", "go-plus", "balance", "byok", "free", "unknown"] = "unknown"
    billing_evidence: Literal["provider_reported", "invoice_verified", "not_available"] = "not_available"


class SourceEvidenceV1(Record):
    source_id: str = Field(min_length=1, max_length=60)
    source_label: str = Field(min_length=1, max_length=240)
    source_kind: Literal[
        "synthetic",
        "public_repository",
        "hypothetical_deployment",
        "controlled_synthetic",
    ]
    quote: str = Field(min_length=1, max_length=12000)
    source_sha256: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")
    start: int | None = Field(default=None, ge=0)
    end: int | None = Field(default=None, ge=0)
    url: str | None = None
    upstream_commit: str | None = None
    structural_grounding: Literal["verified", "invalid", "not_checked"] = "not_checked"
    semantic_support: Literal["supported", "unsupported", "uncertain", "not_adjudicated"] = "not_adjudicated"
    adjudication_basis: Literal["independent_review", "oracle_label", "none"] = "none"


class FactProposalV1(Record):
    key: str = Field(min_length=1, max_length=80)
    value: bool | str
    sources: list[SourceEvidenceV1] = Field(default_factory=list)
    accepted_policies: list[Literal["accept_all_grounded", "oracle_review"]] = Field(default_factory=list)


class ExtractionFailureV1(Record):
    code: str = Field(min_length=1, max_length=120)
    stage: Literal["preflight", "dispatch", "response", "parse", "validation", "replay", "policy"]
    policy: Literal["accept_all_grounded", "oracle_review"] | None = None
    attempt: int | None = Field(default=None, ge=1)
    incomplete_response: bool = False
    provider_diagnostic: str | None = Field(default=None, max_length=240)
    blocked_before_dispatch: bool = False
    request_sha256: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")


class PolicyOutcomeV1(Record):
    policy: Literal["accept_all_grounded", "oracle_review"]
    status: Literal["completed", "blocked", "failed"]
    outcome: Literal[
        "OUT_OF_SCOPE",
        "POTENTIALLY_PROHIBITED",
        "HIGH_RISK",
        "ARTICLE_6_EXCEPTION_CANDIDATE",
        "NOT_HIGH_RISK",
        "INSUFFICIENT_EVIDENCE",
    ] | None
    accepted_fact_keys: list[str] = Field(default_factory=list)
    rejected_fact_keys: list[str] = Field(default_factory=list)
    scripted_policy_actions: bool = True
    independent_human_adjudication: bool = False


class CaseResultV1(Record):
    schema_version: Literal["airce.case-result/1"] = "airce.case-result/1"
    benchmark_id: str
    case_id: str
    split: Literal["development", "heldout", "external"]
    execution_id: str
    repetition: int = Field(ge=1)
    model_id: str
    provider_id: str
    configuration_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    prompt_version: str
    rule_version: str
    regulatory_snapshot_version: str
    regulatory_snapshot_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    response_origin: Literal["http", "recorded_http", "synthetic", "unknown"]
    observed_outcome: str | None = None
    expected_outcome: str | None = None
    decisive_fact_precision: float | None = Field(default=None, ge=0, le=1, allow_inf_nan=False)
    decisive_fact_recall: float | None = Field(default=None, ge=0, le=1, allow_inf_nan=False)
    proposals: list[FactProposalV1] = Field(default_factory=list)
    policy_outcomes: list[PolicyOutcomeV1] = Field(default_factory=list)
    source_evidence: list[SourceEvidenceV1] = Field(default_factory=list)
    extraction_failures: list[ExtractionFailureV1] = Field(default_factory=list)
    measurements: MeasurementV1
    cassette_records: list[str] = Field(default_factory=list)
    label_status: Literal["proposed", "owner_reviewed", "frozen", "not_applicable"]


class ModelSummaryV1(Record):
    model_id: str
    provider_id: str
    policy: Literal["accept_all_grounded", "oracle_review"]
    measurement_scope: Literal["shared_model_executions"] = "shared_model_executions"
    run_count: int = Field(ge=0)
    completed_count: int = Field(ge=0)
    failed_count: int = Field(ge=0)
    latency_mean_ms: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    latency_median_ms: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    latency_p95_ms: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    latency_max_ms: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    pipeline_latency_mean_ms: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    decisive_fact_precision: RateMetricV1
    decisive_fact_recall: RateMetricV1
    raw_decisive_fact_precision: RateMetricV1
    raw_decisive_fact_recall: RateMetricV1
    semantic_evidence_support: RateMetricV1
    invalid_source_reference_rate: RateMetricV1
    critical_false_clearance_rate: RateMetricV1
    high_risk_recall: RateMetricV1
    unnecessary_abstention_rate: RateMetricV1
    outcome_variance_rate: RateMetricV1
    incomplete_response_rate: RateMetricV1
    measurements: MeasurementV1


class ExecutionBudgetV1(Record):
    currency: Literal["USD"] = "USD"
    owner_authorized_limit_usd: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    conservative_estimate_usd: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    contingency_percent: float | None = Field(default=None, ge=0, le=100, allow_inf_nan=False)
    estimate_basis: str
    actual_invoice_total_usd: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    status: Literal["proposed", "approved", "blocked", "measured", "not_applicable"]


class ModelComparisonV1(Record):
    schema_version: Literal["airce.model-comparison/1"] = "airce.model-comparison/1"
    benchmark_id: Literal["AIRCE-R02"] = "AIRCE-R02"
    status: Literal["prepared", "blocked", "running", "complete", "failed"]
    baseline_commit: str
    prompt_version: str
    rule_version: str
    regulatory_snapshot_version: str
    regulatory_snapshot_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    corpus_sha256: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")
    labels_sha256: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")
    configuration_sha256: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")
    frozen: bool
    owner_label_review: Literal["pending", "approved", "rejected", "not_started"]
    independent_technical_review: Literal["pending", "approved", "rejected", "not_started"]
    execution_authorization: Literal["pending", "approved", "blocked", "not_required"]
    budget: ExecutionBudgetV1
    models: list[ModelSummaryV1] = Field(default_factory=list)
    case_results: list[CaseResultV1] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)


class ExternalApplicationAssessmentV1(Record):
    schema_version: Literal["airce.external-assessment/1"] = "airce.external-assessment/1"
    benchmark_id: Literal["AIRCE-EXT-01"] = "AIRCE-EXT-01"
    case_id: str
    application_name: str
    repository_url: str
    pinned_commit: str
    assessment_kind: Literal["upstream_snapshot_with_hypothetical_deployment", "controlled_variant"]
    evidence_provenance: Literal["public_repository", "hypothetical_deployment", "controlled_synthetic"]
    source_evidence: list[SourceEvidenceV1] = Field(default_factory=list)
    extraction_failures: list[ExtractionFailureV1] = Field(default_factory=list)
    observed_outcome: str | None = None
    governance_readiness_findings: list[str] = Field(default_factory=list)
    evidence_gaps: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    measurements: MeasurementV1
    owner_approved: bool = False
    independently_reviewed: bool = False


class ControlledComparisonV1(Record):
    schema_version: Literal["airce.controlled-comparison/1"] = "airce.controlled-comparison/1"
    benchmark_id: Literal["AIRCE-EXT-01"] = "AIRCE-EXT-01"
    comparison_id: str
    original_case_id: str
    variant_case_id: str
    application_name: str
    change_class: Literal[
        "evidence_added",
        "evidence_removed",
        "evidence_conflicted",
        "instruction_injection",
        "deployment_assumption_changed",
    ]
    controlled_change: str
    upstream_repository_modified: Literal[False] = False
    original_assessment: ExternalApplicationAssessmentV1
    variant_assessment: ExternalApplicationAssessmentV1
    outcome_changed: bool | None = None
    findings_changed: bool | None = None


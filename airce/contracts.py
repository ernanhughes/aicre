from enum import StrEnum
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StrictBool, StringConstraints, model_validator


Short = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=400)]
Long = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=12000)]
SourceId = Annotated[str, StringConstraints(pattern=r"^[a-zA-Z0-9_-]{1,60}$")]
FactValue = StrictBool | Annotated[str, StringConstraints(min_length=1, max_length=80)]


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid")


class FactKey(StrEnum):
    AI_SYSTEM = "ai_system"
    SCOPE = "scope"
    EXCLUSION = "exclusion"
    OTHER_PROHIBITIONS = "other_prohibitions_screened_absent"
    EMOTION_CONTEXT = "workplace_or_education_emotion_inference"
    EMOTION_EXCEPTION = "emotion_medical_or_safety_purpose"
    FACE_SCRAPING = "untargeted_facial_image_scraping_for_recognition_database"
    PRODUCT = "ai_is_product_or_safety_component"
    LEGISLATION = "product_legislation"
    CONFORMITY = "third_party_conformity_required"
    HEALTH_SAFETY_CONFORMITY = "conformity_required_on_health_or_safety_grounds"
    BIOMETRIC_PERMITTED = "biometric_use_permitted_under_applicable_law"
    ANNEX_III = "annex_iii_use"
    PROFILING = "profiling_natural_persons"
    SIGNIFICANT_HARM = "significant_risk_of_harm"
    MATERIAL_INFLUENCE = "material_influence"
    EXCEPTION = "exception_condition"
    PROPER_REVIEW = "proper_human_review_for_pattern_check"


class Outcome(StrEnum):
    OUT_OF_SCOPE = "OUT_OF_SCOPE"
    POTENTIALLY_PROHIBITED = "POTENTIALLY_PROHIBITED"
    HIGH_RISK = "HIGH_RISK"
    ARTICLE_6_EXCEPTION_CANDIDATE = "ARTICLE_6_EXCEPTION_CANDIDATE"
    NOT_HIGH_RISK = "NOT_HIGH_RISK"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"


class State(StrEnum):
    DRAFT = "DRAFT"
    ASSESSING = "ASSESSING"
    AWAITING_EVIDENCE = "AWAITING_EVIDENCE"
    PENDING_FACT_VERIFICATION = "PENDING_FACT_VERIFICATION"
    FACTS_VERIFIED = "FACTS_VERIFIED"
    PENDING_REVIEW = "PENDING_REVIEW"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


class Evidence(Contract):
    id: SourceId
    source: Short
    text: Long


class Claim(Contract):
    key: FactKey
    value: FactValue | None
    evidence_id: SourceId
    quote: Long


class Dossier(Contract):
    intended_purpose: Short | None = None
    description: Long | None = None
    deployment_context: Short | None = None
    jurisdiction: Short | None = None
    provider_role: Short | None = None
    deployer_role: Short | None = None
    affected_persons: Short | None = None
    decisions_influenced: Short | None = None
    human_involvement: Short | None = None
    model_data_policy: Literal["local_only", "sanitized_external"] = "local_only"
    uncertainties: list[Short] = Field(default_factory=list, max_length=24)
    evidence: list[Evidence] = Field(default_factory=list, max_length=24)
    claims: list[Claim] = Field(default_factory=list, max_length=64)


class UseCase(Contract):
    name: Short


class Draft(Contract):
    dossier: Dossier
    previous_assessment_id: SourceId | None = None


class EvidenceRequest(Contract):
    rationale: Short


class ProviderSelection(Contract):
    profile: SourceId


class Review(Contract):
    decision: Literal["APPROVED", "REJECTED"]
    rationale: Short
    requested_outcome_for_revision: Outcome | None = None

    @model_validator(mode="after")
    def only_rejections_request_a_different_outcome(self):
        if self.requested_outcome_for_revision and self.decision != "REJECTED":
            raise ValueError("Request a different outcome by rejecting the proposal and opening a revision")
        return self


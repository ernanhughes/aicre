export type Role = "editor" | "analyst" | "reviewer" | "admin";

export interface Connection {
  apiBase: string;
  token: string;
  role: Role;
}

export interface UseCaseSummary {
  id: string;
  name: string;
  assessment_count: number;
  latest_assessment_state: string | null;
}

export interface AssessmentSummary {
  id: string;
  use_case_id: string;
  revision: number;
  state: string;
  proposed_outcome: string | null;
  classification_deferred: boolean | null;
  approved_outcome: string | null;
}

export interface EvidenceItem {
  id: string;
  source: string;
  text: string;
}

export interface Dossier {
  intended_purpose?: string | null;
  description?: string | null;
  deployment_context?: string | null;
  jurisdiction?: string | null;
  provider_role?: string | null;
  deployer_role?: string | null;
  affected_persons?: string | null;
  decisions_influenced?: string | null;
  human_involvement?: string | null;
  model_data_policy?: "local_only" | "sanitized_external";
  uncertainties?: string[];
  evidence?: EvidenceItem[];
  claims?: Array<Record<string, unknown>>;
}

export interface SourceProvenance {
  evidence_id: string;
  source: string;
  quote: string;
  start: number;
  end: number;
  source_sha256: string;
  value: boolean | string;
}

export interface ProposalVerification {
  decision: "ACCEPTED" | "REJECTED";
  rationale: string;
  actor: string;
  timestamp_utc: string;
}

export interface FactProposal {
  id: string;
  key: string;
  value: boolean | string;
  provenance: SourceProvenance[];
  verification?: ProposalVerification | null;
}

export interface DecisionTraceItem {
  rule: string;
  finding: string;
  provisions: string[];
}

export interface EvidenceQuestion {
  fact_key: string;
  question: string;
  reason: string;
  why: string;
  evidence_to_supply: string;
  provisions: Array<{ provision: string; title: string; url?: string }>;
}

export interface WorkflowResult {
  outcome: string;
  review_status: string;
  classification_deferred?: boolean;
  decision_trace: DecisionTraceItem[];
  evidence_requests: EvidenceQuestion[];
  citations: Array<{ provision: string; title: string; url?: string }>;
  model_suggestions: FactProposal[];
  established_facts: Record<string, { value: boolean | string; provenance?: unknown[] }>;
  disputed_facts: Record<string, unknown>;
  missing_facts: string[];
  issues: string[];
  model_uncertainties: string[];
  execution: Record<string, unknown>;
  rule_version?: string;
  regulatory_version?: string;
  snapshot_sha256?: string | null;
  [key: string]: unknown;
}

export interface Assessment {
  id: string;
  use_case_id: string;
  revision: number;
  previous_id: string | null;
  state: string;
  dossier: Dossier;
  result: WorkflowResult | null;
  approved_outcome: string | null;
}

export interface ProviderProfile {
  provider: string;
  mode: string;
  model: string | null;
  billing_mode: string | null;
  availability: "configured" | "unsupported";
  reason?: string | null;
}

export interface ProviderSettings {
  selected_profile: string;
  selection_status: "configured" | "unavailable";
  profiles: Record<string, ProviderProfile>;
  unsupported_harnesses: string[];
}

export interface ApiSnapshot {
  useCases: UseCaseSummary[];
  assessments: AssessmentSummary[];
  provider: ProviderSettings;
  metrics: Record<string, unknown> | null;
  audit: Record<string, unknown> | null;
  metricsError: string | null;
  auditError: string | null;
  loadedAt: string;
}

export interface AuditEvent {
  action: string;
  actor: string;
  timestamp_utc: string;
  seq: number;
  digest?: string;
  assessment_id?: string;
  revision?: number;
  state?: string;
  details: Record<string, unknown>;
}

export type PageId =
  | "overview"
  | "assessments"
  | "external"
  | "evaluation"
  | "cost"
  | "engineering"
  | "operations"
  | "security"
  | "settings"
  | "help";

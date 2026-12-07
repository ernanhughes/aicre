import externalManifestFile from "../../evaluation/external/manifest.json";
import museRunFile from "../../evaluation/r01b/opencode-muse/results.json";
import contradictionRerunFile from "../../evaluation/r01b/opencode-muse-contradiction/results.json";
import offlineReplayFile from "../../evaluation/r01b/offline-replay.json";
import type { Assessment } from "./types";

interface R01BCase {
  id: string;
  assessment: Assessment;
  decisive_value_matches: string[];
  expected_facts_missed: string[];
  different_decisive_values: string[];
  unresolved_facts_proposed: string[];
}

interface R01BDemonstration {
  status: string;
  stages: Array<{
    extraction: Assessment;
    accepted_keys: string[];
    determination: Assessment;
  }>;
  scripted_role_actions: boolean;
  live_model_fact_keys_used: string[];
  operator_attestation_keys: string[];
  approval: Assessment;
  decision_replay: { matched: boolean; different_fields: string[] };
  audit_verified: boolean;
  history: Array<Record<string, unknown>>;
}

interface R01BRun {
  scope: string;
  started_utc: string;
  model: string;
  provider: string;
  configuration: Record<string, unknown>;
  case_results: R01BCase[];
  demonstration: R01BDemonstration | null;
  metered_provider_requests?: number;
  local_budget_debit_usd?: number;
  cumulative_budget_debit_usd?: number;
}

interface ExternalManifest {
  id: string;
  state: string;
  frozen: boolean;
  candidates: Array<{
    name: string;
    repository: string;
    commit: string;
    selection: string;
    reason: string;
  }>;
  cases: Array<{
    id: string;
    dossier: string;
    kind: "upstream_snapshot_with_hypothetical_deployment" | "controlled_variant";
  }>;
}

const museRun = museRunFile as unknown as R01BRun;
const contradictionRun = contradictionRerunFile as unknown as R01BRun;
const externalManifest = externalManifestFile as unknown as ExternalManifest;
const offlineReplay = offlineReplayFile as {
  mode: string;
  response_origin: string;
  live_model_called: boolean;
  workflow_status: string;
  scripted_role_actions: boolean;
  approved_outcome: string;
  audit_verified: boolean;
  decision_replay: boolean;
};

const caseTitles: Record<string, string> = {
  "employer-recruitment": "Employer recruitment",
  "job-seeker-assistance": "Job-seeker assistance",
  "ambiguous-candidate-assessment": "Ambiguous candidate assessment",
  "missing-deployment": "Missing deployment",
  "contradictory-evidence": "Contradictory evidence · first run",
  "embedded-instructions": "Embedded instructions",
};

export const R01B_CASES = [
  ...museRun.case_results.map((item) => ({
    ...item,
    title: caseTitles[item.id] ?? item.id,
    runLabel: "First Muse run · 4,000 output-token ceiling",
  })),
  ...contradictionRun.case_results.map((item) => ({
    ...item,
    title: "Contradictory evidence · bounded rerun",
    runLabel: "Separate Muse rerun · 6,500 output-token ceiling",
  })),
];

export const R01B_FIRST_RUN = museRun;
export const R01B_RERUN = contradictionRun;
export const R01B_DEMONSTRATION = museRun.demonstration;
export const R01B_OFFLINE_REPLAY = offlineReplay;

export const EXTERNAL_CASE_TITLES: Record<string, string> = {
  "aiinterview-matching": "Candidate matching & role scoring",
  "aiinterview-video": "Optional recorded-video path",
  "candidlens-screening": "Rubric-based applicant scoring",
  "offerpilot-job-search": "Applicant-side vacancy discovery",
  "candidlens-oversight-withheld": "Human-oversight evidence withheld",
  "candidlens-unsupported-assurance": "Unsupported robustness assurance",
  "aiinterview-conflicting-ranking": "Conflicting ranking evidence",
  "aiinterview-document-injection": "Untrusted document instructions",
  "offerpilot-deployment-unknown": "Deployment scope unknown",
  "candidlens-oversight-restored": "Human-oversight evidence restored",
};

const projectPrefixes: Record<string, string> = {
  AIInterview: "aiinterview-",
  CandidLens: "candidlens-",
  OfferPilot: "offerpilot-",
};

export const EXTERNAL_PROJECTS = externalManifest.candidates
  .filter((candidate) => candidate.selection === "selected")
  .map((candidate) => {
    const prefix = projectPrefixes[candidate.name];
    const cases = externalManifest.cases.filter((item) => item.id.startsWith(prefix));
    return {
      name: candidate.name,
      repository: candidate.repository,
      commit: candidate.commit,
      reason: candidate.reason,
      cases: cases.map((item) => ({
        ...item,
        title: EXTERNAL_CASE_TITLES[item.id] ?? item.id,
        status: "prepared / awaiting qualification" as const,
      })),
    };
  });

export const R02_EVIDENCE = {
  status: "blocked",
  frozen: false,
  ownerLabelReview: "pending",
  independentTechnicalReview: "pending",
  executionAuthorization: "blocked",
  caseRuns: 0,
  measuredMetrics: null,
  estimatedRequests: 216,
  conservativeEstimateUsd: 4.86,
  authorizedLimitUsd: 5,
  excludesDevelopmentRuns: true,
};

export const HISTORICAL_EVIDENCE = {
  ruleRegression: {
    matched: 28,
    total: 28,
    label: "Developer-authored structured rule-engine corpus",
    rulesVersion: "airce-rules/1.2",
    citationsChecked: 284,
    citationsMatched: 284,
  },
  currentBaselinePythonTests: {
    collected: 67,
    revision: "e5386bd",
    note: "Counted on this branch before R04 changes.",
  },
  firstMuseDecisiveMatches: {
    matched: 21,
    total: 24,
    caseRuns: 6,
  },
  ext01: {
    status: "prepared",
    frozen: externalManifest.frozen,
    caseRuns: 0,
  },
  independentLegalAccuracy: null,
  productionAccuracy: null,
  semanticEvidenceSupport: "not_adjudicated",
};

export const DEMO_QUESTIONS = [
  {
    question: "Q1",
    topic: "Relevant product implementation",
    page: "overview",
    evidence: "Working assessments, inventory and review queue from live API or recorded replay",
  },
  {
    question: "Q2",
    topic: "LLM evaluation, cost and failure handling",
    page: "evaluation",
    evidence: "R01 28/28 rule regression, R01B 21/24 development matches, R02 blocked, cost ledger",
  },
  {
    question: "Q3",
    topic: "Coding-agent accountability",
    page: "engineering",
    evidence: "Recorded findings, corrections, regression tests and uncommitted-change boundary",
  },
  {
    question: "Q4",
    topic: "Backend architecture and measured performance",
    page: "operations",
    evidence: "FastAPI + SQLite prototype, reviewer metrics and recorded execution traces",
  },
  {
    question: "Q5",
    topic: "Domain-specific intelligence improvement",
    page: "evaluation",
    evidence: "Source-bound extraction evidence quality; semantic support remains not adjudicated",
  },
  {
    question: "Q6",
    topic: "Regulatory requirements converted into workflows",
    page: "assessments",
    evidence: "Dossier, analyst verification, deterministic trace, citations and reviewer approval",
  },
  {
    question: "Q7",
    topic: "Failure diagnosis and recovery",
    page: "operations",
    evidence: "Preserved R01B incomplete response and isolated failure table; no live fault injection",
  },
  {
    question: "Q8",
    topic: "Cloud infrastructure and delivery",
    page: "engineering",
    evidence: "Local prototype only; PostgreSQL, container and CI remain not qualified",
  },
  {
    question: "Q9",
    topic: "Security, data protection and agent authority",
    page: "security",
    evidence: "Role enforcement, audit verification, disclosure boundary and unqualified tenancy",
  },
] as const;

export const R01B_HISTORICAL_COST = {
  initialRequests: 6,
  initialInputTokens: 6671,
  initialOutputTokens: 19859,
  initialCalculatedTokenValueUsd: 0.0046389,
  contradictionRerunRequests: 1,
  rerunCalculatedTokenValueUsd: 0.0008694,
  totalRequests: 7,
  totalCalculatedTokenValueUsd: 0.0055083,
  localCapUsd: 5,
  invoiceVerifiedUsd: null,
  providerReportedChargeUsd: null,
};

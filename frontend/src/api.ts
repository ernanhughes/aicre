import type {
  Assessment,
  AssessmentSummary,
  AuditEvent,
  Connection,
  Dossier,
  FactProposal,
  ProviderSettings,
  UseCaseSummary,
} from "./types";

export class ApiError extends Error {
  readonly status: number;
  readonly detail: string;

  constructor(status: number, detail: string) {
    super(detail);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
  }
}

export interface ApiClient {
  getUseCases(): Promise<UseCaseSummary[]>;
  getAssessments(): Promise<AssessmentSummary[]>;
  getAssessment(id: string): Promise<Assessment>;
  getProposals(id: string): Promise<FactProposal[]>;
  createUseCase(name: string): Promise<{ id: string; name: string }>;
  createDraft(useCaseId: string, dossier: Dossier, previousId?: string): Promise<Assessment>;
  runAssessment(id: string): Promise<Assessment>;
  acceptProposal(id: string, proposalId: string, rationale: string): Promise<unknown>;
  rejectProposal(id: string, proposalId: string, rationale: string): Promise<unknown>;
  completeVerification(id: string): Promise<Assessment>;
  requestEvidence(id: string, rationale: string): Promise<Assessment>;
  review(
    id: string,
    decision: "APPROVED" | "REJECTED",
    rationale: string,
    requestedOutcome?: string,
  ): Promise<Assessment>;
  replay(id: string): Promise<{ matched: boolean; different_fields: string[] }>;
  history(useCaseId: string): Promise<AuditEvent[]>;
  metrics(): Promise<Record<string, unknown>>;
  auditVerify(): Promise<Record<string, unknown>>;
  providerSettings(): Promise<ProviderSettings>;
  selectProvider(profile: string): Promise<ProviderSettings>;
  testProvider(): Promise<Record<string, unknown>>;
  demoStatus(): Promise<DemoStatus>;
  demoBootstrap(): Promise<DemoBootstrap>;
  demoReset(): Promise<DemoReset>;
}

export interface DemoStatus {
  mode: string;
  demo: boolean;
  provider: string;
  paid_inference_enabled: boolean;
  database_isolated: boolean;
  use_cases: number;
  identities_generated: boolean;
}

export interface DemoBootstrap {
  mode: string;
  roles: Record<string, { subject: string; token: string }>;
  cases: Array<{ id: string; name: string }>;
}

export interface DemoReset {
  mode: string;
  reset: boolean;
  cases: Array<{ id: string; name: string }>;
}

function endpoint(base: string, path: string): string {
  const cleanBase = base.trim().replace(/\/+$/, "");
  return `${cleanBase}${path}`;
}

export function createApiClient(connection: Connection): ApiClient {
  async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
    const response = await fetch(endpoint(connection.apiBase, path), {
      ...init,
      credentials: "omit",
      cache: "no-store",
      headers: {
        Accept: "application/json",
        ...(init.body ? { "Content-Type": "application/json" } : {}),
        Authorization: `Bearer ${connection.token}`,
        ...init.headers,
      },
    });

    if (!response.ok) {
      let detail = `Request failed (${response.status})`;
      try {
        const body = (await response.json()) as { detail?: unknown };
        if (typeof body.detail === "string") detail = body.detail;
      } catch {
        // Keep the error message bounded; response bodies may contain private data.
      }
      throw new ApiError(response.status, detail);
    }

    if (response.status === 204) return undefined as T;
    return (await response.json()) as T;
  }

  const json = (body: unknown): Pick<RequestInit, "method" | "body"> => ({
    method: "POST",
    body: JSON.stringify(body),
  });

  return {
    getUseCases: () => request("/use-cases"),
    getAssessments: () => request("/assessments"),
    getAssessment: (id) => request(`/assessments/${encodeURIComponent(id)}`),
    getProposals: (id) => request(`/assessments/${encodeURIComponent(id)}/proposals`),
    createUseCase: (name) => request("/use-cases", json({ name })),
    createDraft: (useCaseId, dossier, previousId) =>
      request(
        `/use-cases/${encodeURIComponent(useCaseId)}/assessments`,
        json({
          dossier,
          ...(previousId ? { previous_assessment_id: previousId } : {}),
        }),
      ),
    runAssessment: (id) => request(`/assessments/${encodeURIComponent(id)}/run`, json({})),
    acceptProposal: (id, proposalId, rationale) =>
      request(
        `/assessments/${encodeURIComponent(id)}/proposals/${encodeURIComponent(proposalId)}/accept`,
        json({ rationale }),
      ),
    rejectProposal: (id, proposalId, rationale) =>
      request(
        `/assessments/${encodeURIComponent(id)}/proposals/${encodeURIComponent(proposalId)}/reject`,
        json({ rationale }),
      ),
    completeVerification: (id) =>
      request(`/assessments/${encodeURIComponent(id)}/fact-verification/complete`, json({})),
    requestEvidence: (id, rationale) =>
      request(`/assessments/${encodeURIComponent(id)}/evidence-requests`, json({ rationale })),
    review: (id, decision, rationale, requestedOutcome) =>
      request(
        `/assessments/${encodeURIComponent(id)}/reviews`,
        json({
          decision,
          rationale,
          ...(requestedOutcome ? { requested_outcome_for_revision: requestedOutcome } : {}),
        }),
      ),
    replay: (id) => request(`/assessments/${encodeURIComponent(id)}/replay`, json({})),
    history: (useCaseId) => request(`/use-cases/${encodeURIComponent(useCaseId)}/history`),
    metrics: () => request("/metrics"),
    auditVerify: () => request("/audit/verify"),
    providerSettings: () => request("/settings/provider"),
    selectProvider: (profile) =>
      request("/settings/provider", {
        method: "PUT",
        body: JSON.stringify({ profile }),
        headers: { "Content-Type": "application/json" },
      }),
    testProvider: () => request("/settings/provider/connection-test", json({})),
    demoStatus: () => request("/demo/status"),
    demoBootstrap: () => request("/demo/bootstrap", json({})),
    demoReset: () => request("/demo/reset", json({})),
  };
}

export async function fetchDemoStatus(apiBase: string): Promise<DemoStatus | null> {
  const cleanBase = apiBase.trim().replace(/\/+$/, "");
  try {
    const response = await fetch(`${cleanBase}/demo/status`, {
      headers: { Accept: "application/json" },
      cache: "no-store",
    });
    if (!response.ok) return null;
    return (await response.json()) as DemoStatus;
  } catch {
    return null;
  }
}

export function safeErrorMessage(error: unknown): string {
  if (error instanceof ApiError) {
    if (error.status === 401) return "The API rejected these credentials.";
    if (error.status === 403) return "This action is not available to the authenticated role.";
    if (error.status >= 500) return "The API could not complete the request.";
    return error.detail;
  }
  if (error instanceof TypeError) return "The API could not be reached. Check the URL and server.";
  return "The request could not be completed.";
}

export function secureApiBase(value: string): string | null {
  const trimmed = value.trim();
  if (!trimmed) return "";
  try {
    const url = new URL(trimmed);
    const loopback =
      url.hostname === "localhost" ||
      url.hostname === "127.0.0.1" ||
      url.hostname === "[::1]" ||
      url.hostname === "::1";
    if (url.protocol !== "https:" && !loopback) return null;
    return url.origin;
  } catch {
    return null;
  }
}

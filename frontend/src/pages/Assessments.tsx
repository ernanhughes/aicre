import { useCallback, useEffect, useMemo, useState, type ReactNode } from "react";
import type { ApiClient } from "../api";
import { safeErrorMessage } from "../api";
import {
  Badge,
  Button,
  EmptyState,
  Icon,
  Notice,
  PageHeading,
  Panel,
  ValuePair,
  downloadJson,
  formatMoney,
  formatNumber,
  prettyLabel,
} from "../components";
import type {
  ApiSnapshot,
  Assessment,
  AssessmentSummary,
  AuditEvent,
  Connection,
  EvidenceQuestion,
  FactProposal,
  PageId,
  WorkflowResult,
} from "../types";
import { AssessmentComposer } from "./AssessmentComposer";
import {
  AssessmentStateBadge,
  DossierView,
  EvidenceQuestions,
  ProposalList,
  TraceView,
} from "./assessmentParts";
import { RecordedReplay } from "./RecordedReplay";

type DetailTab = "overview" | "facts" | "trace" | "audit";
type WorkspaceMode = "workspace" | "recorded";

export function AssessmentsPage({
  client,
  connection,
  snapshot,
  refreshing,
  onConnect,
  onRefresh,
  onToast,
}: {
  client: ApiClient | null;
  connection: Connection | null;
  snapshot: ApiSnapshot | null;
  refreshing: boolean;
  onConnect: () => void;
  onRefresh: () => Promise<void>;
  onToast: (message: string, tone?: "neutral" | "good" | "warning" | "danger" | "blue") => void;
}) {
  const [mode, setMode] = useState<WorkspaceMode>(client ? "workspace" : "recorded");
  const [detailTab, setDetailTab] = useState<DetailTab>("overview");
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [assessment, setAssessment] = useState<Assessment | null>(null);
  const [proposals, setProposals] = useState<FactProposal[]>([]);
  const [history, setHistory] = useState<AuditEvent[]>([]);
  const [previousState, setPreviousState] = useState<string | null>(null);
  const [loadingDetail, setLoadingDetail] = useState(false);
  const [actionBusy, setActionBusy] = useState(false);
  const [assessmentError, setAssessmentError] = useState("");
  const [search, setSearch] = useState("");
  const [composer, setComposer] = useState<"new" | "revision" | null>(null);
  const [runGateOpen, setRunGateOpen] = useState(false);
  const [runAcknowledged, setRunAcknowledged] = useState(false);
  const [factRationale, setFactRationale] = useState("");
  const [evidenceRequest, setEvidenceRequest] = useState<EvidenceQuestion | null>(null);
  const [evidenceRationale, setEvidenceRationale] = useState("");
  const [reviewDecision, setReviewDecision] = useState<"APPROVED" | "REJECTED" | null>(null);
  const [reviewRationale, setReviewRationale] = useState("");
  const [alternativeOutcome, setAlternativeOutcome] = useState("");
  const [replayResult, setReplayResult] = useState<{ matched: boolean; different_fields: string[] } | null>(null);

  useEffect(() => {
    setMode(client ? "workspace" : "recorded");
    setSelectedId(null);
    setAssessment(null);
    setProposals([]);
    setHistory([]);
    setAssessmentError("");
  }, [client]);

  const loadAssessment = useCallback(
    async (id: string) => {
      if (!client) return;
      setLoadingDetail(true);
      setAssessmentError("");
      setReplayResult(null);
      try {
        const next = await client.getAssessment(id);
        const [nextProposals, nextHistory, previous] = await Promise.all([
          next.result ? client.getProposals(id) : Promise.resolve([]),
          client.history(next.use_case_id),
          next.previous_id ? client.getAssessment(next.previous_id) : Promise.resolve(null),
        ]);
        setSelectedId(id);
        setAssessment(next);
        setProposals(nextProposals);
        setHistory(nextHistory);
        setPreviousState(previous?.state ?? null);
      } catch (error) {
        setAssessmentError(safeErrorMessage(error));
      } finally {
        setLoadingDetail(false);
      }
    },
    [client],
  );

  const assessmentName = useMemo(() => {
    if (!assessment || !snapshot) return "Assessment";
    return (
      snapshot.useCases.find((item) => item.id === assessment.use_case_id)?.name ?? "Assessment"
    );
  }, [assessment, snapshot]);

  const inventory = useMemo(() => {
    const items = snapshot?.assessments ?? [];
    const useCases = new Map((snapshot?.useCases ?? []).map((item) => [item.id, item.name]));
    const query = search.trim().toLowerCase();
    return items
      .filter((item) => {
        const name = useCases.get(item.use_case_id) ?? "";
        return (
          !query ||
          name.toLowerCase().includes(query) ||
          item.id.toLowerCase().includes(query) ||
          item.state.toLowerCase().includes(query)
        );
      })
      .map((item) => ({ ...item, name: useCases.get(item.use_case_id) ?? "Unnamed use case" }));
  }, [snapshot, search]);

  const latestAssessment = useMemo(() => {
    if (!assessment || !snapshot) return false;
    const latest = snapshot.assessments
      .filter((item) => item.use_case_id === assessment.use_case_id)
      .reduce<AssessmentSummary | null>(
        (current, item) => (!current || item.revision > current.revision ? item : current),
        null,
      );
    return latest?.id === assessment.id;
  }, [assessment, snapshot]);

  const refreshSelected = async (id = assessment?.id) => {
    await onRefresh();
    if (id) await loadAssessment(id);
  };

  const handleSaved = async (draft: Assessment, name: string) => {
    setComposer(null);
    setMode("workspace");
    await onRefresh();
    await loadAssessment(draft.id);
    onToast(`${name} saved as an immutable DRAFT. No extraction was started.`);
  };

  const startRun = async () => {
    if (!client || !assessment || !runAcknowledged) return;
    setActionBusy(true);
    setAssessmentError("");
    try {
      const completed = await client.runAssessment(assessment.id);
      setRunGateOpen(false);
      setRunAcknowledged(false);
      await onRefresh();
      await loadAssessment(completed.id);
      onToast(
        previousState === "FACTS_VERIFIED"
          ? "Deterministic assessment completed from analyst-verified facts."
          : "Assessment run completed using the server-selected provider.",
      );
    } catch (error) {
      setAssessmentError(safeErrorMessage(error));
    } finally {
      setActionBusy(false);
    }
  };

  const decideProposal = async (decision: "accept" | "reject", proposal: FactProposal) => {
    if (!client || !assessment) return;
    if (!factRationale.trim()) {
      setAssessmentError("Enter an analyst rationale before deciding this fact proposal.");
      return;
    }
    setActionBusy(true);
    setAssessmentError("");
    try {
      if (decision === "accept") {
        await client.acceptProposal(assessment.id, proposal.id, factRationale.trim());
      } else {
        await client.rejectProposal(assessment.id, proposal.id, factRationale.trim());
      }
      setFactRationale("");
      await refreshSelected(assessment.id);
      onToast(`Fact proposal ${decision === "accept" ? "accepted" : "rejected"} and audited.`);
    } catch (error) {
      setAssessmentError(safeErrorMessage(error));
    } finally {
      setActionBusy(false);
    }
  };

  const completeVerification = async () => {
    if (!client || !assessment) return;
    setActionBusy(true);
    setAssessmentError("");
    try {
      const child = await client.completeVerification(assessment.id);
      await onRefresh();
      await loadAssessment(child.id);
      setDetailTab("overview");
      onToast("Verification completed. A new draft revision was created; extraction has not run.");
    } catch (error) {
      setAssessmentError(safeErrorMessage(error));
    } finally {
      setActionBusy(false);
    }
  };

  const requestTargetedEvidence = async () => {
    if (!client || !assessment || !evidenceRationale.trim()) {
      setAssessmentError("Add a concise rationale for the evidence request.");
      return;
    }
    setActionBusy(true);
    setAssessmentError("");
    try {
      await client.requestEvidence(assessment.id, evidenceRationale.trim());
      setEvidenceRequest(null);
      setEvidenceRationale("");
      await refreshSelected(assessment.id);
      onToast("Evidence request recorded by the authenticated reviewer.");
    } catch (error) {
      setAssessmentError(safeErrorMessage(error));
    } finally {
      setActionBusy(false);
    }
  };

  const submitReview = async () => {
    if (!client || !assessment || !reviewDecision || !reviewRationale.trim()) {
      setAssessmentError("A reviewer rationale is required.");
      return;
    }
    setActionBusy(true);
    setAssessmentError("");
    try {
      await client.review(
        assessment.id,
        reviewDecision,
        reviewRationale.trim(),
        reviewDecision === "REJECTED" && alternativeOutcome
          ? alternativeOutcome
          : undefined,
      );
      setReviewDecision(null);
      setReviewRationale("");
      setAlternativeOutcome("");
      await refreshSelected(assessment.id);
      onToast(`Reviewer decision recorded: ${reviewDecision}.`);
    } catch (error) {
      setAssessmentError(safeErrorMessage(error));
    } finally {
      setActionBusy(false);
    }
  };

  const replayRules = async () => {
    if (!client || !assessment) return;
    setActionBusy(true);
    setAssessmentError("");
    try {
      const result = await client.replay(assessment.id);
      setReplayResult(result);
      onToast(result.matched ? "Deterministic replay matched." : "Replay found differences; investigate.");
    } catch (error) {
      setAssessmentError(safeErrorMessage(error));
    } finally {
      setActionBusy(false);
    }
  };

  const canEdit = connection?.role === "editor";
  const canAnalyze = connection?.role === "analyst";
  const canReview = connection?.role === "reviewer";
  const profile =
    snapshot?.provider.profiles[snapshot.provider.selected_profile] ?? null;
  const externalProvider = profile?.mode === "external";
  const verifiedRun = previousState === "FACTS_VERIFIED";
  const canCreateRevision =
    Boolean(assessment) &&
    latestAssessment &&
    ["AWAITING_EVIDENCE", "APPROVED", "REJECTED"].includes(assessment?.state ?? "");

  const exportCurrent = () => {
    if (!assessment) return;
    downloadJson(
      `airce-assessment-${assessment.id}-r${assessment.revision}.json`,
      {
        exported_at_utc: new Date().toISOString(),
        source: "Authenticated AIRCE workspace",
        assessment,
        fact_proposals: proposals,
        use_case_history: history,
        replay: replayResult,
      },
    );
  };

  return (
    <div className="page-stack">
      <PageHeading
        eyebrow="AIRCE · Evidence workflow"
        title="Assessments"
        description="Capture a dossier, inspect grounded proposals and preserve reviewer authority."
        action={
          mode === "workspace" && client ? (
            <div className="heading-actions">
              <Button icon="refresh" onClick={() => refreshSelected()} disabled={refreshing}>
                {refreshing ? "Refreshing…" : "Refresh"}
              </Button>
              {canEdit && (
                <Button variant="primary" icon="plus" onClick={() => setComposer("new")}>
                  New assessment
                </Button>
              )}
            </div>
          ) : !client ? (
            <Button variant="secondary" icon="lock" onClick={onConnect}>
              Connect workspace
            </Button>
          ) : null
        }
      />

      <div className="assessment-mode-tabs" role="tablist" aria-label="Assessment view">
        <button
          className={mode === "workspace" ? "is-active" : ""}
          role="tab"
          aria-selected={mode === "workspace"}
          onClick={() => setMode("workspace")}
        >
          <Icon name="assessments" size={16} />
          Live workspace
          {client && snapshot && <span className="mode-tab-count">{snapshot.assessments.length}</span>}
        </button>
        <button
          className={mode === "recorded" ? "is-active" : ""}
          role="tab"
          aria-selected={mode === "recorded"}
          onClick={() => setMode("recorded")}
        >
          <Icon name="play" size={15} />
          Recorded cassette replay
          <Badge tone="good">Offline</Badge>
        </button>
      </div>

      {mode === "recorded" ? (
        <RecordedReplay />
      ) : !client || !connection ? (
        <Panel className="connect-prompt">
          <EmptyState
            icon="lock"
            title="Live workspace is not connected"
            description="Workspace inventory and actions are unavailable until an authenticated API identity is connected. The recorded cassette replay above works without credentials."
            action={
              <Button variant="primary" icon="lock" onClick={onConnect}>
                Connect API
              </Button>
            }
          />
        </Panel>
      ) : (
        <div className="assessment-workspace">
          <aside className="assessment-inventory">
            <div className="assessment-inventory__heading">
              <div>
                <span>WORKSPACE</span>
                <strong>Assessment inventory</strong>
              </div>
              <Badge>{formatNumber(snapshot?.assessments.length ?? 0)}</Badge>
            </div>
            <label className="inventory-search">
              <Icon name="search" size={15} />
              <input
                aria-label="Search assessments"
                placeholder="Search assessments…"
                value={search}
                onChange={(event) => setSearch(event.target.value)}
              />
            </label>
            {assessmentError && (
              <div className="inventory-error" role="alert">
                {assessmentError}
              </div>
            )}
            <div className="assessment-inventory__list">
              {inventory.length === 0 ? (
                <EmptyState
                  icon={search ? "search" : "file"}
                  title={search ? "No matching assessments" : "No assessments in this workspace"}
                  description={
                    search
                      ? "Try a different case name, state or identifier."
                      : "The authenticated API returned an empty assessment inventory."
                  }
                  action={
                    !search && canEdit ? (
                      <Button variant="secondary" icon="plus" onClick={() => setComposer("new")}>
                        Create first assessment
                      </Button>
                    ) : undefined
                  }
                />
              ) : (
                inventory.map((item) => (
                  <AssessmentListRow
                    key={item.id}
                    item={item}
                    active={selectedId === item.id}
                    onClick={() => {
                      setComposer(null);
                      setDetailTab("overview");
                      void loadAssessment(item.id);
                    }}
                  />
                ))
              )}
            </div>
            <div className="inventory-footer">
              <Icon name="lock" size={13} />
              <span>Authenticated · read-only list API</span>
            </div>
          </aside>

          <section className="assessment-detail">
            {composer ? (
              <AssessmentComposer
                client={client}
                revision={composer === "revision" ? assessment : null}
                onSaved={handleSaved}
                onCancel={() => setComposer(null)}
              />
            ) : loadingDetail ? (
              <Panel className="loading-panel">
                <div className="loading-state">
                  <span className="loading-spinner" />
                  <strong>Loading assessment record…</strong>
                </div>
              </Panel>
            ) : !assessment ? (
              <Panel className="assessment-placeholder">
                <EmptyState
                  icon="assessments"
                  title="Choose an assessment"
                  description="Select a revision from the authenticated inventory to inspect its dossier, source proposals, decision trace and audit history."
                  action={
                    canEdit ? (
                      <Button variant="primary" icon="plus" onClick={() => setComposer("new")}>
                        Create an assessment
                      </Button>
                    ) : undefined
                  }
                />
              </Panel>
            ) : (
              <div className="assessment-detail-stack">
                <AssessmentHeader
                  assessment={assessment}
                  name={assessmentName}
                  canEdit={canEdit}
                  canReview={canReview}
                  canReplay={canReview && Boolean(assessment.result) && !assessment.result?.classification_deferred}
                  replayBusy={actionBusy}
                  replayResult={replayResult}
                  onExport={exportCurrent}
                  onReplay={replayRules}
                  onCreateRevision={() => setComposer("revision")}
                  canCreateRevision={canCreateRevision}
                />

                {assessmentError && (
                  <div className="detail-error" role="alert">
                    <Icon name="warning" size={15} />
                    <span>{assessmentError}</span>
                  </div>
                )}

                {assessment.state === "DRAFT" && canEdit && (
                  <RunPanel
                    assessment={assessment}
                    profile={profile}
                    previousState={previousState}
                    externalProvider={externalProvider}
                    verifiedRun={verifiedRun}
                    open={runGateOpen}
                    acknowledged={runAcknowledged}
                    busy={actionBusy}
                    onOpen={() => {
                      setRunGateOpen(true);
                      setRunAcknowledged(false);
                      setAssessmentError("");
                    }}
                    onCancel={() => {
                      setRunGateOpen(false);
                      setRunAcknowledged(false);
                    }}
                    onAcknowledge={setRunAcknowledged}
                    onRun={startRun}
                  />
                )}

                {assessment.state === "DRAFT" && !canEdit && (
                  <Notice tone="warning" title="Editor authority required">
                    This revision is a draft. The API requires an authenticated editor to start the
                    assessment.
                  </Notice>
                )}

                <div className="assessment-detail-tabs" role="tablist" aria-label="Assessment details">
                  {[
                    ["overview", "Dossier & result"],
                    ["facts", `Source proposals${proposals.length ? ` · ${proposals.length}` : ""}`],
                    ["trace", "Decision trace"],
                    ["audit", `Audit history · ${history.length}`],
                  ].map(([key, label]) => (
                    <button
                      key={key}
                      role="tab"
                      aria-selected={detailTab === key}
                      className={detailTab === key ? "is-active" : ""}
                      onClick={() => setDetailTab(key as DetailTab)}
                    >
                      {label}
                    </button>
                  ))}
                </div>

                {detailTab === "overview" && (
                  <div className="detail-tab-content">
                    <Panel
                      title="Submitted dossier"
                      subtitle={`${assessmentName} · revision ${assessment.revision}`}
                    >
                      <DossierView assessment={assessment} />
                    </Panel>
                    {assessment.result ? (
                      <ResultSummary assessment={assessment} />
                    ) : (
                      <div className="result-not-yet">
                        <span className="result-not-yet__icon">
                          <Icon name="clock" size={17} />
                        </span>
                        <div>
                          <strong>No assessment result yet</strong>
                          <p>
                            This record is a draft. No provider has been called; use the explicit
                            editor run control above.
                          </p>
                        </div>
                      </div>
                    )}
                    {assessment.result && (
                      <Panel
                        title="Targeted evidence questions"
                        subtitle="Generated by the deterministic rules and evidence validation path."
                      >
                        <EvidenceQuestions
                          requests={assessment.result.evidence_requests ?? []}
                          alreadyAwaiting={assessment.state === "AWAITING_EVIDENCE"}
                          canRequest={canReview && assessment.state === "PENDING_REVIEW"}
                          busy={actionBusy}
                          onRequest={(request) => {
                            setEvidenceRequest(request);
                            setEvidenceRationale(
                              `Request ${request.fact_key}: ${request.question} Please supply ${request.evidence_to_supply}.`,
                            );
                          }}
                        />
                        {assessment.state === "AWAITING_EVIDENCE" && (
                          <div className="inline-hint">
                            <Icon name="info" size={15} />
                            This revision is already awaiting evidence. Add sources in a new draft
                            revision after the supporting material is available.
                          </div>
                        )}
                      </Panel>
                    )}
                  </div>
                )}

                {detailTab === "facts" && (
                  <div className="detail-tab-content">
                    <Panel
                      title="Source-bound fact proposals"
                      subtitle="The model suggests; an authorised analyst decides. Excerpt presence is not semantic support."
                    >
                      {canAnalyze && assessment.state === "PENDING_FACT_VERIFICATION" && (
                        <label className="field rationale-field">
                          <span>Analyst rationale for next decision</span>
                          <input
                            value={factRationale}
                            onChange={(event) => setFactRationale(event.target.value)}
                            placeholder="Explain why the selected source supports or fails to support the fact."
                            maxLength={400}
                          />
                        </label>
                      )}
                      {assessment.state === "PENDING_FACT_VERIFICATION" && !canAnalyze && (
                        <Notice tone="warning" title="Analyst role required">
                          This API operation accepts decisions only from an authenticated analyst.
                        </Notice>
                      )}
                      <ProposalList
                        proposals={proposals}
                        onDecision={
                          canAnalyze && assessment.state === "PENDING_FACT_VERIFICATION"
                            ? decideProposal
                            : undefined
                        }
                        busy={actionBusy}
                      />
                      {canAnalyze &&
                        assessment.state === "PENDING_FACT_VERIFICATION" &&
                        proposals.length > 0 && (
                          <div className="complete-verification">
                            <div>
                              <strong>Seal analyst verification</strong>
                              <span>
                                {proposals.filter((item) => item.verification).length} of{" "}
                                {proposals.length} proposals decided
                              </span>
                            </div>
                            <Button
                              variant="primary"
                              icon="check"
                              onClick={completeVerification}
                              disabled={
                                actionBusy || proposals.some((item) => !item.verification)
                              }
                            >
                              Complete & create verified revision
                            </Button>
                          </div>
                        )}
                    </Panel>
                    {assessment.result && (
                      <Panel
                        title="Established facts"
                        subtitle="Facts entering the rules after validation or analyst verification."
                      >
                        <EstablishedFacts result={assessment.result} />
                      </Panel>
                    )}
                  </div>
                )}

                {detailTab === "trace" && (
                  <div className="detail-tab-content">
                    {assessment.result ? (
                      <>
                        <Panel
                          title="Deterministic classification trace"
                          subtitle="Rule evaluation is versioned, reproducible and separate from model extraction."
                        >
                          <TraceView result={assessment.result} />
                        </Panel>
                        <Panel
                          title="Evidence requests"
                          subtitle="Fact-level questions and useful material are recorded by the result."
                        >
                          <EvidenceQuestions
                            requests={assessment.result.evidence_requests ?? []}
                            alreadyAwaiting={assessment.state === "AWAITING_EVIDENCE"}
                          />
                        </Panel>
                      </>
                    ) : (
                      <EmptyState
                        icon="clock"
                        title="No trace is available"
                        description="A draft has not been run, so no classification trace exists."
                      />
                    )}
                  </div>
                )}

                {detailTab === "audit" && (
                  <div className="detail-tab-content">
                    <Panel
                      title="Use-case audit history"
                      subtitle="The API returns append-only events for this use case. Subjects are server identities."
                    >
                      {history.length === 0 ? (
                        <EmptyState
                          icon="file"
                          title="No audit events returned"
                          description="The audit history is unavailable or the use case has no events."
                        />
                      ) : (
                        <div className="audit-history">
                          {history.map((event, index) => (
                            <div
                              className={`audit-event ${event.assessment_id === assessment.id ? "audit-event--current" : ""}`}
                              key={`${event.seq}-${event.action}-${index}`}
                            >
                              <span className="audit-event__seq">
                                {String(event.seq).padStart(2, "0")}
                              </span>
                              <div className="audit-event__main">
                                <strong>{event.action}</strong>
                                <small>
                                  {event.actor} · r{event.revision ?? "—"} · {event.state ?? "use case"}
                                </small>
                              </div>
                              <time>
                                {new Date(event.timestamp_utc).toLocaleString()}
                              </time>
                            </div>
                          ))}
                        </div>
                      )}
                      <div className="audit-disclaimer">
                        <Icon name="warning" size={14} />
                        The chain is stored in the same SQLite database. A privileged operator
                        could rewrite and re-hash it; independent external anchoring is not
                        implemented.
                      </div>
                    </Panel>
                  </div>
                )}

                {canReview && assessment.state === "PENDING_REVIEW" && (
                  <ReviewerActions
                    assessment={assessment}
                    busy={actionBusy}
                    onDecision={setReviewDecision}
                    onRequestEvidence={(rationale) => {
                      setEvidenceRequest({
                        fact_key: "reviewer_request",
                        question: "Record a reviewer-directed request for additional evidence.",
                        reason: "reviewer_requested",
                        why: "The reviewer requested a clarification before making a decision.",
                        evidence_to_supply: "Supporting documentation identified by the reviewer.",
                        provisions: [],
                      });
                      setEvidenceRationale(rationale);
                    }}
                  />
                )}

                {assessment.state === "PENDING_REVIEW" && !canReview && (
                  <Notice tone="warning" title="Reviewer authority required">
                    A distinct authenticated reviewer must record an approval, rejection or evidence
                    request. The API enforces separation of duties.
                  </Notice>
                )}
              </div>
            )}
          </section>
        </div>
      )}

      {evidenceRequest && (
        <ActionDialog
          title="Request targeted evidence"
          subtitle="The API records a reviewer transition with this rationale. The deterministic question remains attached to the assessment result."
          rationale={evidenceRationale}
          setRationale={setEvidenceRationale}
          busy={actionBusy}
          onClose={() => setEvidenceRequest(null)}
          onSubmit={requestTargetedEvidence}
          submitLabel="Record evidence request"
        >
          <div className="requested-fact-callout">
            <span className="mono">{evidenceRequest.fact_key}</span>
            <strong>{evidenceRequest.question}</strong>
            <small>Useful material: {evidenceRequest.evidence_to_supply}</small>
          </div>
        </ActionDialog>
      )}

      {reviewDecision && (
        <ActionDialog
          title={reviewDecision === "APPROVED" ? "Approve proposal" : "Reject proposal"}
          subtitle="Only the authenticated reviewer identity can submit this decision. The API checks subject separation and release integrity."
          rationale={reviewRationale}
          setRationale={setReviewRationale}
          busy={actionBusy}
          onClose={() => setReviewDecision(null)}
          onSubmit={submitReview}
          submitLabel={reviewDecision === "APPROVED" ? "Record approval" : "Record rejection"}
          danger={reviewDecision === "REJECTED"}
        >
          {reviewDecision === "REJECTED" && (
            <label className="field">
              <span>Requested outcome for a future revision (optional)</span>
              <select value={alternativeOutcome} onChange={(event) => setAlternativeOutcome(event.target.value)}>
                <option value="">No alternative requested</option>
                {[
                  "OUT_OF_SCOPE",
                  "POTENTIALLY_PROHIBITED",
                  "HIGH_RISK",
                  "ARTICLE_6_EXCEPTION_CANDIDATE",
                  "NOT_HIGH_RISK",
                  "INSUFFICIENT_EVIDENCE",
                ].map((outcome) => (
                  <option value={outcome} key={outcome}>{outcome}</option>
                ))}
              </select>
            </label>
          )}
        </ActionDialog>
      )}
    </div>
  );
}

function AssessmentListRow({
  item,
  active,
  onClick,
}: {
  item: AssessmentSummary & { name: string };
  active: boolean;
  onClick: () => void;
}) {
  return (
    <button
      className={`assessment-list-row ${active ? "assessment-list-row--active" : ""}`}
      onClick={onClick}
    >
      <div className="assessment-list-row__icon">
        <Icon name="file" size={16} />
      </div>
      <div className="assessment-list-row__copy">
        <strong>{item.name}</strong>
        <span>
          Revision {item.revision} · {item.proposed_outcome ?? "No result"}
        </span>
        <AssessmentStateBadge state={item.state} />
      </div>
      <Icon name="chevron" size={15} />
    </button>
  );
}

function AssessmentHeader({
  assessment,
  name,
  canEdit,
  canReview,
  canReplay,
  replayBusy,
  replayResult,
  onExport,
  onReplay,
  onCreateRevision,
  canCreateRevision,
}: {
  assessment: Assessment;
  name: string;
  canEdit: boolean;
  canReview: boolean;
  canReplay: boolean;
  replayBusy: boolean;
  replayResult: { matched: boolean; different_fields: string[] } | null;
  onExport: () => void;
  onReplay: () => void;
  onCreateRevision: () => void;
  canCreateRevision: boolean;
}) {
  return (
    <div className="assessment-header">
      <div className="assessment-header__copy">
        <div className="assessment-header__eyebrow">
          <span className="mono">{assessment.id.slice(0, 12)}</span>
          <span>·</span>
          <span>Revision {assessment.revision}</span>
          {assessment.previous_id && <span>· Supersedes {assessment.previous_id.slice(0, 10)}</span>}
        </div>
        <h2>{name}</h2>
        <div className="assessment-header__meta">
          <AssessmentStateBadge state={assessment.state} />
          {assessment.approved_outcome && (
            <Badge tone="good">Approved outcome · {assessment.approved_outcome}</Badge>
          )}
          {assessment.result?.classification_deferred && (
            <Badge tone="warning">Classification deferred</Badge>
          )}
        </div>
      </div>
      <div className="assessment-header__actions">
        {canCreateRevision && canEdit && (
          <Button size="small" icon="plus" onClick={onCreateRevision}>
            New revision
          </Button>
        )}
        {canReplay && canReview && (
          <Button size="small" icon="refresh" onClick={onReplay} disabled={replayBusy}>
            Replay rules
          </Button>
        )}
        <Button size="small" icon="download" onClick={onExport}>
          Export JSON
        </Button>
      </div>
      {replayResult && (
        <div className={`replay-result ${replayResult.matched ? "replay-result--good" : "replay-result--bad"}`}>
          <Icon name={replayResult.matched ? "check" : "warning"} size={14} />
          <span>
            Deterministic replay {replayResult.matched ? "matched" : "differs"}
            {replayResult.different_fields.length
              ? ` · ${replayResult.different_fields.join(", ")}`
              : ""}
          </span>
        </div>
      )}
    </div>
  );
}

function RunPanel({
  assessment,
  profile,
  previousState,
  externalProvider,
  verifiedRun,
  open,
  acknowledged,
  busy,
  onOpen,
  onCancel,
  onAcknowledge,
  onRun,
}: {
  assessment: Assessment;
  profile: ApiSnapshot["provider"]["profiles"][string] | null;
  previousState: string | null;
  externalProvider: boolean;
  verifiedRun: boolean;
  open: boolean;
  acknowledged: boolean;
  busy: boolean;
  onOpen: () => void;
  onCancel: () => void;
  onAcknowledge: (value: boolean) => void;
  onRun: () => void;
}) {
  const externalBlocked =
    externalProvider && assessment.dossier.model_data_policy !== "sanitized_external";
  return (
    <div className="run-panel">
      {!open ? (
        <div className="run-panel__closed">
          <span className="run-panel__icon">
            <Icon name={verifiedRun ? "check" : "play"} size={17} />
          </span>
          <div>
            <strong>{verifiedRun ? "Verified facts ready for deterministic rules" : "Draft ready for assessment"}</strong>
            <p>
              Selected profile: {profile?.provider ?? "unavailable"} · {profile?.mode ?? "mode unavailable"} ·{" "}
              {profile?.model ?? "no model reported"}
              {verifiedRun && previousState ? ` · predecessor ${previousState}` : ""}
            </p>
          </div>
          <Button variant="primary" icon="play" onClick={onOpen} disabled={externalBlocked}>
            {verifiedRun ? "Run deterministic rules" : "Review & run"}
          </Button>
        </div>
      ) : (
        <div className="run-panel__gate">
          <div className="run-panel__gate-heading">
            <Icon name="warning" size={17} />
            <strong>{verifiedRun ? "Confirm deterministic assessment" : "Confirm one assessment run"}</strong>
          </div>
          {externalBlocked ? (
            <Notice tone="danger" title="External profile will block this dossier">
              The selected profile is external but the dossier is marked local-only. Do not silently
              change the data policy. Create a reviewed revision with an explicit disclosure
              decision first.
            </Notice>
          ) : (
            <Notice tone={verifiedRun ? "good" : "warning"} title={verifiedRun ? "No model extraction in this transition" : "The API uses its selected server-side provider"}>
              {verifiedRun
                ? "The verified-facts revision is evaluated by the deterministic rules. The provider may be read for selection and audit integrity, but extraction is skipped."
                : "This action submits the stored dossier to the API. Depending on the selected server profile, extraction may use a fixture, cassette, local endpoint or owner-authorised external endpoint. The browser never calls a model directly."}
            </Notice>
          )}
          <div className="run-profile-summary">
            <ValuePair label="Provider" value={profile?.provider ?? "Not available"} />
            <ValuePair label="Mode" value={profile?.mode ?? "Not available"} />
            <ValuePair label="Model" value={profile?.model ?? "Not reported"} />
            <ValuePair label="Data policy" value={assessment.dossier.model_data_policy ?? "local_only"} />
          </div>
          {!verifiedRun && !externalBlocked && (
            <label className="confirm-checkbox">
              <input
                type="checkbox"
                checked={acknowledged}
                onChange={(event) => onAcknowledge(event.target.checked)}
              />
              <span>
                I reviewed the disclosure boundary and authorise this single extraction run. Any
                paid external call still requires server-side authorisation and budget controls.
              </span>
            </label>
          )}
          <div className="run-panel__gate-actions">
            <Button variant="quiet" onClick={onCancel} disabled={busy}>Cancel</Button>
            <Button
              variant="primary"
              icon="play"
              onClick={onRun}
              disabled={busy || externalBlocked || (!verifiedRun && !acknowledged)}
            >
              {busy ? "Running…" : verifiedRun ? "Run deterministic rules" : "Submit one extraction"}
            </Button>
          </div>
        </div>
      )}
    </div>
  );
}

function ResultSummary({ assessment }: { assessment: Assessment }) {
  const result = assessment.result!;
  const execution = result.execution;
  const cost = typeof execution.cost_usd === "number" ? execution.cost_usd : null;
  const inputTokens = typeof execution.input_tokens === "number" ? execution.input_tokens : null;
  const outputTokens = typeof execution.output_tokens === "number" ? execution.output_tokens : null;
  const latency = typeof execution.latency_ms === "number" ? execution.latency_ms : null;

  return (
    <Panel
      title="Assessment result"
      subtitle="Current proposal and execution record from the API."
      className="result-summary-panel"
    >
      <div className="result-summary-top">
        <div className={`result-outcome ${result.classification_deferred ? "result-outcome--deferred" : ""}`}>
          <span>{result.classification_deferred ? "Classification deferred" : "Proposed outcome"}</span>
          <strong>{result.outcome}</strong>
          <small>{result.review_status}</small>
        </div>
        <div className="result-summary-facts">
          <ValuePair label="Rule release" value={result.rule_version ?? "Not recorded"} />
          <ValuePair label="Regulatory snapshot" value={result.regulatory_version ?? "Not recorded"} />
          <ValuePair label="Provider mode" value={String(execution.provider_mode ?? "not recorded")} />
          <ValuePair label="Response origin" value={String(execution.response_origin ?? "not recorded")} />
        </div>
      </div>
      <div className="run-metrics-row">
        <div>
          <span>Input tokens</span>
          <strong>{inputTokens == null ? "Not recorded" : formatNumber(inputTokens)}</strong>
        </div>
        <div>
          <span>Output tokens</span>
          <strong>{outputTokens == null ? "Not recorded" : formatNumber(outputTokens)}</strong>
        </div>
        <div>
          <span>Pipeline latency</span>
          <strong>{latency == null ? "Not recorded" : `${Math.round(latency).toLocaleString()} ms`}</strong>
        </div>
        <div>
          <span>Calculated token value</span>
          <strong>{cost == null ? "Unknown" : formatMoney(cost, 6)}</strong>
          <small>Not verified invoice spending</small>
        </div>
      </div>
      {assessment.state === "APPROVED" && assessment.approved_outcome && (
        <div className="approval-strip">
          <Icon name="check" size={16} />
          <span>
            Reviewer-approved outcome: <strong>{assessment.approved_outcome}</strong>
          </span>
        </div>
      )}
    </Panel>
  );
}

function EstablishedFacts({ result }: { result: WorkflowResult }) {
  const facts = Object.entries(result.established_facts ?? {});
  if (facts.length === 0) {
    return (
      <div className="inner-empty">
        <Icon name="warning" size={18} />
        <div>
          <strong>No facts were established</strong>
          <p>Unavailable or deferred facts are not treated as false.</p>
        </div>
      </div>
    );
  }
  return (
    <div className="established-fact-grid">
      {facts.map(([key, fact]) => (
        <div className="established-fact" key={key}>
          <div>
            <strong>{prettyLabel(key)}</strong>
            <span className="mono">{key}</span>
          </div>
          <Badge tone="good">{String(fact.value)}</Badge>
          {fact.provenance && fact.provenance.length > 0 && (
            <small>{fact.provenance.length} provenance record(s)</small>
          )}
        </div>
      ))}
    </div>
  );
}

function ReviewerActions({
  assessment,
  busy,
  onDecision,
  onRequestEvidence,
}: {
  assessment: Assessment;
  busy: boolean;
  onDecision: (decision: "APPROVED" | "REJECTED") => void;
  onRequestEvidence: (rationale: string) => void;
}) {
  const [evidenceText, setEvidenceText] = useState("");
  return (
    <Panel
      title="Reviewer authority"
      subtitle="A reviewer subject distinct from the draft and fact-verification contributors is required."
      className="reviewer-actions-panel"
    >
      <div className="reviewer-actions">
        <Button
          variant="primary"
          icon="check"
          onClick={() => onDecision("APPROVED")}
          disabled={busy}
        >
          Approve proposed outcome
        </Button>
        <Button
          variant="danger"
          icon="close"
          onClick={() => onDecision("REJECTED")}
          disabled={busy}
        >
          Reject proposal
        </Button>
      </div>
      <div className="reviewer-request-row">
        <label className="field">
          <span>Additional reviewer evidence request</span>
          <input
            value={evidenceText}
            onChange={(event) => setEvidenceText(event.target.value)}
            maxLength={400}
            placeholder="Describe the source or clarification needed before a decision"
          />
        </label>
        <Button
          size="small"
          icon="arrow"
          onClick={() => onRequestEvidence(evidenceText)}
          disabled={busy || !evidenceText.trim() || assessment.state !== "PENDING_REVIEW"}
        >
          Request evidence
        </Button>
      </div>
      <p className="microcopy">
        Reviewer transitions do not edit the dossier; add new evidence in a separate revision.
      </p>
    </Panel>
  );
}

function ActionDialog({
  title,
  subtitle,
  rationale,
  setRationale,
  busy,
  onClose,
  onSubmit,
  submitLabel,
  danger = false,
  children,
}: {
  title: string;
  subtitle: string;
  rationale: string;
  setRationale: (value: string) => void;
  busy: boolean;
  onClose: () => void;
  onSubmit: () => void;
  submitLabel: string;
  danger?: boolean;
  children?: ReactNode;
}) {
  return (
    <div className="modal-backdrop" role="presentation">
      <div
        className="modal-card action-modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby="action-title"
      >
        <div className="modal-header">
          <div>
            <div className="eyebrow">AUTHORISED API ACTION</div>
            <h2 id="action-title">{title}</h2>
          </div>
          <button className="icon-button" aria-label="Close dialog" onClick={onClose} disabled={busy}>
            <Icon name="close" />
          </button>
        </div>
        <p className="modal-intro">{subtitle}</p>
        {children}
        <label className="field">
          <span>Rationale <b>*</b></span>
          <textarea
            rows={4}
            value={rationale}
            onChange={(event) => setRationale(event.target.value)}
            maxLength={400}
            placeholder="Record the evidence and reasoning considered."
            required
          />
          <small>{rationale.length} / 400 characters</small>
        </label>
        <div className="modal-actions">
          <Button variant="quiet" onClick={onClose} disabled={busy}>Cancel</Button>
          <Button
            variant={danger ? "danger" : "primary"}
            icon={danger ? "close" : "check"}
            onClick={onSubmit}
            disabled={busy || !rationale.trim()}
          >
            {busy ? "Submitting…" : submitLabel}
          </Button>
        </div>
      </div>
    </div>
  );
}

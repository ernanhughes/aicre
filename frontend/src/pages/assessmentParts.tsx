import type { ReactNode } from "react";
import { Badge, Button, Icon, Panel, prettyLabel } from "../components";
import type {
  Assessment,
  DecisionTraceItem,
  Dossier,
  EvidenceQuestion,
  FactProposal,
  WorkflowResult,
} from "../types";

export function DossierView({
  assessment,
}: {
  assessment: Pick<Assessment, "dossier" | "id" | "revision">;
}) {
  const dossier = assessment.dossier;
  const fields = ([
    ["Intended purpose", dossier.intended_purpose],
    ["Deployment context", dossier.deployment_context],
    ["Jurisdiction", dossier.jurisdiction],
    ["Provider role", dossier.provider_role],
    ["Deployer role", dossier.deployer_role],
    ["Affected persons", dossier.affected_persons],
    ["Decisions influenced", dossier.decisions_influenced],
    ["Human involvement", dossier.human_involvement],
  ] as Array<[string, string | null | undefined]>).filter(
    ([, value]) => typeof value === "string" && value.trim().length > 0,
  );

  return (
    <div className="dossier-view">
      <div className="dossier-view__description">
        <div className="dossier-view__label">
          <span>Natural-language dossier</span>
          <Badge>{dossier.model_data_policy ?? "local_only"}</Badge>
        </div>
        <p>{dossier.description || "No description was supplied."}</p>
      </div>
      {fields.length > 0 && (
        <div className="dossier-facts-grid">
          {fields.map(([label, value]) => (
            <div className="dossier-fact" key={label}>
              <span>{label}</span>
              <strong>{String(value)}</strong>
            </div>
          ))}
        </div>
      )}
      {dossier.uncertainties && dossier.uncertainties.length > 0 && (
        <div className="dossier-uncertainties">
          <strong>Operator-reported uncertainties</strong>
          <ul>
            {dossier.uncertainties.map((item, index) => (
              <li key={`${assessment.id}-uncertainty-${index}`}>{item}</li>
            ))}
          </ul>
        </div>
      )}
      <EvidenceList items={dossier.evidence ?? []} />
    </div>
  );
}

export function EvidenceList({ items }: { items: Dossier["evidence"] }) {
  if (!items || items.length === 0) {
    return (
      <div className="evidence-empty">
        <Icon name="file" size={16} />
        <span>No documentary evidence was supplied with this revision.</span>
      </div>
    );
  }

  return (
    <div className="evidence-list">
      {items.map((item) => (
        <article className="evidence-document" key={item.id}>
          <div className="evidence-document__header">
            <span className="evidence-document__icon">
              <Icon name="file" size={15} />
            </span>
            <div>
              <strong>{item.source}</strong>
              <small>Source ID · {item.id}</small>
            </div>
            <Badge tone="neutral">Supplied evidence</Badge>
          </div>
          <p>{item.text}</p>
        </article>
      ))}
    </div>
  );
}

export function ProposalCard({
  proposal,
  onDecision,
  busy = false,
}: {
  proposal: FactProposal;
  onDecision?: (decision: "accept" | "reject", proposal: FactProposal) => void;
  busy?: boolean;
}) {
  const verification = proposal.verification;
  return (
    <article className="proposal-card">
      <div className="proposal-card__top">
        <div className="proposal-card__identity">
          <span className="proposal-card__index">
            {proposal.key.slice(0, 2).toUpperCase()}
          </span>
          <div>
            <span className="proposal-card__key">{prettyLabel(proposal.key)}</span>
            <small className="mono">{proposal.key}</small>
          </div>
        </div>
        <div className="proposal-card__value">
          <span>Proposed value</span>
          <strong>{String(proposal.value)}</strong>
        </div>
        {verification ? (
          <Badge tone={verification.decision === "ACCEPTED" ? "good" : "danger"}>
            {verification.decision}
          </Badge>
        ) : (
          <Badge tone="warning">Needs analyst</Badge>
        )}
      </div>

      <div className="proposal-sources">
        {proposal.provenance.map((source, index) => (
          <div className="source-quote" key={`${proposal.id}-${source.evidence_id}-${index}`}>
            <div className="source-quote__heading">
              <span className="source-quote__label">
                <Icon name="book" size={14} />
                {source.source}
              </span>
              <span className="source-quote__position">
                chars {source.start}–{source.end}
              </span>
            </div>
            <blockquote>“{source.quote}”</blockquote>
            <details className="source-quote__details">
              <summary>Source binding details</summary>
              <div>
                <span>Evidence ID</span>
                <code>{source.evidence_id}</code>
              </div>
              <div>
                <span>SHA-256</span>
                <code>{source.source_sha256}</code>
              </div>
            </details>
          </div>
        ))}
      </div>

      {verification && (
        <div className="proposal-verification">
          <Icon name="check" size={15} />
          <span>
            {verification.decision} by <strong>{verification.actor}</strong> ·{" "}
            {new Date(verification.timestamp_utc).toLocaleString()}
          </span>
          <small>{verification.rationale}</small>
        </div>
      )}

      {onDecision && !verification && (
        <div className="proposal-actions">
          <span>Analyst review required; no model proposal establishes a fact.</span>
          <div>
            <Button
              variant="quiet"
              size="small"
              onClick={() => onDecision("reject", proposal)}
              disabled={busy}
            >
              Reject proposal
            </Button>
            <Button
              variant="primary"
              size="small"
              icon="check"
              onClick={() => onDecision("accept", proposal)}
              disabled={busy}
            >
              Accept source
            </Button>
          </div>
        </div>
      )}
    </article>
  );
}

export function ProposalList({
  proposals,
  onDecision,
  busy = false,
}: {
  proposals: FactProposal[];
  onDecision?: (decision: "accept" | "reject", proposal: FactProposal) => void;
  busy?: boolean;
}) {
  if (proposals.length === 0) {
    return (
      <div className="inner-empty">
        <Icon name="assessments" size={18} />
        <div>
          <strong>No model proposals on this revision</strong>
          <p>The result may be a deterministic-only assessment or extraction may not have returned usable proposals.</p>
        </div>
      </div>
    );
  }

  return (
    <div className="proposal-list">
      {proposals.map((proposal) => (
        <ProposalCard
          key={proposal.id}
          proposal={proposal}
          onDecision={onDecision}
          busy={busy}
        />
      ))}
    </div>
  );
}

export function TraceView({ result }: { result: WorkflowResult }) {
  const trace = result.decision_trace ?? [];
  return (
    <div className="trace-view">
      <div className="trace-result">
        <div className="trace-result__mark">
          <Icon name={result.classification_deferred ? "clock" : "check"} size={20} />
        </div>
        <div>
          <span>{result.classification_deferred ? "Classification deferred" : "Rule outcome"}</span>
          <strong>{result.outcome}</strong>
          <small>
            {result.review_status} · {result.rule_version ?? "rule version not recorded"}
          </small>
        </div>
      </div>
      <div className="decision-trace">
        {trace.length === 0 ? (
          <div className="inner-empty">
            <Icon name="warning" size={18} />
            <div>
              <strong>No deterministic trace recorded</strong>
              <p>Unavailable trace data is not treated as an empty successful result.</p>
            </div>
          </div>
        ) : (
          trace.map((item: DecisionTraceItem, index: number) => (
            <div className="trace-step" key={`${item.rule}-${index}`}>
              <div className="trace-step__rail">
                <span>{String(index + 1).padStart(2, "0")}</span>
                {index < trace.length - 1 && <i />}
              </div>
              <div className="trace-step__body">
                <div className="trace-step__title">
                  <strong>{prettyLabel(item.rule)}</strong>
                  <span>{item.provisions?.length ? item.provisions.join(" · ") : "No provision cited"}</span>
                </div>
                <p>{item.finding}</p>
              </div>
            </div>
          ))
        )}
      </div>
      {result.citations?.length > 0 && (
        <div className="citation-block">
          <strong>Resolved citations</strong>
          <div className="citation-chips">
            {result.citations.map((citation, index) => (
              <a
                key={`${citation.provision}-${index}`}
                href={citation.url}
                target="_blank"
                rel="noreferrer"
                className="citation-chip"
              >
                {citation.provision}
                <Icon name="externalLink" size={12} />
              </a>
            ))}
          </div>
        </div>
      )}
      {(result.model_uncertainties?.length > 0 ||
        result.issues?.length > 0 ||
        result.missing_facts?.length > 0) && (
        <div className="trace-limits">
          <strong>Unresolved items</strong>
          {result.missing_facts?.length > 0 && (
            <p>
              Missing fact slots: <span className="mono">{result.missing_facts.join(", ")}</span>
            </p>
          )}
          {result.issues?.map((issue, index) => <p key={`issue-${index}`}>{issue}</p>)}
          {result.model_uncertainties?.map((uncertainty, index) => (
            <p key={`uncertainty-${index}`}>{uncertainty}</p>
          ))}
        </div>
      )}
    </div>
  );
}

export function EvidenceQuestions({
  requests,
  alreadyAwaiting = false,
  onRequest,
  canRequest = false,
  busy = false,
}: {
  requests: EvidenceQuestion[];
  alreadyAwaiting?: boolean;
  onRequest?: (request: EvidenceQuestion) => void;
  canRequest?: boolean;
  busy?: boolean;
}) {
  if (requests.length === 0) {
    return (
      <div className="inner-empty">
        <Icon name="check" size={17} />
        <div>
          <strong>No targeted evidence request recorded</strong>
          <p>Absence of requests is not a legal finding; inspect unresolved facts and context.</p>
        </div>
      </div>
    );
  }

  return (
    <div className="evidence-question-list">
      {requests.map((request, index) => (
        <article className="evidence-question" key={`${request.fact_key}-${index}`}>
          <div className="evidence-question__top">
            <span className="evidence-question__index">{String(index + 1).padStart(2, "0")}</span>
            <div>
              <strong>{prettyLabel(request.fact_key)}</strong>
              <span className="mono">{request.fact_key}</span>
            </div>
            <Badge tone={request.reason === "missing" ? "warning" : "blue"}>
              {prettyLabel(request.reason)}
            </Badge>
          </div>
          <p className="evidence-question__question">{request.question}</p>
          <div className="evidence-question__supply">
            <span>Useful material</span>
            <strong>{request.evidence_to_supply}</strong>
          </div>
          {request.provisions?.length > 0 && (
            <div className="citation-chips">
              {request.provisions.map((provision) => (
                <span className="citation-chip citation-chip--static" key={provision.provision}>
                  {provision.provision}
                </span>
              ))}
            </div>
          )}
          {canRequest && onRequest && (
            <div className="evidence-question__action">
              {alreadyAwaiting ? (
                <span className="microcopy">This revision is already awaiting evidence.</span>
              ) : (
                <Button
                  variant="secondary"
                  size="small"
                  icon="arrow"
                  onClick={() => onRequest(request)}
                  disabled={busy}
                >
                  Request this evidence
                </Button>
              )}
            </div>
          )}
        </article>
      ))}
    </div>
  );
}

export function AssessmentStateBadge({ state }: { state: string }) {
  const tone =
    state === "APPROVED"
      ? "good"
      : state === "PENDING_REVIEW" || state === "PENDING_FACT_VERIFICATION"
        ? "warning"
        : state === "AWAITING_EVIDENCE"
          ? "blue"
          : state === "REJECTED"
            ? "danger"
            : "neutral";
  return <Badge tone={tone}>{prettyLabel(state)}</Badge>;
}

export function AssessmentResultPanel({
  assessment,
  children,
}: {
  assessment: Assessment;
  children?: ReactNode;
}) {
  return (
    <Panel
      title={`Revision ${assessment.revision}`}
      subtitle={`Assessment ${assessment.id}`}
      className="assessment-result-panel"
      action={<AssessmentStateBadge state={assessment.state} />}
    >
      {children}
    </Panel>
  );
}

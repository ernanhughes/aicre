import { useState } from "react";
import {
  Badge,
  Button,
  Icon,
  Notice,
  Panel,
  ValuePair,
  downloadJson,
  formatNumber,
} from "../components";
import {
  R01B_DEMONSTRATION,
  R01B_FIRST_RUN,
  R01B_OFFLINE_REPLAY,
} from "../evidence";
import {
  DossierView,
  ProposalList,
  TraceView,
} from "./assessmentParts";

const replaySteps = [
  { title: "Dossier intake", subtitle: "Synthetic employment use case" },
  { title: "Recorded extraction", subtitle: "Source-bound model proposals" },
  { title: "Analyst verification", subtitle: "Nine scripted proposal decisions" },
  { title: "Deterministic trace", subtitle: "Rules evaluated verified facts" },
  { title: "Reviewer action", subtitle: "Recorded scripted approval" },
  { title: "Audit & replay", subtitle: "Historical integrity checks" },
];

export function RecordedReplay() {
  const [step, setStep] = useState(0);
  const demonstration = R01B_DEMONSTRATION;
  const firstStage = demonstration?.stages[0];
  const extraction = firstStage?.extraction;
  const determination = firstStage?.determination;
  const approval = demonstration?.approval;
  const extractionResult = extraction?.result;
  const approvalResult = approval?.result;

  if (!demonstration || !extraction || !determination || !approval) {
    return (
      <Notice tone="danger" title="Recorded evidence is unavailable">
        The R01B workflow record could not be loaded. No substitute result is shown.
      </Notice>
    );
  }

  const goTo = (next: number) => setStep(Math.max(0, Math.min(replaySteps.length - 1, next)));
  const replayExport = {
    benchmark: "AIRCE-R01B · recorded development-only workflow",
    offline_replay: R01B_OFFLINE_REPLAY,
    stage: firstStage,
    approval,
    decision_replay: demonstration.decision_replay,
    audit_verified: demonstration.audit_verified,
    history: demonstration.history,
  };

  return (
    <div className="recorded-replay">
      <div className="recorded-replay__banner">
        <div className="recorded-replay__banner-icon">
          <Icon name="play" size={17} />
        </div>
        <div>
          <strong>Recorded cassette workflow · read-only playback</strong>
          <p>
            This is committed synthetic development evidence. The browser does not call a model or
            write to the current workspace.
          </p>
        </div>
        <Badge tone="good" dot>
          Live call: none
        </Badge>
      </div>

      <div className="replay-stepper">
        {replaySteps.map((item, index) => (
          <button
            type="button"
            className={`replay-stepper__step ${step === index ? "is-current" : ""} ${
              step > index ? "is-complete" : ""
            }`}
            key={item.title}
            onClick={() => goTo(index)}
            aria-current={step === index ? "step" : undefined}
          >
            <span className="replay-stepper__number">
              {step > index ? <Icon name="check" size={13} /> : index + 1}
            </span>
            <span className="replay-stepper__copy">
              <strong>{item.title}</strong>
              <small>{item.subtitle}</small>
            </span>
          </button>
        ))}
      </div>

      <Panel
        title={replaySteps[step].title}
        subtitle={replaySteps[step].subtitle}
        className="replay-detail-panel"
        action={
          <Button
            variant="quiet"
            size="small"
            icon="download"
            onClick={() => downloadJson("airce-r01b-recorded-workflow.json", replayExport)}
          >
            Export record
          </Button>
        }
      >
        {step === 0 && (
          <>
            <div className="replay-data-meta">
              <ValuePair label="Case" value="employer-recruitment" mono />
              <ValuePair label="Provider" value={`${R01B_FIRST_RUN.provider} · cassette replay`} />
              <ValuePair label="Model" value={R01B_FIRST_RUN.model} />
              <ValuePair label="Data class" value="Synthetic development-only" />
            </div>
            <DossierView assessment={extraction} />
          </>
        )}

        {step === 1 && (
          <>
            <div className="replay-data-meta">
              <ValuePair
                label="Original response"
                value={String(extractionResult?.execution?.response_origin ?? "recorded_http")}
              />
              <ValuePair
                label="Input tokens"
                value={formatNumber(Number(extractionResult?.execution?.input_tokens ?? 0))}
              />
              <ValuePair
                label="Output tokens"
                value={formatNumber(Number(extractionResult?.execution?.output_tokens ?? 0))}
              />
              <ValuePair
                label="Prompt"
                value={String(extractionResult?.execution?.prompt_version ?? "not recorded")}
              />
            </div>
            <Notice tone="warning" title="Structural binding is not semantic adjudication">
              The validator checked source identifiers and excerpt occurrence. A human must still
              judge whether each quotation supports its proposed fact.
            </Notice>
            <ProposalList proposals={extractionResult?.model_suggestions ?? []} />
          </>
        )}

        {step === 2 && (
          <>
            <div className="scripted-action-summary">
              <span className="scripted-action-summary__mark">
                <Icon name="lock" size={18} />
              </span>
              <div>
                <strong>Recorded analyst actions were scripted</strong>
                <p>
                  The evidence file records the API transition; it does not represent independent
                  analyst or legal adjudication.
                </p>
              </div>
              <Badge tone="warning">Not human review</Badge>
            </div>
            <div className="accepted-fact-grid">
              {firstStage.accepted_keys.map((key) => (
                <div className="accepted-fact" key={key}>
                  <Icon name="check" size={14} />
                  <span>{key}</span>
                </div>
              ))}
            </div>
            <div className="replay-stat-strip">
              <ValuePair label="Accepted proposals" value={firstStage.accepted_keys.length} />
              <ValuePair label="Operator attestations" value={demonstration.operator_attestation_keys.length} />
              <ValuePair label="Action mode" value="scripted API identities" />
            </div>
          </>
        )}

        {step === 3 && (
          <>
            <div className="replay-data-meta">
              <ValuePair label="Revision" value={`#${determination.revision}`} />
              <ValuePair label="State before reviewer" value={determination.state} />
              <ValuePair
                label="Model attempts in this stage"
                value={formatNumber(Number(determination.result?.execution?.attempts ?? 0))}
              />
              <ValuePair label="Outcome proposed" value={determination.result?.outcome ?? "Unavailable"} />
            </div>
            <TraceView result={determination.result!} />
          </>
        )}

        {step === 4 && (
          <>
            <div className="approval-result">
              <div className="approval-result__icon">
                <Icon name="check" size={19} />
              </div>
              <div>
                <span>Recorded reviewer outcome</span>
                <strong>{approval.approved_outcome ?? approval.result?.outcome ?? "Not recorded"}</strong>
                <small>Revision {approval.revision} · state {approval.state}</small>
              </div>
              <Badge tone="warning">Scripted identity</Badge>
            </div>
            <Notice tone="warning" title="Demonstration of role separation only">
              The scripted reviewer subject differs from the scripted editor and analyst in the
              record. This proves an API path was exercised, not that two people reviewed the case.
            </Notice>
            <div className="replay-data-meta">
              <ValuePair label="Rule release" value={approval.result?.rule_version ?? "Not recorded"} />
              <ValuePair label="Verified facts used" value={demonstration.live_model_fact_keys_used.length} />
              <ValuePair label="Supplemental attestations" value={demonstration.operator_attestation_keys.length} />
              <ValuePair label="Decision state" value="APPROVED in recorded demo" />
            </div>
            <TraceView result={approvalResult!} />
          </>
        )}

        {step === 5 && (
          <>
            <div className="audit-summary-grid">
              <div className="audit-summary-cell">
                <span className="audit-summary-cell__icon audit-summary-cell__icon--good">
                  <Icon name="check" size={17} />
                </span>
                <div>
                  <span>Audit verification</span>
                  <strong>{demonstration.audit_verified ? "Valid" : "Not valid"}</strong>
                </div>
              </div>
              <div className="audit-summary-cell">
                <span className="audit-summary-cell__icon audit-summary-cell__icon--good">
                  <Icon name="refresh" size={17} />
                </span>
                <div>
                  <span>Deterministic replay</span>
                  <strong>{demonstration.decision_replay.matched ? "Matched" : "Different"}</strong>
                </div>
              </div>
              <div className="audit-summary-cell">
                <span className="audit-summary-cell__icon">
                  <Icon name="file" size={17} />
                </span>
                <div>
                  <span>Recorded events</span>
                  <strong>{demonstration.history.length}</strong>
                </div>
              </div>
            </div>
            <div className="audit-history">
              {demonstration.history.map((event, index) => (
                <div className="audit-event" key={`${event.action}-${index}`}>
                  <span className="audit-event__seq">{String(event.seq ?? index + 1).padStart(2, "0")}</span>
                  <div className="audit-event__main">
                    <strong>{String(event.action ?? "Event")}</strong>
                    <small>{String(event.actor ?? "unknown actor")} · {String(event.state ?? "")}</small>
                  </div>
                  <time>{String(event.timestamp_utc ?? "")}</time>
                </div>
              ))}
            </div>
            <div className="microcopy">
              Offline replay record: {R01B_OFFLINE_REPLAY.mode} mode · live model called:{" "}
              {String(R01B_OFFLINE_REPLAY.live_model_called)} · approved outcome:{" "}
              {R01B_OFFLINE_REPLAY.approved_outcome}
            </div>
          </>
        )}
      </Panel>

      <div className="replay-footer">
        <div className="replay-footer__caption">
          <span>
            Step {step + 1} of {replaySteps.length}
          </span>
          <span className="replay-footer__track">
            <i style={{ width: `${((step + 1) / replaySteps.length) * 100}%` }} />
          </span>
        </div>
        <div className="replay-footer__actions">
          <Button variant="quiet" onClick={() => goTo(step - 1)} disabled={step === 0}>
            Previous
          </Button>
          <Button
            variant="primary"
            icon={step === replaySteps.length - 1 ? "check" : "arrow"}
            onClick={() => goTo(step + 1)}
            disabled={step === replaySteps.length - 1}
          >
            {step === replaySteps.length - 1 ? "Replay complete" : "Next step"}
          </Button>
        </div>
      </div>
    </div>
  );
}

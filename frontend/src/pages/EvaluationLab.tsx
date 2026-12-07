import { useMemo, useState } from "react";
import {
  Badge,
  Button,
  Icon,
  MetricCard,
  Notice,
  PageHeading,
  Panel,
  ValuePair,
  formatNumber,
} from "../components";
import {
  HISTORICAL_EVIDENCE,
  R01B_CASES,
  R01B_FIRST_RUN,
  R01B_OFFLINE_REPLAY,
  R02_EVIDENCE,
} from "../evidence";
import type { WorkflowResult } from "../types";
import { ProposalList, TraceView } from "./assessmentParts";

export function EvaluationLabPage() {
  const [selectedKey, setSelectedKey] = useState(`${R01B_CASES[0]?.id}-0`);
  const selectedIndex = useMemo(
    () => Math.max(0, R01B_CASES.findIndex((item, index) => `${item.id}-${index}` === selectedKey)),
    [selectedKey],
  );
  const selected = R01B_CASES[selectedIndex];
  const result = selected?.assessment.result;
  const execution = result?.execution ?? {};
  const selectedErrors = selected?.assessment.result?.execution.errors;
  const selectedHasErrors = Array.isArray(selectedErrors) && selectedErrors.length > 0;

  return (
    <div className="page-stack">
      <PageHeading
        eyebrow="AIRCE · Qualification evidence"
        title="Evaluation Lab"
        description="Historical evidence, actual case records and explicit qualification gaps."
      />

      <div className="evaluation-status-banner">
        <div className="evaluation-status-banner__icon">
          <Icon name="warning" size={19} />
        </div>
        <div>
          <strong>R02 is blocked · no measured cases</strong>
          <p>
            Frozen: no · case results: {R02_EVIDENCE.caseRuns} · execution authorization: blocked.
            Empty results are not a zero-error benchmark.
          </p>
        </div>
        <Badge tone="warning">Owner gate untouched</Badge>
      </div>

      <div className="metric-grid metric-grid--four">
        <MetricCard
          label="R01 rule regression"
          value={`${HISTORICAL_EVIDENCE.ruleRegression.matched}/${HISTORICAL_EVIDENCE.ruleRegression.total}`}
          detail="Developer-authored structured-input corpus"
          icon="check"
          tone="good"
        />
        <MetricCard
          label="R01B first Muse run"
          value={`${HISTORICAL_EVIDENCE.firstMuseDecisiveMatches.matched}/${HISTORICAL_EVIDENCE.firstMuseDecisiveMatches.total}`}
          detail="Decisive fact matches across six development cases"
          icon="evaluation"
          tone="blue"
        />
        <MetricCard
          label="R02 measured cases"
          value={String(R02_EVIDENCE.caseRuns)}
          detail="Blocked before execution · frozen=false"
          icon="clock"
          tone="warning"
        />
        <MetricCard
          label="Legal / production accuracy"
          value="Unmeasured"
          detail="No independent legal adjudication"
          icon="security"
        />
      </div>

      <div className="evaluation-two-col">
        <Panel
          title="What the records support"
          subtitle="Keep evidence type and denominator attached to each number."
          className="evaluation-ledger"
        >
          <div className="evidence-ledger-row">
            <span className="evidence-ledger-row__icon evidence-ledger-row__icon--good">
              <Icon name="check" size={15} />
            </span>
            <div>
              <strong>Bounded rule-engine regression · 28/28</strong>
              <small>
                Historical `airce-rules/1.2` result; structured attestations and
                developer-authored synthetic expectations.
              </small>
            </div>
            <a href="/reference/docs/enhancement/BASELINE.md" target="_blank" rel="noreferrer">
              Evidence <Icon name="externalLink" size={12} />
            </a>
          </div>
          <div className="evidence-ledger-row">
            <span className="evidence-ledger-row__icon evidence-ledger-row__icon--blue">
              <Icon name="book" size={15} />
            </span>
            <div>
              <strong>R01B first Muse run · 21/24</strong>
              <small>
                Six authored development cases; source/value matching only. One incomplete response
                missed its decisive facts.
              </small>
            </div>
            <a href="/reference/r01b/opencode-muse/results.json" target="_blank" rel="noreferrer">
              Record <Icon name="externalLink" size={12} />
            </a>
          </div>
          <div className="evidence-ledger-row">
            <span className="evidence-ledger-row__icon evidence-ledger-row__icon--warning">
              <Icon name="lock" size={15} />
            </span>
            <div>
              <strong>R02 held-out evaluation · blocked</strong>
              <small>
                Owner label review and freeze pending; no case runs, model rows or measured metrics.
              </small>
            </div>
            <Badge tone="warning">Blocked</Badge>
          </div>
          <div className="evidence-ledger-row">
            <span className="evidence-ledger-row__icon">
              <Icon name="external" size={15} />
            </span>
            <div>
              <strong>EXT-01 external project benchmark · prepared only</strong>
              <small>Owner review, freeze and execution remain pending.</small>
            </div>
            <Badge>Prepared</Badge>
          </div>
          <div className="evidence-ledger-row">
            <span className="evidence-ledger-row__icon">
              <Icon name="engineering" size={15} />
            </span>
            <div>
              <strong>Python tests at e5386bd · 67 collected</strong>
              <small>Verified on this branch baseline before AIRCE-R04 changes.</small>
            </div>
            <Badge>{HISTORICAL_EVIDENCE.currentBaselinePythonTests.revision}</Badge>
          </div>
        </Panel>

        <Panel
          title="Qualification boundaries"
          subtitle="The result contract deliberately distinguishes these states."
          className="evaluation-boundaries"
        >
          <div className="boundary-list">
            <div>
              <Badge tone="warning">not_adjudicated</Badge>
              <p>Semantic support is unknown—not a positive score or a supported claim.</p>
            </div>
            <div>
              <Badge tone="blue">oracle_review</Badge>
              <p>A deterministic label-matching policy, not independent human review.</p>
            </div>
            <div>
              <Badge>Shared executions</Badge>
              <p>R02 policy rows reuse the same model executions and costs; never sum twice.</p>
            </div>
            <div>
              <Badge tone="neutral">Structural grounding</Badge>
              <p>Exact excerpt occurrence verifies location, not meaning or source authenticity.</p>
            </div>
          </div>
          <div className="boundary-footer">
            <span>Independent legal accuracy</span>
            <strong>Unmeasured</strong>
          </div>
          <div className="boundary-footer">
            <span>Production accuracy</span>
            <strong>Unmeasured</strong>
          </div>
        </Panel>
      </div>

      <Panel
        title="Evidence quality · structural signals only"
        subtitle="Practical use of the owner's evidence-quality principle. No composite hallucination score."
        className="evidence-quality-panel"
      >
        <div className="evidence-quality-grid">
          <ValuePair label="First Muse run grounded proposals" value="25 recorded" />
          <ValuePair label="Invalid source references in that run" value="0 among those 25" />
          <ValuePair label="Decisive fact matches" value="21 / 24 expected values" />
          <ValuePair label="Decisive facts missed" value="3 · first contradictory response incomplete" />
          <ValuePair label="Contradictory-evidence abstention" value="1 case · preserved with separate rerun" />
          <ValuePair label="Independently adjudicated semantic support" value="Not adjudicated" />
        </div>
        <Notice tone="warning" title="Do not sum these into one score">
          Valid source attribution means the quote occurred at the cited source. It does not prove
          the quotation means what the proposal claims, that the source is authentic, or that no
          decisive fact is missing. Earlier Qwen development runs recorded rejected invalid source
          IDs; see the R01B evidence record. No model is trained here.
        </Notice>
        <div className="case-record-links">
          <a href="/reference/docs/enhancement/R01B.md" target="_blank" rel="noreferrer">
            R01B failure and rerun record <Icon name="externalLink" size={12} />
          </a>
          <a href="/reference/r01b/opencode-muse/results.json" target="_blank" rel="noreferrer">
            First Muse run artifact <Icon name="externalLink" size={12} />
          </a>
        </div>
      </Panel>

      <Panel
        title="R01B case explorer"
        subtitle="Recorded model outputs from the six development-only cases, plus the separately preserved contradiction rerun."
        className="case-explorer"
      >
        <div className="case-explorer__layout">
          <div className="case-explorer__list">
            <div className="case-list-heading">
              <span>RECORDED RUN</span>
              <span>{R01B_CASES.length} records</span>
            </div>
            {R01B_CASES.map((item, index) => {
              const key = `${item.id}-${index}`;
              const matches = item.decisive_value_matches.length;
              const missed = item.expected_facts_missed.length;
              const errors = item.assessment.result?.execution.errors;
              const hasErrors = Array.isArray(errors) && errors.length > 0;
              return (
                <button
                  key={key}
                  className={`case-list-item ${key === selectedKey ? "case-list-item--active" : ""}`}
                  onClick={() => setSelectedKey(key)}
                >
                  <span className="case-list-item__mark">
                    <Icon
                      name={hasErrors ? "warning" : "file"}
                      size={15}
                    />
                  </span>
                  <span className="case-list-item__body">
                    <strong>{item.title}</strong>
                    <small>{item.runLabel}</small>
                  </span>
                  <span className="case-list-item__score">
                    {matches}/{matches + missed}
                  </span>
                </button>
              );
            })}
            <div className="case-list-footnote">
              Match counts compare decisive developer-authored expectations; they do not measure
              independent legal accuracy.
            </div>
          </div>

          {selected && result ? (
            <div className="case-explorer__record">
              <div className="case-record-heading">
                <div>
                  <span className="eyebrow">{selected.runLabel}</span>
                  <h3>{selected.title}</h3>
                  <span className="mono">{selected.id}</span>
                </div>
                <Badge tone={selectedHasErrors ? "warning" : "blue"}>
                  {selected.assessment.state}
                </Badge>
              </div>

              <div className="case-record-metrics">
                <ValuePair label="Outcome" value={result.outcome} />
                <ValuePair label="Review state" value={result.review_status} />
                <ValuePair
                  label="Input / output tokens"
                  value={`${formatNumber(Number(execution.input_tokens ?? 0))} / ${formatNumber(Number(execution.output_tokens ?? 0))}`}
                />
                <ValuePair
                  label="Provider latency"
                  value={
                    typeof execution.latency_ms === "number"
                      ? `${Math.round(execution.latency_ms).toLocaleString()} ms`
                      : "Not recorded"
                  }
                />
              </div>

              <div className="case-label-comparison">
                <div>
                  <span>Decisive value matches</span>
                  <strong>{selected.decisive_value_matches.length}</strong>
                  <div className="fact-key-list">
                    {selected.decisive_value_matches.length > 0
                      ? selected.decisive_value_matches.map((fact) => (
                          <span className="fact-key-chip fact-key-chip--good" key={fact}>{fact}</span>
                        ))
                      : <small>None recorded</small>}
                  </div>
                </div>
                <div>
                  <span>Expected decisive facts missed</span>
                  <strong>{selected.expected_facts_missed.length}</strong>
                  <div className="fact-key-list">
                    {selected.expected_facts_missed.length > 0
                      ? selected.expected_facts_missed.map((fact) => (
                          <span className="fact-key-chip fact-key-chip--warning" key={fact}>{fact}</span>
                        ))
                      : <small>None recorded</small>}
                  </div>
                </div>
                {selected.unresolved_facts_proposed.length > 0 && (
                  <div>
                    <span>Unresolved facts proposed</span>
                    <strong>{selected.unresolved_facts_proposed.length}</strong>
                    <div className="fact-key-list">
                      {selected.unresolved_facts_proposed.map((fact) => (
                        <span className="fact-key-chip" key={fact}>{fact}</span>
                      ))}
                    </div>
                  </div>
                )}
              </div>

              {Array.isArray(result.execution.errors) && result.execution.errors.length > 0 && (
                <Notice tone="warning" title="Recorded extraction failure">
                  Errors: {result.execution.errors.map(String).join(", ")}. The first contradictory
                  evidence response did not establish facts; its later bounded rerun is a separate
                  record, not a replacement.
                </Notice>
              )}

              <div className="case-record-section">
                <div className="case-record-section__heading">
                  <strong>Source-bound proposals</strong>
                  <span>{result.model_suggestions.length} recorded</span>
                </div>
                <ProposalList proposals={result.model_suggestions} />
              </div>

              <div className="case-record-section">
                <div className="case-record-section__heading">
                  <strong>Recorded deterministic trace</strong>
                  <span>Model output was not a classification</span>
                </div>
                <TraceView result={result} />
              </div>

              {result.model_uncertainties?.length > 0 && (
                <div className="uncertainty-list">
                  <strong>Recorded model uncertainty</strong>
                  {result.model_uncertainties.map((item, index) => (
                    <p key={`uncertainty-${index}`}>{item}</p>
                  ))}
                </div>
              )}
              <div className="case-record-links">
                <a href="/reference/r01b/opencode-muse/results.json" target="_blank" rel="noreferrer">
                  First Muse run artifact <Icon name="externalLink" size={12} />
                </a>
                {selected.runLabel.includes("rerun") && (
                  <a
                    href="/reference/r01b/opencode-muse-contradiction/results.json"
                    target="_blank"
                    rel="noreferrer"
                  >
                    Contradiction rerun artifact <Icon name="externalLink" size={12} />
                  </a>
                )}
              </div>
            </div>
          ) : (
            <div className="case-explorer__record">
              <div className="empty-state">
                <Icon name="file" size={21} />
                <strong>Case record unavailable</strong>
                <p>No substitute results are generated.</p>
              </div>
            </div>
          )}
        </div>
      </Panel>

      <div className="evaluation-r02-grid">
        <Panel
          title="R02 gate"
          subtitle="Prepared configuration is not frozen measurement evidence."
          className="r02-gate-panel"
        >
          <div className="r02-gate-state">
            <span className="r02-gate-state__badge">
              <Icon name="lock" size={16} />
            </span>
            <div>
              <strong>Execution blocked</strong>
              <small>
                Owner label review: {R02_EVIDENCE.ownerLabelReview} · technical review:{" "}
                {R02_EVIDENCE.independentTechnicalReview}
              </small>
            </div>
            <Badge tone="warning">Frozen: no</Badge>
          </div>
          <div className="r02-gate-facts">
            <ValuePair label="Measured case results" value={R02_EVIDENCE.caseRuns} />
            <ValuePair label="Measured model metrics" value="Not available" />
            <ValuePair label="Independent technical review" value="Pending" />
            <ValuePair label="Execution authorization" value="Blocked" />
          </div>
          <div className="r02-no-labels">
            <Icon name="lock" size={14} />
            <span>No held-out dossier or label is included in this workbench bundle.</span>
          </div>
        </Panel>

        <Panel
          title="R01B replay provenance"
          subtitle="Actual offline replay record from the captured live response."
        >
          <div className="replay-provenance">
            <div className="replay-provenance__row">
              <span>Replay mode</span>
              <strong>{R01B_FIRST_RUN.demonstration ? "Cassette" : "Unavailable"}</strong>
            </div>
            <div className="replay-provenance__row">
              <span>Live model called during offline replay</span>
              <strong>{String(R01B_OFFLINE_REPLAY.live_model_called)}</strong>
            </div>
            <div className="replay-provenance__row">
              <span>Audit chain verification</span>
              <strong>{String(R01B_FIRST_RUN.demonstration?.audit_verified ?? false)}</strong>
            </div>
            <div className="replay-provenance__row">
              <span>Deterministic replay</span>
              <strong>{String(R01B_FIRST_RUN.demonstration?.decision_replay.matched ?? false)}</strong>
            </div>
          </div>
          <Notice tone="warning" title="Scripted identities are not reviewers">
            The recorded analyst and reviewer actions exercise API transitions only. The oracle
            policy is deterministic label matching, not human adjudication.
          </Notice>
        </Panel>
      </div>
    </div>
  );
}

import { useMemo, useState } from "react";
import type { ApiClient } from "../api";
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
  formatMoney,
  prettyLabel,
} from "../components";
import { R01B_CASES } from "../evidence";
import type { ApiSnapshot, PageId } from "../types";

type JsonRecord = Record<string, unknown>;

function record(value: unknown): JsonRecord | null {
  return value && typeof value === "object" ? (value as JsonRecord) : null;
}

function displayCount(value: unknown): string {
  return typeof value === "number" ? formatNumber(value) : "Unavailable";
}

export function OperationsPage({
  client,
  snapshot,
  refreshing,
  onConnect,
  onRefresh,
  onNavigate,
}: {
  client: ApiClient | null;
  snapshot: ApiSnapshot | null;
  refreshing: boolean;
  onConnect: () => void;
  onRefresh: () => Promise<void>;
  onNavigate: (page: PageId) => void;
}) {
  const [selectedCase, setSelectedCase] = useState(0);
  const metrics = record(snapshot?.metrics);
  const quality = record(metrics?.classification_quality);
  const operations = record(metrics?.operational_performance);
  const integrity = record(metrics?.evidence_integrity);
  const drift = record(metrics?.regulatory_drift);
  const states = record(operations?.states);
  const errors = record(operations?.execution_errors);
  const tokens = record(operations?.tokens);
  const knownCostObservations = operations?.cost_usd_observations;
  const averageKnownCost = operations?.average_known_cost_usd_per_assessment;
  const configurations = Array.isArray(record(metrics?.behavioural_regression)?.observed_configurations)
    ? (record(metrics?.behavioural_regression)?.observed_configurations as unknown[])
    : null;
  const recordedCases = R01B_CASES;
  const currentCase = recordedCases[selectedCase] ?? recordedCases[0];
  const currentResult = currentCase?.assessment.result;
  const attemptList = Array.isArray(currentResult?.execution.attempt_details)
    ? (currentResult.execution.attempt_details as JsonRecord[])
    : [];
  const apiOnline = Boolean(client && snapshot);
  const auditValid =
    snapshot?.audit && typeof snapshot.audit.valid === "boolean"
      ? snapshot.audit.valid
      : null;

  const sortedStates = useMemo(
    () => Object.entries(states ?? {}).sort(([a], [b]) => a.localeCompare(b)),
    [states],
  );
  const sortedErrors = useMemo(
    () => Object.entries(errors ?? {}).sort(([a], [b]) => a.localeCompare(b)),
    [errors],
  );

  return (
    <div className="page-stack">
      <PageHeading
        eyebrow="AIRCE · Service signals"
        title="Operations"
        description="Inspect live metrics when authorised and recorded traces without triggering work."
        action={
          client ? (
            <Button icon="refresh" onClick={onRefresh} disabled={refreshing}>
              {refreshing ? "Refreshing…" : "Refresh"}
            </Button>
          ) : (
            <Button icon="lock" onClick={onConnect}>Connect API</Button>
          )
        }
      />

      <div className="operations-health-banner">
        <div className={`health-orb ${apiOnline ? "health-orb--good" : ""}`}>
          <span />
        </div>
        <div className="operations-health-banner__main">
          <span>AUTHENTICATED API REACHABILITY</span>
          <strong>{apiOnline ? "Connected · read requests succeeded" : "Unavailable · no API connection"}</strong>
          <small>
            {snapshot
              ? `Workspace read at ${new Date(snapshot.loadedAt).toLocaleString()}`
              : "No connection attempt has been made from this screen."}
          </small>
        </div>
        <div className="operations-health-banner__checks">
          <div>
            <span>Dedicated health endpoint</span>
            <Badge>Not implemented</Badge>
          </div>
          <div>
            <span>Audit verification</span>
            <Badge tone={auditValid === true ? "good" : auditValid === false ? "danger" : "warning"}>
              {auditValid === true ? "Valid" : auditValid === false ? "Invalid" : "Unavailable"}
            </Badge>
          </div>
        </div>
      </div>

      {!snapshot?.metrics && (
        <Notice tone="warning" title="Live metrics unavailable">
          {snapshot?.metricsError ??
            "The metrics endpoint requires an authenticated reviewer. Counts are not displayed as zero."}
        </Notice>
      )}

      <div className="metric-grid metric-grid--four">
        <MetricCard
          label="Completed proposals"
          value={quality ? displayCount(quality.completed_proposals) : "—"}
          detail={quality ? "Current workspace · reviewer API" : "Unavailable"}
          icon="check"
          tone="blue"
        />
        <MetricCard
          label="Review decisions"
          value={quality ? displayCount(quality.review_decisions) : "—"}
          detail={quality ? "Approvals + rejections" : "Unavailable"}
          icon="security"
        />
        <MetricCard
          label="P95 pipeline latency"
          value={
            typeof operations?.latency_p95_ms === "number"
              ? `${Math.round(operations.latency_p95_ms).toLocaleString()} ms`
              : "Not measured"
          }
          detail={operations ? "Recorded completed assessments only" : "Unavailable"}
          icon="clock"
        />
        <MetricCard
          label="Active snapshot"
          value={drift?.active_snapshot_sha256 ? "Available" : "Unavailable"}
          detail={
            typeof drift?.active_snapshot_sha256 === "string"
              ? String(drift.active_snapshot_sha256).slice(0, 12)
              : "Not verified by the API"
          }
          icon="file"
          tone="warning"
        />
      </div>

      <div className="operations-grid">
        <Panel
          title="Workspace metric detail"
          subtitle="Live values are populated only from the reviewer-only GET /metrics response."
        >
          {!metrics ? (
            <div className="inner-empty">
              <Icon name="lock" size={18} />
              <div>
                <strong>Reviewer metrics are not available</strong>
                <p>Connect an authenticated reviewer to inspect metrics. This screen does not synthesize counters.</p>
              </div>
            </div>
          ) : (
            <div className="operations-metric-groups">
              <div className="operations-metric-group">
                <div className="operations-metric-group__heading">
                  <Icon name="assessments" size={16} />
                  <strong>Assessment states</strong>
                </div>
                {sortedStates.length === 0 ? (
                  <span className="microcopy">No state counts returned.</span>
                ) : (
                  sortedStates.map(([state, count]) => (
                    <ValuePair key={state} label={prettyLabel(state)} value={displayCount(count)} />
                  ))
                )}
              </div>
              <div className="operations-metric-group">
                <div className="operations-metric-group__heading">
                  <Icon name="warning" size={16} />
                  <strong>Evidence integrity</strong>
                </div>
                {integrity && Object.keys(integrity).length > 0 ? (
                  Object.entries(integrity).map(([name, count]) => (
                    <ValuePair key={name} label={prettyLabel(name)} value={displayCount(count)} />
                  ))
                ) : (
                  <span className="microcopy">No evidence integrity counters returned.</span>
                )}
              </div>
              <div className="operations-metric-group">
                <div className="operations-metric-group__heading">
                  <Icon name="cost" size={16} />
                  <strong>Recorded usage</strong>
                </div>
                <ValuePair label="Input tokens" value={displayCount(tokens?.input_tokens)} />
                <ValuePair label="Output tokens" value={displayCount(tokens?.output_tokens)} />
                <ValuePair label="Known-cost observations" value={displayCount(knownCostObservations)} />
                <ValuePair
                  label="Average known cost / assessment"
                  value={
                    typeof averageKnownCost === "number"
                      ? formatMoney(averageKnownCost, 6)
                      : "Unknown"
                  }
                />
              </div>
              <div className="operations-metric-group">
                <div className="operations-metric-group__heading">
                  <Icon name="engineering" size={16} />
                  <strong>Configurations & drift</strong>
                </div>
                <ValuePair
                  label="Observed configurations"
                  value={configurations ? configurations.length : "Unavailable"}
                />
                <ValuePair
                  label="Reassessment candidates"
                  value={
                    Array.isArray(drift?.reassessment_candidates)
                      ? drift.reassessment_candidates.length
                      : "Unavailable"
                  }
                />
                <ValuePair
                  label="Stale approved assessments"
                  value={
                    Array.isArray(drift?.stale_approved_assessments)
                      ? drift.stale_approved_assessments.length
                      : "Unavailable"
                  }
                />
              </div>
            </div>
          )}
        </Panel>

        <Panel
          title="Execution errors"
          subtitle="Recorded model errors from the current workspace, when reviewer metrics are available."
        >
          {!metrics ? (
            <div className="inner-empty">
              <Icon name="lock" size={18} />
              <div>
                <strong>Error counters unavailable</strong>
                <p>Connect a reviewer identity to read the live metrics endpoint.</p>
              </div>
            </div>
          ) : sortedErrors.length === 0 ? (
            <div className="zero-recorded">
              <span className="zero-recorded__icon"><Icon name="check" size={16} /></span>
              <div>
                <strong>No execution errors recorded</strong>
                <p>This reflects the current API metric counter, not a guarantee of system health.</p>
              </div>
              <Badge tone="good">0 recorded</Badge>
            </div>
          ) : (
            <div className="error-counter-list">
              {sortedErrors.map(([name, count]) => (
                <div key={name}>
                  <span className="error-counter-list__icon"><Icon name="warning" size={14} /></span>
                  <span>{name}</span>
                  <strong>{displayCount(count)}</strong>
                </div>
              ))}
            </div>
          )}
          <div className="operations-subnote">
            Independent recall, false-negative rate and semantic support remain unmeasured.
          </div>
        </Panel>
      </div>

      <Panel
        title="Recorded execution trace"
        subtitle="R01B development-only records. Browsing them does not contact a provider or mutate persistent state."
        className="recorded-trace-panel"
      >
        <div className="recorded-trace__layout">
          <div className="recorded-trace__selector">
            {recordedCases.map((item, index) => (
              <button
                key={`${item.id}-${index}`}
                className={selectedCase === index ? "is-selected" : ""}
                onClick={() => setSelectedCase(index)}
              >
                <span>{String(index + 1).padStart(2, "0")}</span>
                <strong>{item.title}</strong>
                <Badge tone={item.assessment.result?.execution.errors ? "warning" : "blue"}>
                  {item.assessment.state}
                </Badge>
              </button>
            ))}
          </div>
          {currentCase && currentResult ? (
            <div className="recorded-trace__detail">
              <div className="recorded-trace__heading">
                <div>
                  <span className="eyebrow">{currentCase.runLabel}</span>
                  <h3>{currentCase.title}</h3>
                </div>
                <a
                  href="/reference/r01b/opencode-muse/results.json"
                  target="_blank"
                  rel="noreferrer"
                >
                  Source record <Icon name="externalLink" size={12} />
                </a>
              </div>
              <div className="trace-facts-grid">
                <ValuePair label="Provider mode" value={String(currentResult.execution.provider_mode ?? "not recorded")} />
                <ValuePair label="Response origin" value={String(currentResult.execution.response_origin ?? "not recorded")} />
                <ValuePair label="Attempts" value={displayCount(currentResult.execution.attempts)} />
                <ValuePair
                  label="Recorded errors"
                  value={
                    Array.isArray(currentResult.execution.errors)
                      ? currentResult.execution.errors.join(", ") || "None recorded"
                      : "Unavailable"
                  }
                />
              </div>
              {attemptList.length > 0 && (
                <div className="attempt-timeline">
                  {attemptList.map((attempt, index) => (
                    <div className="attempt-record" key={`${attempt.attempt ?? index}-${index}`}>
                      <span className="attempt-record__number">{String(index + 1).padStart(2, "0")}</span>
                      <div>
                        <strong>Attempt {String(attempt.attempt ?? index + 1)}</strong>
                        <small>
                          {attempt.error ? `Failure · ${String(attempt.error)}` : "Response received"}
                          {attempt.blocked_before_dispatch ? " · blocked before dispatch" : ""}
                        </small>
                      </div>
                      <div className="attempt-record__usage">
                        <span>{displayCount(attempt.input_tokens)} input</span>
                        <span>{displayCount(attempt.output_tokens)} output</span>
                      </div>
                      <code>{String(attempt.request_sha256 ?? "No request hash")}</code>
                    </div>
                  ))}
                </div>
              )}
              <Notice tone="warning" title="Failure demos are recorded, not injected">
                The original contradictory-evidence Muse response was incomplete at its configured
                output ceiling. This view preserves the failure and its separate rerun. No failure
                is induced in a live provider or persistent workspace.
              </Notice>
            </div>
          ) : (
            <div className="recorded-trace__detail">
              <span>No recorded case result.</span>
            </div>
          )}
        </div>
      </Panel>

      <Panel
        title="Failure laboratory · isolated and recorded"
        subtitle="Each row names the safe response and the existing evidence. No live fault is injected from this page."
        className="failure-lab-panel"
      >
        <div className="failure-lab-table-wrap">
          <table className="usage-table">
            <thead>
              <tr>
                <th>Failure scenario</th>
                <th>Expected safe response</th>
                <th>Existing evidence</th>
              </tr>
            </thead>
            <tbody>
              <tr><td>Model connection unavailable</td><td>Controlled failure and evidence queue</td><td>R01 local smoke timeouts · tests/test_r01.py</td></tr>
              <tr><td>Invalid JSON response</td><td>Reject response; preserve billable usage</td><td>tests/test_r01.py invalid-response coverage</td></tr>
              <tr><td>Invented evidence reference</td><td>Reject unsupported proposal</td><td>tests/test_r01b.py wrong source ID; Qwen invalid_source_or_value</td></tr>
              <tr><td>Output token limit reached</td><td>Record incomplete execution</td><td>R01B contradiction ValueError + 6,500-token rerun</td></tr>
              <tr><td>Cost budget exhausted</td><td>Prevent further dispatch</td><td>Budget ledger and run-budget tests</td></tr>
              <tr><td>Database unavailable</td><td>Fail safely without losing decision integrity</td><td>Transactional store tests; not induced against live data</td></tr>
              <tr><td>Conflicting evidence</td><td>Abstain and request clarification</td><td>Recorded contradictory R01B case</td></tr>
              <tr><td>Regulatory snapshot modified</td><td>Block affected classifications</td><td>Snapshot digest and citation-membership tests</td></tr>
              <tr><td>Unauthorised approval attempted</td><td>Deny and audit</td><td>Reviewer-authority and separation tests</td></tr>
              <tr><td>Concurrent reviewer decisions</td><td>Permit only the valid transactional outcome</td><td>Concurrent-review test</td></tr>
            </tbody>
          </table>
        </div>
        <Notice tone="warning" title="Isolation boundary">
          This table is documentation over recorded tests and artifacts. Fault injection, if ever
          exercised, must use a disposable database and fixture/cassette providers only. This page
          never sends a dossier to a model, spends budget, or rewrites operational records.
        </Notice>
      </Panel>

      <Panel
        title="Local load probe · deterministic path only"
        subtitle="Bounded offline command. No model traffic and no persistent workspace changes."
        className="load-probe-panel"
      >
        <div className="probe-command">
          <code>python -m evaluation.load_test --assessments 20</code>
        </div>
        <p className="microcopy">
          Creates isolated temporary use cases with the fixture provider, runs the deterministic
          assessment path sequentially, and reports p50/p95 latency with audit verification. Do not
          extrapolate local SQLite results to production capacity; live-model latency is excluded.
        </p>
      </Panel>

      <div className="operations-footer-actions">
        <span>
          No public uptime probe exists. Current API reachability is only established when an
          authenticated read request succeeds.
        </span>
        <Button size="small" variant="quiet" icon="arrow" onClick={() => onNavigate("security")}>
          Audit & security details
        </Button>
      </div>
    </div>
  );
}

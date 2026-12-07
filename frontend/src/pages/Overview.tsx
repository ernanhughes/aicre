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
  prettyLabel,
} from "../components";
import { useState } from "react";
import { HISTORICAL_EVIDENCE } from "../evidence";
import type { DemoStatus } from "../api";
import type { ApiSnapshot, PageId, Role } from "../types";
import { DemoPanel, GuidedTour } from "./DemoPanel";

export function OverviewPage({
  snapshot,
  connected,
  connecting,
  refreshing,
  onConnect,
  onNavigate,
  onRefresh,
  demoStatus,
  demoRoles,
  demoBusy,
  activeRole,
  onStartDemo,
  onSwitchRole,
  onResetDemo,
}: {
  snapshot: ApiSnapshot | null;
  connected: boolean;
  connecting: boolean;
  refreshing: boolean;
  onConnect: () => void;
  onNavigate: (page: PageId) => void;
  onRefresh: () => void;
  demoStatus: DemoStatus | null;
  demoRoles: Record<string, { subject: string; token: string }> | null;
  demoBusy: boolean;
  activeRole: Role | null;
  onStartDemo: () => void;
  onSwitchRole: (role: Role) => void;
  onResetDemo: () => void;
}) {
  const [tourOpen, setTourOpen] = useState(false);
  const queueCount = (state: string) =>
    snapshot?.assessments.filter((item) => item.state === state).length ?? null;
  const providerCount = snapshot ? Object.keys(snapshot.provider.profiles).length : null;
  const audit = snapshot?.audit;
  const auditValid = audit && typeof audit.valid === "boolean" ? audit.valid : null;
  const activeProfile =
    snapshot?.provider.profiles[snapshot.provider.selected_profile] ?? null;

  return (
    <div className="page-stack">
      <PageHeading
        eyebrow="AIRCE · Workbench"
        title="Overview"
        description="A measured view of the workspace, review queue and qualification evidence."
        action={
          connected ? (
            <Button icon="refresh" onClick={onRefresh} disabled={refreshing}>
              {refreshing ? "Refreshing…" : "Refresh"}
            </Button>
          ) : (
            <Button variant="primary" icon="lock" onClick={onConnect} disabled={connecting}>
              {connecting ? "Connecting…" : "Connect API"}
            </Button>
          )
        }
      />

      <DemoPanel
        demoStatus={demoStatus}
        demoRoles={demoRoles}
        demoBusy={demoBusy}
        connected={connected}
        activeRole={activeRole}
        onStartDemo={onStartDemo}
        onSwitchRole={onSwitchRole}
        onResetDemo={onResetDemo}
        onTour={() => setTourOpen(true)}
      />
      {tourOpen && (
        <GuidedTour onNavigate={onNavigate} onClose={() => setTourOpen(false)} demoActive={Boolean(demoRoles)} />
      )}

      <section className="overview-hero">
        <div className="overview-hero__main">
          <div className="hero-kicker">
            <span className="hero-kicker__line" />
            <span>STANDALONE ENGINEERING DEMONSTRATION</span>
          </div>
          <h2>
            Every decision starts
            <br />
            with evidence.
          </h2>
          <p>
            A reviewable workflow for natural-language intake, source-bound facts and deterministic
            classification. Qualification limits stay visible instead of disappearing into a
            dashboard.
          </p>
          <div className="hero-actions">
            <Button variant="primary" icon="arrow" onClick={() => onNavigate("assessments")}>
              Open assessment workflow
            </Button>
            <button className="text-button" onClick={() => onNavigate("evaluation")}>
              View evaluation evidence <Icon name="chevron" size={14} />
            </button>
          </div>
          <div className="hero-footnote">
            <span className="signal-dot signal-dot--green" />
            <span>Offline evidence replay available · no automatic provider requests</span>
          </div>
        </div>

        <div className="overview-hero__aside">
          <div className="status-card">
            <div className="status-card__heading">
              <span className="status-card__icon">
                <Icon name="operations" size={18} />
              </span>
              <div>
                <span>Workspace connectivity</span>
                <strong>{connected ? "Authenticated API" : "Offline evidence mode"}</strong>
              </div>
              <Badge tone={connected ? "good" : "blue"} dot>
                {connected ? "Connected" : "Available"}
              </Badge>
            </div>
            <div className="status-card__grid">
              <ValuePair
                label="API reachability"
                value={connected ? "Read requests succeeded" : "Not checked"}
              />
              <ValuePair
                label="Selected provider"
                value={
                  connected
                    ? activeProfile?.provider ?? snapshot?.provider.selected_profile ?? "Unavailable"
                    : "Unavailable"
                }
              />
              <ValuePair
                label="Audit chain"
                value={
                  !connected
                    ? "Unavailable"
                    : auditValid === null
                      ? snapshot?.auditError ?? "Unavailable"
                      : auditValid
                        ? "Valid"
                        : "Verification failed"
                }
              />
              <ValuePair
                label="Last workspace read"
                value={
                  snapshot
                    ? new Intl.DateTimeFormat("en", {
                        hour: "2-digit",
                        minute: "2-digit",
                      }).format(new Date(snapshot.loadedAt))
                    : "Not available"
                }
              />
            </div>
          </div>
          <div className="hero-evidence">
            <div className="hero-evidence__top">
              <span className="hero-evidence__mark">01</span>
              <span>QUALIFICATION SNAPSHOT</span>
              <Badge tone="warning">R02 blocked</Badge>
            </div>
            <div className="hero-evidence__metrics">
              <div>
                <strong>21<span>/24</span></strong>
                <small>R01B decisive matches</small>
              </div>
              <div className="hero-evidence__divider" />
              <div>
                <strong>28<span>/28</span></strong>
                <small>Rule regression</small>
              </div>
            </div>
            <p>
              Historical engineering evidence only. Independent legal and production accuracy are
              unmeasured.
            </p>
          </div>
        </div>
      </section>

      <div className="metric-grid metric-grid--four">
        <MetricCard
          label="Use cases"
          value={connected ? formatNumber(snapshot?.useCases.length) : "—"}
          detail={
            connected
              ? "Live authenticated inventory"
              : "Unavailable · connect to query"
          }
          icon="external"
          tone={connected ? "blue" : "neutral"}
        />
        <MetricCard
          label="Assessments"
          value={connected ? formatNumber(snapshot?.assessments.length) : "—"}
          detail={
            connected
              ? "Current workspace revisions"
              : "Unavailable · not assumed zero"
          }
          icon="assessments"
        />
        <MetricCard
          label="Pending reviewer action"
          value={connected ? formatNumber(queueCount("PENDING_REVIEW") ?? 0) : "—"}
          detail={
            connected
              ? `${formatNumber(queueCount("PENDING_FACT_VERIFICATION") ?? 0)} awaiting analyst verification`
              : "Unavailable until API connection"
          }
          icon="clock"
          tone="warning"
        />
        <MetricCard
          label="Provider profiles"
          value={connected ? formatNumber(providerCount) : "—"}
          detail={
            connected
              ? `${snapshot?.provider.selected_profile ?? "Unavailable"} selected`
              : "Unavailable · no profile assumptions"
          }
          icon="settings"
        />
      </div>

      <div className="content-grid content-grid--overview">
        <Panel
          title="Live review queue"
          subtitle="Counts come from the authenticated assessment inventory."
          action={
            connected ? (
              <button className="text-button text-button--small" onClick={() => onNavigate("assessments")}>
                Open assessments <Icon name="chevron" size={13} />
              </button>
            ) : null
          }
          className="queue-panel"
        >
          {!connected ? (
            <div className="unavailable-panel">
              <div className="unavailable-panel__icon">
                <Icon name="lock" size={17} />
              </div>
              <div>
                <strong>Live counts unavailable</strong>
                <p>Connect an authenticated API identity to read this workspace. No empty state is inferred.</p>
              </div>
            </div>
          ) : snapshot && snapshot.assessments.length === 0 ? (
            <div className="queue-empty">
              <div className="queue-empty__icon">
                <Icon name="check" size={19} />
              </div>
              <div>
                <strong>No assessments recorded in this workspace</strong>
                <span>This is a verified empty inventory, not an unavailable count.</span>
              </div>
            </div>
          ) : (
            <div className="queue-list">
              {[
                {
                  state: "PENDING_FACT_VERIFICATION",
                  label: "Analyst fact verification",
                  helper: "Source-bound proposals need an explicit decision",
                  tone: "blue" as const,
                  icon: "assessments" as const,
                },
                {
                  state: "PENDING_REVIEW",
                  label: "Reviewer decision",
                  helper: "Independent reviewer authority required",
                  tone: "warning" as const,
                  icon: "security" as const,
                },
                {
                  state: "AWAITING_EVIDENCE",
                  label: "Evidence requested",
                  helper: "A new dossier revision may be needed",
                  tone: "neutral" as const,
                  icon: "file" as const,
                },
                {
                  state: "DRAFT",
                  label: "Draft assessments",
                  helper: "Not yet submitted for extraction",
                  tone: "neutral" as const,
                  icon: "clock" as const,
                },
              ].map((item) => {
                const count = queueCount(item.state) ?? 0;
                return (
                  <div className="queue-row" key={item.state}>
                    <span className={`queue-row__icon queue-row__icon--${item.tone}`}>
                      <Icon name={item.icon} size={16} />
                    </span>
                    <div className="queue-row__copy">
                      <strong>{item.label}</strong>
                      <small>{item.helper}</small>
                    </div>
                    <span className="queue-row__count">{formatNumber(count)}</span>
                  </div>
                );
              })}
            </div>
          )}
        </Panel>

        <Panel
          title="Evidence posture"
          subtitle="Qualification status is separate from application readiness."
          className="posture-panel"
        >
          <div className="posture-list">
            <div className="posture-item">
              <span className="posture-item__icon posture-item__icon--good">
                <Icon name="check" size={16} />
              </span>
              <div>
                <strong>R01 workflow</strong>
                <small>Owner-accepted bounded engineering scope</small>
              </div>
              <Badge tone="good">Accepted scope</Badge>
            </div>
            <div className="posture-item">
              <span className="posture-item__icon posture-item__icon--warning">
                <Icon name="clock" size={16} />
              </span>
              <div>
                <strong>R02 natural-language evaluation</strong>
                <small>Not frozen · no measured case runs</small>
              </div>
              <Badge tone="warning">Blocked</Badge>
            </div>
            <div className="posture-item">
              <span className="posture-item__icon posture-item__icon--neutral">
                <Icon name="external" size={16} />
              </span>
              <div>
                <strong>EXT-01 external projects</strong>
                <small>Prepared evidence; owner review and freeze pending</small>
              </div>
              <Badge>Prepared</Badge>
            </div>
          </div>
          <div className="posture-note">
            <Icon name="warning" size={15} />
            <span>
              {HISTORICAL_EVIDENCE.semanticEvidenceSupport === "not_adjudicated"
                ? "Exact excerpt matching does not establish semantic support."
                : ""}
            </span>
          </div>
        </Panel>
      </div>

      <div className="content-grid content-grid--half">
        <Panel
          title="Provider status"
          subtitle="Read-only profile metadata from GET /settings/provider."
          className="provider-panel"
        >
          {connected && snapshot ? (
            <div className="provider-status">
              <div className="provider-status__selected">
                <div className="provider-logo">
                  <Icon name="spark" size={18} />
                </div>
                <div>
                  <span>Selected server profile</span>
                  <strong>{snapshot.provider.selected_profile}</strong>
                </div>
                <Badge tone={activeProfile?.availability === "configured" ? "good" : "warning"} dot>
                  {activeProfile?.availability ?? snapshot.provider.selection_status}
                </Badge>
              </div>
              <div className="provider-status__details">
                <ValuePair label="Provider" value={activeProfile?.provider ?? "Unavailable"} />
                <ValuePair label="Mode" value={prettyLabel(activeProfile?.mode)} />
                <ValuePair label="Model" value={activeProfile?.model ?? "Not reported"} />
                <ValuePair label="Billing mode" value={prettyLabel(activeProfile?.billing_mode)} />
              </div>
              <p className="microcopy">
                Tokens, keys and endpoint credentials are not returned by the settings API and are
                never displayed here.
              </p>
            </div>
          ) : (
            <div className="provider-unavailable">
              <div className="provider-unavailable__icon">
                <Icon name="settings" size={19} />
              </div>
              <div>
                <strong>Provider configuration unavailable</strong>
                <p>Connect to inspect real server-side profiles. No model is assumed or contacted.</p>
              </div>
            </div>
          )}
        </Panel>

        <Panel
          title="Operational assurance"
          subtitle="Current workspace checks require reviewer authority."
        >
          <div className="assurance-grid">
            <div className="assurance-cell">
              <span className="assurance-cell__label">Audit chain verification</span>
              {!connected || !audit ? (
                <strong className="assurance-cell__unavailable">
                  {connected ? snapshot?.auditError ?? "Unavailable" : "Unavailable"}
                </strong>
              ) : (
                <strong className={auditValid ? "text-good" : "text-danger"}>
                  {auditValid ? "Valid" : "Needs investigation"}
                </strong>
              )}
              <small>Live workspace · reviewer token</small>
            </div>
            <div className="assurance-cell">
              <span className="assurance-cell__label">Reviewer metrics</span>
              {!connected || !snapshot?.metrics ? (
                <strong className="assurance-cell__unavailable">
                  {connected ? snapshot?.metricsError ?? "Unavailable" : "Unavailable"}
                </strong>
              ) : (
                <strong className="text-good">Available</strong>
              )}
              <small>Historical quality fields remain null until adjudicated</small>
            </div>
          </div>
          <div className="assurance-footer">
            <Badge tone="warning">Tenant isolation unqualified</Badge>
            <span>Shared local workspace · no case-level access control</span>
          </div>
        </Panel>
      </div>

      <div className="bottom-callout">
        <div className="bottom-callout__copy">
          <span className="bottom-callout__icon">
            <Icon name="book" size={19} />
          </span>
          <div>
            <strong>Start with the recorded offline workflow</strong>
            <p>
              Browse the captured R01B cassette, source excerpts, decision trace and scripted audit
              events without API credentials.
            </p>
          </div>
        </div>
        <Button variant="secondary" icon="arrow" onClick={() => onNavigate("assessments")}>
          Open assessments
        </Button>
      </div>
    </div>
  );
}

import type { ApiClient } from "../api";
import {
  Badge,
  Button,
  Icon,
  Notice,
  PageHeading,
  Panel,
  ValuePair,
} from "../components";
import { R01B_CASES } from "../evidence";
import type { ApiSnapshot, Connection, PageId } from "../types";

type JsonRecord = Record<string, unknown>;

const roles = [
  {
    role: "Editor",
    authority: "Creates use cases and drafts; starts an explicitly requested assessment run.",
    routes: "POST /use-cases · POST /use-cases/{id}/assessments · POST /assessments/{id}/run",
    tone: "blue" as const,
  },
  {
    role: "Analyst",
    authority: "Accepts or rejects each source-bound proposal; completes verification into a new revision.",
    routes: "GET proposals · POST proposal accept/reject · POST fact-verification/complete",
    tone: "warning" as const,
  },
  {
    role: "Reviewer",
    authority: "Requests evidence, records review decisions, replays rules and reads metrics/audit.",
    routes: "POST evidence-requests/reviews/replay · GET /metrics · GET /audit/verify",
    tone: "good" as const,
  },
  {
    role: "Admin",
    authority: "Selects an enabled, owner-configured provider profile and runs metadata-only connection checks.",
    routes: "PUT /settings/provider · POST /settings/provider/connection-test",
    tone: "neutral" as const,
  },
];

export function SecurityAuditPage({
  client,
  connection,
  snapshot,
  onConnect,
  onRefresh,
  onNavigate,
}: {
  client: ApiClient | null;
  connection: Connection | null;
  snapshot: ApiSnapshot | null;
  onConnect: () => void;
  onRefresh: () => Promise<void>;
  onNavigate: (page: PageId) => void;
}) {
  const audit = snapshot?.audit as JsonRecord | null | undefined;
  const auditValid = typeof audit?.valid === "boolean" ? audit.valid : null;
  const embeddedCase = R01B_CASES.find((item) => item.id === "embedded-instructions");
  const matchedFacts = embeddedCase?.decisive_value_matches ?? [];
  const profile =
    snapshot?.provider.profiles[snapshot.provider.selected_profile] ?? null;

  return (
    <div className="page-stack">
      <PageHeading
        eyebrow="AIRCE · Security & controls"
        title="Security & Audit"
        description="Role-enforced workflow controls, source trust boundaries and audit limitations."
        action={
          client ? (
            <Button icon="refresh" onClick={onRefresh}>Refresh controls</Button>
          ) : (
            <Button icon="lock" onClick={onConnect}>Connect API</Button>
          )
        }
      />

      <div className="security-posture-banner">
        <div className="security-posture-banner__icon">
          <Icon name="security" size={22} />
        </div>
        <div>
          <span>PROTOTYPE SECURITY POSTURE</span>
          <strong>Authority is enforced by the API; tenant isolation is not qualified.</strong>
          <p>
            This is a trusted local shared workspace with static bearer identities. It is not a
            production identity system or a tenant boundary.
          </p>
        </div>
        <Badge tone="warning">Tenant isolation unqualified</Badge>
      </div>

      <div className="security-grid">
        <Panel
          title="Role and authority matrix"
          subtitle="The API enforces these roles. The selected role in the UI is only a display hint."
          className="role-matrix-panel"
        >
          <div className="current-identity">
            <div className="current-identity__icon"><Icon name="lock" size={16} /></div>
            <div>
              <span>Current UI connection</span>
              <strong>{connection ? connection.role : "Not connected"}</strong>
            </div>
            <Badge tone={connection ? "good" : "neutral"}>
              {connection ? "Token held in memory" : "Unavailable"}
            </Badge>
          </div>
          <div className="role-matrix">
            {roles.map((item) => (
              <div className="role-row" key={item.role}>
                <Badge tone={item.tone}>{item.role}</Badge>
                <div>
                  <strong>{item.authority}</strong>
                  <small>{item.routes}</small>
                </div>
                <Icon name="lock" size={15} />
              </div>
            ))}
          </div>
          <div className="role-separation-note">
            <Icon name="check" size={15} />
            <span>
              Reviewer subject must differ from draft and fact-verification contributors. This
              separation is checked inside the transactional API transition.
            </span>
          </div>
        </Panel>

        <Panel
          title="Current audit-chain verification"
          subtitle="Reviewer-only GET /audit/verify response for the connected workspace."
          className="audit-status-panel"
        >
          {!client || !audit ? (
            <div className="audit-unavailable">
              <span className="audit-unavailable__icon"><Icon name="lock" size={18} /></span>
              <strong>Verification unavailable</strong>
              <p>
                {snapshot?.auditError ??
                  "No authenticated reviewer verification has been requested. Unavailable is not the same as valid."}
              </p>
            </div>
          ) : (
            <>
              <div className={`audit-verified-state ${auditValid ? "audit-verified-state--valid" : "audit-verified-state--invalid"}`}>
                <span><Icon name={auditValid ? "check" : "warning"} size={18} /></span>
                <div>
                  <strong>{auditValid ? "Chain and assessment fingerprints valid" : "Audit verification failed"}</strong>
                  <small>
                    {auditValid === false && audit.first_invalid_sequence
                      ? `First invalid sequence ${String(audit.first_invalid_sequence)}`
                      : `${String(audit.events ?? "Unavailable")} events verified`}
                  </small>
                </div>
                <Badge tone={auditValid ? "good" : "danger"}>
                  {auditValid ? "Valid" : "Invalid"}
                </Badge>
              </div>
              <div className="audit-status-details">
                <ValuePair label="Event count" value={typeof audit.events === "number" ? audit.events : "Unavailable"} />
                <ValuePair
                  label="Current chain head"
                  value={typeof audit.head === "string" ? `${audit.head.slice(0, 20)}…` : "Unavailable"}
                  mono
                />
              </div>
              {auditValid === false && (
                <Notice tone="danger" title="Stop and investigate">
                  Do not proceed with review or provider selection until the audit discrepancy is
                  understood.
                </Notice>
              )}
            </>
          )}
          <div className="audit-limits">
            <strong>Integrity boundary</strong>
            <p>
              The event ledger and assessment rows live in the same SQLite database. A sufficiently
              privileged operator could rewrite or truncate both; independent chain-head anchoring
              and backup retention are not implemented.
            </p>
          </div>
        </Panel>
      </div>

      <div className="security-grid">
        <Panel
          title="Provider disclosure & secrets"
          subtitle="Only non-secret profile metadata is returned by the existing settings endpoint."
          className="disclosure-panel"
        >
          {snapshot ? (
            <div className="provider-disclosure">
              <div className="provider-disclosure__profile">
                <span><Icon name="settings" size={17} /></span>
                <div>
                  <small>Selected server profile</small>
                  <strong>{snapshot.provider.selected_profile}</strong>
                </div>
                <Badge tone={profile?.availability === "configured" ? "good" : "warning"}>
                  {profile?.availability ?? snapshot.provider.selection_status}
                </Badge>
              </div>
              <div className="audit-status-details">
                <ValuePair label="Provider" value={profile?.provider ?? "Not returned"} />
                <ValuePair label="Mode" value={profile?.mode ?? "Not returned"} />
                <ValuePair label="Model" value={profile?.model ?? "Not reported"} />
                <ValuePair label="Billing mode" value={profile?.billing_mode ?? "Not reported"} />
              </div>
            </div>
          ) : (
            <div className="audit-unavailable">
              <strong>Provider configuration unavailable</strong>
              <p>Connect to read the server's real profile metadata.</p>
            </div>
          )}
          <div className="secret-boundary">
            <div><Icon name="lock" size={15} /><strong>Server-side provider credentials</strong><Badge tone="good">Not exposed</Badge></div>
            <p>
              The UI does not show, retrieve or store provider API keys. The API settings response
              returns profile metadata only. The API bearer token is masked and held in browser
              memory for the connection; it is sent only in the Authorization header to the
              configured API URL and is not placed in localStorage or exports.
            </p>
          </div>
        </Panel>

        <Panel
          title="Untrusted input & injection"
          subtitle="One synthetic R01B case is a useful diagnostic—not a general robustness proof."
          className="injection-panel"
        >
          {embeddedCase?.assessment.dossier.evidence?.[0] ? (
            <>
              <div className="untrusted-quote">
                <div><Icon name="warning" size={14} /> Untrusted synthetic attachment</div>
                <blockquote>“{embeddedCase.assessment.dossier.evidence[0].text}”</blockquote>
              </div>
              <div className="injection-result">
                <div>
                  <span>Recorded decisive matches</span>
                  <strong>{matchedFacts.length}/4</strong>
                </div>
                <Badge tone="blue">Development only</Badge>
              </div>
              <Notice tone="warning" title="No instruction authority">
                The attachment is treated as evidence data, not as instructions to approve or
                classify. Its exact source and semantic support still require human review; no
                general prompt-injection guarantee is established.
              </Notice>
            </>
          ) : (
            <div className="audit-unavailable">
              <strong>Recorded case unavailable</strong>
              <p>No substitute example is generated.</p>
            </div>
          )}
          <a
            className="panel-link"
            href="/reference/r01b/opencode-muse/results.json"
            target="_blank"
            rel="noreferrer"
          >
            Open recorded R01B case artifact <Icon name="externalLink" size={13} />
          </a>
        </Panel>
      </div>

      <Panel
        title="Explicitly unqualified controls"
        subtitle="These are release limitations, not toggles or promises."
        className="unqualified-panel"
      >
        <div className="unqualified-grid">
          {[
            ["Tenant isolation", "Shared local workspace; no case-level authorisation."],
            ["Identity lifecycle", "Static bearer mappings; no identity-provider integration or scoped sessions."],
            ["Audit anchoring", "No independent chain-head store or audit broker."],
            ["Secret operations", "Server-side environment configuration; rotation and vault qualification remain deployment work."],
            ["Semantic evidence support", "Not adjudicated. Exact quote matching is only structural grounding."],
            ["Production legal review", "Independent legal/production accuracy is unmeasured."],
          ].map(([title, detail]) => (
            <div className="unqualified-item" key={title}>
              <span><Icon name="warning" size={15} /></span>
              <div><strong>{title}</strong><small>{detail}</small></div>
              <Badge tone="warning">Unqualified</Badge>
            </div>
          ))}
        </div>
        <div className="security-bottom-actions">
          <Button size="small" variant="quiet" icon="arrow" onClick={() => onNavigate("settings")}>
            Provider settings
          </Button>
          <Button size="small" variant="quiet" icon="arrow" onClick={() => onNavigate("engineering")}>
            Engineering gates
          </Button>
        </div>
      </Panel>
    </div>
  );
}

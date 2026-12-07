import { useState } from "react";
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
  prettyLabel,
} from "../components";
import type { ApiSnapshot, Connection } from "../types";

export function SettingsPage({
  client,
  connection,
  snapshot,
  onConnect,
  onRefresh,
  onToast,
}: {
  client: ApiClient | null;
  connection: Connection | null;
  snapshot: ApiSnapshot | null;
  onConnect: () => void;
  onRefresh: () => Promise<void>;
  onToast: (message: string, tone?: "neutral" | "good" | "warning" | "danger" | "blue") => void;
}) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [probeResult, setProbeResult] = useState<Record<string, unknown> | null>(null);

  const selectProfile = async (profile: string) => {
    if (!client || connection?.role !== "admin") return;
    setBusy(true);
    setError("");
    try {
      await client.selectProvider(profile);
      setProbeResult(null);
      await onRefresh();
      onToast(`Selected server-configured provider profile "${profile}".`);
    } catch (requestError) {
      setError(safeErrorMessage(requestError));
    } finally {
      setBusy(false);
    }
  };

  const probeProvider = async () => {
    if (!client || connection?.role !== "admin") return;
    setBusy(true);
    setError("");
    setProbeResult(null);
    try {
      const result = await client.testProvider();
      setProbeResult(result);
      onToast(
        `Metadata-only connection test: ${String(result.status ?? "status unavailable")}.`,
        result.status === "reachable" || result.status === "offline_ready" ? "good" : "warning",
      );
    } catch (requestError) {
      setError(safeErrorMessage(requestError));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="page-stack">
      <PageHeading
        eyebrow="AIRCE · Provider configuration"
        title="Settings"
        description="Inspect server-configured provider profiles. Credentials remain on the server."
        action={
          client ? (
            <Button icon="refresh" onClick={onRefresh} disabled={busy}>Refresh</Button>
          ) : (
            <Button icon="lock" onClick={onConnect}>Connect API</Button>
          )
        }
      />

      <Notice tone="blue" title="This page only shows real API settings">
        Profile names, provider mode, model and billing metadata are read from GET
        /settings/provider. No placeholder credentials, endpoint keys or synthetic settings are
        shown.
      </Notice>

      {!snapshot ? (
        <Panel className="settings-empty-panel">
          <EmptyState
            icon="settings"
            title="Provider settings unavailable"
            description="Connect to an authenticated AIRCE API to inspect its actual server-side configuration."
            action={<Button variant="primary" icon="lock" onClick={onConnect}>Connect API</Button>}
          />
        </Panel>
      ) : (
        <>
          <div className="settings-current-banner">
            <div className="settings-current-banner__icon">
              <Icon name="spark" size={18} />
            </div>
            <div>
              <span>SELECTED SERVER PROFILE</span>
              <strong>{snapshot.provider.selected_profile}</strong>
              <small>
                {snapshot.provider.selection_status === "configured"
                  ? "Configured in the AIRCE server process"
                  : "Selected profile is not available in the server configuration"}
              </small>
            </div>
            <Badge tone={snapshot.provider.selection_status === "configured" ? "good" : "warning"}>
              {snapshot.provider.selection_status}
            </Badge>
          </div>

          <Panel
            title="Configured provider profiles"
            subtitle="Only profiles returned by the authenticated API are listed."
            className="provider-settings-panel"
          >
            {Object.keys(snapshot.provider.profiles).length === 0 ? (
              <EmptyState
                icon="settings"
                title="No profiles returned"
                description="The API returned an empty profile map. This is different from settings being unavailable."
              />
            ) : (
              <div className="provider-profile-list">
                {Object.entries(snapshot.provider.profiles).map(([name, profile]) => {
                  const selected = snapshot.provider.selected_profile === name;
                  return (
                    <article
                      className={`provider-profile-card ${selected ? "provider-profile-card--selected" : ""}`}
                      key={name}
                    >
                      <div className="provider-profile-card__header">
                        <div className="provider-profile-card__icon">
                          <Icon name="settings" size={17} />
                        </div>
                        <div className="provider-profile-card__title">
                          <strong>{name}</strong>
                          <span>{profile.provider}</span>
                        </div>
                        {selected ? (
                          <Badge tone="good">Selected</Badge>
                        ) : (
                          <Badge tone={profile.availability === "configured" ? "blue" : "warning"}>
                            {profile.availability}
                          </Badge>
                        )}
                      </div>
                      <div className="provider-profile-card__fields">
                        <ValuePair label="Mode" value={prettyLabel(profile.mode)} />
                        <ValuePair label="Model" value={profile.model ?? "Not reported"} />
                        <ValuePair label="Billing mode" value={prettyLabel(profile.billing_mode)} />
                        <ValuePair label="Availability" value={prettyLabel(profile.availability)} />
                      </div>
                      {profile.reason && (
                        <div className="provider-profile-card__reason">
                          <Icon name="info" size={14} />
                          <span>{profile.reason}</span>
                        </div>
                      )}
                      {!selected && (
                        <div className="provider-profile-card__action">
                          <Button
                            size="small"
                            onClick={() => selectProfile(name)}
                            disabled={busy || connection?.role !== "admin" || profile.availability !== "configured"}
                          >
                            Select profile
                          </Button>
                        </div>
                      )}
                    </article>
                  );
                })}
              </div>
            )}
            {connection?.role !== "admin" && (
              <div className="settings-admin-note">
                <Icon name="lock" size={14} />
                Only an authenticated admin can change the selected provider profile. Current
                connection role: {connection?.role ?? "not connected"}.
              </div>
            )}
          </Panel>

          <div className="settings-bottom-grid">
            <Panel
              title="Metadata-only connection test"
              subtitle="Explicit admin action; no dossier or generation request."
              className="connection-test-panel"
            >
              <div className="connection-test-explainer">
                <span className="connection-test-explainer__icon"><Icon name="operations" size={17} /></span>
                <p>
                  The API may read provider metadata (for example a model catalogue). It does not
                  submit a prompt or call generation. This test is never run automatically.
                </p>
              </div>
              <Button
                variant="secondary"
                icon="play"
                onClick={probeProvider}
                disabled={busy || !client || connection?.role !== "admin"}
              >
                {busy ? "Testing…" : "Run metadata-only test"}
              </Button>
              {connection?.role !== "admin" && (
                <p className="microcopy">Admin role required by the API.</p>
              )}
              {probeResult && (
                <div className="probe-result" role="status">
                  <div>
                    <span>Status</span>
                    <strong>{String(probeResult.status ?? "not reported")}</strong>
                  </div>
                  <div>
                    <span>Generation attempted</span>
                    <strong>{String(probeResult.generation_attempted ?? false)}</strong>
                  </div>
                  {typeof probeResult.reason === "string" && (
                    <div><span>Reason</span><strong>{probeResult.reason}</strong></div>
                  )}
                  {typeof probeResult.provider === "string" && (
                    <div><span>Provider</span><strong>{probeResult.provider}</strong></div>
                  )}
                </div>
              )}
            </Panel>

            <Panel
              title="Credential boundary"
              subtitle="No secret editing or token export is available in this page."
              className="credential-boundary-panel"
            >
              <div className="credential-protection">
                <span><Icon name="lock" size={18} /></span>
                <div>
                  <strong>Provider API keys are server-side only</strong>
                  <p>
                    Provider profiles are loaded from server configuration. API keys are not
                    returned by the settings endpoint. The browser does not request, store or
                    export them.
                  </p>
                </div>
                <Badge tone="good">Protected</Badge>
              </div>
              <div className="credential-protection credential-protection--secondary">
                <span><Icon name="file" size={17} /></span>
                <div>
                  <strong>API bearer token is transient</strong>
                  <p>
                    The workbench keeps the token in memory only, masks entry and clears it on
                    disconnect or page refresh. It is not written to local storage, URL parameters
                    or report exports.
                  </p>
                </div>
              </div>
              <Notice tone="warning" title="Trusted browser boundary">
                A browser session and its developer tools remain part of the trusted client
                environment. Use a protected local session and HTTPS for remote APIs.
              </Notice>
            </Panel>
          </div>

          <Panel
            title="Optional live-model setup"
            subtitle="Only for owner-authorised runs. The demonstration works without this."
            className="live-setup-panel"
          >
            <ol className="live-setup-steps">
              <li>Select an available provider profile configured on the server.</li>
              <li>Obtain an API key from that provider; never paste it into a dossier.</li>
              <li>Store the key in the server environment only (e.g. AIRCE_LLM_API_KEY).</li>
              <li>Select the model and confirm billing mode in the profile list above.</li>
              <li>Run the metadata-only connection test; it must not submit dossier evidence.</li>
              <li>Review provider data-disclosure and retention terms before any extraction.</li>
              <li>Set run and aggregate budgets in the server configuration.</li>
              <li>Explicitly enable authorised inference server-side; the browser never calls a model directly.</li>
            </ol>
            <p className="microcopy">
              A connection test never generates a completion. Paid R02/EXT-01 runs additionally
              require frozen labels, workload entitlement and separate run authorization.
            </p>
          </Panel>

          {snapshot.provider.unsupported_harnesses.length > 0 && (
            <Panel
              title="Unsupported provider harnesses"
              subtitle="Returned by the server's real settings metadata."
              className="unsupported-harness-panel"
            >
              <div className="harness-chip-list">
                {snapshot.provider.unsupported_harnesses.map((item) => (
                  <span key={item}><Icon name="warning" size={13} />{item}</span>
                ))}
              </div>
              <p className="microcopy">
                Unsupported integrations are not enabled by this workbench and are not contacted.
              </p>
            </Panel>
          )}
        </>
      )}

      {error && <div className="detail-error" role="alert"><Icon name="warning" size={15} />{error}</div>}
    </div>
  );
}

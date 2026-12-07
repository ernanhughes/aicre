import { useCallback, useEffect, useMemo, useState } from "react";
import {
  ApiError,
  createApiClient,
  fetchDemoStatus,
  safeErrorMessage,
  secureApiBase,
  type DemoBootstrap,
  type DemoStatus,
} from "./api";
import {
  Badge,
  Button,
  Icon,
  Notice,
  type Tone,
} from "./components";
import type { ApiSnapshot, Connection, PageId, Role } from "./types";
import { OverviewPage } from "./pages/Overview";
import { AssessmentsPage } from "./pages/Assessments";
import { ExternalProjectsPage } from "./pages/ExternalProjects";
import { EvaluationLabPage } from "./pages/EvaluationLab";
import { CostExplorerPage } from "./pages/CostExplorer";
import { EngineeringPage } from "./pages/Engineering";
import { OperationsPage } from "./pages/Operations";
import { SecurityAuditPage } from "./pages/SecurityAudit";
import { SettingsPage } from "./pages/Settings";
import { HelpPage } from "./pages/Help";

interface NavigationItem {
  id: PageId;
  label: string;
  icon: Parameters<typeof Icon>[0]["name"];
}

const navigation: NavigationItem[] = [
  { id: "overview", label: "Overview", icon: "overview" },
  { id: "assessments", label: "Assessments", icon: "assessments" },
  { id: "external", label: "External Projects", icon: "external" },
  { id: "evaluation", label: "Evaluation Lab", icon: "evaluation" },
  { id: "cost", label: "Cost Explorer", icon: "cost" },
  { id: "engineering", label: "Engineering", icon: "engineering" },
  { id: "operations", label: "Operations", icon: "operations" },
  { id: "security", label: "Security & Audit", icon: "security" },
  { id: "settings", label: "Settings", icon: "settings" },
  { id: "help", label: "Help", icon: "book" },
];

const pageCopy: Record<PageId, { eyebrow: string; title: string; description: string }> = {
  overview: {
    eyebrow: "AIRCE · Workbench",
    title: "Overview",
    description: "A measured view of the workspace, review queue and qualification evidence.",
  },
  assessments: {
    eyebrow: "AIRCE · Evidence workflow",
    title: "Assessments",
    description: "Capture a dossier, inspect grounded proposals and preserve reviewer authority.",
  },
  external: {
    eyebrow: "AIRCE · EXT-01",
    title: "External Projects",
    description: "Pinned public evidence and hypothetical scenarios, prepared but not assessed.",
  },
  evaluation: {
    eyebrow: "AIRCE · Qualification",
    title: "Evaluation Lab",
    description: "Inspect what was measured, what remains blocked and the actual recorded cases.",
  },
  cost: {
    eyebrow: "AIRCE · Usage evidence",
    title: "Cost Explorer",
    description: "Separate measured token value, proposed budgets and unverified billing.",
  },
  engineering: {
    eyebrow: "AIRCE · Build record",
    title: "Engineering",
    description: "Trace the implementation, corrections, evidence and remaining release gates.",
  },
  operations: {
    eyebrow: "AIRCE · Service signals",
    title: "Operations",
    description: "Inspect live metrics when authorised and recorded traces without triggering work.",
  },
  security: {
    eyebrow: "AIRCE · Controls",
    title: "Security & Audit",
    description: "Review role boundaries, disclosure controls and the limits of the current audit design.",
  },
  settings: {
    eyebrow: "AIRCE · Provider configuration",
    title: "Settings",
    description: "Inspect server-configured provider profiles. Credentials remain on the server.",
  },
  help: {
    eyebrow: "AIRCE · Help",
    title: "Help",
    description: "The packaged product manual. Works offline; rendered as plain text, never executed.",
  },
};

function isApiError(error: unknown, status: number): boolean {
  return error instanceof ApiError && error.status === status;
}

function App() {
  const [page, setPage] = useState<PageId>("overview");
  const [connection, setConnection] = useState<Connection | null>(null);
  const [snapshot, setSnapshot] = useState<ApiSnapshot | null>(null);
  const [connectionOpen, setConnectionOpen] = useState(false);
  const [connecting, setConnecting] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const [connectionError, setConnectionError] = useState("");
  const [toast, setToast] = useState<{ message: string; tone: Tone } | null>(null);
  const [mobileNavOpen, setMobileNavOpen] = useState(false);
  const [demoStatus, setDemoStatus] = useState<DemoStatus | null>(null);
  const [demoRoles, setDemoRoles] = useState<DemoBootstrap["roles"] | null>(null);
  const [demoBusy, setDemoBusy] = useState(false);

  const client = useMemo(
    () => (connection ? createApiClient(connection) : null),
    [connection],
  );

  const readSnapshot = useCallback(async (api: ReturnType<typeof createApiClient>, role: Role) => {
    const [useCases, assessments, provider] = await Promise.all([
      api.getUseCases(),
      api.getAssessments(),
      api.providerSettings(),
    ]);

    let metrics: Record<string, unknown> | null = null;
    let audit: Record<string, unknown> | null = null;
    let metricsError: string | null = role === "reviewer" ? null : "Reviewer authority required";
    let auditError: string | null = role === "reviewer" ? null : "Reviewer authority required";

    if (role === "reviewer") {
      const [metricsResponse, auditResponse] = await Promise.allSettled([
        api.metrics(),
        api.auditVerify(),
      ]);
      if (metricsResponse.status === "fulfilled") metrics = metricsResponse.value;
      else metricsError = safeErrorMessage(metricsResponse.reason);
      if (auditResponse.status === "fulfilled") audit = auditResponse.value;
      else auditError = safeErrorMessage(auditResponse.reason);
    }

    return {
      useCases,
      assessments,
      provider,
      metrics,
      audit,
      metricsError,
      auditError,
      loadedAt: new Date().toISOString(),
    } satisfies ApiSnapshot;
  }, []);

  const establishConnection = useCallback(
    async (candidate: Connection) => {
      setConnecting(true);
      setConnectionError("");
      try {
        const api = createApiClient(candidate);
        const nextSnapshot = await readSnapshot(api, candidate.role);
        setConnection(candidate);
        setSnapshot(nextSnapshot);
        setConnectionOpen(false);
        setConnectionError("");
        setToast({ message: "Connected to the authenticated AIRCE workspace.", tone: "good" });
      } catch (error) {
        const message = isApiError(error, 401)
          ? "The API rejected these credentials. Check the server identity and role mapping."
          : safeErrorMessage(error);
        setConnectionError(message);
      } finally {
        setConnecting(false);
      }
    },
    [readSnapshot],
  );

  const refreshSnapshot = useCallback(async () => {
    if (!client || !connection) return;
    setRefreshing(true);
    try {
      const nextSnapshot = await readSnapshot(client, connection.role);
      setSnapshot(nextSnapshot);
      setConnectionError("");
    } catch (error) {
      const message = safeErrorMessage(error);
      setConnectionError(message);
      setToast({ message, tone: "warning" });
    } finally {
      setRefreshing(false);
    }
  }, [client, connection, readSnapshot]);

  const disconnect = () => {
    setConnection(null);
    setSnapshot(null);
    setConnectionError("");
    setToast({ message: "Disconnected. The in-memory API token was cleared.", tone: "neutral" });
  };

  useEffect(() => {
    let cancelled = false;
    fetchDemoStatus(window.location.origin).then((status) => {
      if (!cancelled) setDemoStatus(status);
    });
    return () => {
      cancelled = true;
    };
  }, []);

  const startDemo = useCallback(async () => {
    setDemoBusy(true);
    setConnectionError("");
    try {
      const base = window.location.origin;
      const api = createApiClient({ apiBase: base, token: "demo-bootstrap", role: "editor" });
      const bootstrap = await api.demoBootstrap();
      setDemoRoles(bootstrap.roles);
      const editor = bootstrap.roles.editor;
      await establishConnection({ apiBase: base, token: editor.token, role: "editor" });
      setToast({ message: "Demonstration ready. Signed in as Editor.", tone: "good" });
    } catch (error) {
      setConnectionError(safeErrorMessage(error));
    } finally {
      setDemoBusy(false);
    }
  }, [establishConnection]);

  const switchDemoRole = useCallback(
    async (role: Role) => {
      if (!demoRoles || !demoRoles[role]) return;
      const entry = demoRoles[role];
      await establishConnection({ apiBase: window.location.origin, token: entry.token, role });
    },
    [demoRoles, establishConnection],
  );

  const resetDemo = useCallback(async () => {
    if (!client) return;
    setDemoBusy(true);
    try {
      await client.demoReset();
      await refreshSnapshot();
      setToast({ message: "Demonstration data reset to the curated examples.", tone: "good" });
    } catch (error) {
      setToast({ message: safeErrorMessage(error), tone: "warning" });
    } finally {
      setDemoBusy(false);
    }
  }, [client, refreshSnapshot]);

  const navigate = (nextPage: PageId) => {
    setPage(nextPage);
    setMobileNavOpen(false);
  };

  const currentPage = pageCopy[page];

  return (
    <div className="app-shell">
      {mobileNavOpen && (
        <button
          aria-label="Close navigation overlay"
          className="sidebar-backdrop"
          onClick={() => setMobileNavOpen(false)}
        />
      )}
      <aside className={`sidebar ${mobileNavOpen ? "sidebar--open" : ""}`}>
        <div className="brand-lockup">
          <div className="brand-mark" aria-hidden="true">
            <span />
            <span />
            <span />
          </div>
          <div>
            <strong>AIRCE</strong>
            <small>Evidence Workbench</small>
          </div>
        </div>

        <div className="workspace-switcher">
          <span className="workspace-switcher__label">WORKSPACE</span>
          <div className="workspace-switcher__name">
            <span className="workspace-avatar">A</span>
            <span>Standalone demo</span>
            <span className="workspace-caret">⌄</span>
          </div>
        </div>

        <div className="nav-label">WORKSPACE</div>
        <nav className="side-nav" aria-label="Primary navigation">
          {navigation.map((item) => (
            <button
              key={item.id}
              className={`nav-item ${page === item.id ? "nav-item--active" : ""}`}
              onClick={() => navigate(item.id)}
              aria-current={page === item.id ? "page" : undefined}
            >
              <Icon name={item.icon} size={18} />
              <span>{item.label}</span>
              {item.id === "assessments" &&
                snapshot &&
                snapshot.assessments.filter((entry) => entry.state === "PENDING_REVIEW").length >
                  0 && (
                  <span className="nav-count">
                    {
                      snapshot.assessments.filter((entry) => entry.state === "PENDING_REVIEW")
                        .length
                    }
                  </span>
                )}
            </button>
          ))}
        </nav>

        <div className="sidebar-spacer" />
        <div className="sidebar-evidence">
          <div className="sidebar-evidence__icon">
            <Icon name="lock" size={16} />
          </div>
          <div>
            <strong>Evidence-first mode</strong>
            <span>No automatic model calls</span>
          </div>
          <span className="signal-dot signal-dot--green" />
        </div>
        <div className="sidebar-footer">
          <span className="sidebar-footer__mark">AIRCE</span>
          <span>Standalone · local workspace</span>
        </div>
      </aside>

      <div className="main-shell">
        <header className="topbar">
          <button
            className="mobile-menu-button"
            aria-label="Open navigation"
            onClick={() => setMobileNavOpen(true)}
          >
            <Icon name="menu" />
          </button>
          <div className="breadcrumbs">
            <span>Workbench</span>
            <Icon name="chevron" size={14} />
            <strong>{currentPage.title}</strong>
          </div>
          <div className="topbar__actions">
            {connection && (
              <span className="connected-role">
                <span className="signal-dot signal-dot--green" />
                <span>{connection.role}</span>
              </span>
            )}
            <div className="api-indicator">
              <span className={`signal-dot ${connection ? "signal-dot--green" : ""}`} />
              <span>{connection ? "API connected" : "Offline evidence"}</span>
            </div>
            {connection ? (
              <Button variant="quiet" size="small" onClick={disconnect}>
                Disconnect
              </Button>
            ) : (
              <Button
                variant="secondary"
                size="small"
                icon="lock"
                onClick={() => setConnectionOpen(true)}
              >
                Connect API
              </Button>
            )}
          </div>
        </header>

        <main className="main-content">
          {connectionError && !connectionOpen && (
            <div className="global-alert">
              <Notice tone="warning" title="Workspace request unavailable">
                {connectionError}
              </Notice>
            </div>
          )}
          {page === "overview" && (
            <OverviewPage
              snapshot={snapshot}
              connected={Boolean(connection)}
              connecting={connecting}
              refreshing={refreshing}
              onConnect={() => setConnectionOpen(true)}
              onNavigate={navigate}
              onRefresh={refreshSnapshot}
              demoStatus={demoStatus}
              demoRoles={demoRoles}
              demoBusy={demoBusy}
              activeRole={connection?.role ?? null}
              onStartDemo={startDemo}
              onSwitchRole={switchDemoRole}
              onResetDemo={resetDemo}
            />
          )}
          {page === "assessments" && (
            <AssessmentsPage
              client={client}
              connection={connection}
              snapshot={snapshot}
              refreshing={refreshing}
              onConnect={() => setConnectionOpen(true)}
              onRefresh={refreshSnapshot}
              onToast={(message, tone = "good") => setToast({ message, tone })}
            />
          )}
          {page === "external" && <ExternalProjectsPage />}
          {page === "evaluation" && <EvaluationLabPage />}
          {page === "cost" && <CostExplorerPage />}
          {page === "engineering" && <EngineeringPage onNavigate={navigate} />}
          {page === "operations" && (
            <OperationsPage
              client={client}
              snapshot={snapshot}
              refreshing={refreshing}
              onConnect={() => setConnectionOpen(true)}
              onRefresh={refreshSnapshot}
              onNavigate={navigate}
            />
          )}
          {page === "security" && (
            <SecurityAuditPage
              client={client}
              connection={connection}
              snapshot={snapshot}
              onConnect={() => setConnectionOpen(true)}
              onRefresh={refreshSnapshot}
              onNavigate={navigate}
            />
          )}
          {page === "settings" && (
            <SettingsPage
              client={client}
              connection={connection}
              snapshot={snapshot}
              onConnect={() => setConnectionOpen(true)}
              onRefresh={refreshSnapshot}
              onToast={(message, tone = "good") => setToast({ message, tone })}
            />
          )}
          {page === "help" && <HelpPage />}
        </main>
        <footer className="main-footer">
          <span>AIRCE engineering demonstration · historical evidence remains labelled</span>
          <span>R02 blocked · EXT-01 prepared only</span>
        </footer>
      </div>

      {connectionOpen && (
        <ConnectionDialog
          loading={connecting}
          error={connectionError}
          initialBase={connection?.apiBase || window.location.origin}
          initialRole={connection?.role || "editor"}
          onClose={() => {
            if (!connecting) {
              setConnectionOpen(false);
              setConnectionError("");
            }
          }}
          onConnect={establishConnection}
        />
      )}
      {toast && (
        <div className={`toast toast--${toast.tone}`} role="status" aria-live="polite">
          <span className="toast__dot" />
          <span>{toast.message}</span>
          <button aria-label="Dismiss notification" onClick={() => setToast(null)}>
            <Icon name="close" size={15} />
          </button>
        </div>
      )}
    </div>
  );
}

function ConnectionDialog({
  loading,
  error,
  initialBase,
  initialRole,
  onClose,
  onConnect,
}: {
  loading: boolean;
  error: string;
  initialBase: string;
  initialRole: Role;
  onClose: () => void;
  onConnect: (connection: Connection) => Promise<void>;
}) {
  const [apiBase, setApiBase] = useState(initialBase);
  const [role, setRole] = useState<Role>(initialRole);
  const [token, setToken] = useState("");
  const [localError, setLocalError] = useState("");

  const submit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const base = secureApiBase(apiBase);
    if (base === null) {
      setLocalError("Use HTTPS for remote APIs. Plain HTTP is allowed only for a loopback host.");
      return;
    }
    if (!token.trim()) {
      setLocalError("Enter a bearer token configured for an AIRCE identity.");
      return;
    }
    setLocalError("");
    await onConnect({ apiBase: base, token: token.trim(), role });
  };

  return (
    <div className="modal-backdrop" role="presentation" onMouseDown={(event) => {
      if (event.target === event.currentTarget && !loading) onClose();
    }}>
      <div
        className="modal-card connection-modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby="connect-title"
      >
        <div className="modal-header">
          <div>
            <div className="eyebrow">AUTHENTICATED WORKSPACE</div>
            <h2 id="connect-title">Connect to AIRCE API</h2>
          </div>
          <button className="icon-button" aria-label="Close dialog" onClick={onClose} disabled={loading}>
            <Icon name="close" />
          </button>
        </div>
        <p className="modal-intro">
          Connects only to the API URL you provide. No API request is made until you submit this
          form.
        </p>
        <form className="form-stack" onSubmit={submit}>
          <label className="field">
            <span>API base URL</span>
            <input
              value={apiBase}
              onChange={(event) => setApiBase(event.target.value)}
              placeholder="http://127.0.0.1:8000"
              autoComplete="url"
              required
            />
            <small>Use the same origin when the UI is served by FastAPI.</small>
          </label>
          <label className="field">
            <span>Configured role</span>
            <select value={role} onChange={(event) => setRole(event.target.value as Role)}>
              <option value="editor">Editor · create and run drafts</option>
              <option value="analyst">Analyst · verify fact proposals</option>
              <option value="reviewer">Reviewer · decisions, metrics and audit</option>
              <option value="admin">Admin · provider profile selection</option>
            </select>
            <small>The server identity mapping remains authoritative.</small>
          </label>
          <label className="field">
            <span>Bearer token</span>
            <input
              type="password"
              value={token}
              onChange={(event) => setToken(event.target.value)}
              autoComplete="off"
              spellCheck={false}
              required
            />
            <small>Masked in the UI, held in memory only, and cleared on disconnect or refresh.</small>
          </label>
          <Notice tone="warning" title="Connection is read-only">
            Connecting loads the authenticated inventory and provider status. It does not submit a
            dossier, run extraction, or probe a provider.
          </Notice>
          {(localError || error) && (
            <div className="form-error" role="alert">
              {localError || error}
            </div>
          )}
          <div className="modal-actions">
            <Button type="button" variant="quiet" onClick={onClose} disabled={loading}>
              Cancel
            </Button>
            <Button type="submit" variant="primary" icon="lock" disabled={loading}>
              {loading ? "Connecting…" : "Connect securely"}
            </Button>
          </div>
        </form>
      </div>
    </div>
  );
}

export default App;

import { useState } from "react";
import { Badge, Button, Icon, Notice, Panel } from "../components";
import type { DemoStatus } from "../api";
import type { PageId, Role } from "../types";

const ROLES: Array<{ role: Role; label: string; detail: string }> = [
  { role: "editor", label: "Editor", detail: "Create use cases and submit evidence" },
  { role: "analyst", label: "Analyst", detail: "Inspect and verify AI-generated facts" },
  { role: "reviewer", label: "Reviewer", detail: "Approve or reject classification proposals" },
  { role: "admin", label: "Administrator", detail: "Inspect settings and operational controls" },
];

const TOUR_STEPS: Array<{ title: string; page: PageId; text: string }> = [
  { title: "Register an AI system", page: "assessments", text: "Create a use case and save a natural-language dossier. Nothing runs until you explicitly confirm." },
  { title: "Submit evidence", page: "assessments", text: "Attach source excerpts with stable IDs. Unknown facts stay unknown." },
  { title: "Run extraction or replay", page: "assessments", text: "Use the fixture provider or the recorded R01B cassette. Paid inference stays disabled in demo mode." },
  { title: "Verify proposed facts", page: "assessments", text: "Accept or reject each source-bound proposal as Analyst. Excerpt presence is not semantic proof." },
  { title: "Resolve missing evidence", page: "assessments", text: "Answer the deterministic targeted questions with a new revision." },
  { title: "Read the classification", page: "assessments", text: "Inspect the outcome, rule trace, citations and execution record." },
  { title: "Switch to Reviewer", page: "assessments", text: "Change identity above. Analysts cannot approve their own verification." },
  { title: "Complete the review", page: "assessments", text: "Approve or reject with a rationale, then inspect the audit trail." },
  { title: "Evaluate intelligence", page: "evaluation", text: "Compare 28/28 regression, 21/24 development matches and the blocked R02 gate." },
  { title: "Explore costs", page: "cost", text: "Separate calculated token value from invoices; the planner never launches inference." },
  { title: "Review failures and controls", page: "operations", text: "Read the recorded incomplete response, then open Engineering and Security & Audit." },
];

export function DemoPanel({
  demoStatus,
  demoRoles,
  demoBusy,
  connected,
  activeRole,
  onStartDemo,
  onSwitchRole,
  onResetDemo,
  onTour,
}: {
  demoStatus: DemoStatus | null;
  demoRoles: Record<string, { subject: string; token: string }> | null;
  demoBusy: boolean;
  connected: boolean;
  activeRole: Role | null;
  onStartDemo: () => void;
  onSwitchRole: (role: Role) => void;
  onResetDemo: () => void;
  onTour: () => void;
}) {
  if (!demoStatus) return null;
  return (
    <Panel
      title="Demonstration mode"
      subtitle="Offline, loopback-only, isolated database. Fixture and recorded responses only; paid inference disabled."
      className="demo-panel"
      action={<Badge tone="neutral">Offline demo</Badge>}
    >
      {!demoRoles ? (
        <div className="demo-start">
          <div>
            <strong>Try AIRCE without an API key</strong>
            <p>
              One action generates temporary identities, seeds curated examples and signs you in
              as Editor. The real backend permission checks stay enforced.
            </p>
          </div>
          <Button variant="primary" icon="play" onClick={onStartDemo} disabled={demoBusy}>
            {demoBusy ? "Preparing…" : "Start Demonstration"}
          </Button>
        </div>
      ) : (
        <div className="demo-roles">
          <div className="segmented" role="group" aria-label="Demonstration identity">
            {ROLES.map((item) => (
              <button
                key={item.role}
                type="button"
                className={`segmented__item ${activeRole === item.role ? "segmented__item--active" : ""}`}
                aria-pressed={activeRole === item.role}
                onClick={() => onSwitchRole(item.role)}
              >
                {item.label}
              </button>
            ))}
          </div>
          <p className="microcopy">
            Active identity: <strong>{ROLES.find((item) => item.role === activeRole)?.label ?? "none"}</strong>
            {" · "}
            {ROLES.find((item) => item.role === activeRole)?.detail ?? "Select an identity to explore its permissions."}
          </p>
          <div className="demo-actions">
            <Button size="small" variant="primary" icon="arrow" onClick={onTour}>
              Guided tour
            </Button>
            <Button
              size="small"
              variant="secondary"
              icon="refresh"
              onClick={() => {
                if (window.confirm("Reset the isolated demonstration database to its curated examples?")) {
                  onResetDemo();
                }
              }}
              disabled={demoBusy || !connected}
            >
              Reset demo data
            </Button>
          </div>
          <details className="demo-details">
            <summary>How demo security works</summary>
            <p className="microcopy">
              Demo tokens are ephemeral and held in memory only. Switching identity exercises the
              same backend role checks as standard mode; an analyst still cannot approve their own
              verification. Reset affects only the isolated demonstration database.
            </p>
          </details>
        </div>
      )}
    </Panel>
  );
}

export function GuidedTour({
  onNavigate,
  onClose,
  demoActive,
}: {
  onNavigate: (page: PageId) => void;
  onClose: () => void;
  demoActive: boolean;
}) {
  const [step, setStep] = useState(0);
  const current = TOUR_STEPS[step];
  return (
    <Panel
      title={`Guided tour · step ${step + 1} of ${TOUR_STEPS.length}`}
      subtitle={demoActive ? "Using the curated demonstration data." : "Start the demonstration to follow along with live data."}
      className="guided-tour"
      action={
        <Button size="small" variant="quiet" icon="close" onClick={onClose}>
          Skip tour
        </Button>
      }
    >
      <div className="guided-tour__body">
        <div>
          <span className="eyebrow">{current.page}</span>
          <h3>{current.title}</h3>
          <p>{current.text}</p>
        </div>
        <div className="guided-tour__actions">
          <Button size="small" variant="quiet" onClick={() => setStep(Math.max(0, step - 1))} disabled={step === 0}>
            Previous
          </Button>
          <Button
            size="small"
            variant="secondary"
            icon="arrow"
            onClick={() => {
              onNavigate(current.page);
            }}
          >
            Open {current.page}
          </Button>
          <Button
            size="small"
            variant="primary"
            onClick={() => {
              if (step + 1 >= TOUR_STEPS.length) onClose();
              else setStep(step + 1);
            }}
          >
            {step + 1 >= TOUR_STEPS.length ? "Finish" : "Next"}
          </Button>
        </div>
        <div className="guided-tour__progress">
          <i style={{ width: `${((step + 1) / TOUR_STEPS.length) * 100}%` }} />
        </div>
      </div>
      <div className="guided-tour__note">
        <Icon name="info" size={14} />
        <span>Backend role enforcement stays active throughout the tour.</span>
      </div>
    </Panel>
  );
}

import {
  Badge,
  Button,
  Icon,
  Notice,
  PageHeading,
  Panel,
  type Tone,
} from "../components";
import { DEMO_QUESTIONS, HISTORICAL_EVIDENCE } from "../evidence";
import type { PageId } from "../types";

const commits = [
  {
    sha: "9b43479",
    title: "Finalise AIRCE interview submission",
    detail: "Preserved original interview-era implementation and measured baseline.",
    tone: "neutral" as Tone,
  },
  {
    sha: "ade44cd",
    title: "Preserve baseline and define standalone release gates",
    detail: "Added the enhancement ledger and the standalone programme.",
    tone: "blue" as Tone,
  },
  {
    sha: "ff65ff0",
    title: "Implement governed evidence extraction and provider settings",
    detail: "R01 source-bound proposals, provider profiles, budgets, cassette controls and reviewer separation.",
    tone: "good" as Tone,
  },
  {
    sha: "e5386bd",
    title: "Qualify AIRCE with live OpenCode evidence extraction",
    detail: "R01B development-only live evidence, recorded failures and offline cassette replay.",
    tone: "warning" as Tone,
  },
];

const corrections = [
  {
    finding: "Catalog and citation drift could be hidden by a matching version label.",
    correction: "Pin the catalog digest, validate citation membership and require the active release for approval.",
    proof: "tests/test_airce.py · snapshot failure, citation membership and replay",
  },
  {
    finding: "Stored result integrity was not checked inside the approval transaction.",
    correction: "Verify the append-only audit chain and row fingerprints transactionally; enforce distinct reviewer subjects.",
    proof: "tests/test_airce.py · tampering, concurrent review and subject separation",
  },
  {
    finding: "Source quotes could be incorrectly attributed or silently repaired.",
    correction: "Prompt 2.1 binds explicit source IDs and exact excerpts; AIRCE rejects invalid or mismatched references.",
    proof: "tests/test_r01b.py · wrong source ID remains invalid",
  },
  {
    finding: "Incomplete model responses could obscure transport failure evidence.",
    correction: "Preserve recognised incomplete-response diagnostics and keep the first contradiction failure alongside its rerun.",
    proof: "evaluation/r01b/opencode-muse/results.json · evaluation/r01b/opencode-muse-contradiction/results.json",
  },
  {
    finding: "A model proposal could be mistaken for an established fact or a human decision.",
    correction: "Analyst acceptance creates a verified revision; a separate reviewer identity is required for approval.",
    proof: "docs/enhancement/R01.md · tests/test_r01.py · offline replay record",
  },
  {
    finding: "The CI secret scan blocked the build on legitimate public evidence.",
    correction: "Kept the evidence and fixed the detector: pinned Gitleaks with precise rules, redacted logs and regression tests.",
    proof: "tests/test_secret_scanner.py · docs/enhancement/SECRET_SCANNER_FIX.md",
  },
];

export function EngineeringPage({ onNavigate }: { onNavigate: (page: PageId) => void }) {
  return (
    <div className="page-stack">
      <PageHeading
        eyebrow="AIRCE · Build record"
        title="Engineering"
        description="Implementation lineage, reviewed corrections and honest delivery qualification."
      />

      <div className="engineering-hero">
        <div>
          <div className="hero-kicker">
            <span className="hero-kicker__line" />
            <span>ENGINEERING EVIDENCE · NO PRODUCTION CLAIM</span>
          </div>
          <h2>Built to keep uncertainty visible.</h2>
          <p>
            AIRCE separates natural-language evidence acquisition, deterministic rules and
            authenticated reviewer action. Current evidence qualifies a bounded engineering
            workflow—not legal accuracy or production readiness.
          </p>
          <div className="engineering-links">
            <a href="/reference/docs/ARCHITECTURE.md" target="_blank" rel="noreferrer">
              Architecture <Icon name="externalLink" size={13} />
            </a>
            <a href="/reference/docs/enhancement/R01.md" target="_blank" rel="noreferrer">
              R01 review packet <Icon name="externalLink" size={13} />
            </a>
            <a href="/reference/docs/enhancement/R01B.md" target="_blank" rel="noreferrer">
              R01B evidence <Icon name="externalLink" size={13} />
            </a>
          </div>
        </div>
        <div className="engineering-hero__aside">
          <Badge tone="good" dot>R01 bounded scope accepted</Badge>
          <Badge tone="warning" dot>Independent legal accuracy unmeasured</Badge>
          <Badge tone="warning" dot>Production qualification pending</Badge>
          <Badge>R05 / R06 not complete</Badge>
        </div>
      </div>

      <div className="engineering-grid">
        <Panel
          title="Implementation lineage"
          subtitle="Existing repository history; AIRCE-R04 changes are uncommitted in this worktree."
          className="commit-timeline-panel"
        >
          <div className="commit-timeline">
            {commits.map((commit, index) => (
              <div className="commit-row" key={commit.sha}>
                <div className="commit-row__rail">
                  <span className={`commit-row__dot commit-row__dot--${commit.tone}`} />
                  {index < commits.length - 1 && <i />}
                </div>
                <div className="commit-row__content">
                  <div className="commit-row__header">
                    <code>{commit.sha}</code>
                    <Badge tone={commit.tone}>{index < 2 ? "Baseline" : index === 2 ? "R01" : "R01B"}</Badge>
                  </div>
                  <strong>{commit.title}</strong>
                  <p>{commit.detail}</p>
                </div>
              </div>
            ))}
          </div>
          <div className="commit-timeline__note">
            <Icon name="info" size={15} />
            <span>
              These references describe historical commits. This demonstration worktree has not
              been staged or committed.
            </span>
          </div>
        </Panel>

        <Panel
          title="Reviewed corrections"
          subtitle="Findings and fixes documented in repository records."
          className="corrections-panel"
        >
          <div className="correction-list">
            {corrections.map((item, index) => (
              <article className="correction-card" key={item.finding}>
                <div className="correction-card__number">{String(index + 1).padStart(2, "0")}</div>
                <div>
                  <span className="correction-card__finding">Finding</span>
                  <p>{item.finding}</p>
                  <span className="correction-card__finding">Correction</span>
                  <p>{item.correction}</p>
                  <small>{item.proof}</small>
                </div>
              </article>
            ))}
          </div>
          <a
            className="panel-link"
            href="/reference/docs/ENGINEERING_REVIEW.md"
            target="_blank"
            rel="noreferrer"
          >
            Open full implementation review <Icon name="externalLink" size={13} />
          </a>
        </Panel>
      </div>

      <div className="engineering-grid">
        <Panel
          title="Test evidence"
          subtitle="Keep historical test counts separate from current R04 checks."
          className="test-evidence-panel"
        >
          <div className="test-evidence-banner">
            <div>
              <span>Branch baseline · e5386bd</span>
              <strong>{HISTORICAL_EVIDENCE.currentBaselinePythonTests.collected} Python tests collected</strong>
              <small>Verified before R04 changes; not the post-change test count.</small>
            </div>
            <Badge tone="blue">Historical baseline</Badge>
          </div>
          <div className="test-evidence-rows">
            <div>
              <span>R01 independent technical recheck</span>
              <strong>63 offline tests passed</strong>
              <small>Historical reviewer record; separate from current suite count.</small>
            </div>
            <div>
              <span>Recorded Muse demonstration</span>
              <strong>Audit verified · deterministic replay matched</strong>
              <small>Scripted role actions, not independent human review.</small>
            </div>
            <div>
              <span>Live production accuracy</span>
              <strong>Not measured</strong>
              <small>No production deployment or independent case adjudication.</small>
            </div>
          </div>
          <div className="test-evidence-links">
            <a href="/reference/docs/enhancement/verification.json" target="_blank" rel="noreferrer">
              Archived verification record <Icon name="externalLink" size={12} />
            </a>
            <a href="/reference/r01b/offline-replay.json" target="_blank" rel="noreferrer">
              Offline replay record <Icon name="externalLink" size={12} />
            </a>
          </div>
        </Panel>

        <Panel
          title="Architecture & delivery qualification"
          subtitle="Current implementation is intentionally a bounded local prototype."
          className="architecture-panel"
        >
          <div className="architecture-flow">
            {[
              ["Dossier", "Narrative + supplied sources"],
              ["Extraction", "Fixture, cassette or configured provider"],
              ["Analyst", "Accept or reject each source-bound proposal"],
              ["Rules", "Versioned deterministic trace"],
              ["Reviewer", "Distinct subject approves or rejects"],
              ["Audit", "SQLite append-only event chain"],
            ].map(([title, detail], index) => (
              <div className="architecture-flow__step" key={title}>
                <span>{String(index + 1).padStart(2, "0")}</span>
                <div>
                  <strong>{title}</strong>
                  <small>{detail}</small>
                </div>
                {index < 5 && <Icon name="arrow" size={14} />}
              </div>
            ))}
          </div>
          <div className="qualification-list">
            <div><Badge tone="good">Implemented</Badge><span>FastAPI · React/TypeScript · SQLite</span></div>
            <div><Badge tone="warning">Not qualified</Badge><span>PostgreSQL parity and migrations</span></div>
            <div><Badge tone="warning">Not qualified</Badge><span>Non-root container and clean-room install</span></div>
            <div><Badge tone="warning">Not qualified</Badge><span>CI, deployment and independent R06 review</span></div>
          </div>
          <Notice tone="warning" title="No historical production experience claimed">
            This branch contains local synthetic workflow and development-only evidence. It does
            not establish production deployment, tenant isolation or independent legal sign-off.
          </Notice>
          <div className="architecture-actions">
            <Button size="small" variant="quiet" icon="arrow" onClick={() => onNavigate("operations")}>
              Operations limits
            </Button>
            <Button size="small" variant="quiet" icon="arrow" onClick={() => onNavigate("security")}>
              Security controls
            </Button>
          </div>
        </Panel>
      </div>

      <Panel
        title="Engineering demonstration index"
        subtitle="Q1–Q9 map to working pages and recorded evidence. This checkout does not contain the supplied transcript wording."
        className="question-index-panel"
      >
        <Notice tone="blue" title="Topic index only">
          The original interview question text is not present in the repository. These entries are
          navigation routes to demonstrable evidence, not reconstructed question wording. Q10 is
          absent and remains unassigned.
        </Notice>
        <div className="question-index-grid">
          {DEMO_QUESTIONS.map((item) => (
            <button
              className="question-index-item"
              key={item.question}
              onClick={() => onNavigate(item.page as PageId)}
            >
              <span className="question-index-item__number">{item.question}</span>
              <div>
                <strong>{item.topic}</strong>
                <small>{item.evidence}</small>
              </div>
              <Icon name="arrow" size={15} />
            </button>
          ))}
          <div className="question-index-item question-index-item--unassigned">
            <span className="question-index-item__number">Q10</span>
            <div>
              <strong>Unassigned</strong>
              <small>No question supplied; no evidence route invented.</small>
            </div>
            <Badge>Unspecified</Badge>
          </div>
        </div>
      </Panel>
    </div>
  );
}

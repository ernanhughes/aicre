import { useEffect, useState } from "react";
import { Badge, Button, EmptyState, Icon, Notice, PageHeading, Panel } from "../components";

const TOPICS: Array<{ slug: string; title: string; group: string }> = [
  { slug: "index", title: "Help home", group: "Getting started" },
  { slug: "quickstart", title: "Quick start", group: "Getting started" },
  { slug: "docker", title: "Docker installation", group: "Getting started" },
  { slug: "five-minute-demo", title: "Five-minute demonstration", group: "Getting started" },
  { slug: "assessment-workflow", title: "Assessment workflow", group: "User guide" },
  { slug: "evidence-submission", title: "Evidence submission", group: "User guide" },
  { slug: "fact-verification", title: "Fact verification", group: "User guide" },
  { slug: "regulatory-classification", title: "Regulatory classification", group: "User guide" },
  { slug: "human-review", title: "Human review", group: "User guide" },
  { slug: "external-projects", title: "External project assessments", group: "User guide" },
  { slug: "model-providers", title: "Model providers", group: "Intelligence and evaluation" },
  { slug: "api-key-configuration", title: "API key configuration", group: "Intelligence and evaluation" },
  { slug: "evaluation-lab", title: "Evaluation laboratory", group: "Intelligence and evaluation" },
  { slug: "evidence-quality", title: "Evidence quality", group: "Intelligence and evaluation" },
  { slug: "cost-explorer", title: "Cost explorer", group: "Intelligence and evaluation" },
  { slug: "architecture", title: "System architecture", group: "Engineering" },
  { slug: "backend-database", title: "Backend and database", group: "Engineering" },
  { slug: "agent-accountability", title: "Coding-agent accountability", group: "Engineering" },
  { slug: "performance", title: "Performance", group: "Engineering" },
  { slug: "failure-recovery", title: "Failure diagnosis and recovery", group: "Engineering" },
  { slug: "authentication-roles", title: "Authentication and roles", group: "Security and deployment" },
  { slug: "security-boundaries", title: "Security boundaries", group: "Security and deployment" },
  { slug: "deployment", title: "Deployment", group: "Security and deployment" },
  { slug: "practical-exercise", title: "Practical exercise", group: "Modulos demonstration" },
  { slug: "capability-index", title: "Engineering capability index", group: "Modulos demonstration" },
  { slug: "measured-results", title: "Measured results", group: "Modulos demonstration" },
  { slug: "limitations", title: "Known limitations", group: "Modulos demonstration" },
];

export function HelpPage() {
  const [slug, setSlug] = useState("index");
  const [content, setContent] = useState<string | null>(null);
  const [error, setError] = useState("");
  const active = TOPICS.find((item) => item.slug === slug) ?? TOPICS[0];

  useEffect(() => {
    let cancelled = false;
    setContent(null);
    setError("");
    fetch(`/reference/docs/help/${slug}.md`, { cache: "no-store" })
      .then((response) => {
        if (!response.ok) throw new Error(`Help topic unavailable (${response.status})`);
        return response.text();
      })
      .then((text) => {
        if (!cancelled) setContent(text);
      })
      .catch(() => {
        if (!cancelled) setError("This help topic could not be loaded from the packaged documentation.");
      });
    return () => {
      cancelled = true;
    };
  }, [slug]);

  const groups = [...new Set(TOPICS.map((item) => item.group))];

  return (
    <div className="page-stack">
      <PageHeading
        eyebrow="AIRCE · Help"
        title="Help"
        description="The packaged product manual. Works offline; rendered as plain text, never executed."
      />
      <div className="help-layout">
        <Panel title="Contents" subtitle="Canonical source: docs/help/" className="help-index-panel">
          {groups.map((group) => (
            <div className="help-group" key={group}>
              <span className="help-group__label">{group}</span>
              {TOPICS.filter((item) => item.group === group).map((item) => (
                <button
                  key={item.slug}
                  className={`help-topic ${item.slug === slug ? "help-topic--active" : ""}`}
                  onClick={() => setSlug(item.slug)}
                >
                  <Icon name="book" size={14} />
                  <span>{item.title}</span>
                </button>
              ))}
            </div>
          ))}
        </Panel>
        <Panel
          title={active.title}
          subtitle={`docs/help/${active.slug}.md`}
          className="help-article-panel"
          action={<Badge>Offline</Badge>}
        >
          {error ? (
            <EmptyState icon="file" title="Topic unavailable" description={error} />
          ) : content === null ? (
            <div className="loading-state">
              <span className="loading-spinner" />
              <strong>Loading packaged documentation…</strong>
            </div>
          ) : (
            <pre className="help-article">{content}</pre>
          )}
          <Notice tone="blue" title="Plain-text rendering">
            Help pages render as text only. Embedded scripts, if any were ever present, would not
            execute — documentation is data here too.
          </Notice>
        </Panel>
      </div>
      <div className="help-footer-actions">
        <Button size="small" variant="quiet" icon="externalLink" onClick={() => window.open("https://github.com/ernanhughes/aicre/tree/main/docs/help", "_blank", "noopener")}>
          Open documentation source on GitHub
        </Button>
      </div>
    </div>
  );
}

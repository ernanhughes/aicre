import { Badge, Icon, Notice, PageHeading, Panel } from "../components";
import { EXTERNAL_PROJECTS } from "../evidence";

export function ExternalProjectsPage() {
  const projectCaseCount = EXTERNAL_PROJECTS.reduce((count, item) => count + item.cases.length, 0);
  const variantCount = EXTERNAL_PROJECTS.reduce(
    (count, item) => count + item.cases.filter((scenario) => scenario.kind === "controlled_variant").length,
    0,
  );
  const originalCount = projectCaseCount - variantCount;

  return (
    <div className="page-stack">
      <PageHeading
        eyebrow="AIRCE · EXT-01 · Read-only evidence preparation"
        title="External Projects"
        description="Pinned public source snapshots and hypothetical deployment cases. No benchmark classifications are inferred here."
      />

      <div className="external-intro">
        <div className="external-intro__mark">
          <Icon name="external" size={20} />
        </div>
        <div className="external-intro__copy">
          <strong>Prepared evidence · awaiting owner review and qualification</strong>
          <p>
            Three selected projects, {originalCount} prepared source scenarios and {variantCount}{" "}
            controlled variants. This view reports preparation status only—not risk, compliance or
            model performance.
          </p>
        </div>
        <div className="external-intro__status">
          <Badge tone="warning">Not frozen</Badge>
          <Badge>0 benchmark runs</Badge>
        </div>
      </div>

      <Notice tone="warning" title="No inferred violations or model results">
        Upstream source inspection is not deployment evidence. Every deployment description here is
        hypothetical; missing public evidence is not an established deficiency. No third-party
        project code was executed and no dossier was sent to a model.
      </Notice>

      <div className="external-project-grid">
        {EXTERNAL_PROJECTS.map((project, index) => {
          const projectOriginals = project.cases.filter(
            (scenario) => scenario.kind !== "controlled_variant",
          );
          const projectVariants = project.cases.filter(
            (scenario) => scenario.kind === "controlled_variant",
          );
          const commitUrl = `${project.repository}/commit/${project.commit}`;
          return (
            <Panel
              key={project.name}
              className="external-project-card"
              title={project.name}
              subtitle={project.reason}
              action={<span className="external-project-card__index">0{index + 1}</span>}
            >
              <div className="external-project-meta">
                <a href={project.repository} target="_blank" rel="noreferrer">
                  <Icon name="externalLink" size={13} />
                  Repository
                </a>
                <a href={commitUrl} target="_blank" rel="noreferrer">
                  <Icon name="file" size={13} />
                  Pinned commit <code>{project.commit.slice(0, 10)}</code>
                </a>
              </div>

              {projectOriginals.length > 0 && (
                <div className="external-case-group">
                  <div className="external-case-group__heading">
                    <span>PUBLIC SNAPSHOT + HYPOTHETICAL DEPLOYMENT</span>
                    <Badge>{projectOriginals.length} prepared</Badge>
                  </div>
                  {projectOriginals.map((scenario) => (
                    <ScenarioRow
                      key={scenario.id}
                      id={scenario.id}
                      title={scenario.title}
                      type="Original evidence scenario"
                      sourcePath={scenario.dossier}
                    />
                  ))}
                </div>
              )}

              {projectVariants.length > 0 && (
                <div className="external-case-group external-case-group--variant">
                  <div className="external-case-group__heading">
                    <span>CONTROLLED SYNTHETIC VARIANTS</span>
                    <Badge tone="blue">{projectVariants.length} prepared</Badge>
                  </div>
                  {projectVariants.map((scenario) => (
                    <ScenarioRow
                      key={scenario.id}
                      id={scenario.id}
                      title={scenario.title}
                      type="Controlled change · not assessed"
                      sourcePath={scenario.dossier}
                    />
                  ))}
                </div>
              )}
              <div className="external-project-card__footer">
                <span>Preparation state</span>
                <strong>Prepared / awaiting qualification</strong>
              </div>
            </Panel>
          );
        })}
      </div>

      <Panel
        title="Qualification gate"
        subtitle="EXT-01 remains separate from R01B and R02."
        className="qualification-gate-panel"
      >
        <div className="qualification-gate-steps">
          {[
            ["01", "Owner reviews pinned references", "Pending"],
            ["02", "References and labels frozen", "Not started"],
            ["03", "Extraction interface qualified", "Not complete"],
            ["04", "Execution authority recorded", "Blocked"],
          ].map(([number, label, status]) => (
            <div className="qualification-gate-step" key={number}>
              <span>{number}</span>
              <div>
                <strong>{label}</strong>
                <small>{status}</small>
              </div>
              <Icon name="clock" size={15} />
            </div>
          ))}
        </div>
        <div className="external-source-boundary">
          <Icon name="lock" size={15} />
          <span>
            Candidate dossiers, controlled variants and reference expectations remain read-only
            inputs until their separate review and freeze gate is satisfied.
          </span>
        </div>
      </Panel>
    </div>
  );
}

function ScenarioRow({
  id,
  title,
  type,
  sourcePath,
}: {
  id: string;
  title: string;
  type: string;
  sourcePath: string;
}) {
  return (
    <div className="external-scenario">
      <div className="external-scenario__icon">
        <Icon name={type.startsWith("Controlled") ? "spark" : "file"} size={15} />
      </div>
      <div className="external-scenario__copy">
        <strong>{title}</strong>
        <small>{id} · {type}</small>
        <code>{sourcePath}</code>
      </div>
      <Badge tone="neutral">Prepared</Badge>
    </div>
  );
}

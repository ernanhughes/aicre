import { useState, type FormEvent } from "react";
import { ApiError, safeErrorMessage } from "../api";
import {
  Badge,
  Button,
  Icon,
  Notice,
  Panel,
} from "../components";
import type { ApiClient } from "../api";
import type { Assessment, Dossier, EvidenceItem } from "../types";

const blankEvidence = (): EvidenceItem => ({ id: "source_1", source: "", text: "" });

function dossierFromAssessment(assessment?: Assessment | null): Dossier {
  if (!assessment) return { model_data_policy: "local_only", evidence: [], uncertainties: [] };
  return {
    ...assessment.dossier,
    model_data_policy: assessment.dossier.model_data_policy ?? "local_only",
    evidence: assessment.dossier.evidence?.map((item) => ({ ...item })) ?? [],
    uncertainties: [...(assessment.dossier.uncertainties ?? [])],
  };
}

export function AssessmentComposer({
  client,
  revision,
  onSaved,
  onCancel,
}: {
  client: ApiClient;
  revision?: Assessment | null;
  onSaved: (assessment: Assessment, name: string) => void;
  onCancel: () => void;
}) {
  const [name, setName] = useState("");
  const [dossier, setDossier] = useState<Dossier>(() => dossierFromAssessment(revision));
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const evidence = dossier.evidence ?? [];

  const setField = <K extends keyof Dossier>(key: K, value: Dossier[K]) => {
    setDossier((current) => ({ ...current, [key]: value }));
  };

  const updateEvidence = (index: number, patch: Partial<EvidenceItem>) => {
    setDossier((current) => {
      const currentEvidence = current.evidence ?? [];
      const nextEvidence =
        index < currentEvidence.length
          ? currentEvidence.map((item, row) => (row === index ? { ...item, ...patch } : item))
          : [...currentEvidence, { ...blankEvidence(), ...patch }];
      return { ...current, evidence: nextEvidence };
    });
  };

  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setError("");

    const enteredEvidence = evidence.filter(
      (item) => item.source.trim() || item.text.trim() || item.id.trim() !== "source_1",
    );
    if (enteredEvidence.some((item) => !item.source.trim() || !item.text.trim())) {
      setError("Each evidence source needs both a source name and excerpt text.");
      return;
    }
    if (enteredEvidence.some((item) => !/^[a-zA-Z0-9_-]{1,60}$/.test(item.id))) {
      setError("Evidence IDs may contain only letters, numbers, underscores and hyphens (max 60).");
      return;
    }
    if (new Set(enteredEvidence.map((item) => item.id)).size !== enteredEvidence.length) {
      setError("Evidence IDs must be unique within a dossier.");
      return;
    }

    const payload: Dossier = {
      ...dossier,
      description: dossier.description?.trim(),
      evidence: enteredEvidence,
      uncertainties: (dossier.uncertainties ?? [])
        .map((item) => item.trim())
        .filter(Boolean),
    };

    setBusy(true);
    try {
      if (revision) {
        const draft = await client.createDraft(revision.use_case_id, payload, revision.id);
        onSaved(draft, `Revision of ${revision.use_case_id}`);
      } else {
        const useCase = await client.createUseCase(name.trim());
        const draft = await client.createDraft(useCase.id, payload);
        onSaved(draft, useCase.name);
      }
    } catch (requestError) {
      if (requestError instanceof ApiError && requestError.status === 422) {
        setError(`The API rejected this dossier: ${requestError.detail}`);
      } else {
        setError(safeErrorMessage(requestError));
      }
    } finally {
      setBusy(false);
    }
  };

  const showExternalWarning = dossier.model_data_policy === "sanitized_external";

  return (
    <Panel
      title={revision ? `Create revision ${revision.revision + 1}` : "New assessment"}
      subtitle={
        revision
          ? `This creates a new immutable dossier revision from assessment ${revision.id}.`
          : "Save the natural-language dossier first. Extraction is a separate, explicitly authorised action."
      }
      className="composer-panel"
      action={
        <button className="icon-button" aria-label="Close assessment form" onClick={onCancel}>
          <Icon name="close" />
        </button>
      }
    >
      <form className="assessment-form" onSubmit={submit}>
        {!revision && (
          <label className="field">
            <span>Use case name <b>*</b></span>
            <input
              value={name}
              onChange={(event) => setName(event.target.value)}
              maxLength={400}
              placeholder="e.g. Candidate ranking workflow"
              required
            />
          </label>
        )}

        <div className="form-section-title">
          <span className="form-section-title__number">01</span>
          <div>
            <strong>Intended use</strong>
            <small>Describe the system in your own words. Unknown facts should remain unknown.</small>
          </div>
        </div>
        <label className="field">
          <span>Natural-language dossier <b>*</b></span>
          <textarea
            rows={5}
            maxLength={12000}
            value={dossier.description ?? ""}
            onChange={(event) => setField("description", event.target.value)}
            placeholder="What does the AI system do, who uses it, and which real-world decision may it influence?"
            required
          />
          <small>{(dossier.description ?? "").length.toLocaleString()} / 12,000 characters</small>
        </label>
        <div className="field-grid field-grid--two">
          <label className="field">
            <span>Intended purpose</span>
            <input
              value={dossier.intended_purpose ?? ""}
              onChange={(event) => setField("intended_purpose", event.target.value)}
              maxLength={400}
              placeholder="Purpose supplied by the deployer"
            />
          </label>
          <label className="field">
            <span>Jurisdiction / territorial context</span>
            <input
              value={dossier.jurisdiction ?? ""}
              onChange={(event) => setField("jurisdiction", event.target.value)}
              maxLength={400}
              placeholder="State what is known; do not infer"
            />
          </label>
          <label className="field">
            <span>Deployment context</span>
            <input
              value={dossier.deployment_context ?? ""}
              onChange={(event) => setField("deployment_context", event.target.value)}
              maxLength={400}
              placeholder="Where and how is the system used?"
            />
          </label>
          <label className="field">
            <span>Deployer role</span>
            <input
              value={dossier.deployer_role ?? ""}
              onChange={(event) => setField("deployer_role", event.target.value)}
              maxLength={400}
              placeholder="Employer, public body, provider…"
            />
          </label>
          <label className="field">
            <span>Affected persons</span>
            <input
              value={dossier.affected_persons ?? ""}
              onChange={(event) => setField("affected_persons", event.target.value)}
              maxLength={400}
              placeholder="People affected by outputs"
            />
          </label>
          <label className="field">
            <span>Decisions influenced</span>
            <input
              value={dossier.decisions_influenced ?? ""}
              onChange={(event) => setField("decisions_influenced", event.target.value)}
              maxLength={400}
              placeholder="Downstream decision and effect"
            />
          </label>
          <label className="field field--span-two">
            <span>Human involvement / oversight</span>
            <input
              value={dossier.human_involvement ?? ""}
              onChange={(event) => setField("human_involvement", event.target.value)}
              maxLength={400}
              placeholder="Describe actual review authority and practice"
            />
          </label>
        </div>

        <div className="form-section-title form-section-title--spaced">
          <span className="form-section-title__number">02</span>
          <div>
            <strong>Source material</strong>
            <small>Use stable IDs and include the exact excerpt to inspect.</small>
          </div>
          <Button
            type="button"
            icon="plus"
            size="small"
            onClick={() =>
              setDossier((current) => ({
                ...current,
                evidence: [
                  ...(current.evidence ?? []),
                  { id: `source_${(current.evidence?.length ?? 0) + 1}`, source: "", text: "" },
                ],
              }))
            }
          >
            Add source
          </Button>
        </div>
        {(evidence.length ? evidence : [blankEvidence()]).map((item, index) => (
          <div className="evidence-input-card" key={`evidence-${index}`}>
            <div className="evidence-input-card__heading">
              <span>Source {String(index + 1).padStart(2, "0")}</span>
              {evidence.length > 0 && (
                <button
                  type="button"
                  className="text-button text-button--danger text-button--small"
                  onClick={() =>
                    setDossier((current) => ({
                      ...current,
                      evidence: (current.evidence ?? []).filter((_, row) => row !== index),
                    }))
                  }
                >
                  Remove
                </button>
              )}
            </div>
            <div className="field-grid field-grid--two">
              <label className="field">
                <span>Evidence ID</span>
                <input
                  value={item.id}
                  onChange={(event) => updateEvidence(index, { id: event.target.value })}
                  maxLength={60}
                  pattern="[-A-Za-z0-9_]{1,60}"
                  placeholder="source_1"
                />
              </label>
              <label className="field">
                <span>Source label</span>
                <input
                  value={item.source}
                  onChange={(event) => updateEvidence(index, { source: event.target.value })}
                  maxLength={400}
                  placeholder="Policy memo, product documentation…"
                />
              </label>
              <label className="field field--span-two">
                <span>Evidence text / excerpt</span>
                <textarea
                  rows={3}
                  maxLength={12000}
                  value={item.text}
                  onChange={(event) => updateEvidence(index, { text: event.target.value })}
                  placeholder="Paste the evidence text to be stored with this dossier revision."
                />
              </label>
            </div>
          </div>
        ))}

        <label className="field">
          <span>Reported uncertainties <small>(one per line)</small></span>
          <textarea
            rows={3}
            maxLength={4800}
            value={(dossier.uncertainties ?? []).join("\n")}
            onChange={(event) => setField("uncertainties", event.target.value.split("\n"))}
            placeholder={"Unknown deployment location\nHuman override practice not documented"}
          />
        </label>

        <div className="form-section-title form-section-title--spaced">
          <span className="form-section-title__number">03</span>
          <div>
            <strong>Data handling boundary</strong>
            <small>Provider mode is server-selected. The browser does not call model endpoints.</small>
          </div>
        </div>
        <label className="field">
          <span>Data policy</span>
          <select
            value={dossier.model_data_policy ?? "local_only"}
            onChange={(event) =>
              setField("model_data_policy", event.target.value as Dossier["model_data_policy"])
            }
          >
            <option value="local_only">Local-only / no external disclosure by default</option>
            <option value="sanitized_external">Sanitized external data — use only after review</option>
          </select>
        </label>
        {showExternalWarning && (
          <Notice tone="warning" title="External disclosure selected">
            This declaration is not a disclosure approval. Review the dossier, provider terms and
            destination before any run; the server must independently permit external execution.
          </Notice>
        )}

        {error && <div className="form-error" role="alert">{error}</div>}
        <div className="composer-actions">
          <span className="microcopy">
            Saving creates an immutable DRAFT. No extraction starts from this form.
          </span>
          <div>
            <Button type="button" variant="quiet" onClick={onCancel} disabled={busy}>
              Cancel
            </Button>
            <Button type="submit" variant="primary" icon="check" disabled={busy}>
              {busy ? "Saving…" : revision ? "Save new revision" : "Save draft"}
            </Button>
          </div>
        </div>
      </form>
    </Panel>
  );
}

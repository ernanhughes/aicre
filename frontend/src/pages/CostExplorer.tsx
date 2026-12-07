import { useMemo, useState } from "react";
import {
  Badge,
  Button,
  Icon,
  MetricCard,
  Notice,
  PageHeading,
  Panel,
  ValuePair,
  formatMoney,
  formatNumber,
} from "../components";
import { R01B_HISTORICAL_COST, R02_EVIDENCE } from "../evidence";

const r02PreContingencyUsd = 3.88440486;

export function CostExplorerPage() {
  const [plannedRequests, setPlannedRequests] = useState(String(R02_EVIDENCE.estimatedRequests));
  const [averageValue, setAverageValue] = useState(
    (r02PreContingencyUsd / R02_EVIDENCE.estimatedRequests).toFixed(10),
  );
  const [contingency, setContingency] = useState("25");
  const [cap, setCap] = useState(String(R02_EVIDENCE.authorizedLimitUsd));

  const planner = useMemo(() => {
    const requests = Number(plannedRequests);
    const average = Number(averageValue);
    const margin = Number(contingency);
    const authorized = Number(cap);
    if (
      !Number.isFinite(requests) ||
      !Number.isFinite(average) ||
      !Number.isFinite(margin) ||
      !Number.isFinite(authorized) ||
      requests < 0 ||
      average < 0 ||
      margin < 0 ||
      authorized < 0
    ) {
      return null;
    }
    const base = requests * average;
    const estimate = base * (1 + margin / 100);
    return {
      requests,
      base,
      estimate,
      cap: authorized,
      headroom: authorized - estimate,
    };
  }, [plannedRequests, averageValue, contingency, cap]);

  const inputTokensTotal = 6671 + 1106;
  const outputTokensTotal = 19859 + 3794;
  const capUsagePercent =
    (R01B_HISTORICAL_COST.totalCalculatedTokenValueUsd / R01B_HISTORICAL_COST.localCapUsd) * 100;

  return (
    <div className="page-stack">
      <PageHeading
        eyebrow="AIRCE · Usage evidence"
        title="Cost Explorer"
        description="Separate calculated token value, proposed budget exposure, provider billing and verified invoices."
      />

      <div className="cost-hero">
        <div className="cost-hero__copy">
          <div className="hero-kicker">
            <span className="hero-kicker__line" />
            <span>R01B · RECORDED TOKEN USAGE</span>
          </div>
          <h2>{formatMoney(R01B_HISTORICAL_COST.totalCalculatedTokenValueUsd, 7)}</h2>
          <p>Calculated token value across seven metered provider requests.</p>
          <div className="cost-hero__tags">
            <Badge tone="blue">Token tariff calculation</Badge>
            <Badge tone="warning">Invoice not verified</Badge>
          </div>
        </div>
        <div className="cost-hero__chart" aria-label="Calculated token value compared with the local cap">
          <div className="cost-meter-heading">
            <span>Calculated value vs. local cap</span>
            <strong>{capUsagePercent.toFixed(2)}%</strong>
          </div>
          <div className="cost-meter">
            <span style={{ width: `${Math.max(capUsagePercent, 0.7)}%` }} />
          </div>
          <div className="cost-meter-foot">
            <span>{formatMoney(R01B_HISTORICAL_COST.totalCalculatedTokenValueUsd, 7)} calculated token value</span>
            <span>{formatMoney(R01B_HISTORICAL_COST.localCapUsd, 2)} local cap</span>
          </div>
          <small>
            This comparison is not provider-reported spending or invoice reconciliation.
          </small>
        </div>
      </div>

      <div className="metric-grid metric-grid--four">
        <MetricCard
          label="Initial Muse requests"
          value={String(R01B_HISTORICAL_COST.initialRequests)}
          detail="Six development-only dossiers"
          icon="play"
          tone="blue"
        />
        <MetricCard
          label="Input tokens"
          value={formatNumber(inputTokensTotal)}
          detail="6,671 initial + 1,106 contradiction rerun"
          icon="file"
        />
        <MetricCard
          label="Output tokens"
          value={formatNumber(outputTokensTotal)}
          detail="19,859 initial + 3,794 contradiction rerun"
          icon="file"
        />
        <MetricCard
          label="Local run cap"
          value={formatMoney(R01B_HISTORICAL_COST.localCapUsd, 2)}
          detail="R01B local budget limit · not amount spent"
          icon="lock"
          tone="warning"
        />
      </div>

      <div className="cost-grid">
        <Panel
          title="R01B usage ledger"
          subtitle="Recorded token usage and tariff calculations, not a provider invoice."
          className="usage-ledger-panel"
        >
          <div className="usage-table-wrap">
            <table className="usage-table">
              <thead>
                <tr>
                  <th>Run</th>
                  <th>Requests</th>
                  <th>Input</th>
                  <th>Output</th>
                  <th>Calculated token value</th>
                  <th>Billing evidence</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td>
                    <strong>Initial Muse run</strong>
                    <small>Six authored development cases</small>
                  </td>
                  <td>{R01B_HISTORICAL_COST.initialRequests}</td>
                  <td>{formatNumber(R01B_HISTORICAL_COST.initialInputTokens)}</td>
                  <td>{formatNumber(R01B_HISTORICAL_COST.initialOutputTokens)}</td>
                  <td>{formatMoney(R01B_HISTORICAL_COST.initialCalculatedTokenValueUsd, 7)}</td>
                  <td><Badge tone="blue">Calculated</Badge></td>
                </tr>
                <tr>
                  <td>
                    <strong>Contradiction rerun</strong>
                    <small>Separate 6,500-token response</small>
                  </td>
                  <td>{R01B_HISTORICAL_COST.contradictionRerunRequests}</td>
                  <td>1,106</td>
                  <td>3,794</td>
                  <td>{formatMoney(R01B_HISTORICAL_COST.rerunCalculatedTokenValueUsd, 7)}</td>
                  <td><Badge tone="blue">Calculated</Badge></td>
                </tr>
                <tr className="usage-table__total">
                  <td>
                    <strong>Seven requests total</strong>
                    <small>Initial run plus preserved rerun</small>
                  </td>
                  <td>{R01B_HISTORICAL_COST.totalRequests}</td>
                  <td>{formatNumber(inputTokensTotal)}</td>
                  <td>{formatNumber(outputTokensTotal)}</td>
                  <td>{formatMoney(R01B_HISTORICAL_COST.totalCalculatedTokenValueUsd, 7)}</td>
                  <td><Badge tone="warning">Invoice absent</Badge></td>
                </tr>
              </tbody>
            </table>
          </div>
          <div className="billing-separation">
            <ValuePair
              label="Calculated token value"
              value={formatMoney(R01B_HISTORICAL_COST.totalCalculatedTokenValueUsd, 7)}
            />
            <ValuePair label="Conservative budget value" value="Not recorded for R01B" />
            <ValuePair
              label="Provider-reported charge"
              value={R01B_HISTORICAL_COST.providerReportedChargeUsd == null ? "Not observed" : formatMoney(R01B_HISTORICAL_COST.providerReportedChargeUsd)}
            />
            <ValuePair label="Subscription allowance" value="Not verified" />
            <ValuePair
              label="Invoice-verified cost"
              value={R01B_HISTORICAL_COST.invoiceVerifiedUsd == null ? "Not verified" : formatMoney(R01B_HISTORICAL_COST.invoiceVerifiedUsd)}
            />
          </div>
          <p className="table-footnote">
            The R01B report identifies subscription usage value and states that provider billing was
            not observed. These numbers must not be presented as invoice spending.
          </p>
        </Panel>

        <Panel
          title="R02 proposal-only estimate"
          subtitle="Held-out-only upper-bound planning; development inference is excluded."
          className="r02-estimate-panel"
        >
          <div className="estimate-amount">
            <span>Conservative estimate with contingency</span>
            <strong>{formatMoney(R02_EVIDENCE.conservativeEstimateUsd, 2)}</strong>
            <div className="estimate-amount__vs">
              <span>Authorized limit</span>
              <strong>{formatMoney(R02_EVIDENCE.authorizedLimitUsd, 2)}</strong>
              <span>·</span>
              <span>{formatMoney(R02_EVIDENCE.authorizedLimitUsd - R02_EVIDENCE.conservativeEstimateUsd, 2)} headroom</span>
            </div>
          </div>
          <div className="estimate-facts">
            <ValuePair label="Proposed extraction requests" value={formatNumber(R02_EVIDENCE.estimatedRequests)} />
            <ValuePair label="Scope" value="36 held-out × 3 repeats × 2 models" />
            <ValuePair label="Development runs" value="Excluded" />
            <ValuePair label="Execution state" value="Blocked · not run" />
          </div>
          <Notice tone="warning" title="Proposal only — no R02 execution">
            This conservative estimate is a budget proposal, not measured token cost, an invoice or
            proof of provider entitlement. The R02 owner gate remains untouched.
          </Notice>
        </Panel>
      </div>

      <Panel
        title="Budget planner · arithmetic only"
        subtitle="Change assumptions to compare a proposed exposure with a cap. This control cannot launch inference."
        className="budget-planner"
        action={<Badge tone="good">No provider action</Badge>}
      >
        <div className="planner-layout">
          <div className="planner-inputs">
            <label className="field">
              <span>Planned provider requests</span>
              <input
                type="number"
                min="0"
                step="1"
                value={plannedRequests}
                onChange={(event) => setPlannedRequests(event.target.value)}
              />
            </label>
            <label className="field">
              <span>Average pre-contingency token value / request (USD)</span>
              <input
                type="number"
                min="0"
                step="0.000000001"
                value={averageValue}
                onChange={(event) => setAverageValue(event.target.value)}
              />
            </label>
            <label className="field">
              <span>Contingency (%)</span>
              <input
                type="number"
                min="0"
                max="100"
                step="1"
                value={contingency}
                onChange={(event) => setContingency(event.target.value)}
              />
            </label>
            <label className="field">
              <span>Authorization cap (USD)</span>
              <input
                type="number"
                min="0"
                step="0.01"
                value={cap}
                onChange={(event) => setCap(event.target.value)}
              />
            </label>
          </div>
          <div className="planner-result">
            <span className="planner-result__label">Calculated planning estimate</span>
            <strong>{planner ? formatMoney(planner.estimate, 4) : "Invalid inputs"}</strong>
            <div className="planner-result__row">
              <span>Base token-value estimate</span>
              <b>{planner ? formatMoney(planner.base, 4) : "—"}</b>
            </div>
            <div className="planner-result__row">
              <span>Cap headroom</span>
              <b className={planner && planner.headroom < 0 ? "text-danger" : "text-good"}>
                {planner ? formatMoney(planner.headroom, 4) : "—"}
              </b>
            </div>
            <p>
              {planner
                ? `${formatNumber(planner.requests)} planned requests · ${contingency}% contingency`
                : "Enter non-negative numeric assumptions."}
            </p>
            <div className="planner-safe-note">
              <Icon name="lock" size={14} />
              Local calculation only. No API request, model call, reservation or persisted change.
            </div>
          </div>
        </div>
      </Panel>
    </div>
  );
}

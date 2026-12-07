import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import App from "./App";
import { EXTERNAL_PROJECTS, HISTORICAL_EVIDENCE, R01B_CASES, R02_EVIDENCE } from "./evidence";

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

describe("AIRCE standalone workbench", () => {
  it("starts without authenticated requests and marks live inventory unavailable", () => {
    const fetch = vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response("not found", { status: 404 }),
    );
    render(<App />);

    expect(screen.getByRole("heading", { name: "Overview" })).toBeTruthy();
    expect(screen.getByText("Live counts unavailable")).toBeTruthy();
    expect(screen.getByText("Unavailable · connect to query")).toBeTruthy();
    const authed = fetch.mock.calls.filter(([, options]) =>
      (options?.headers as Record<string, string> | undefined)?.Authorization,
    );
    expect(authed).toHaveLength(0);
  });

  it("keeps all external scenarios prepared and avoids inferred violation claims", () => {
    render(<App />);
    fireEvent.click(screen.getByRole("button", { name: "External Projects" }));

    expect(EXTERNAL_PROJECTS).toHaveLength(3);
    expect(EXTERNAL_PROJECTS.reduce((total, project) => total + project.cases.length, 0)).toBe(10);
    expect(EXTERNAL_PROJECTS.reduce(
      (total, project) =>
        total + project.cases.filter((item) => item.kind === "controlled_variant").length,
      0,
    )).toBe(6);
    expect(screen.getByText("No inferred violations or model results")).toBeTruthy();
    expect(screen.getByText(/6 controlled variants/)).toBeTruthy();
    expect(screen.getAllByText("Prepared / awaiting qualification").length).toBe(3);
  });

  it("shows blocked R02 status and the historical rule and R01B evidence", () => {
    render(<App />);
    fireEvent.click(screen.getByRole("button", { name: "Evaluation Lab" }));

    expect(screen.getByText(/R02 is blocked · no measured cases/)).toBeTruthy();
    expect(screen.getByText("28/28")).toBeTruthy();
    expect(screen.getByText("21/24")).toBeTruthy();
    expect(R02_EVIDENCE.status).toBe("blocked");
    expect(R02_EVIDENCE.frozen).toBe(false);
    expect(R02_EVIDENCE.caseRuns).toBe(0);
    expect(HISTORICAL_EVIDENCE.independentLegalAccuracy).toBeNull();
    expect(R01B_CASES).toHaveLength(7);
  });

  it("plays the recorded workflow offline and labels scripted actions honestly", () => {
    const fetch = vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response("not found", { status: 404 }),
    );
    render(<App />);
    fireEvent.click(screen.getByRole("button", { name: "Assessments" }));

    expect(screen.getByText("Recorded cassette workflow · read-only playback")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: /Analyst verification/ }));
    expect(screen.getByText("Recorded analyst actions were scripted")).toBeTruthy();
    expect(screen.getByText("Not human review")).toBeTruthy();
    const authed = fetch.mock.calls.filter(([, options]) =>
      (options?.headers as Record<string, string> | undefined)?.Authorization,
    );
    expect(authed).toHaveLength(0);
  });

  it("shows the recorded cost totals without presenting them as invoice spend", () => {
    render(<App />);
    fireEvent.click(screen.getByRole("button", { name: "Cost Explorer" }));

    expect(screen.getAllByText("$0.0055083").length).toBeGreaterThan(0);
    expect(screen.getByText("Invoice not verified")).toBeTruthy();
    expect(screen.getAllByText("$4.86").length).toBeGreaterThan(0);
    expect(screen.getByText("Proposal only — no R02 execution")).toBeTruthy();
  });

  it("opens offline help rendered as plain text", async () => {
    const fetch = vi.spyOn(globalThis, "fetch").mockResolvedValue(new Response("# Help home", { status: 200 }));
    render(<App />);
    fireEvent.click(screen.getByRole("button", { name: "Help" }));
    expect(await screen.findByText("Help home", { selector: "h2" })).toBeTruthy();
    expect(fetch).toHaveBeenCalledWith(expect.stringContaining("/reference/docs/help/index.md"), expect.anything());
  });

  it("leaves Q10 unassigned in the engineering index", () => {
    render(<App />);
    fireEvent.click(screen.getByRole("button", { name: "Engineering" }));

    expect(screen.getByText("Q10")).toBeTruthy();
    expect(screen.getByText("Unassigned")).toBeTruthy();
    expect(screen.getByText("Topic index only")).toBeTruthy();
  });
});

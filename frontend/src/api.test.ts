import { afterEach, describe, expect, it, vi } from "vitest";
import { createApiClient, secureApiBase } from "./api";

afterEach(() => vi.restoreAllMocks());

describe("API client boundaries", () => {
  it("sends transient bearer credentials only to the configured API request", async () => {
    const setItem = vi.fn();
    Object.defineProperty(window, "localStorage", {
      configurable: true,
      value: { getItem: vi.fn(), setItem },
    });
    const fetch = vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response("[]", { status: 200, headers: { "Content-Type": "application/json" } }),
    );
    const token = "test-token-never-persisted";
    const client = createApiClient({
      apiBase: "http://127.0.0.1:8000",
      token,
      role: "editor",
    });

    await client.getUseCases();

    expect(fetch).toHaveBeenCalledTimes(1);
    expect(fetch.mock.calls[0][0]).toBe("http://127.0.0.1:8000/use-cases");
    const options = fetch.mock.calls[0][1] as RequestInit;
    expect(options.credentials).toBe("omit");
    expect((options.headers as Record<string, string>).Authorization).toBe(`Bearer ${token}`);
    expect(setItem).not.toHaveBeenCalled();
  });

  it("permits loopback HTTP and rejects non-TLS remote API URLs", () => {
    expect(secureApiBase("http://127.0.0.1:8000")).toBe("http://127.0.0.1:8000");
    expect(secureApiBase("http://localhost:8000")).toBe("http://localhost:8000");
    expect(secureApiBase("http://api.example.org")).toBeNull();
    expect(secureApiBase("https://api.example.org/v1")).toBe("https://api.example.org");
  });

  it("treats demo status as unavailable outside demo mode", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(new Response("no demo", { status: 404 }));
    const { fetchDemoStatus } = await import("./api");
    expect(await fetchDemoStatus("http://127.0.0.1:8000")).toBeNull();
  });
});

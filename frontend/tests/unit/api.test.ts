import { afterEach, describe, expect, it, vi } from "vitest";

import { api, ApiError } from "@/lib/api";

afterEach(() => vi.unstubAllGlobals());

const respond = (status: number, body?: unknown) =>
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response(body === undefined ? null : JSON.stringify(body), { status })));

describe("api client", () => {
  it("returns JSON and sends the request body", async () => {
    const fetchMock = vi.fn().mockResolvedValue(new Response(JSON.stringify({ id: "a1" }), { status: 200 }));
    vi.stubGlobal("fetch", fetchMock);
    await expect(api.analyze({ profile: { property_type: "house", input_mode: "monthly_kwh", monthly_kwh: 300 } })).resolves.toEqual({ id: "a1" });
    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe("http://localhost:8000/api/v1/analysis");
    expect(init.method).toBe("POST");
    expect(new Headers(init.headers).get("Content-Type")).toBe("application/json");
  });

  it("handles 204 responses", async () => {
    respond(204);
    await expect(api.deleteAnalysis("a1")).resolves.toBeUndefined();
  });

  it("turns validation errors into readable messages", async () => {
    respond(422, { detail: [{ loc: ["body", "profile", "monthly_kwh"], msg: "Value error, must be positive" }, { msg: "bad" }] });
    await expect(api.analyze({} as never)).rejects.toMatchObject({ status: 422, message: "profile.monthly_kwh: must be positive; bad" });
  });

  it("uses string details and a generic fallback", async () => {
    respond(404, { detail: "Analysis not found" });
    await expect(api.getAnalysis("x")).rejects.toMatchObject({ message: "Analysis not found" });
    respond(500, {});
    await expect(api.listAnalyses()).rejects.toMatchObject({ message: "Something went wrong" });
  });

  it("reports network failures", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("Failed to fetch")));
    const error = await api.health().catch((e) => e);
    expect(error).toBeInstanceOf(ApiError);
    expect(error.status).toBe(0);
  });

  it("encodes ids in paths", async () => {
    const fetchMock = vi.fn().mockResolvedValue(new Response(JSON.stringify({ share_token: "t" }), { status: 200 }));
    vi.stubGlobal("fetch", fetchMock);
    await api.share("a/b");
    expect(fetchMock.mock.calls[0][0]).toBe("http://localhost:8000/api/v1/analyses/a%2Fb/share");
  });
});

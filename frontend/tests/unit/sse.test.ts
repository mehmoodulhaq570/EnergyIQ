import { afterEach, describe, expect, it, vi } from "vitest";

import { parseSse, streamAdvisor, type StreamEvent } from "@/lib/api";

const block = (data: object) => `data: ${JSON.stringify(data)}\n\n`;

describe("parseSse", () => {
  it("returns complete events and keeps the partial rest", () => {
    const text = block({ event: "meta", provider: "gemini" }) + block({ event: "token", text: "Hi " }) + 'data: {"event":"tok';
    const { events, rest } = parseSse(text);
    expect(events).toEqual([
      { event: "meta", provider: "gemini" },
      { event: "token", text: "Hi " },
    ]);
    expect(rest).toBe('data: {"event":"tok');
  });

  it("skips comments and malformed blocks", () => {
    const { events } = parseSse(": keep-alive\n\ndata: not json\n\n" + block({ event: "token", text: "x" }));
    expect(events).toEqual([{ event: "token", text: "x" }]);
  });
});

describe("streamAdvisor", () => {
  afterEach(() => vi.unstubAllGlobals());

  it("delivers events split across network chunks", async () => {
    const payload = block({ event: "meta", provider: "fallback" }) + block({ event: "token", text: "Hello" }) + block({ event: "done", replace: false, answer: "Hello", provider: "fallback", grounded: true, grounded_fields: [], tools_used: [], notes: [] });
    const bytes = new TextEncoder().encode(payload);
    const stream = new ReadableStream({
      start(controller) {
        controller.enqueue(bytes.slice(0, 17));
        controller.enqueue(bytes.slice(17, 60));
        controller.enqueue(bytes.slice(60));
        controller.close();
      },
    });
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response(stream, { status: 200 })));
    const seen: StreamEvent[] = [];
    await streamAdvisor({ question: "hi", context: {} as never }, (e) => seen.push(e));
    expect(seen.map((e) => e.event)).toEqual(["meta", "token", "done"]);
  });

  it("throws the server's message on errors", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response(JSON.stringify({ detail: "Too many requests" }), { status: 429 })));
    await expect(streamAdvisor({ question: "hi", context: {} as never }, () => {})).rejects.toMatchObject({ status: 429, message: "Too many requests" });
  });
});

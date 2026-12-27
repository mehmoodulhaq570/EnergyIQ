import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";

import { AdvisorChat, providerName } from "@/components/advisor/chat";

import analysisJson from "../fixtures/analysis.json";
import { renderWithProviders } from "../render";

const sse = (events: object[]) => events.map((e) => `data: ${JSON.stringify(e)}\n\n`).join("");

describe("AdvisorChat", () => {
  afterEach(() => vi.unstubAllGlobals());

  it("names providers for people", () => {
    expect(providerName("fallback", "Built-in")).toBe("Built-in");
    expect(providerName("gemini", "Built-in")).toBe("Gemini");
    expect(providerName("qwen", "Built-in")).toBe("Qwen");
    expect(providerName("other", "Built-in")).toBe("other");
  });

  it("asks for a report first", () => {
    renderWithProviders(<AdvisorChat />);
    expect(screen.getByText(/Run an analysis first/)).toBeInTheDocument();
  });

  it("streams an answer and marks replaced answers", async () => {
    localStorage.setItem("energyiq:latest-analysis", JSON.stringify(analysisJson));
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(
        sse([
          { event: "meta", provider: "gemini" },
          { event: "token", text: "Your bill is Rs. 99" },
          { event: "done", replace: true, answer: "Checked answer.", provider: "fallback", grounded: false, grounded_fields: [], tools_used: ["simulate_solar_system"], notes: [], session_id: "s1" },
        ]),
        { status: 200 },
      ),
    );
    vi.stubGlobal("fetch", fetchMock);
    renderWithProviders(<AdvisorChat />);
    await userEvent.type(screen.getByLabelText("Ask a question…"), "Why this size?");
    await userEvent.click(screen.getByRole("button", { name: "Send" }));
    await waitFor(() => expect(screen.getByText("Checked answer.")).toBeInTheDocument());
    expect(screen.getByText(/answer was replaced/)).toBeInTheDocument();
    expect(screen.getByText("Answered by EnergyIQ's built-in advisor")).toBeInTheDocument();
    expect(screen.getByText("Re-ran EnergyIQ's calculations")).toBeInTheDocument();
    const body = JSON.parse(fetchMock.mock.calls[0][1].body);
    expect(body.question).toBe("Why this size?");
    expect(body.language).toBe("en");
  });
});

import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { Wizard } from "@/components/wizard/wizard";

import analysisJson from "../fixtures/analysis.json";
import { renderWithProviders } from "../render";

const catalog: Record<string, unknown> = {
  "/api/v1/locations": [{ city: "Lahore", province: "Punjab", latitude: 31.5, longitude: 74.3, disco: "LESCO", climate_zone: "composite" }],
  "/api/v1/appliances": [
    { key: "fan", name: "Ceiling fan", category: "cooling", default_power_w: 75, typical_hours_per_day: 12, duty_cycle: 1, season_profile: "summer", daytime_share: 0.5, used_in: "both" },
  ],
  "/api/v1/discos": [{ code: "LESCO", name: "Lahore Electric Supply Company", fpa_pkr_per_kwh: 0 }],
};

describe("Wizard", () => {
  let fetchMock: ReturnType<typeof vi.fn>;
  beforeEach(() => {
    fetchMock = vi.fn(async (url: string, init?: RequestInit) => {
      const path = new URL(url).pathname;
      if (init?.method === "POST") return new Response(JSON.stringify(analysisJson), { status: 200 });
      return new Response(JSON.stringify(catalog[path] ?? []), { status: 200 });
    });
    vi.stubGlobal("fetch", fetchMock);
  });
  afterEach(() => vi.unstubAllGlobals());

  it("blocks an empty usage step, then submits the request", async () => {
    const user = userEvent.setup();
    renderWithProviders(<Wizard />);
    await waitFor(() => expect(screen.getByRole("option", { name: /Lahore Electric/ })).toBeInTheDocument());
    await user.click(screen.getByRole("button", { name: "Next" }));
    await user.click(screen.getByRole("button", { name: "Next" }));
    await user.click(screen.getByRole("button", { name: "Next" }));
    expect(screen.getByRole("alert")).toHaveTextContent("Enter your bill amount.");

    await user.click(screen.getByRole("radio", { name: "Appliances" }));
    await user.click(screen.getByRole("button", { name: /Ceiling fan/ }));
    expect(screen.getByText("1 appliances added")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Next" }));
    await user.click(screen.getByRole("button", { name: "Run analysis" }));

    await waitFor(() => expect(fetchMock.mock.calls.some(([, i]) => i?.method === "POST")).toBe(true));
    const [, init] = fetchMock.mock.calls.find(([, i]) => i?.method === "POST")!;
    const body = JSON.parse(init.body);
    expect(body.profile.input_mode).toBe("appliances");
    expect(body.profile.appliances).toEqual([{ appliance_key: "fan", quantity: 1, hours_per_day: 12, power_w: null }]);
    expect(localStorage.getItem("energyiq:latest-analysis")).toContain("recommendation");
  });
});

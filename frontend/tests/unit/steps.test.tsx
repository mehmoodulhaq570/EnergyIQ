import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { useEffect, useState } from "react";
import { describe, expect, it } from "vitest";

import { LocationStep, PropertyStep, SolarStep, UsageStep } from "@/components/wizard/steps";
import { initialState, toRequest, type WizardState } from "@/lib/wizard";

import { renderWithProviders } from "../render";

let latest: WizardState = initialState;

function Harness({ step, start = initialState }: { step: "location" | "property" | "usage" | "solar"; start?: WizardState }) {
  const [state, setState] = useState(start);
  useEffect(() => {
    latest = state;
  }, [state]);
  const props = { state, update: (p: Partial<WizardState>) => setState((s) => ({ ...s, ...p })), error: null };
  if (step === "location")
    return (
      <LocationStep
        {...props}
        discos={[{ code: "MEPCO", name: "Multan", fpa_pkr_per_kwh: 0 }]}
        locations={[{ city: "Lahore", province: "Punjab", latitude: 31.5, longitude: 74.3, disco: "LESCO", climate_zone: "composite" }]}
      />
    );
  if (step === "property") return <PropertyStep {...props} />;
  if (step === "usage") return <UsageStep {...props} appliances={[]} />;
  return <SolarStep {...props} />;
}

describe("wizard steps", () => {
  it("switches to coordinates and picks a company", async () => {
    const user = userEvent.setup();
    renderWithProviders(<Harness step="location" />);
    expect(screen.getByRole("option", { name: "Automatic (LESCO)" })).toBeInTheDocument();
    await user.click(screen.getByRole("checkbox"));
    await user.type(screen.getByLabelText("Latitude"), "30.2");
    await user.type(screen.getByLabelText("Longitude"), "71.5");
    await user.selectOptions(screen.getByLabelText("Electricity company"), "MEPCO");
    expect(latest).toMatchObject({ useCoords: true, lat: 30.2, lon: 71.5, disco: "MEPCO" });
  });

  it("hides protected status for businesses", async () => {
    const user = userEvent.setup();
    renderWithProviders(<Harness step="property" />);
    await user.click(screen.getByRole("radio", { name: "Yes, protected" }));
    await user.click(screen.getByRole("radio", { name: "Three phase" }));
    expect(latest).toMatchObject({ protectedChoice: "yes", phase: "three" });
    await user.click(screen.getByRole("radio", { name: "Small business" }));
    expect(screen.queryByText("Protected status")).not.toBeInTheDocument();
  });

  it("collects monthly readings", async () => {
    const user = userEvent.setup();
    renderWithProviders(<Harness start={{ ...initialState, mode: "history" }} step="usage" />);
    await user.type(screen.getByLabelText("Jan"), "450");
    await user.type(screen.getByLabelText("Jul"), "700");
    expect(toRequest(latest).profile.history).toEqual([
      { month: 1, kwh: 450 },
      { month: 7, kwh: 700 },
    ]);
  });

  it("sets financing and advanced options", async () => {
    const user = userEvent.setup();
    renderWithProviders(<Harness step="solar" />);
    await user.click(screen.getByRole("radio", { name: "Fastest payback" }));
    await user.click(screen.getByRole("checkbox", { name: "I'll pay with a bank loan" }));
    await user.clear(screen.getByLabelText("Loan years"));
    await user.type(screen.getByLabelText("Loan years"), "3");
    await user.click(screen.getByRole("button", { name: "More options" }));
    await user.type(screen.getByLabelText("Usable roof area (m²)"), "40");
    const solar = toRequest(latest).solar!;
    expect(solar).toMatchObject({ goal: "fastest_payback", roof_area_m2: 40 });
    expect(solar.financing).toMatchObject({ tenure_years: 3 });
  });
});

import { describe, expect, it } from "vitest";

import { scenarios } from "@/lib/scenarios";
import { fromRequest, initialState, toRequest, validateStep } from "@/lib/wizard";

describe("wizard", () => {
  it("validates each step", () => {
    expect(validateStep(0, initialState)).toBeNull();
    expect(validateStep(0, { ...initialState, useCoords: true })).toBe("city");
    expect(validateStep(2, initialState)).toBe("bill");
    expect(validateStep(2, { ...initialState, bill: 9000 })).toBeNull();
    expect(validateStep(2, { ...initialState, mode: "monthly_kwh" })).toBe("kwh");
    expect(validateStep(2, { ...initialState, mode: "history" })).toBe("history");
    expect(validateStep(2, { ...initialState, mode: "appliances" })).toBe("appliances");
  });

  it("builds a bill request", () => {
    const req = toRequest({ ...initialState, bill: 15000, referenceMonth: 7, protectedChoice: "no" });
    expect(req.profile).toMatchObject({ input_mode: "monthly_bill", monthly_bill_pkr: 15000, reference_month: 7, is_protected: false, location_city: "Lahore" });
    expect(req.profile.monthly_kwh).toBeNull();
    expect(req.solar?.financing).toBeNull();
  });

  it("builds history readings and coordinates", () => {
    const history = Array(12).fill(null);
    history[0] = 400;
    history[6] = 0;
    const req = toRequest({ ...initialState, mode: "history", history, historyKind: "bill", useCoords: true, lat: 30.1, lon: 71.4 });
    expect(req.profile.history).toEqual([{ month: 1, bill_pkr: 400 }]);
    expect(req.profile.location_city).toBeNull();
    expect(req.profile.latitude).toBe(30.1);
  });

  it("round-trips every example scenario", () => {
    for (const s of scenarios) {
      const state = fromRequest(s.request);
      for (let step = 0; step < 4; step++) expect(validateStep(step, state)).toBeNull();
      const again = toRequest(state);
      expect(again.profile.input_mode).toBe(s.request.profile.input_mode);
      expect(again.profile.location_city).toBe(s.request.profile.location_city);
      expect(Boolean(again.solar?.financing)).toBe(Boolean(s.request.solar?.financing));
    }
  });
});

import type { AnalysisRequest, ApplianceUsage, Goal, InputMode, MeteringMode, PropertyType } from "./types";

export type ProtectedChoice = "auto" | "yes" | "no";

export interface WizardState {
  city: string;
  useCoords: boolean;
  lat: number | null;
  lon: number | null;
  disco: string;
  propertyType: PropertyType;
  phase: "single" | "three";
  protectedChoice: ProtectedChoice;
  filer: boolean;
  mode: InputMode;
  bill: number | null;
  kwh: number | null;
  referenceMonth: number | null;
  appliances: ApplianceUsage[];
  historyKind: "kwh" | "bill";
  history: (number | null)[];
  goal: Goal;
  metering: MeteringMode;
  battery: number | null;
  loadShedding: number | null;
  roof: number | null;
  shading: number | null;
  exportRate: number | null;
  costPerKw: number | null;
  financingOn: boolean;
  downPayment: number | null;
  markup: number | null;
  tenure: number | null;
  title: string;
}

export const initialState: WizardState = {
  city: "Lahore",
  useCoords: false,
  lat: null,
  lon: null,
  disco: "",
  propertyType: "house",
  phase: "single",
  protectedChoice: "auto",
  filer: true,
  mode: "monthly_bill",
  bill: null,
  kwh: null,
  referenceMonth: null,
  appliances: [],
  historyKind: "kwh",
  history: Array(12).fill(null),
  goal: "max_savings",
  metering: "net_billing",
  battery: 0,
  loadShedding: 0,
  roof: null,
  shading: 0,
  exportRate: null,
  costPerKw: null,
  financingOn: false,
  downPayment: 20,
  markup: 18,
  tenure: 5,
  title: "",
};

export type StepError = "city" | "bill" | "kwh" | "history" | "appliances" | null;

export function validateStep(step: number, s: WizardState): StepError {
  if (step === 0) {
    if (s.useCoords ? s.lat == null || s.lon == null : !s.city) return "city";
  }
  if (step === 2) {
    if (s.mode === "monthly_bill" && !(s.bill && s.bill > 0)) return "bill";
    if (s.mode === "monthly_kwh" && !(s.kwh && s.kwh > 0)) return "kwh";
    if (s.mode === "history" && !s.history.some((v) => v != null && v > 0)) return "history";
    if (s.mode === "appliances" && !s.appliances.some((a) => a.quantity > 0 && a.hours_per_day > 0)) return "appliances";
  }
  return null;
}

const positive = (v: number | null | undefined) => (v != null && v > 0 ? v : null);

export function toRequest(s: WizardState): AnalysisRequest {
  return {
    title: s.title.trim() || null,
    save: true,
    profile: {
      location_city: s.useCoords ? null : s.city,
      latitude: s.useCoords ? s.lat : null,
      longitude: s.useCoords ? s.lon : null,
      property_type: s.propertyType,
      input_mode: s.mode,
      monthly_bill_pkr: s.mode === "monthly_bill" ? s.bill : null,
      monthly_kwh: s.mode === "monthly_kwh" ? s.kwh : null,
      reference_month: s.mode === "monthly_bill" || s.mode === "monthly_kwh" ? s.referenceMonth : null,
      appliances: s.mode === "appliances" ? s.appliances.filter((a) => a.quantity > 0 && a.hours_per_day > 0) : [],
      history:
        s.mode === "history"
          ? s.history.flatMap((value, i) =>
              value != null && value > 0
                ? [s.historyKind === "kwh" ? { month: i + 1, kwh: value } : { month: i + 1, bill_pkr: value }]
                : [],
            )
          : [],
      disco: s.disco || null,
      is_protected: s.protectedChoice === "auto" ? null : s.protectedChoice === "yes",
      connection_phase: s.phase,
      is_tax_filer: s.filer,
    },
    solar: {
      goal: s.goal,
      metering_mode: s.metering,
      battery_kwh: s.battery ?? 0,
      load_shedding_hours_per_day: s.loadShedding ?? 0,
      roof_area_m2: positive(s.roof),
      shading_percent: s.shading ?? 0,
      export_rate_pkr_per_kwh: s.exportRate,
      cost_per_kw_pkr: positive(s.costPerKw),
      financing: s.financingOn
        ? {
            down_payment_percent: s.downPayment ?? 20,
            markup_percent: s.markup ?? 18,
            tenure_years: s.tenure ?? 5,
          }
        : null,
    },
  };
}

export function fromRequest(req: AnalysisRequest): WizardState {
  const p = req.profile;
  const solar = req.solar ?? {};
  const history: (number | null)[] = Array(12).fill(null);
  let historyKind: "kwh" | "bill" = "kwh";
  for (const r of p.history ?? []) {
    if (r.kwh != null) history[r.month - 1] = r.kwh;
    else if (r.bill_pkr != null) {
      history[r.month - 1] = r.bill_pkr;
      historyKind = "bill";
    }
  }
  const useCoords = !p.location_city && p.latitude != null;
  return {
    ...initialState,
    city: p.location_city ?? initialState.city,
    useCoords,
    lat: p.latitude ?? null,
    lon: p.longitude ?? null,
    disco: p.disco ?? "",
    propertyType: p.property_type,
    phase: p.connection_phase ?? "single",
    protectedChoice: p.is_protected == null ? "auto" : p.is_protected ? "yes" : "no",
    filer: p.is_tax_filer ?? true,
    mode: p.input_mode,
    bill: p.monthly_bill_pkr ?? null,
    kwh: p.monthly_kwh ?? null,
    referenceMonth: p.reference_month ?? null,
    appliances: p.appliances ?? [],
    historyKind,
    history,
    goal: solar.goal ?? "max_savings",
    metering: solar.metering_mode ?? "net_billing",
    battery: solar.battery_kwh ?? 0,
    loadShedding: solar.load_shedding_hours_per_day ?? 0,
    roof: solar.roof_area_m2 ?? null,
    shading: solar.shading_percent ?? 0,
    exportRate: solar.export_rate_pkr_per_kwh ?? null,
    costPerKw: solar.cost_per_kw_pkr ?? null,
    financingOn: Boolean(solar.financing),
    downPayment: solar.financing?.down_payment_percent ?? 20,
    markup: solar.financing?.markup_percent ?? 18,
    tenure: solar.financing?.tenure_years ?? 5,
    title: req.title ?? "",
  };
}

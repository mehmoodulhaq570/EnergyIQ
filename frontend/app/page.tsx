"use client";

import { useEffect, useMemo, useState } from "react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  Activity,
  BadgeCheck,
  Building2,
  CheckCircle2,
  Home as HomeIcon,
  Loader2,
  PlugZap,
  Send,
  Server,
  Sparkles,
  SunMedium,
  WalletCards,
} from "lucide-react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

type HealthResponse = {
  status: string;
  service: string;
  phase: string;
};

type Location = {
  city: string;
  province: string;
  latitude: number;
  longitude: number;
};

type Appliance = {
  key: string;
  name: string;
  default_power_w: number;
  typical_hours_per_day: number;
  efficiency_factor: number;
};

type ApplianceUsage = {
  appliance_key: string;
  quantity: number;
  hours_per_day: number;
  power_w: number;
};

type InputMode = "monthly_bill" | "monthly_kwh" | "appliances";
type PropertyType = "house" | "apartment" | "small_business";

type PreviewResponse = {
  location_city: string;
  property_type: PropertyType;
  input_mode: InputMode;
  data_readiness_score: number;
  next_engine: string;
  message: string;
  accepted_appliances: number;
};

type ApplianceConsumption = {
  appliance_key: string;
  appliance_name: string;
  quantity: number;
  power_w: number;
  hours_per_day: number;
  efficiency_factor: number;
  daily_kwh: number;
  monthly_kwh: number;
};

type ConsumptionResponse = {
  source: string;
  location_city: string;
  property_type: string;
  days_per_month: number;
  estimated_daily_kwh: number;
  estimated_monthly_kwh: number;
  bill_to_kwh_rate_pkr: number | null;
  appliance_breakdown: ApplianceConsumption[];
  confidence: string;
  notes: string[];
};

type BillResponse = {
  customer_type: string;
  monthly_kwh: number;
  tariff_source: string;
  tariff_source_url: string;
  slab_label: string;
  rate_pkr_per_kwh: number;
  fixed_charge_pkr: number;
  energy_charge_pkr: number;
  subtotal_pkr: number;
  estimated_bill_pkr: number;
  forecast_plus_10_percent_pkr: number;
  line_items: { label: string; amount_pkr: number }[];
  notes: string[];
};

type SolarResponse = {
  location_city: string;
  province: string | null;
  latitude: number | null;
  longitude: number | null;
  system_capacity_kw: number;
  peak_sun_hours: number;
  performance_ratio: number;
  generation_per_kw_month_kwh: number;
  expected_monthly_generation_kwh: number;
  expected_annual_generation_kwh: number;
  monthly_forecast: { month: string; generation_kwh: number }[];
  confidence: string;
  notes: string[];
};

type SolarCandidate = {
  system_capacity_kw: number;
  expected_generation_kwh: number;
  usable_generation_kwh: number;
  offset_ratio: number;
  estimated_bill_after_solar_pkr: number;
  monthly_savings_pkr: number;
  annual_savings_pkr: number;
  system_cost_pkr: number;
  payback_years: number | null;
  roi_percent: number;
  co2_avoided_kg_month: number;
};

type RecommendationResponse = {
  location_city: string;
  recommended_system_kw: number;
  expected_generation_kwh: number;
  usable_generation_kwh: number;
  current_monthly_bill_pkr: number;
  estimated_bill_after_solar_pkr: number;
  monthly_savings_pkr: number;
  annual_savings_pkr: number;
  system_cost_pkr: number;
  payback_years: number | null;
  roi_percent: number;
  co2_avoided_kg_month: number;
  co2_avoided_kg_year: number;
  candidates: SolarCandidate[];
  assumptions: Record<string, number>;
  notes: string[];
};

type ChatMessage = {
  role: "user" | "assistant";
  content: string;
};

type AdvisorResponse = {
  provider: string;
  answer: string;
  grounded_fields: string[];
  notes: string[];
};

type Scenario = {
  label: string;
  icon: "home" | "apartment" | "business";
  city: string;
  property: PropertyType;
  inputMode: InputMode;
  monthlyBill: number;
  monthlyKwh: number;
  quantities: Record<string, number>;
};

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

const scenarios: Scenario[] = [
  {
    label: "Lahore home",
    icon: "home",
    city: "Lahore",
    property: "house",
    inputMode: "appliances",
    monthlyBill: 45000,
    monthlyKwh: 842,
    quantities: {
      air_conditioner: 2,
      fan: 5,
      desert_cooler: 0,
      refrigerator: 1,
      deep_freezer: 0,
      television: 2,
      washing_machine: 1,
      iron: 1,
      water_pump: 1,
      laptop: 1,
      wifi_router: 1,
      led_light: 10,
      tube_light: 0,
      electric_kettle: 1,
      microwave: 1,
    },
  },
  {
    label: "Karachi flat",
    icon: "apartment",
    city: "Karachi",
    property: "apartment",
    inputMode: "monthly_bill",
    monthlyBill: 32000,
    monthlyKwh: 590,
    quantities: {
      air_conditioner: 1,
      fan: 4,
      desert_cooler: 0,
      refrigerator: 1,
      deep_freezer: 0,
      television: 1,
      washing_machine: 1,
      iron: 1,
      water_pump: 0,
      laptop: 1,
      wifi_router: 1,
      led_light: 8,
      tube_light: 0,
      electric_kettle: 1,
      microwave: 0,
    },
  },
  {
    label: "Multan shop",
    icon: "business",
    city: "Multan",
    property: "small_business",
    inputMode: "monthly_kwh",
    monthlyBill: 65000,
    monthlyKwh: 1150,
    quantities: {
      air_conditioner: 2,
      fan: 3,
      desert_cooler: 1,
      refrigerator: 2,
      deep_freezer: 1,
      television: 1,
      washing_machine: 0,
      iron: 0,
      water_pump: 0,
      laptop: 0,
      wifi_router: 1,
      led_light: 18,
      tube_light: 4,
      electric_kettle: 0,
      microwave: 0,
    },
  },
];

const fallbackAppliances: Appliance[] = [
  { key: "air_conditioner", name: "Air Conditioner", default_power_w: 1500, typical_hours_per_day: 8, efficiency_factor: 1 },
  { key: "fan", name: "Fan", default_power_w: 75, typical_hours_per_day: 10, efficiency_factor: 1 },
  { key: "desert_cooler", name: "Desert Cooler", default_power_w: 250, typical_hours_per_day: 10, efficiency_factor: 1 },
  { key: "refrigerator", name: "Refrigerator", default_power_w: 200, typical_hours_per_day: 24, efficiency_factor: 0.35 },
  { key: "deep_freezer", name: "Deep Freezer", default_power_w: 250, typical_hours_per_day: 24, efficiency_factor: 0.4 },
  { key: "television", name: "Television", default_power_w: 100, typical_hours_per_day: 5, efficiency_factor: 1 },
  { key: "washing_machine", name: "Washing Machine", default_power_w: 500, typical_hours_per_day: 1, efficiency_factor: 1 },
  { key: "iron", name: "Iron", default_power_w: 1200, typical_hours_per_day: 0.5, efficiency_factor: 1 },
  { key: "water_pump", name: "Water Pump", default_power_w: 750, typical_hours_per_day: 2, efficiency_factor: 1 },
  { key: "laptop", name: "Laptop", default_power_w: 65, typical_hours_per_day: 6, efficiency_factor: 1 },
  { key: "wifi_router", name: "WiFi Router", default_power_w: 15, typical_hours_per_day: 24, efficiency_factor: 1 },
  { key: "led_light", name: "LED Light", default_power_w: 12, typical_hours_per_day: 6, efficiency_factor: 1 },
  { key: "tube_light", name: "Tube Light", default_power_w: 40, typical_hours_per_day: 6, efficiency_factor: 1 },
  { key: "electric_kettle", name: "Electric Kettle", default_power_w: 1500, typical_hours_per_day: 0.3, efficiency_factor: 1 },
  { key: "microwave", name: "Microwave Oven", default_power_w: 1000, typical_hours_per_day: 0.3, efficiency_factor: 1 },
];

export default function Home() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [locations, setLocations] = useState<Location[]>([]);
  const [appliances, setAppliances] = useState<Appliance[]>(fallbackAppliances);
  const [locationCity, setLocationCity] = useState("Lahore");
  const [propertyType, setPropertyType] = useState<PropertyType>("house");
  const [inputMode, setInputMode] = useState<InputMode>("appliances");
  const [monthlyBill, setMonthlyBill] = useState(45000);
  const [monthlyKwh, setMonthlyKwh] = useState(842);
  const [usage, setUsage] = useState<Record<string, ApplianceUsage>>({});
  const [preview, setPreview] = useState<PreviewResponse | null>(null);
  const [consumption, setConsumption] = useState<ConsumptionResponse | null>(null);
  const [bill, setBill] = useState<BillResponse | null>(null);
  const [solar, setSolar] = useState<SolarResponse | null>(null);
  const [recommendation, setRecommendation] =
    useState<RecommendationResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isCalculating, setIsCalculating] = useState(false);
  const [advisorQuestion, setAdvisorQuestion] = useState(
    "Why are you recommending this solar size?",
  );
  const [advisorMessages, setAdvisorMessages] = useState<ChatMessage[]>([]);
  const [isAdvisorThinking, setIsAdvisorThinking] = useState(false);

  const statusLabel = useMemo(() => {
    if (health?.status === "ok") return "Backend connected";
    if (error) return "Backend needs attention";
    return "Checking backend";
  }, [error, health]);

  const applianceChart = useMemo(() => {
    if (consumption?.appliance_breakdown.length) {
      return consumption.appliance_breakdown.map((item) => ({
        name: item.appliance_name.replace("Air Conditioner", "AC"),
        kwh: item.monthly_kwh,
      }));
    }

    return appliances.map((appliance) => {
      const item = usage[appliance.key];
      const quantity = item?.quantity ?? 0;
      const hours = item?.hours_per_day ?? appliance.typical_hours_per_day;
      const power = item?.power_w ?? appliance.default_power_w;
      const monthlyKwhPreview =
        (quantity * power * hours * appliance.efficiency_factor * 30) / 1000;
      return {
        name: appliance.name.replace("Air Conditioner", "AC"),
        kwh: Number(monthlyKwhPreview.toFixed(1)),
      };
    });
  }, [appliances, consumption, usage]);

  const billComparison = useMemo(
    () => [
      {
        label: "Before",
        bill: bill?.estimated_bill_pkr ?? 0,
      },
      {
        label: "After Solar",
        bill: recommendation?.estimated_bill_after_solar_pkr ?? 0,
      },
    ],
    [bill, recommendation],
  );

  useEffect(() => {
    async function loadFoundationData() {
      try {
        const [healthResponse, locationsResponse, appliancesResponse] =
          await Promise.all([
            fetch(`${API_URL}/api/v1/health`, { cache: "no-store" }),
            fetch(`${API_URL}/api/v1/locations`, { cache: "no-store" }),
            fetch(`${API_URL}/api/v1/appliances`, { cache: "no-store" }),
          ]);

        if (!healthResponse.ok || !locationsResponse.ok || !appliancesResponse.ok) {
          throw new Error("One or more foundation APIs are unavailable");
        }

        const healthData = (await healthResponse.json()) as HealthResponse;
        const locationData = (await locationsResponse.json()) as Location[];
        const applianceData = (await appliancesResponse.json()) as Appliance[];

        setHealth(healthData);
        setLocations(locationData);
        setAppliances(applianceData);
        setUsage(buildDefaultUsage(applianceData, scenarios[0].quantities));
      } catch (loadError) {
        setError(
          loadError instanceof Error
            ? loadError.message
            : "Unable to load foundation data",
        );
        setUsage(buildDefaultUsage(fallbackAppliances, scenarios[0].quantities));
      }
    }

    loadFoundationData();
  }, []);

  function applyScenario(scenario: Scenario) {
    setLocationCity(scenario.city);
    setPropertyType(scenario.property);
    setInputMode(scenario.inputMode);
    setMonthlyBill(scenario.monthlyBill);
    setMonthlyKwh(scenario.monthlyKwh);
    setUsage(buildDefaultUsage(appliances, scenario.quantities));
    setPreview(null);
    setConsumption(null);
    setBill(null);
    setSolar(null);
    setRecommendation(null);
    setError(null);
    setAdvisorMessages([]);
  }

  async function submitPreview() {
    setError(null);
    setPreview(null);
    setConsumption(null);
    setBill(null);
    setSolar(null);
    setRecommendation(null);
    setIsCalculating(true);

    const appliancePayload = Object.values(usage).filter((item) => item.quantity > 0);
    const payload = {
      location_city: locationCity,
      property_type: propertyType,
      input_mode: inputMode,
      monthly_bill_pkr: inputMode === "monthly_bill" ? monthlyBill : null,
      monthly_kwh: inputMode === "monthly_kwh" ? monthlyKwh : null,
      appliances: inputMode === "appliances" ? appliancePayload : [],
    };

    try {
      const [previewResponse, consumptionResponse] = await Promise.all([
        fetch(`${API_URL}/api/v1/energy-profiles/preview`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        }),
        fetch(`${API_URL}/api/v1/consumption/estimate`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        }),
      ]);

      if (!previewResponse.ok || !consumptionResponse.ok) {
        const detail = !previewResponse.ok
          ? await previewResponse.text()
          : await consumptionResponse.text();
        throw new Error(detail);
      }

      const previewData = (await previewResponse.json()) as PreviewResponse;
      const consumptionData = (await consumptionResponse.json()) as ConsumptionResponse;
      const customerType =
        propertyType === "small_business" ? "commercial" : "residential";
      const billResponse = await fetch(`${API_URL}/api/v1/bills/estimate`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          monthly_kwh: consumptionData.estimated_monthly_kwh,
          customer_type: customerType,
        }),
      });

      if (!billResponse.ok) {
        throw new Error(await billResponse.text());
      }

      const billData = (await billResponse.json()) as BillResponse;
      const starterKw = Math.min(
        15,
        Math.max(1, Math.ceil(consumptionData.estimated_monthly_kwh / 120)),
      );
      const [solarResponse, recommendationResponse] = await Promise.all([
        fetch(`${API_URL}/api/v1/solar/forecast`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            location_city: locationCity,
            system_capacity_kw: starterKw,
          }),
        }),
        fetch(`${API_URL}/api/v1/recommendations/solar`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            location_city: locationCity,
            monthly_consumption_kwh: consumptionData.estimated_monthly_kwh,
            current_monthly_bill_pkr: billData.estimated_bill_pkr,
            customer_type: customerType,
          }),
        }),
      ]);

      if (!solarResponse.ok || !recommendationResponse.ok) {
        const detail = !solarResponse.ok
          ? await solarResponse.text()
          : await recommendationResponse.text();
        throw new Error(detail);
      }

      setPreview(previewData);
      setConsumption(consumptionData);
      setBill(billData);
      setSolar((await solarResponse.json()) as SolarResponse);
      setRecommendation(
        (await recommendationResponse.json()) as RecommendationResponse,
      );
    } catch (submitError) {
      setError(
        submitError instanceof Error
          ? submitError.message
          : "Unable to complete EnergyIQ analysis",
      );
    } finally {
      setIsCalculating(false);
    }
  }

  async function askAdvisor(question = advisorQuestion) {
    if (!consumption || !bill || !recommendation) {
      setError("Run EnergyIQ Analysis before asking the advisor.");
      return;
    }

    const trimmedQuestion = question.trim();
    if (!trimmedQuestion) return;

    setError(null);
    setIsAdvisorThinking(true);
    setAdvisorQuestion("");
    setAdvisorMessages((messages) => [
      ...messages,
      { role: "user", content: trimmedQuestion },
    ]);

    try {
      const response = await fetch(`${API_URL}/api/v1/advisor/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          question: trimmedQuestion,
          context: {
            location_city: recommendation.location_city,
            property_type: propertyType,
            input_mode: inputMode,
            monthly_consumption_kwh: consumption.estimated_monthly_kwh,
            estimated_bill_pkr: bill.estimated_bill_pkr,
            recommended_solar_kw: recommendation.recommended_system_kw,
            expected_solar_generation_kwh: recommendation.expected_generation_kwh,
            bill_after_solar_pkr: recommendation.estimated_bill_after_solar_pkr,
            monthly_savings_pkr: recommendation.monthly_savings_pkr,
            annual_savings_pkr: recommendation.annual_savings_pkr,
            payback_years: recommendation.payback_years,
            roi_percent: recommendation.roi_percent,
            co2_avoided_kg_year: recommendation.co2_avoided_kg_year,
          },
        }),
      });

      if (!response.ok) {
        throw new Error(await response.text());
      }

      const data = (await response.json()) as AdvisorResponse;
      setAdvisorMessages((messages) => [
        ...messages,
        { role: "assistant", content: data.answer },
      ]);
    } catch (advisorError) {
      setError(
        advisorError instanceof Error
          ? advisorError.message
          : "Unable to reach EnergyIQ advisor",
      );
    } finally {
      setIsAdvisorThinking(false);
    }
  }

  return (
    <main className="min-h-screen bg-[#f6f8f5] text-zinc-950">
      <section className="border-b border-zinc-200 bg-white">
        <div className="mx-auto flex w-full max-w-7xl flex-col gap-7 px-5 py-7 md:px-8">
          <nav className="flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-md bg-emerald-700 text-white">
                <PlugZap className="h-5 w-5" />
              </div>
              <div>
                <p className="text-lg font-semibold">EnergyIQ AI</p>
                <p className="text-sm text-zinc-500">Predict. Optimize. Save.</p>
              </div>
            </div>
            <div className="flex items-center gap-2 rounded-md border border-zinc-200 px-3 py-2 text-sm">
              <Server className="h-4 w-4 text-emerald-700" />
              {statusLabel}
            </div>
          </nav>

          <div className="grid gap-5 lg:grid-cols-[1fr_420px] lg:items-end">
            <div className="max-w-3xl">
              <p className="mb-3 text-sm font-semibold uppercase tracking-normal text-emerald-700">
                Phase 6 dashboard + visualization
              </p>
              <h1 className="text-4xl font-semibold leading-tight md:text-6xl">
                A complete EnergyIQ decision dashboard.
              </h1>
              <p className="mt-5 max-w-2xl text-base leading-7 text-zinc-600 md:text-lg">
                Enter a profile or load a judge-ready scenario to calculate
                consumption, bill impact, solar output, recommendation, ROI, and
                environmental savings through the backend pipeline.
              </p>
            </div>

            <Card>
              <CardHeader>
                <CardTitle>Pipeline Status</CardTitle>
              </CardHeader>
              <CardContent className="grid gap-3 text-sm">
                {["Profile", "Consumption", "Bill", "Solar", "ROI"].map(
                  (item, index) => (
                    <div className="flex items-center justify-between" key={item}>
                      <span className="text-zinc-500">{item}</span>
                      <span className="flex items-center gap-2 font-medium">
                        <CheckCircle2 className="h-4 w-4 text-emerald-700" />
                        Phase {index + 1}
                      </span>
                    </div>
                  ),
                )}
              </CardContent>
            </Card>
          </div>
        </div>
      </section>

      <section className="mx-auto grid w-full max-w-7xl gap-5 px-5 py-8 md:px-8 xl:grid-cols-[420px_1fr]">
        <div className="grid gap-5">
          <Card>
            <CardHeader>
              <CardTitle>Demo Scenarios</CardTitle>
            </CardHeader>
            <CardContent className="grid gap-2">
              {scenarios.map((scenario) => (
                <button
                  className="flex items-center justify-between rounded-md border border-zinc-200 bg-white px-3 py-3 text-left text-sm transition-colors hover:bg-zinc-50"
                  key={scenario.label}
                  onClick={() => applyScenario(scenario)}
                  type="button"
                >
                  <span className="flex items-center gap-2 font-medium">
                    <ScenarioIcon icon={scenario.icon} />
                    {scenario.label}
                  </span>
                  <span className="text-zinc-500">{scenario.city}</span>
                </button>
              ))}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Energy Profile</CardTitle>
            </CardHeader>
            <CardContent className="grid gap-5">
              <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-1">
                <label className="grid gap-2 text-sm font-medium">
                  City
                  <select
                    className="h-10 rounded-md border border-zinc-300 bg-white px-3"
                    value={locationCity}
                    onChange={(event) => setLocationCity(event.target.value)}
                  >
                    {(locations.length
                      ? locations
                      : [
                          {
                            city: "Lahore",
                            province: "Punjab",
                            latitude: 0,
                            longitude: 0,
                          },
                        ]
                    ).map((location) => (
                      <option key={location.city} value={location.city}>
                        {location.city}, {location.province}
                      </option>
                    ))}
                  </select>
                </label>

                <label className="grid gap-2 text-sm font-medium">
                  Property
                  <select
                    className="h-10 rounded-md border border-zinc-300 bg-white px-3"
                    value={propertyType}
                    onChange={(event) =>
                      setPropertyType(event.target.value as PropertyType)
                    }
                  >
                    <option value="house">House</option>
                    <option value="apartment">Apartment</option>
                    <option value="small_business">Small Business</option>
                  </select>
                </label>
              </div>

              <div className="grid gap-2">
                <span className="text-sm font-medium">Input Mode</span>
                <div className="grid gap-2">
                  {[
                    ["appliances", "Appliances"],
                    ["monthly_bill", "Monthly Bill"],
                    ["monthly_kwh", "Monthly kWh"],
                  ].map(([value, label]) => (
                    <button
                      className={`h-10 rounded-md border px-3 text-sm font-medium ${
                        inputMode === value
                          ? "border-emerald-700 bg-emerald-700 text-white"
                          : "border-zinc-300 bg-white text-zinc-800"
                      }`}
                      key={value}
                      onClick={() => setInputMode(value as InputMode)}
                      type="button"
                    >
                      {label}
                    </button>
                  ))}
                </div>
              </div>

              {inputMode === "monthly_bill" && (
                <NumberField
                  label="Monthly bill in PKR"
                  value={monthlyBill}
                  onChange={setMonthlyBill}
                />
              )}

              {inputMode === "monthly_kwh" && (
                <NumberField
                  label="Monthly consumption in kWh"
                  value={monthlyKwh}
                  onChange={setMonthlyKwh}
                />
              )}

              {inputMode === "appliances" && (
                <div className="grid gap-3">
                  {appliances.map((appliance) => {
                    const item = usage[appliance.key] ?? {
                      appliance_key: appliance.key,
                      quantity: 0,
                      hours_per_day: appliance.typical_hours_per_day,
                      power_w: appliance.default_power_w,
                    };

                    return (
                      <div
                        className="grid gap-3 rounded-md border border-zinc-200 p-3"
                        key={appliance.key}
                      >
                        <div>
                          <p className="font-medium">{appliance.name}</p>
                          <p className="text-sm text-zinc-500">
                            Default {appliance.default_power_w}W
                          </p>
                        </div>
                        <div className="grid grid-cols-3 gap-2">
                          <NumberField
                            compact
                            label="Qty"
                            value={item.quantity}
                            onChange={(value) =>
                              setUsage({
                                ...usage,
                                [appliance.key]: { ...item, quantity: value },
                              })
                            }
                          />
                          <NumberField
                            compact
                            label="Hours"
                            value={item.hours_per_day}
                            onChange={(value) =>
                              setUsage({
                                ...usage,
                                [appliance.key]: {
                                  ...item,
                                  hours_per_day: value,
                                },
                              })
                            }
                          />
                          <NumberField
                            compact
                            label="Watts"
                            value={item.power_w}
                            onChange={(value) =>
                              setUsage({
                                ...usage,
                                [appliance.key]: { ...item, power_w: value },
                              })
                            }
                          />
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}

              <Button disabled={isCalculating} onClick={submitPreview}>
                {isCalculating ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <Send className="h-4 w-4" />
                )}
                {isCalculating ? "Calculating" : "Run EnergyIQ Analysis"}
              </Button>
            </CardContent>
          </Card>
        </div>

        <div className="grid gap-5">
          <section className="grid gap-5 md:grid-cols-2 xl:grid-cols-4">
            <MetricCard
              helper="Estimated monthly use"
              icon={<Activity className="h-5 w-5" />}
              label="Consumption"
              value={consumption ? `${consumption.estimated_monthly_kwh} kWh` : "--"}
            />
            <MetricCard
              helper={bill ? bill.slab_label : "Tariff engine output"}
              icon={<WalletCards className="h-5 w-5" />}
              label="Bill"
              value={bill ? formatPkr(bill.estimated_bill_pkr) : "--"}
            />
            <MetricCard
              helper="Recommended capacity"
              icon={<SunMedium className="h-5 w-5" />}
              label="Solar"
              value={
                recommendation
                  ? `${recommendation.recommended_system_kw} kW`
                  : "--"
              }
            />
            <MetricCard
              helper={
                recommendation
                  ? `Payback ${recommendation.payback_years ?? "--"} years`
                  : "ROI engine output"
              }
              icon={<BadgeCheck className="h-5 w-5" />}
              label="Savings"
              value={
                recommendation
                  ? formatPkr(recommendation.monthly_savings_pkr)
                  : "--"
              }
            />
          </section>

          <section className="grid gap-5 lg:grid-cols-[1fr_360px]">
            <Card>
              <CardHeader>
                <CardTitle>Decision Summary</CardTitle>
              </CardHeader>
              <CardContent>
                {recommendation && bill && consumption ? (
                  <div className="grid gap-4">
                    <div className="grid gap-3 text-sm md:grid-cols-2">
                      <ResultRow label="City" value={recommendation.location_city} />
                      <ResultRow label="Input source" value={consumption.source} />
                      <ResultRow
                        label="Bill after solar"
                        value={formatPkr(
                          recommendation.estimated_bill_after_solar_pkr,
                        )}
                      />
                      <ResultRow
                        label="Annual savings"
                        value={formatPkr(recommendation.annual_savings_pkr)}
                      />
                      <ResultRow
                        label="System cost"
                        value={formatPkr(recommendation.system_cost_pkr)}
                      />
                      <ResultRow
                        label="ROI"
                        value={`${recommendation.roi_percent}%/year`}
                      />
                      <ResultRow
                        label="CO2 avoided"
                        value={`${recommendation.co2_avoided_kg_year} kg/year`}
                      />
                      <ResultRow
                        label="Solar output"
                        value={`${recommendation.expected_generation_kwh} kWh/month`}
                      />
                    </div>
                    <p className="text-xs leading-5 text-zinc-500">
                      Tariff: {bill.tariff_source}. Estimate includes base tariff
                      and placeholder GST. FPA, QTA, meter rent, arrears, export
                      tariff, financing, and degradation remain future refinements.
                    </p>
                  </div>
                ) : (
                  <EmptyState />
                )}

                {error && (
                  <p className="mt-4 rounded-md border border-red-200 bg-red-50 p-3 text-sm text-red-700">
                    {error}
                  </p>
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Data Readiness</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="flex items-center gap-4">
                  <div className="flex h-20 w-20 items-center justify-center rounded-md bg-emerald-100 text-3xl font-semibold text-emerald-800">
                    {preview?.data_readiness_score ?? "--"}
                  </div>
                  <div>
                    <p className="font-semibold">
                      {recommendation ? "Analysis complete" : "Awaiting run"}
                    </p>
                    <p className="mt-1 text-sm leading-6 text-zinc-500">
                      {recommendation?.notes[0] ??
                        "Run a scenario or enter your own profile."}
                    </p>
                  </div>
                </div>
              </CardContent>
            </Card>
          </section>

          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <CardTitle>AI Energy Advisor</CardTitle>
              <Sparkles className="h-5 w-5 text-emerald-700" />
            </CardHeader>
            <CardContent className="grid gap-4">
              <div className="flex flex-wrap gap-2">
                {[
                  "Why are you recommending this solar size?",
                  "How can I reduce my bill?",
                  "Would a battery be useful?",
                ].map((question) => (
                  <button
                    className="rounded-md border border-zinc-200 bg-white px-3 py-2 text-sm hover:bg-zinc-50 disabled:opacity-60"
                    disabled={!recommendation || isAdvisorThinking}
                    key={question}
                    onClick={() => askAdvisor(question)}
                    type="button"
                  >
                    {question}
                  </button>
                ))}
              </div>

              <div className="grid max-h-72 gap-3 overflow-y-auto rounded-md border border-zinc-200 bg-zinc-50 p-3">
                {advisorMessages.length ? (
                  advisorMessages.map((message, index) => (
                    <div
                      className={`rounded-md px-3 py-2 text-sm leading-6 ${
                        message.role === "user"
                          ? "ml-auto bg-emerald-700 text-white"
                          : "mr-auto border border-zinc-200 bg-white text-zinc-700"
                      }`}
                      key={`${message.role}-${index}`}
                    >
                      {message.content}
                    </div>
                  ))
                ) : (
                  <p className="text-sm leading-6 text-zinc-500">
                    Run an analysis, then ask EnergyIQ to explain the numbers.
                  </p>
                )}
                {isAdvisorThinking && (
                  <div className="mr-auto flex items-center gap-2 rounded-md border border-zinc-200 bg-white px-3 py-2 text-sm text-zinc-600">
                    <Loader2 className="h-4 w-4 animate-spin" />
                    Thinking
                  </div>
                )}
              </div>

              <div className="flex gap-2">
                <input
                  className="h-10 min-w-0 flex-1 rounded-md border border-zinc-300 bg-white px-3 text-sm"
                  onChange={(event) => setAdvisorQuestion(event.target.value)}
                  onKeyDown={(event) => {
                    if (event.key === "Enter") {
                      askAdvisor();
                    }
                  }}
                  placeholder="Ask about solar size, savings, battery, or bill reduction"
                  value={advisorQuestion}
                />
                <Button
                  disabled={!recommendation || isAdvisorThinking}
                  onClick={() => askAdvisor()}
                >
                  {isAdvisorThinking ? (
                    <Loader2 className="h-4 w-4 animate-spin" />
                  ) : (
                    <Send className="h-4 w-4" />
                  )}
                  Ask
                </Button>
              </div>
            </CardContent>
          </Card>

          <section className="grid gap-5 xl:grid-cols-2">
            <ChartCard title="Appliance Monthly kWh" icon={<Activity className="h-5 w-5" />}>
              <BarChart data={applianceChart}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e4e4e7" />
                <XAxis dataKey="name" stroke="#71717a" />
                <YAxis stroke="#71717a" />
                <Tooltip />
                <Bar dataKey="kwh" fill="#0f766e" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ChartCard>

            <ChartCard title="Bill Before vs After Solar" icon={<WalletCards className="h-5 w-5" />}>
              <BarChart data={billComparison}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e4e4e7" />
                <XAxis dataKey="label" stroke="#71717a" />
                <YAxis stroke="#71717a" />
                <Tooltip />
                <Bar dataKey="bill" fill="#065f46" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ChartCard>

            <ChartCard title="Solar Monthly Forecast" icon={<SunMedium className="h-5 w-5" />}>
              <AreaChart data={solar?.monthly_forecast ?? []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e4e4e7" />
                <XAxis dataKey="month" stroke="#71717a" />
                <YAxis stroke="#71717a" />
                <Tooltip />
                <Area
                  dataKey="generation_kwh"
                  fill="#fde68a"
                  stroke="#ca8a04"
                  type="monotone"
                />
              </AreaChart>
            </ChartCard>

            <ChartCard title="Candidate Monthly Savings" icon={<BadgeCheck className="h-5 w-5" />}>
              <BarChart data={recommendation?.candidates ?? []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e4e4e7" />
                <XAxis dataKey="system_capacity_kw" stroke="#71717a" />
                <YAxis stroke="#71717a" />
                <Tooltip />
                <Legend />
                <Bar
                  dataKey="monthly_savings_pkr"
                  fill="#047857"
                  name="Monthly savings"
                  radius={[4, 4, 0, 0]}
                />
              </BarChart>
            </ChartCard>
          </section>
        </div>
      </section>
    </main>
  );
}

function buildDefaultUsage(
  appliances: Appliance[],
  quantities: Record<string, number>,
): Record<string, ApplianceUsage> {
  return Object.fromEntries(
    appliances.map((appliance) => [
      appliance.key,
      {
        appliance_key: appliance.key,
        quantity: quantities[appliance.key] ?? 0,
        hours_per_day: appliance.typical_hours_per_day,
        power_w: appliance.default_power_w,
      },
    ]),
  );
}

function formatPkr(value: number) {
  return new Intl.NumberFormat("en-PK", {
    currency: "PKR",
    maximumFractionDigits: 0,
    style: "currency",
  }).format(value);
}

function NumberField({
  compact = false,
  label,
  onChange,
  value,
}: {
  compact?: boolean;
  label: string;
  onChange: (value: number) => void;
  value: number;
}) {
  return (
    <label className={`grid gap-2 text-sm font-medium ${compact ? "" : "max-w-sm"}`}>
      {label}
      <input
        className="h-10 min-w-0 rounded-md border border-zinc-300 bg-white px-3"
        min={0}
        onChange={(event) => onChange(Number(event.target.value))}
        type="number"
        value={value}
      />
    </label>
  );
}

function MetricCard({
  helper,
  icon,
  label,
  value,
}: {
  helper: string;
  icon: React.ReactNode;
  label: string;
  value: string;
}) {
  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between gap-3">
        <CardTitle>{label}</CardTitle>
        <span className="text-emerald-700">{icon}</span>
      </CardHeader>
      <CardContent>
        <p className="text-2xl font-semibold md:text-3xl">{value}</p>
        <p className="mt-2 text-sm text-zinc-500">{helper}</p>
      </CardContent>
    </Card>
  );
}

function ChartCard({
  children,
  icon,
  title,
}: {
  children: React.ReactElement;
  icon: React.ReactNode;
  title: string;
}) {
  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between">
        <CardTitle>{title}</CardTitle>
        <span className="text-emerald-700">{icon}</span>
      </CardHeader>
      <CardContent className="h-72">
        <ResponsiveContainer height="100%" width="100%">
          {children}
        </ResponsiveContainer>
      </CardContent>
    </Card>
  );
}

function ResultRow({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex min-h-9 items-center justify-between gap-4 border-b border-zinc-100 pb-2 last:border-b-0">
      <span className="text-zinc-500">{label}</span>
      <span className="flex items-center gap-2 text-right font-medium">
        <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-700" />
        {value}
      </span>
    </div>
  );
}

function EmptyState() {
  return (
    <div className="flex min-h-44 items-center justify-center rounded-md border border-dashed border-zinc-300 bg-zinc-50 p-6 text-center">
      <p className="max-w-sm text-sm leading-6 text-zinc-500">
        Run EnergyIQ Analysis to see consumption, tariff, solar, savings, ROI,
        and environmental results in one dashboard.
      </p>
    </div>
  );
}

function ScenarioIcon({ icon }: { icon: Scenario["icon"] }) {
  if (icon === "business") return <Building2 className="h-4 w-4 text-emerald-700" />;
  if (icon === "apartment") return <Building2 className="h-4 w-4 text-emerald-700" />;
  return <HomeIcon className="h-4 w-4 text-emerald-700" />;
}

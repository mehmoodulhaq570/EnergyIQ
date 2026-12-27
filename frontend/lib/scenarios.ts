import type { AnalysisRequest } from "./types";

export interface Scenario {
  id: string;
  label: { en: string; ur: string };
  request: AnalysisRequest;
}

/** The same five scenarios are used by the backend scenario tests. */
export const scenarios: Scenario[] = [
  {
    id: "lahore-house",
    label: { en: "Lahore house, 2 ACs", ur: "لاہور کا گھر، 2 اے سی" },
    request: {
      profile: {
        location_city: "Lahore",
        property_type: "house",
        input_mode: "appliances",
        appliances: [
          { appliance_key: "air_conditioner", quantity: 2, hours_per_day: 9 },
          { appliance_key: "fan", quantity: 6, hours_per_day: 14 },
          { appliance_key: "refrigerator", quantity: 1, hours_per_day: 24 },
          { appliance_key: "led_light", quantity: 14, hours_per_day: 7 },
          { appliance_key: "water_pump", quantity: 1, hours_per_day: 1.5 },
          { appliance_key: "television", quantity: 2, hours_per_day: 5 },
          { appliance_key: "washing_machine", quantity: 1, hours_per_day: 1 },
          { appliance_key: "iron", quantity: 1, hours_per_day: 0.5 },
          { appliance_key: "electric_geyser", quantity: 1, hours_per_day: 1.5 },
        ],
      },
      solar: { goal: "max_savings" },
      save: true,
    },
  },
  {
    id: "karachi-apartment",
    label: { en: "Karachi apartment, 300 units", ur: "کراچی فلیٹ، 300 یونٹ" },
    request: {
      profile: { location_city: "Karachi", property_type: "apartment", input_mode: "monthly_kwh", monthly_kwh: 300 },
      solar: { goal: "fastest_payback", roof_area_m2: 25 },
      save: true,
    },
  },
  {
    id: "multan-protected",
    label: { en: "Multan home, protected (150 units)", ur: "ملتان، پروٹیکٹڈ (150 یونٹ)" },
    request: {
      profile: {
        location_city: "Multan",
        property_type: "house",
        input_mode: "monthly_kwh",
        monthly_kwh: 150,
        is_protected: true,
      },
      solar: { goal: "fastest_payback" },
      save: true,
    },
  },
  {
    id: "islamabad-shop",
    label: { en: "Islamabad shop, 500 units", ur: "اسلام آباد دکان، 500 یونٹ" },
    request: {
      profile: {
        location_city: "Islamabad",
        property_type: "small_business",
        input_mode: "monthly_bill",
        monthly_bill_pkr: 24000,
        connection_phase: "three",
      },
      solar: { goal: "max_savings", financing: { down_payment_percent: 30, markup_percent: 18, tenure_years: 3 } },
      save: true,
    },
  },
  {
    id: "quetta-history",
    label: { en: "Quetta house, past bills", ur: "کوئٹہ گھر، پچھلے بل" },
    request: {
      profile: {
        location_city: "Quetta",
        property_type: "house",
        input_mode: "history",
        history: [
          { month: 1, kwh: 520 },
          { month: 3, kwh: 330 },
          { month: 5, kwh: 360 },
          { month: 7, kwh: 470 },
          { month: 9, kwh: 340 },
          { month: 11, kwh: 430 },
        ],
      },
      solar: { goal: "max_independence", battery_kwh: 5, load_shedding_hours_per_day: 4 },
      save: true,
    },
  },
];

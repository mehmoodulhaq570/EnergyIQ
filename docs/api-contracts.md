# API Contracts

## Phase 0

### `GET /api/v1/health`

Response:

```json
{
  "status": "ok",
  "service": "energyiq-backend",
  "phase": "Phase 0 - Project Foundation"
}
```

## Phase 1

### `GET /api/v1/locations`

Returns supported Pakistani cities with province and coordinates.

### `GET /api/v1/appliances`

Returns the starter appliance catalog with default power, typical usage, and efficiency factor.

### `POST /api/v1/energy-profiles/preview`

Request:

```json
{
  "location_city": "Lahore",
  "property_type": "house",
  "input_mode": "appliances",
  "monthly_bill_pkr": null,
  "monthly_kwh": null,
  "appliances": [
    {
      "appliance_key": "air_conditioner",
      "quantity": 2,
      "hours_per_day": 8,
      "power_w": 1500
    }
  ]
}
```

## Phase 2

### `POST /api/v1/consumption/estimate`

Uses the same profile request shape as `energy-profiles/preview`, then returns the estimated daily/monthly kWh and appliance-level breakdown where available.

For bill-only input, Phase 2 uses a temporary `55 PKR/kWh` fallback. Phase 3 will replace this with the tariff engine.

## Phase 3

### `POST /api/v1/bills/estimate`

Request:

```json
{
  "monthly_kwh": 877.86,
  "customer_type": "residential",
  "is_protected": null,
  "include_placeholders": true
}
```

Response includes the selected slab, rate, fixed charge, energy charge, subtotal, estimated bill, and a `+10%` consumption forecast.

Tariff source: IESCO Tariff Guide, S.R.O No. 279(I)/2026, February 2026.

## Phase 4

### `POST /api/v1/solar/forecast`

Request:

```json
{
  "location_city": "Lahore",
  "system_capacity_kw": 7
}
```

Response includes city coordinates, peak sun hours, performance ratio, expected monthly generation, annual generation, and 12-month forecast points.

Phase 4 starts with a rule-based solar baseline. NASA POWER/PVGIS data and XGBoost/Joblib artifacts can later calibrate or replace this forecast while keeping the API stable.

## Phase 5

### `POST /api/v1/recommendations/solar`

Request:

```json
{
  "location_city": "Lahore",
  "monthly_consumption_kwh": 877.86,
  "current_monthly_bill_pkr": 49240,
  "customer_type": "residential",
  "cost_per_kw_pkr": 190000,
  "max_offset_ratio": 0.95,
  "co2_factor_kg_per_kwh": 0.42
}
```

Response includes recommended capacity, candidate comparison, bill after solar, monthly/annual savings, payback, ROI, and CO2 avoided.

## Phase 7

### `POST /api/v1/advisor/chat`

Request:

```json
{
  "question": "Why do I need this solar size?",
  "context": {
    "location_city": "Lahore",
    "property_type": "house",
    "input_mode": "appliances",
    "monthly_consumption_kwh": 877.86,
    "estimated_bill_pkr": 49240,
    "recommended_solar_kw": 7,
    "expected_solar_generation_kwh": 835.38,
    "bill_after_solar_pkr": 8200,
    "monthly_savings_pkr": 41040,
    "annual_savings_pkr": 492480,
    "payback_years": 2.7,
    "roi_percent": 37,
    "co2_avoided_kg_year": 4210
  }
}
```

Response includes the selected provider, answer, grounded fields, and notes. If no Gemini/Qwen key is configured, EnergyIQ uses a deterministic fallback advisor.

Response:

```json
{
  "location_city": "Lahore",
  "property_type": "house",
  "input_mode": "appliances",
  "data_readiness_score": 85,
  "next_engine": "Energy Consumption Engine",
  "message": "Energy profile accepted. Phase 2 will convert this into a real consumption estimate.",
  "accepted_appliances": 1
}
```

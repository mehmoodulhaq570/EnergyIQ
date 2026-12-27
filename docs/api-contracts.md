[EnergyIQ](../README.md) › [Docs](README.md) › API reference

# API contracts

Base path `/api/v1`. The full, always-current schema is in `frontend/lib/openapi.json`
(regenerate with `python backend/scripts/export_openapi.py`) and at `/docs` when the
backend runs outside production.

Money is in Pakistani rupees (`*_pkr`), energy in kWh, power in kW. Errors use FastAPI's
`{"detail": ...}` shape: a string, or a list of field errors for 422.

## Auth

Send `Authorization: Bearer <Supabase access token>` to save and read your own data. Without
a token the calculators work and nothing is saved. A token that fails to verify gives 401
(never silently anonymous). Routes that need an account return 503 when Supabase isn't set up.

## Routes

| Method | Path | Auth | Purpose |
| --- | --- | --- | --- |
| GET | `/health` | – | Status, version, Supabase, advisor provider, solar model |
| GET | `/locations` | – | 20 cities with DISCO and climate zone |
| GET | `/locations/resolve?latitude=&longitude=` | – | Nearest city for a point in Pakistan |
| GET | `/appliances` | – | Appliance catalog (power, hours, duty cycle, season profile) |
| GET | `/discos` | – | Electricity companies |
| POST | `/energy-profiles/preview` | – | Validate a profile and show how it will be read |
| POST | `/consumption/estimate` | – | 12-month consumption profile |
| POST | `/bills/estimate` | – | Bill for given units: line items, slab warning |
| POST | `/bills/reverse` | – | Units from a bill amount |
| POST | `/solar/forecast` | – | Monthly generation for a system size, P10/P90 |
| POST | `/recommendations/solar` | – | Best system size and financials |
| POST | `/analysis` | optional | Whole pipeline in one call; saved when signed in |
| GET | `/analyses` | required | Your saved analyses (summaries) |
| GET | `/analyses/{id}` | required | One saved analysis |
| DELETE | `/analyses/{id}` | required | Delete it |
| POST | `/analyses/{id}/share` | required | Create a share token |
| DELETE | `/analyses/{id}/share` | required | Stop sharing |
| GET | `/shared/{token}` | – | Read-only shared analysis (no id exposed) |
| POST | `/advisor/chat` | optional | One advisor answer |
| POST | `/advisor/chat/stream` | optional | Same, as server-sent events |
| GET | `/advisor/sessions/{id}` | required | Saved chat messages |
| GET | `/me` | required | The signed-in user |

## POST /analysis

```json
{
  "title": "Our house",
  "save": true,
  "profile": {
    "location_city": "Lahore",
    "property_type": "house",
    "input_mode": "monthly_bill",
    "monthly_bill_pkr": 18000,
    "reference_month": 7,
    "is_protected": null,
    "connection_phase": "single",
    "is_tax_filer": true
  },
  "solar": {
    "goal": "max_savings",
    "metering_mode": "net_billing",
    "battery_kwh": 0,
    "roof_area_m2": 40,
    "financing": { "down_payment_percent": 20, "markup_percent": 18, "tenure_years": 5 }
  }
}
```

`input_mode` is one of `monthly_bill`, `monthly_kwh`, `appliances` (with `appliances:
[{appliance_key, quantity, hours_per_day, power_w?}]`) or `history` (with `history:
[{month, kwh | bill_pkr}]`). Instead of `location_city`, send `latitude` and `longitude`.

The response (`AnalysisResponse`) contains `readiness`, `consumption`, `bill`,
`yearly_bill_pkr`, `average_monthly_bill_pkr`, `solar_forecast`, `recommendation` (with
`candidates`, `monthly_detail`, `cash_flow`, `battery_options`, `loan`, `cost_breakdown`,
`reasons`, `assumptions`), `advisor_context`, and `id`/`saved`/`share_token`/`created_at`.

## Advisor streaming

`POST /advisor/chat/stream` takes `{question, context, history?, language?, analysis_id?,
session_id?}` and returns `text/event-stream`:

```
event: meta   data: {"event":"meta","provider":"gemini"}
event: token  data: {"event":"token","text":"EnergyIQ "}
event: done   data: {"event":"done","replace":false,"answer":"...","grounded":true,
                     "tools_used":[],"session_id":null, ...}
```

When `replace` is true, the client must show `answer` instead of the streamed text: the
streamed answer used a number EnergyIQ could not confirm.

## Limits

120 requests a minute per client (20 for the advisor), 256 KB request bodies. Over the
limit: 429 with `Retry-After`.

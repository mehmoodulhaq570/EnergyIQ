# Architecture

EnergyIQ has one rule: **the engines calculate every number; the AI only explains them.**

```
Browser (Next.js 16, React 19)
  │  /analyze form → POST /api/v1/analysis
  │  /results dashboard, /advisor chat (server-sent events)
  ▼
FastAPI backend (/api/v1)
  ├─ ProtectionMiddleware: rate limits, 256 KB body limit, security headers
  ├─ auth: Supabase JWT (HS256 secret or JWKS), optional; bad token = 401
  ├─ services/analysis.run_analysis — the full pipeline:
  │    catalog.resolve_location   city or lat/lon → nearest city, DISCO, climate zone
  │    consumption                appliances / bill / units / past bills → 12-month profile
  │    bill                       NEPRA uniform tariff + charges → line items, slab warning
  │    solar (+ solar_model)      monthly kWh per kW, P10/P90; ML bundle if present
  │    recommendation + finance   hourly typical-day simulation per month, battery,
  │                               net billing/metering, 25-year cash flow, NPV, IRR, loan
  │    readiness                  data-quality score
  ├─ repository: SupabaseRepository (RLS, per-user client) | InMemoryRepository (dev only)
  └─ advisor: Gemini or Qwen with what-if tools → grounding check → fallback text
       ▲
Supabase Postgres (optional): energy_profiles, analyses, chat_sessions, chat_messages
```

## Request flow for one analysis

1. The browser sends an `AnalysisRequest` (`profile` + `solar` preferences).
2. `run_analysis` resolves the location, builds a 12-month consumption profile
   (from appliances with season profiles and duty cycles, a bill run backwards through
   the tariff, monthly units, or a fit to past bills), and prices each month.
3. The solar engine gives monthly generation per kW: peak sun hours × days × performance
   ratio × seasonality × temperature derate × orientation × shading, or a trained XGBoost
   model when `ml/models/solar_xgb.joblib` exists (synthetic models are refused in production).
4. The recommendation engine tries sizes in 0.5 kW steps (capped by 120% of yearly use,
   roof area, sanctioned load and property limits), simulates a typical day each month hour
   by hour with the battery, applies the metering rules, and ranks by the chosen goal.
5. The response includes everything the dashboard draws plus an `advisor_context`.
   If the user is signed in, it is saved (the request and the full result as JSON).

## Advisor

- The provider (Gemini first, Qwen as an alternative) gets the user's numbers and two
  tools — `simulate_solar_system` and `estimate_bill` — that call the same engines, so
  "what if 3 kW?" is answered with real calculations.
- Every number in the answer is checked against the context and tool results
  (tolerance: the larger of 0.51 or 2.5%). If any number can't be confirmed, the answer is
  replaced with the built-in template answer and the UI says so.
- With no API key, or when the provider fails, the built-in advisor answers in English or Urdu.

## Frontend

- `app/` routes; data comes only from the backend through `lib/api.ts`, whose types are
  generated from the backend's OpenAPI schema (`npm run gen:api`; CI fails on drift).
- English and Urdu (right-to-left), dark mode with no flash, print stylesheet for PDF,
  chart table views and screen-reader summaries.
- Without Supabase settings the latest report is kept in `localStorage` and nothing is saved.

## Deployment

Nginx (HTTPS, Let's Encrypt) routes `/api/` to the backend and everything else to the
frontend on one domain. See `docs/deploy-alibaba.md`.

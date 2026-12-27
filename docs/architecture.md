[EnergyIQ](../README.md) › [Docs](README.md) › Architecture

# Architecture

EnergyIQ has one rule: **the engines calculate every number; the AI only explains them.**

```mermaid
flowchart TB
    subgraph Browser["Browser — Next.js 16 / React 19"]
        W["/analyze form"] --> R["/results dashboard"]
        R --> C["/advisor chat"]
    end
    subgraph API["FastAPI — /api/v1"]
        MW["ProtectionMiddleware<br/>rate limits · body limit · headers"]
        AU["Auth<br/>Supabase JWT, optional"]
        RA["run_analysis"]
        AD["Advisor<br/>Gemini / Qwen + tools + grounding"]
        RP["Repository<br/>Supabase (RLS) or in-memory (dev)"]
    end
    subgraph Engines
        L["catalog<br/>location, DISCO, climate zone"]
        CO["consumption<br/>12-month profile"]
        B["bill<br/>NEPRA tariff + charges"]
        S["solar<br/>baseline or XGBoost"]
        RE["recommendation + finance<br/>hourly simulation, NPV, IRR, loan"]
    end
    W -- "POST /analysis" --> MW --> AU --> RA
    C -- "POST /advisor/chat/stream (SSE)" --> MW
    MW --> AD
    RA --> L --> CO --> B --> S --> RE
    AD -- "what-if tools" --> RE
    RA --> RP
    AD --> RP
    RP -.-> DB[("Supabase Postgres")]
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

```mermaid
sequenceDiagram
    participant U as Browser
    participant A as Advisor
    participant P as Gemini / Qwen
    participant E as Engines
    U->>A: question + advisor_context
    A->>P: prompt with the user's numbers and tools
    P-->>A: tool call (e.g. simulate_solar_system 3 kW)
    A->>E: run the engine
    E-->>A: real result
    A->>P: tool result
    P-->>U: streamed tokens
    A->>A: check every number against context + tool results
    A-->>U: done (replace = true if a number couldn't be confirmed)
```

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

# Development Phases

## Phase 0 - Project Foundation

Create the repository structure, Next.js frontend, FastAPI backend, Docker setup, environment variables, and a basic frontend/backend connection.

## Phase 1 - Data & Database Foundation

Define Supabase schema, energy profile data contracts, appliance data, location data, and initial persistence strategy.

Current Phase 1 vertical slice:

- `GET /api/v1/locations`
- `GET /api/v1/appliances`
- `POST /api/v1/energy-profiles/preview`
- Frontend onboarding form for city, property type, input mode, bill, kWh, and appliances

## Phase 2 - Energy Consumption Engine

Estimate kWh from appliance counts, rated power, usage hours, duty cycles, or direct user-provided consumption.

## Phase 3 - Pakistan Electricity Bill Engine

Convert consumption into realistic bill estimates using configurable Pakistan tariff files.

Current Phase 3 tariff source:

- IESCO Tariff Guide, S.R.O No. 279(I)/2026, February 2026
- Base tariff and fixed charge are included
- GST is included as a clearly marked placeholder
- FPA, QTA, meter rent, TV fee, arrears, and distributor-specific adjustments remain future line items

## Phase 4 - Solar Data Pipeline + ML

Collect NASA POWER/PVGIS data, engineer features, train XGBoost models, evaluate, and store artifacts with Joblib.

Current Phase 4 vertical slice:

- `POST /api/v1/solar/forecast`
- City-level peak sun hour assumptions
- Monthly seasonal generation forecast
- Stable API boundary for later NASA POWER/PVGIS/XGBoost integration

## Phase 5 - Solar Recommendation + ROI

Evaluate solar capacities, estimate generation, savings, payback, ROI, grid dependency, and CO2 avoided.

Current Phase 5 vertical slice:

- `POST /api/v1/recommendations/solar`
- Candidate systems from 3 kW to 10 kW
- Uses Phase 3 bill engine and Phase 4 solar forecast
- Calculates savings, payback, ROI, and CO2 avoided

## Phase 6 - Dashboard + Visualization

Build the product dashboard with consumption, bill, solar, savings, ROI, appliance breakdown, and environmental charts.

## Phase 7 - AI Energy Advisor

Integrate Gemini/Qwen as a grounded explanation layer over EnergyIQ results.

Current Phase 7 vertical slice:

- `POST /api/v1/advisor/chat`
- Structured EnergyIQ context contract
- Provider config through `AI_PROVIDER`, `GEMINI_API_KEY`, and `QWEN_API_KEY`
- Deterministic fallback response when no model key is available

## Phase 8 - Integration + Testing

Test the full flow across representative Pakistani household and small business scenarios.

## Phase 9 - Alibaba Cloud Deployment + Demo

Containerize, configure production environment variables, deploy frontend/backend, and prepare demo flows.

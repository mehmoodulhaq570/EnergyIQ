[EnergyIQ](../README.md) › [Docs](README.md) › Original build plan

# EnergyIQ — Original build plan

> **Historical record.** This is the plan the project was built from (milestones M1–M10, all
> delivered). It describes the repository as it was before the rebuild. For current status
> see [roadmap.md](roadmap.md); for how the system works see [architecture.md](architecture.md).

Predict. Optimize. Save.

This plan takes the repository from its current state (Phase 0–7 "vertical slices") to a
complete, tested, deployable product. Each milestone lists what gets built, which files
change, and how we know it's done. Work happens on branch `claude/adoring-gates-72oiod`,
one commit per milestone.

---

## 0. Where things stand today

**Working**
- FastAPI backend with 8 endpoints: health, locations, appliances, profile preview,
  consumption estimate, bill estimate, solar forecast, solar recommendation, advisor chat.
- Next.js single-page frontend that chains those calls and shows charts (Recharts).
- JSON data: 11 cities, 15 appliances, IESCO residential + commercial tariffs, solar assumptions.
- 10 backend tests, all passing.

**Not built / broken**
| # | Problem | Where |
|---|---------|-------|
| 1 | AI advisor never calls Gemini/Qwen — template answers only | `backend/app/services/advisor.py` |
| 2 | Supabase writes use the service-role key, have no `user_id`, swallow errors | `backend/app/services/consumption.py` |
| 3 | No auth, no RLS policies in the schema | `docs/supabase-schema.sql` |
| 4 | Bill "before solar" may be protected, "after solar" is forced unprotected → wrong savings for small users | `backend/app/services/recommendation.py` |
| 5 | Whole bill charged at one slab rate; FPA, QTA, meter rent, TV fee, ED missing | `backend/app/services/bill.py`, `data/tariffs/` |
| 6 | Readiness score has two dead/incorrect bonuses | `backend/app/api/energy_profiles.py` |
| 7 | Health endpoint returns raw exception text | `backend/app/api/health.py` |
| 8 | `run_schema.py` hardcodes a real Supabase project ref; splits SQL on `;` | `backend/run_schema.py` |
| 9 | **Backend Docker image can't find `data/`** (only `app/` is copied; `DATA_DIR` resolves to `/data`) | `backend/Dockerfile`, `docker/docker-compose.yml` |
| 10 | `NEXT_PUBLIC_API_URL` set at container runtime, but Next.js inlines it at build time | `docker/docker-compose.yml`, `frontend/Dockerfile` |
| 11 | `frontend/.env.example` referenced in README but missing; README Windows-only; stray root `main.py`, root `package.json` | repo root |
| 12 | Whole UI is one 1,200-line `page.tsx`; no routing, no saved history | `frontend/app/page.tsx` |
| 13 | Solar forecast is a flat sun-hours formula; no ML yet | `backend/app/services/solar.py` |
| 14 | Tests only cover happy paths; no frontend tests, no CI | `backend/tests/` |

---

## 1. Guiding rules (unchanged from the project's own design)

1. **Engines calculate, AI explains.** Every number shown comes from a deterministic or ML
   engine. The LLM only receives structured results and is instructed not to invent figures.
2. **Data lives in versioned files** (`data/`), with source + effective date on every tariff.
3. **The app works with zero external services.** No Supabase → no persistence, still fully
   usable. No LLM key → fallback advisor. No ML model file → baseline solar formula.
4. **Every engine has tests** with hand-checked numbers.

---

## Milestone 1 — Fix bugs & clean the foundation

**Goal:** everything that exists today is correct, safe and runs in Docker.

Tasks
- [ ] Fix Docker data path: build backend with repo-root context, copy `data/` into the image,
      make `DATA_DIR` configurable via env var `ENERGYIQ_DATA_DIR`.
- [ ] Fix frontend API URL: pass `NEXT_PUBLIC_API_URL` as a Docker build arg.
- [ ] Health endpoint: return `"error"` only; log the exception server-side.
- [ ] Replace silent `except: pass` with `logging` (add a `app/core/logging.py`).
- [ ] Readiness score: remove the always-true `positive_value` bonus; make `detailed_usage`
      count appliances whose hours differ from the catalog default.
- [ ] Recommendation: use the same protected/unprotected status for the before- and
      after-solar bill (derive from the user's profile, not hardcoded `False`).
- [ ] `run_schema.py`: read `SUPABASE_URL` from `.env` only (no hardcoded project ref),
      run the whole SQL file in one `execute` instead of naive `;` splitting.
- [ ] Add `frontend/.env.example`; rewrite README setup for macOS/Linux **and** Windows.
- [ ] Remove root `main.py` and root `package.json`/`package-lock.json` (Supabase JS deps
      move into `frontend/package.json` in Milestone 4).
- [ ] Fill `pyproject.toml` description.

Done when: `docker compose up` serves a working app at :3000; all tests pass; new tests
cover the protected-user savings case and readiness scoring.

---

## Milestone 2 — Accurate Pakistan bill engine

**Goal:** bill estimates that look like a real DISCO bill.

Tasks
- [ ] Extend tariff JSON schema: `fpa_pkr_per_kwh`, `qta_pkr_per_kwh`, `electricity_duty_percent`,
      `gst_percent`, `tv_fee_pkr`, `meter_rent_pkr`, `income_tax_threshold`, each with source + date.
- [ ] Line items in the response: energy charge, fixed charge, FPA, QTA, ED, GST, TV fee,
      meter rent — every one flagged `official` or `assumed`.
- [ ] Support all DISCOs: LESCO, IESCO, MEPCO, FESCO, GEPCO, PESCO, HESCO, QESCO, SEPCO,
      TESCO, K-Electric. Map each city in `pakistan_locations.json` to its DISCO.
      (Base tariff is uniform NEPRA for the 10 public DISCOs; K-Electric gets its own file.)
- [ ] Protected-status input: user can say "my last 6 months were all ≤ 200 units"; default stays as today.
- [ ] Single-phase / three-phase choice (affects minimum charge).
- [ ] Rewrite bill→kWh reverse calculation to invert the full bill (all line items), using
      binary search over kWh instead of per-slab guessing.
- [ ] Tests: hand-calculated bills at every slab edge (100/101, 200/201, 700/701), protected vs
      unprotected, commercial, K-Electric, and reverse-calc round trips (kWh → bill → kWh within 1%).

Done when: a user's bill amount round-trips to kWh and back within 1%, and line items match a
worked example from a published tariff.

> ⚠️ I can't download official tariff PDFs from this sandbox (nepra.org.pk / DISCO sites are not
> on the network allowlist). I'll build the structure with today's IESCO numbers and mark new
> fields `assumed` — **you'll need to check/fill the current FPA/QTA values**, or allow those hosts.

---

## Milestone 3 — Better consumption engine

Tasks
- [ ] Expand appliance catalog (~35 items): inverter vs non-inverter AC (1/1.5/2 ton), UPS/inverter
      charging losses, water pump, geyser (electric), iron, washing machine, microwave, LED/tube
      lights, TV, laptop/PC, router, EV charger, commercial items (freezer, POS, compressor).
- [ ] Duty cycle per appliance (fridge/AC compressors don't run 100% of the time).
- [ ] Seasonal usage: summer/winter hours per appliance → 12-month consumption profile
      (Pakistan AC load in Jun–Aug vs Dec–Jan is very different).
- [ ] Monthly bill/kWh history input (up to 12 months) → use the real seasonal curve.
- [ ] Return a 12-month consumption forecast that the bill and solar engines both use.
- [ ] Tests for duty-cycle math, seasonal profile, and history-based input.

Done when: the dashboard shows a believable summer-peak/winter-low curve for a Lahore house.

---

## Milestone 4 — Auth & persistence (Supabase)

Tasks
- [ ] Final schema migration (`docs/supabase-schema.sql` → `supabase/migrations/001_init.sql`):
      `user_id` on every user table, `updated_at` triggers, indexes, and **RLS policies**
      (users read/write only their own rows; `appliances` is public read).
- [ ] Frontend: Supabase Auth (email magic link + Google) using `@supabase/ssr`.
- [ ] Backend: verify the Supabase JWT on each request (`Authorization: Bearer`), get `user_id`.
      Use the anon client + user JWT for user-scoped writes so RLS applies; keep service-role
      only for seeding scripts.
- [ ] Anonymous mode keeps working (calculate without saving).
- [ ] New endpoints: `GET/POST/DELETE /api/v1/profiles`, `GET /api/v1/profiles/{id}/results`,
      persist bill, solar prediction, recommendation, and chat messages.
- [ ] Tests with Supabase mocked; persistence failures logged, never break the response.

Done when: a signed-in user can save a profile, reload the page, and see their past analyses.

---

## Milestone 5 — Solar data pipeline + ML (Phase 4 proper)

Tasks
- [ ] `ml/data/fetch_nasa_power.py`: download daily irradiance (GHI), temperature, cloud cover
      for each city, 2005–2025, from NASA POWER; also PVGIS monthly PV output for comparison.
- [ ] `ml/features/`: build features (month, day-of-year, lat/lon, GHI, temperature, clear-sky index).
- [ ] `ml/train/train_solar.py`: XGBoost model for kWh/kWp/day; baseline = pvlib physics model.
- [ ] `ml/evaluate/`: MAE/MAPE vs PVGIS per city, saved as a JSON report.
- [ ] Save model with Joblib to `ml/models/solar_xgb.joblib` (+ metadata: version, train dates, metrics).
- [ ] Backend loads the model if present, else falls back to today's formula. Response says
      which one was used (`model_version`) and returns a P10/P50/P90 range.
- [ ] Panel inputs: tilt, azimuth, shading %, panel degradation (0.5%/yr).
- [ ] Add any Pakistani city by lat/lon (not just the 11 listed).

Done when: model beats the flat formula on MAPE for all 11 cities, and the API reports it.

> ⚠️ `power.larc.nasa.gov` and `re.jrc.ec.europa.eu` (PVGIS) aren't reachable from this
> sandbox. Either allow those two hosts, or I write the scripts and you run the download once
> and commit the CSVs (small: ~11 cities × 20 years).

---

## Milestone 6 — Solar recommendation + full ROI

Tasks
- [ ] Candidate sizes 1–20 kW in 0.5 kW steps (and up to 50 kW for business).
- [ ] Hourly self-consumption model: daytime vs night load split; only daytime usage offsets
      directly, surplus is exported.
- [ ] Net metering: export at NEPRA buyback rate (configurable), import at retail; also a
      "no net metering / gross metering" option.
- [ ] Battery option: size in kWh, cost, backup hours during load-shedding.
- [ ] Costs: panels, inverter (on-grid / hybrid), structure, installation; inverter
      replacement in year 10–12; panel degradation; tariff escalation %/yr.
- [ ] Financials over 25 years: payback, ROI, NPV, IRR, cumulative cash-flow chart data.
- [ ] Financing option: bank loan with markup rate and tenure → monthly installment vs savings.
- [ ] Rooftop space limit (m² → max kW).
- [ ] Ranking: user picks goal — fastest payback / max 25-year savings / max independence.
- [ ] Tests: hand-checked NPV/IRR, net-metering export credit, battery case.

Done when: the recommendation explains *why* a size wins and shows a 25-year cash-flow.

---

## Milestone 7 — Frontend rebuild & dashboard (Phase 6)

Tasks
- [ ] Split `page.tsx` into routes and components:
  - `/` landing page
  - `/analyze` step-by-step wizard (location → property → usage → solar preferences)
  - `/results/[id]` dashboard
  - `/history` saved analyses (signed-in)
  - `/advisor` full chat
- [ ] Typed API client (`frontend/lib/api.ts`) generated from the FastAPI OpenAPI schema.
- [ ] Backend endpoint `POST /api/v1/analysis` that runs the whole pipeline in one call
      (removes the 5-request waterfall in the browser).
- [ ] Dashboard charts: 12-month consumption, bill line-item breakdown, appliance share,
      monthly solar vs demand, candidate comparison, 25-year cash-flow, CO2 avoided.
- [ ] Export results as PDF; shareable read-only link.
- [ ] Urdu / English toggle; PKR formatting (lakh/crore); mobile-first layout; dark mode.
- [ ] Accessibility: keyboard navigation, labels, chart text alternatives.
- [ ] Loading, empty and error states for every screen.

Done when: the full flow works on a phone screen, and a saved analysis opens from `/history`.

---

## Milestone 8 — Real AI advisor (Phase 7 proper)

Tasks
- [ ] Provider interface `AdvisorProvider` with `GeminiProvider`, `QwenProvider`
      (DashScope, OpenAI-compatible API) and `FallbackProvider`.
- [ ] System prompt: Pakistan energy expert; must only use numbers from the supplied context;
      say "I don't have that number" otherwise; answer in the user's language (English/Urdu).
- [ ] Context = full analysis JSON (consumption, bill line items, solar, candidates, ROI).
- [ ] Grounding check: scan the answer for numbers; any number not in the context (within
      rounding) → regenerate once, then fall back to the template answer.
- [ ] Streaming responses (server-sent events) to the chat UI.
- [ ] Conversation memory stored in `chat_sessions` / `chat_messages`.
- [ ] Suggested questions; "what-if" tools: the LLM can call the engines
      (e.g. "what if I add a 5 kWh battery?") instead of guessing.
- [ ] Timeouts, retries, per-user rate limit, cost logging.
- [ ] Tests with providers mocked; a grounding test that rejects invented numbers.

Done when: with a key set, answers come from Gemini/Qwen, quote only real numbers, and stream.

> ⚠️ I need to know **which provider is primary** (see Decisions). The Gemini/DashScope API
> hosts may also need allowing for live testing here; the code and mocked tests don't.

---

## Milestone 9 — Integration, testing & CI (Phase 8)

Tasks
- [ ] Scenario fixtures: Karachi apartment (K-Electric, 300 units), Lahore house (900 units, 2 ACs),
      Multan protected home (150 units), Islamabad shop (commercial 500 units), Quetta house.
- [ ] Backend: unit tests per engine, API tests per endpoint, property tests on the bill engine,
      ≥ 85% coverage.
- [ ] Frontend: component tests (Vitest + Testing Library) and Playwright end-to-end for the
      full wizard → dashboard → advisor flow.
- [ ] Lint/format: ruff + mypy (backend), ESLint + TypeScript strict (frontend).
- [ ] GitHub Actions: lint, tests, Docker build on every push/PR.
- [ ] API rate limiting, input size limits, CORS config per environment, security headers.

Done when: CI is green and the 5 scenarios produce stable, reviewed outputs.

---

## Milestone 10 — Deployment & demo (Phase 9)

Tasks
- [ ] Production Dockerfiles (non-root user, healthchecks, small images, Next.js standalone output).
- [ ] `docker-compose.prod.yml` with Nginx reverse proxy + HTTPS (Let's Encrypt).
- [ ] Alibaba Cloud guide: ECS instance or ACK, Container Registry (ACR), env vars, domain, SSL;
      optional deploy workflow in GitHub Actions pushing to ACR.
- [ ] Structured logging + error tracking hook; `/api/v1/health` with version + model version.
- [ ] Seed/demo data and a scripted demo walkthrough (`docs/demo.md`).
- [ ] Update all docs: architecture, API contracts (from OpenAPI), schema, phases.

Done when: one documented command sequence deploys the app on a fresh Alibaba Cloud server.

> ⚠️ I can't log in to your Alibaba Cloud account from here. I'll prepare everything; you
> run the final deploy (or give the session access).

---

## Build order & rough size

| Order | Milestone | Depends on | Size |
|-------|-----------|------------|------|
| 1 | M1 Fixes & cleanup | — | S |
| 2 | M2 Bill engine | M1 | M |
| 3 | M3 Consumption engine | M1 | M |
| 4 | M6 Recommendation + ROI | M2, M3 | L |
| 5 | M5 Solar ML | M1 (data access) | L |
| 6 | M4 Auth & persistence | M1 | M |
| 7 | M7 Frontend & dashboard | M2–M6 | L |
| 8 | M8 AI advisor | M7 | M |
| 9 | M9 Testing & CI | all | M |
| 10 | M10 Deployment | M9 | M |

M5 can run in parallel with M2–M4 if the NASA/PVGIS data is available.

---

## Decisions I need from you before starting

1. **AI provider:** Gemini first, Qwen first, or both behind a switch? (Plan assumes both, Gemini default.)
2. **Accounts:** require sign-in to save, with anonymous calculation allowed? (Plan assumes yes.)
3. **Supabase project:** use your existing project, or keep everything mockable until you connect it?
4. **External data:** allow NASA POWER, PVGIS, and NEPRA hosts in this environment, or will you
   download the data yourself?
5. **Urdu UI:** in scope now, or later?
6. **Scope:** all 10 milestones, or stop after a milestone (e.g. M1–M7 for a demo) first?

## Not in this plan (unless you ask)
- Native mobile apps
- Smart-meter / IoT live data
- Installer marketplace or payments
- Multi-tenant admin dashboard

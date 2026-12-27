# CLAUDE.md — EnergyIQ project memory

Read this first in every new session. It records where the project stands, how to work on
it, and what's left. Keep it up to date when something important changes.

## Where things stand (last updated 2026-12-27)

- All ten milestones of the [original plan](docs/plan.md) are built, tested and merged to
  `main` (PR #1: the full build, PR #2: README/docs layout and a mobile layout fix).
- CI (GitHub Actions) is green on `main`: backend, frontend, API type drift check,
  Playwright end-to-end, synthetic ML smoke test, Docker builds.
- Backend: 132 pytest tests, 92% coverage. Frontend: 37 Vitest tests, 86% lines, plus
  Playwright end-to-end on desktop and mobile.
- Current status table and owner to-dos: [docs/roadmap.md](docs/roadmap.md).

## Open work, in order

1. **Train the real solar model (blocked on PVGIS).**
   - NASA POWER downloads fine. PVGIS (`re.jrc.ec.europa.eu`) was down on 2026-12-27: every
     API call 302-redirected to
     `joint-research-centre.ec.europa.eu/temporary-unavailability-services_en`.
   - Check it first:
     `curl -s -o /dev/null -w "%{http_code} %{redirect_url}\n" "https://re.jrc.ec.europa.eu/api/v5_3/PVcalc?lat=31.5&lon=74.3&peakpower=1&loss=14&outputformat=json"`
     (200 = back; 302 to the unavailability page = still down).
   - When it's back, from the repo root:
     ```bash
     pip install -r backend/requirements-ml.txt
     python ml/data/fetch_nasa_power.py
     python ml/data/fetch_pvgis.py
     python ml/features/build_features.py
     python ml/train/train_solar.py      # refuses to run if < 10 cities have PVGIS data
     python ml/evaluate/evaluate_solar.py
     ```
   - The model must beat the baseline in `ml/reports/` before it is used. Then commit
     `ml/reports/`, and either commit `ml/models/solar_xgb.joblib` (remove its line from
     `.gitignore`) or copy it to the server's `ml/models/`. `/api/v1/health` then shows the
     model version, and the dashboard shows "Solar model: ml".
   - Raw data is gitignored and was lost with the old session; downloading it again takes
     about two minutes.
   - Network: the cloud environment **"EnergyIQ"** (personal) allows `power.larc.nasa.gov`
     and `re.jrc.ec.europa.eu`. Start sessions on that environment; the Default environment
     blocks both hosts.
2. **Owner tasks (need their accounts, not code):**
   - Make the GitHub repo private (the session's GitHub proxy refuses settings changes):
     Settings → General → Danger Zone → Change repository visibility → Make private.
   - Check the bill charges marked "assumed" (FPA, QTA, duty, GST, TV fee, meter rent) in
     `data/tariffs/` against a current bill.
   - Create the Supabase project and apply `supabase/migrations/001_init.sql`
     ([docs/supabase-schema.md](docs/supabase-schema.md)).
   - Add `GEMINI_API_KEY` or `QWEN_API_KEY` to `backend/.env`.
   - Deploy to Alibaba Cloud ([docs/deploy-alibaba.md](docs/deploy-alibaba.md)).
3. **Ideas for later** (not started): listed at the end of [docs/roadmap.md](docs/roadmap.md).

## Rules from the owner

- **Don't store anything in connectors** (no claude-artifacts, Claude Docs, Google Drive
  and so on). Keep everything in the repo and git.
- Work on a `claude/...` branch, open a PR, and merge only when the owner asks.
- Don't put model names or IDs in commits, code or docs.
- Keep the owner's personal details (email etc.) out of code, commits and outside requests.

## Key design decisions

- **The engines calculate every number; the AI only explains them.** The advisor's
  answers are number-checked (`backend/app/services/grounding.py`); unconfirmed answers are
  replaced with the built-in template answer.
- AI: Gemini first, Qwen as an alternative, built-in advisor when no key is set.
- Sign-in is needed only to save; anonymous calculation works. Supabase is optional; without
  it the backend uses an in-memory repository in development and saves nothing in production.
- Urdu (right-to-left) is fully supported in the UI and advisor.
- Bill: NEPRA uniform tariff, single applicable slab; protected status ≤200 units, kept
  after solar. Export under net billing earns a flat Rs 10/kWh (not escalated).
- Recommendation sizes are capped at 120% of yearly use, roof area (6.5 m²/kW),
  sanctioned load and property maximum.

## How to work on it

**Setup**
```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r backend/requirements.txt -r backend/requirements-dev.txt
cd frontend && npm ci
```

**Checks to run before pushing**
```bash
# from repo root
ruff check backend ml && ruff format --check backend ml
(cd backend && mypy --config-file ../pyproject.toml app && pytest -q --cov=app)
# from frontend/
npm run lint && npm run typecheck && npx vitest run
PYTHON=../.venv/bin/python npx playwright test --trace off   # starts both servers itself
```

**After changing backend schemas:**
`python backend/scripts/export_openapi.py && (cd frontend && npm run gen:api)`. CI fails if
`frontend/lib/openapi.json` or `frontend/lib/api-types.ts` are out of date.

**Golden scenarios:** `backend/tests/fixtures/scenarios.json` must match
`frontend/lib/scenarios.ts` (a frontend test checks this). After an intended engine change,
regenerate with `UPDATE_GOLDEN=1 pytest tests/test_scenarios.py` from `backend/`.

## Gotchas learned the hard way

- **Next.js 16** has breaking changes (async params, `proxy` instead of middleware, no
  `next lint`). Read `frontend/node_modules/next/dist/docs/` before writing frontend code
  (see `frontend/AGENTS.md`).
- `openapi-typescript` must run with `--default-non-nullable false` (already in
  `npm run gen:api`), or request fields with defaults become required.
- Grid children need `min-width: 0` (global rule in `frontend/app/globals.css`), or wide
  tables make the page scroll sideways on phones. The e2e test checks this.
- Playwright: use `getByLabel("City", { exact: true })`; Next's route announcer is also a
  `role="alert"`, so match error messages by text.
- Rate limiting reads `X-Forwarded-For` only behind `TRUSTED_PROXY_COUNT` proxies (1 in
  production behind Nginx), from the right.
- The production Nginx config listens on IPv4 only; add `[::]` listens if the server has IPv6.
- Docker builds inside the cloud sandbox need its proxy CA: build with a temporary copy of
  the Dockerfile that adds `COPY --from=ca ca-bundle.crt` and
  `--build-context ca=/root/.ccr --network host`. Don't change the real Dockerfiles for this.
- Use `xgboost-cpu`, not `xgboost` (the GPU wheel pulls in hundreds of MB of NVIDIA libraries).

## Map of the repo

| Path | What |
| --- | --- |
| `backend/app/services/` | Engines: `consumption`, `bill`, `solar`, `solar_model`, `recommendation`, `finance`, `analysis` (pipeline), `advisor`, `llm`, `grounding`, `repository` |
| `backend/app/api/` | Routes under `/api/v1` |
| `data/` | Tariffs, charges, cities, appliances, solar and cost assumptions (JSON) |
| `ml/` | Data download, features, training, evaluation |
| `frontend/app/`, `frontend/components/`, `frontend/lib/` | Pages, UI, API client, i18n, wizard logic |
| `supabase/migrations/` | Database schema with row-level security |
| `docker/`, `deploy/`, `.github/workflows/` | Compose files, Nginx and Let's Encrypt, CI and manual deploy |
| `docs/` | Architecture, API, database, deployment, roadmap, demo, original plan |

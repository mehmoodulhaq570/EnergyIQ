# EnergyIQ

**Predict. Optimize. Save.** Electricity and solar planning for homes and small businesses
in Pakistan.

EnergyIQ estimates a home's electricity use month by month, prices it with the NEPRA
tariff slabs and the charges on a real bill, finds the solar system (and battery) that fits
your goal, roof and budget, and lets you ask an AI advisor about it in English or Urdu.

**The engines calculate every number; the AI only explains them.** Every number in an AI
answer is checked against EnergyIQ's own results, and an answer with numbers that can't be
confirmed is replaced.

## What it does

- **Four ways to describe usage**: a monthly bill, monthly units, past bills, or a list of
  appliances. Seasonal profiles for four climate zones turn one month into a full year.
- **Real bill maths**: uniform tariff slabs, protected/unprotected status, fixed charges,
  FPA, electricity duty, GST, TV fee, meter rent, non-filer tax, and a warning when you're
  close to the next slab.
- **Solar forecast**: per-city sun hours, temperature, orientation and shading, with a
  P10–P90 range. An optional XGBoost model trained on NASA POWER and PVGIS data replaces
  the baseline when you train one.
- **Recommendation**: an hour-by-hour simulation of a typical day each month, battery
  storage, net billing or net metering, 25-year cash flow, payback, NPV, IRR and bank-loan
  installments, with plain-language reasons.
- **AI advisor**: Gemini or Qwen, streaming, with what-if tools that rerun the engines.
  Works without an API key using the built-in advisor.
- **Web app**: step-by-step form, dashboard with accessible charts, Urdu (right-to-left),
  dark mode, PDF export, optional sign-in with saved history and share links.

## Repository layout

| Folder | Contents |
| --- | --- |
| `backend/` | FastAPI app (`app/`), tests, Dockerfile, admin scripts |
| `frontend/` | Next.js 16 app, Vitest and Playwright tests, Dockerfile |
| `data/` | Cities, tariffs, bill charges, appliances, solar and cost assumptions |
| `ml/` | Solar model pipeline: data download, features, training, evaluation |
| `supabase/` | Database schema with row-level security |
| `docker/` | Local and production Compose files |
| `deploy/` | Nginx config, Let's Encrypt setup, production env example |
| `docs/` | Architecture, API, schema, deployment, demo |

## Run it locally

You need Python 3.12+ and Node.js 22.

### Backend

macOS / Linux:

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
cp .env.example .env
uvicorn app.main:app --reload
```

Windows (PowerShell):

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt -r requirements-dev.txt
copy .env.example .env
uvicorn app.main:app --reload
```

The API runs at http://localhost:8000 (interactive docs at http://localhost:8000/docs).

### Frontend

```bash
cd frontend
cp .env.example .env.local      # Windows: copy .env.example .env.local
npm install
npm run dev
```

Open http://localhost:3000.

### Or with Docker

```bash
cp backend/.env.example backend/.env
docker compose -f docker/docker-compose.yml up --build
```

## Configuration

Everything is optional; with no settings every calculator works and nothing is saved.

| Setting | Where | What it turns on |
| --- | --- | --- |
| `GEMINI_API_KEY` or `QWEN_API_KEY`, `AI_PROVIDER` | `backend/.env` | The AI advisor (otherwise the built-in advisor answers) |
| `SUPABASE_URL`, `SUPABASE_ANON_KEY` | `backend/.env` | Saving, history, sharing, chat history |
| `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY` | `frontend/.env.local` | Sign-in in the browser |
| `NEXT_PUBLIC_API_URL` | `frontend/.env.local` | Where the browser finds the backend |

Database setup: `docs/supabase-schema.md`. Training the solar model: `ml/README.md`.

## Tests

```bash
# backend (from backend/)
pytest --cov=app
ruff check .. && mypy --config-file ../pyproject.toml app

# frontend (from frontend/)
npm run lint && npm run typecheck && npm test
PYTHON=../backend/.venv/bin/python npm run test:e2e
```

On Windows PowerShell, set the Python path first:

```powershell
$env:PYTHON = "..\backend\.venv\Scripts\python.exe"; npm run test:e2e
```

GitHub Actions runs all of these, plus an API-type drift check, a synthetic ML training
run and Docker builds, on every pull request.

## Deploy

`docs/deploy-alibaba.md` covers a single Alibaba Cloud ECS server with Nginx and Let's
Encrypt, and an optional GitHub Actions workflow that builds images, pushes them to
Alibaba Container Registry and rolls them out.

## Before you rely on the numbers

- Charges marked **assumed** in the bill (FPA, QTA, duty, GST, TV fee, meter rent) are
  planning values. Check them against a recent bill and update `data/tariffs/`.
- System prices in `data/system_costs.json` are typical market prices; installer quotes vary.
- The solar forecast uses the baseline model until you train the ML model on real data.

Estimates are for planning only.

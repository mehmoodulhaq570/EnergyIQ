<div align="center">

# ⚡ EnergyIQ

**Predict. Optimize. Save.**

Electricity bill and solar planning for homes and small businesses in Pakistan,
with an AI advisor that explains the numbers in English or Urdu.

[![CI](https://github.com/mehmoodulhaq570/EnergyIQ/actions/workflows/ci.yml/badge.svg)](https://github.com/mehmoodulhaq570/EnergyIQ/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.124-009688?logo=fastapi&logoColor=white)
![Next.js](https://img.shields.io/badge/Next.js-16-000000?logo=nextdotjs&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-5-3178C6?logo=typescript&logoColor=white)
![Supabase](https://img.shields.io/badge/Supabase-optional-3FCF8E?logo=supabase&logoColor=white)

[Features](#features) · [Quick start](#quick-start) · [Architecture](#architecture) ·
[Documentation](#documentation) · [Deployment](#deployment)

<img src="docs/images/dashboard.jpg" alt="EnergyIQ results dashboard showing a 7.5 kW recommendation, monthly savings and solar output against use" width="900">

</div>

---

## Overview

EnergyIQ answers three questions for a Pakistani household or shop:

1. **What will my electricity bill be?** Month by month through the year, priced with the
   NEPRA tariff slabs and every charge on a real bill.
2. **What solar system should I buy?** The size, battery, cost, savings and payback that
   fit your goal, roof and budget.
3. **Why?** An AI advisor (Gemini or Qwen) answers follow-up questions using your numbers.

> **The engines calculate every number; the AI only explains them.** Every figure in an AI
> answer is checked against EnergyIQ's own results. An answer with a number that can't be
> confirmed is replaced, and the app says so.

## Features

| Capability | What it does |
| --- | --- |
| **Flexible input** | A monthly bill, monthly units, past bills, or a list of appliances. Seasonal profiles for four climate zones turn one month into a full year. |
| **Accurate bills** | Uniform tariff slabs, protected/unprotected status, fixed charges, FPA, electricity duty, GST, TV fee, meter rent, non-filer tax, and a warning when you're near the next slab. |
| **Solar forecast** | Per-city sun hours, temperature, orientation and shading, with a P10–P90 range. An optional XGBoost model trained on NASA POWER and PVGIS data. |
| **Recommendation** | Hour-by-hour simulation of a typical day each month, battery storage, net billing or net metering, 25-year cash flow, payback, NPV, IRR and bank-loan installments, with plain-language reasons. |
| **AI advisor** | Streaming answers with what-if tools that rerun the engines ("What if I install 3 kW?"). Works without an API key using the built-in advisor. |
| **Built for everyone** | Urdu with right-to-left layout, dark mode, mobile-first, accessible charts with table views, PDF export. |
| **Accounts (optional)** | Supabase sign-in, saved history, read-only share links, protected by row-level security. |

<table>
  <tr>
    <td width="50%"><img src="docs/images/analyze.jpg" alt="Step-by-step analysis form with appliance list"></td>
    <td width="50%"><img src="docs/images/advisor.jpg" alt="Energy advisor answering a battery what-if question"></td>
  </tr>
  <tr>
    <td align="center"><sub>Step-by-step analysis</sub></td>
    <td align="center"><sub>AI advisor with what-if answers</sub></td>
  </tr>
</table>

<p align="center">
  <img src="docs/images/mobile-urdu-dark.jpg" alt="Results on a phone in Urdu with dark mode" width="260"><br>
  <sub>Urdu, right to left, dark mode on mobile</sub>
</p>

## Quick start

**Requirements:** Python 3.12+, Node.js 22. Docker is optional.

### With Docker

```bash
cp backend/.env.example backend/.env
docker compose -f docker/docker-compose.yml up --build
```

Open <http://localhost:3000>. The API runs at <http://localhost:8000>.

### Without Docker

<details open>
<summary><b>macOS / Linux</b></summary>

```bash
# Backend
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
cp .env.example .env
uvicorn app.main:app --reload
```

```bash
# Frontend (in a second terminal)
cd frontend
cp .env.example .env.local
npm install
npm run dev
```

</details>

<details>
<summary><b>Windows (PowerShell)</b></summary>

```powershell
# Backend
cd backend
python -m venv .venv; .venv\Scripts\Activate.ps1
pip install -r requirements.txt -r requirements-dev.txt
copy .env.example .env
uvicorn app.main:app --reload
```

```powershell
# Frontend (in a second terminal)
cd frontend
copy .env.example .env.local
npm install
npm run dev
```

</details>

Interactive API docs: <http://localhost:8000/docs> (development only).

## Configuration

Everything is optional. With no settings every calculator works and nothing is saved.

| Variable | File | Enables |
| --- | --- | --- |
| `GEMINI_API_KEY` or `QWEN_API_KEY`, `AI_PROVIDER` | `backend/.env` | The AI advisor (otherwise the built-in advisor answers) |
| `SUPABASE_URL`, `SUPABASE_ANON_KEY` | `backend/.env` | Saved analyses, history, share links, chat history |
| `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY` | `frontend/.env.local` | Sign-in in the browser |
| `NEXT_PUBLIC_API_URL` | `frontend/.env.local` | Where the browser finds the backend |

See [`backend/.env.example`](backend/.env.example) for every setting, the
[Supabase guide](docs/supabase-schema.md) for the database, and the
[ML guide](ml/README.md) to train the solar model.

## Architecture

```mermaid
flowchart LR
    U[Browser<br/>Next.js 16] -->|REST + SSE| API[FastAPI<br/>/api/v1]
    API --> E[Engines<br/>consumption · bill · solar · recommendation]
    API --> A[AI advisor]
    A -->|tools| E
    A -.->|Gemini / Qwen| LLM[(LLM provider)]
    API -.->|optional| DB[(Supabase<br/>Postgres + RLS)]
    E --> D[/data/*.json<br/>tariffs · cities · appliances/]
    E -.->|optional| M[/ml/models<br/>XGBoost/]
```

One request to `POST /api/v1/analysis` runs the whole pipeline: location → 12-month
consumption → bill → solar forecast → recommendation → advisor context. Details in
[docs/architecture.md](docs/architecture.md).

## Project structure

```
EnergyIQ/
├── backend/          FastAPI app, tests, Dockerfile, admin scripts
│   ├── app/api/        HTTP routes
│   ├── app/services/   engines, advisor, repository
│   └── tests/          pytest suite and golden scenarios
├── frontend/         Next.js app, Vitest and Playwright tests, Dockerfile
├── data/             tariffs, bill charges, cities, appliances, cost assumptions
├── ml/               solar model pipeline (data → features → train → evaluate)
├── supabase/         database schema with row-level security
├── docker/           local and production Compose files
├── deploy/           Nginx config, Let's Encrypt setup, production env template
└── docs/             architecture, API, deployment, roadmap
```

## Testing

```bash
# Backend (from backend/)
pytest --cov=app
ruff check .. && mypy --config-file ../pyproject.toml app

# Frontend (from frontend/)
npm run lint && npm run typecheck && npm test
PYTHON=../backend/.venv/bin/python npm run test:e2e
```

On Windows PowerShell, set the Python path first:
`$env:PYTHON = "..\backend\.venv\Scripts\python.exe"; npm run test:e2e`

| Suite | Scope |
| --- | --- |
| Backend (pytest) | 132 tests, 92% coverage, golden results for five example homes |
| Frontend (Vitest) | 37 unit and component tests, 86% line coverage |
| End-to-end (Playwright) | Form → dashboard → advisor on desktop and mobile |

GitHub Actions runs all suites plus an API-type drift check, a synthetic ML training run
and Docker image builds on every pull request.

## Deployment

Production runs on one server: Nginx terminates HTTPS (Let's Encrypt, auto-renewed) and
routes `/api/` to the backend and everything else to the frontend.

```bash
cp deploy/.env.prod.example deploy/.env.prod   # domain, email, registry
./deploy/init-letsencrypt.sh
```

The [Alibaba Cloud guide](docs/deploy-alibaba.md) covers the server, domain, HTTPS and an
optional GitHub Actions workflow that builds images, pushes them to Alibaba Container
Registry and rolls them out.

## Documentation

| Document | Contents |
| --- | --- |
| [Architecture](docs/architecture.md) | Components, request flow, advisor grounding |
| [API reference](docs/api-contracts.md) | Routes, request and response shapes, streaming, limits |
| [Database](docs/supabase-schema.md) | Tables, row-level security, auth setup |
| [Deployment](docs/deploy-alibaba.md) | Alibaba Cloud ECS, Nginx, Let's Encrypt, CI deploy |
| [Solar model](ml/README.md) | Data sources, training and evaluation |
| [Demo script](docs/demo.md) | A five-minute walkthrough |
| [Roadmap](docs/roadmap.md) | Status and what's left to do |

## Accuracy and limitations

- Bill charges marked **assumed** (FPA, QTA, duty, GST, TV fee, meter rent) are planning
  values. Check them against a recent bill and update [`data/tariffs/`](data/tariffs).
- System prices in [`data/solar/system_costs.json`](data/solar/system_costs.json) are typical market
  prices; installer quotes vary.
- The solar forecast uses the baseline model until the ML model is trained on real data.

EnergyIQ's estimates are for planning only. Confirm with your electricity company and installer.

## License

This is a private project and no license has been chosen yet. All rights are reserved by
the repository owner.

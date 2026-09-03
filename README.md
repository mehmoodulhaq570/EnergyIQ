# EnergyIQ AI

Predict. Optimize. Save.

EnergyIQ AI is a Pakistan-focused energy intelligence platform for households and small businesses. The product will estimate electricity consumption, calculate bills, forecast solar generation, recommend solar capacity, estimate savings/ROI, and use Gemini or Qwen as a grounded AI advisor.

## Phase 0 Status

This repository now contains the development foundation:

- `frontend/`: Next.js, TypeScript, Tailwind CSS, Recharts, shadcn/ui-compatible components
- `backend/`: FastAPI, Python, Pydantic, health API
- `data/`: starter appliance, tariff, and Pakistan city datasets
- `ml/`: future ML data, training, evaluation, notebooks, and model artifacts
- `docs/`: architecture, API contracts, Supabase schema draft, and development phases
- `docker/`: Docker Compose entry point for frontend/backend

## Local Development

### Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
uvicorn app.main:app --reload
```

Backend health endpoint:

```text
http://localhost:8000/api/v1/health
```

### Frontend

```bash
cd frontend
copy .env.example .env.local
npm install
npm run dev
```

Frontend app:

```text
http://localhost:3000
```

## Development Pipeline

Phase 0 -> Phase 1 -> Phase 2 -> Phase 3 -> Phase 4 -> Phase 5 -> Phase 6 -> Phase 7 -> Phase 8 -> Phase 9

The core rule is simple: EnergyIQ engines calculate the numbers; Gemini/Qwen explains the results using structured context.

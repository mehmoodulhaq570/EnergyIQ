# EnergyIQ AI Architecture

EnergyIQ AI is built as a vertical decision pipeline:

User profile -> energy consumption engine -> bill engine -> solar prediction -> solar recommendation and ROI -> dashboard -> Gemini/Qwen advisor.

The backend owns all calculations and predictions. The AI advisor receives structured EnergyIQ results as context and explains them; it does not invent bill, solar sizing, ROI, or savings numbers.

## Phase 0 Stack

- Frontend: Next.js, TypeScript, Tailwind CSS, shadcn/ui-compatible components, Recharts
- Backend: FastAPI, Python, Pydantic
- Data foundation: JSON seed files for appliances, tariffs, and Pakistani city coordinates
- Future database: Supabase (PostgreSQL), Supabase Auth, Supabase Storage
- Deployment target: Alibaba Cloud with Docker

## API Boundary

The frontend calls the backend over REST/JSON. Phase 0 exposes a health endpoint at:

`GET /api/v1/health`

Later phases will add endpoints for profiles, consumption estimation, bill estimation, solar forecasts, recommendations, and advisor chat.

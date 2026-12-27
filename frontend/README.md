# EnergyIQ frontend

Next.js 16 (App Router) + React 19 + Tailwind CSS 4 + Recharts. Every number comes from the FastAPI backend; the frontend only collects inputs and shows results.

## Run it

```bash
cp .env.example .env.local   # point NEXT_PUBLIC_API_URL at the backend
npm install
npm run dev                  # http://localhost:3000
```

The backend must be running (see the root README). Sign-in and saved reports turn on only when `NEXT_PUBLIC_SUPABASE_URL` and `NEXT_PUBLIC_SUPABASE_ANON_KEY` are set; without them every calculator still works and the latest report is kept in the browser.

## Scripts

| Command | What it does |
| --- | --- |
| `npm run dev` | Development server |
| `npm run build` / `npm start` | Production build (standalone output) and server |
| `npm run lint` | ESLint |
| `npm run typecheck` | TypeScript, no output |
| `npm test` | Vitest unit and component tests |
| `npm run test:e2e` | Playwright end-to-end test (starts backend and frontend itself) |
| `npm run gen:api` | Regenerate `lib/api-types.ts` from `lib/openapi.json` |

To refresh the API types after a backend change:

```bash
python ../backend/scripts/export_openapi.py && npm run gen:api
```

## Layout

- `app/` routes: `/` landing, `/analyze` step-by-step form, `/results/[id]` dashboard (`latest` = the report in this browser), `/advisor` streaming chat, `/history`, `/login`, `/auth/callback`, `/shared/[token]`.
- `components/wizard`, `components/dashboard`, `components/advisor`, `components/ui`.
- `lib/api.ts` typed API client and SSE parser; `lib/i18n` English and Urdu (right-to-left); `lib/theme.tsx` dark mode with no flash; `lib/auth.tsx` Supabase sign-in; `lib/wizard.ts` form state to API request.

"Export PDF" uses the browser's print dialog with a print stylesheet.

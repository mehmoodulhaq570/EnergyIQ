[EnergyIQ](../README.md) › [Docs](README.md) › Roadmap

# Roadmap

EnergyIQ was built in ten milestones from the [original build plan](plan.md).

| Milestone | Status |
| --- | --- |
| M1 Data and tariffs (DISCOs, charges, appliances, climate zones) | Done; some charges marked "assumed" |
| M2 Consumption engine (appliances, bill, units, past bills; seasons) | Done |
| M3 Bill engine (NEPRA slabs, protected status, taxes, reverse) | Done |
| M4 Solar forecast (baseline + ML pipeline) | Done; real model not trained yet |
| M5 Recommendation and finance (hourly simulation, battery, metering, NPV/IRR, loan) | Done |
| M6 Auth, saving, sharing (Supabase, RLS) | Done; needs your Supabase project |
| M7 Frontend (wizard, dashboard, advisor, Urdu, dark mode) | Done |
| M8 AI advisor (Gemini/Qwen, tools, grounding, streaming) | Done; needs an API key |
| M9 Tests and CI | Done: backend 92% coverage, frontend 86% of lines, Playwright, golden scenarios |
| M10 Deployment (Docker, Nginx, Let's Encrypt, Alibaba Cloud) | Done; you run the deploy |

## Next steps for the project owner

1. Check the charges marked "assumed" (FPA, QTA, electricity duty, GST, TV fee, meter rent)
   against a current bill or NEPRA/FBR notification and update `data/tariffs/`.
2. Download real weather data and train the solar model (`ml/README.md`).
3. Create the Supabase project and apply the schema (`docs/supabase-schema.md`).
4. Add a Gemini or Qwen API key to `backend/.env`.
5. Deploy (`docs/deploy-alibaba.md`).

## Ideas for later

- Time-of-use (peak/off-peak) tariffs for three-phase and commercial meters.
- More cities and a map picker for any location in Pakistan.
- Installer quotes: compare a real quote against the recommendation.
- Email or WhatsApp a report summary.

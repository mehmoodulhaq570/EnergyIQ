# Supabase Schema Draft

Phase 1 will turn this draft into SQL migrations.

The first SQL draft is available in `docs/supabase-schema.sql`.

## Tables

- `users`: Supabase Auth user metadata extension if needed
- `energy_profiles`: location, property type, known bill, known kWh, household/business attributes
- `appliances`: appliance catalog with rated power, typical usage, and efficiency factors
- `consumption_records`: calculated or user-provided kWh records
- `predictions`: bill, consumption, and solar forecasts
- `solar_recommendations`: system size, expected generation, savings, payback, ROI, CO2 avoided
- `chat_sessions`: advisor sessions linked to users/profiles
- `chat_messages`: user and advisor messages with structured context references

## Phase 1 Policy

Supabase credentials are intentionally not required for local Phase 1 development. The backend uses local JSON catalog files first, then these tables can be connected once the data contracts stabilize.

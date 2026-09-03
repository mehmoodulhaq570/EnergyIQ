-- EnergyIQ AI Phase 1 Supabase schema draft.
-- Run in Supabase SQL editor after reviewing auth/RLS policies for production.

create extension if not exists "pgcrypto";

create table if not exists public.energy_profiles (
  id uuid primary key default gen_random_uuid(),
  user_id uuid references auth.users(id) on delete cascade,
  location_city text not null,
  province text,
  latitude double precision,
  longitude double precision,
  property_type text not null check (property_type in ('house', 'apartment', 'small_business')),
  input_mode text not null check (input_mode in ('monthly_bill', 'monthly_kwh', 'appliances')),
  monthly_bill_pkr numeric(12, 2),
  monthly_kwh numeric(10, 2),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists public.appliances (
  id uuid primary key default gen_random_uuid(),
  key text not null unique,
  name text not null,
  default_power_w integer not null check (default_power_w > 0),
  typical_hours_per_day numeric(5, 2) not null check (typical_hours_per_day >= 0 and typical_hours_per_day <= 24),
  efficiency_factor numeric(4, 3) not null check (efficiency_factor > 0 and efficiency_factor <= 1),
  created_at timestamptz not null default now()
);

create table if not exists public.energy_profile_appliances (
  id uuid primary key default gen_random_uuid(),
  energy_profile_id uuid not null references public.energy_profiles(id) on delete cascade,
  appliance_key text not null references public.appliances(key),
  quantity integer not null check (quantity >= 0),
  hours_per_day numeric(5, 2) not null check (hours_per_day >= 0 and hours_per_day <= 24),
  power_w integer not null check (power_w > 0)
);

create table if not exists public.consumption_records (
  id uuid primary key default gen_random_uuid(),
  energy_profile_id uuid not null references public.energy_profiles(id) on delete cascade,
  source text not null check (source in ('user_kwh', 'bill_estimate', 'appliance_estimate')),
  monthly_kwh numeric(10, 2) not null,
  daily_kwh numeric(10, 2),
  created_at timestamptz not null default now()
);

create table if not exists public.predictions (
  id uuid primary key default gen_random_uuid(),
  energy_profile_id uuid not null references public.energy_profiles(id) on delete cascade,
  prediction_type text not null check (prediction_type in ('bill', 'solar_generation', 'consumption')),
  model_name text,
  input jsonb not null default '{}'::jsonb,
  output jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);

create table if not exists public.solar_recommendations (
  id uuid primary key default gen_random_uuid(),
  energy_profile_id uuid not null references public.energy_profiles(id) on delete cascade,
  recommended_kw numeric(6, 2) not null,
  expected_generation_kwh numeric(10, 2) not null,
  monthly_savings_pkr numeric(12, 2) not null,
  annual_savings_pkr numeric(12, 2) not null,
  payback_years numeric(5, 2) not null,
  roi_percent numeric(6, 2),
  co2_avoided_kg_month numeric(10, 2),
  assumptions jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);

create table if not exists public.chat_sessions (
  id uuid primary key default gen_random_uuid(),
  user_id uuid references auth.users(id) on delete cascade,
  energy_profile_id uuid references public.energy_profiles(id) on delete set null,
  title text,
  created_at timestamptz not null default now()
);

create table if not exists public.chat_messages (
  id uuid primary key default gen_random_uuid(),
  chat_session_id uuid not null references public.chat_sessions(id) on delete cascade,
  role text not null check (role in ('user', 'assistant', 'system')),
  content text not null,
  context jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);

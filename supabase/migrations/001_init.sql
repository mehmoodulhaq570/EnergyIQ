-- EnergyIQ AI database schema with row-level security.
-- Apply with the Supabase SQL editor, `supabase db push`, or backend/run_schema.py.

create extension if not exists "pgcrypto";

-- Keeps updated_at current on every update.
create or replace function public.set_updated_at()
returns trigger
language plpgsql
as $$
begin
  new.updated_at = now();
  return new;
end;
$$;

-- ---------------------------------------------------------------- appliances (public catalog)
create table if not exists public.appliances (
  id uuid primary key default gen_random_uuid(),
  key text not null unique,
  name text not null,
  category text not null,
  default_power_w integer not null check (default_power_w > 0),
  typical_hours_per_day numeric(5, 2) not null check (typical_hours_per_day >= 0 and typical_hours_per_day <= 24),
  duty_cycle numeric(4, 3) not null check (duty_cycle > 0 and duty_cycle <= 1),
  season_profile text not null,
  daytime_share numeric(4, 3) not null check (daytime_share >= 0 and daytime_share <= 1),
  used_in text not null check (used_in in ('home', 'business', 'both')),
  created_at timestamptz not null default now()
);

-- ---------------------------------------------------------------- energy profiles
create table if not exists public.energy_profiles (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
  location_city text not null,
  province text,
  latitude double precision,
  longitude double precision,
  property_type text not null check (property_type in ('house', 'apartment', 'small_business')),
  input_mode text not null check (input_mode in ('monthly_bill', 'monthly_kwh', 'appliances', 'history')),
  monthly_bill_pkr numeric(12, 2),
  monthly_kwh numeric(10, 2),
  input jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create index if not exists energy_profiles_user_idx on public.energy_profiles (user_id, created_at desc);

create table if not exists public.energy_profile_appliances (
  id uuid primary key default gen_random_uuid(),
  energy_profile_id uuid not null references public.energy_profiles(id) on delete cascade,
  appliance_key text not null,
  quantity integer not null check (quantity >= 0),
  hours_per_day numeric(5, 2) not null check (hours_per_day >= 0 and hours_per_day <= 24),
  power_w integer check (power_w is null or power_w > 0)
);
create index if not exists energy_profile_appliances_profile_idx on public.energy_profile_appliances (energy_profile_id);

-- ---------------------------------------------------------------- analyses (full saved results)
create table if not exists public.analyses (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
  energy_profile_id uuid references public.energy_profiles(id) on delete set null,
  title text not null,
  location_city text not null,
  property_type text not null,
  monthly_kwh numeric(10, 2) not null,
  monthly_bill_pkr numeric(12, 2) not null,
  recommended_kw numeric(6, 2) not null,
  monthly_savings_pkr numeric(12, 2) not null,
  payback_years numeric(6, 2),
  request jsonb not null,
  result jsonb not null,
  share_token text unique check (share_token is null or length(share_token) >= 16),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create index if not exists analyses_user_idx on public.analyses (user_id, created_at desc);

-- ---------------------------------------------------------------- chat
create table if not exists public.chat_sessions (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
  analysis_id uuid references public.analyses(id) on delete set null,
  title text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create index if not exists chat_sessions_user_idx on public.chat_sessions (user_id, created_at desc);

create table if not exists public.chat_messages (
  id uuid primary key default gen_random_uuid(),
  chat_session_id uuid not null references public.chat_sessions(id) on delete cascade,
  role text not null check (role in ('user', 'assistant', 'system')),
  content text not null check (length(content) <= 8000),
  created_at timestamptz not null default now()
);
create index if not exists chat_messages_session_idx on public.chat_messages (chat_session_id, created_at);

-- ---------------------------------------------------------------- updated_at triggers
drop trigger if exists energy_profiles_updated_at on public.energy_profiles;
create trigger energy_profiles_updated_at before update on public.energy_profiles
  for each row execute function public.set_updated_at();
drop trigger if exists analyses_updated_at on public.analyses;
create trigger analyses_updated_at before update on public.analyses
  for each row execute function public.set_updated_at();
drop trigger if exists chat_sessions_updated_at on public.chat_sessions;
create trigger chat_sessions_updated_at before update on public.chat_sessions
  for each row execute function public.set_updated_at();

-- ---------------------------------------------------------------- row-level security
alter table public.appliances enable row level security;
alter table public.energy_profiles enable row level security;
alter table public.energy_profile_appliances enable row level security;
alter table public.analyses enable row level security;
alter table public.chat_sessions enable row level security;
alter table public.chat_messages enable row level security;

drop policy if exists "appliances are public" on public.appliances;
create policy "appliances are public" on public.appliances for select using (true);

drop policy if exists "own profiles" on public.energy_profiles;
create policy "own profiles" on public.energy_profiles
  for all using (auth.uid() = user_id) with check (auth.uid() = user_id);

drop policy if exists "own profile appliances" on public.energy_profile_appliances;
create policy "own profile appliances" on public.energy_profile_appliances
  for all
  using (exists (select 1 from public.energy_profiles p where p.id = energy_profile_id and p.user_id = auth.uid()))
  with check (exists (select 1 from public.energy_profiles p where p.id = energy_profile_id and p.user_id = auth.uid()));

drop policy if exists "own analyses" on public.analyses;
create policy "own analyses" on public.analyses
  for all using (auth.uid() = user_id) with check (auth.uid() = user_id);

drop policy if exists "own chat sessions" on public.chat_sessions;
create policy "own chat sessions" on public.chat_sessions
  for all using (auth.uid() = user_id) with check (auth.uid() = user_id);

drop policy if exists "own chat messages" on public.chat_messages;
create policy "own chat messages" on public.chat_messages
  for all
  using (exists (select 1 from public.chat_sessions s where s.id = chat_session_id and s.user_id = auth.uid()))
  with check (exists (select 1 from public.chat_sessions s where s.id = chat_session_id and s.user_id = auth.uid()));

-- ---------------------------------------------------------------- shared links
-- Anyone with the token can read that one analysis; nothing else is exposed.
create or replace function public.get_shared_analysis(token text)
returns table (
  title text,
  request jsonb,
  result jsonb,
  share_token text,
  created_at timestamptz
)
language sql
stable
security definer
set search_path = public
as $$
  select a.title, a.request, a.result, a.share_token, a.created_at
  from public.analyses a
  where a.share_token is not null and a.share_token = token
  limit 1;
$$;

revoke all on function public.get_shared_analysis(text) from public;
grant execute on function public.get_shared_analysis(text) to anon, authenticated;

-- RatUndTat Kommunal – Vollständiges Supabase PostgreSQL Schema (EU / Frankfurt)
-- Strikte Mandantentrennung (Row-Level Security) für alle Fraktionsdaten + KI-Kontingent.

create extension if not exists "pgcrypto";

-- 1. Fraktionen (Mandanten / Tenants inkl. Tarif & monatlichem KI-Kontingent)
create table if not exists public.factions (
  id uuid primary key default gen_random_uuid(),
  name text not null,
  city text not null default '',
  state_code text not null default 'NW',
  council_type text not null default 'Rat der Stadt',
  invite_code text unique not null,
  plan_tier text not null default 'starter' check (plan_tier in ('starter', 'fraktion', 'kreis', 'enterprise')),
  monthly_ai_limit integer not null default 100,
  profile_json jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);

-- 2. Persönliche Nutzerprofile (verknüpft mit auth.users)
create table if not exists public.user_profiles (
  user_id uuid primary key references auth.users(id) on delete cascade,
  display_name text not null default '',
  role_title text not null default 'Ratsmitglied',
  preferred_committee text not null default '',
  personal_signature text not null default '',
  preferences_json jsonb not null default '{}'::jsonb,
  updated_at timestamptz not null default now()
);

-- 3. Fraktions-Mitgliedschaften (n:m mit Rollen)
create table if not exists public.faction_members (
  faction_id uuid not null references public.factions(id) on delete cascade,
  user_id uuid not null references auth.users(id) on delete cascade,
  member_role text not null default 'mitglied' check (member_role in ('vorsitz', 'geschaeftsstelle', 'mitglied', 'sachkundig')),
  joined_at timestamptz not null default now(),
  primary key (faction_id, user_id)
);

-- 4. Wissensdatenbank / Bibliothek pro Fraktion (Haushalte, Wahlprogramm, Satzungen, Vorlagen)
create table if not exists public.library_docs (
  id bigserial primary key,
  faction_id uuid not null references public.factions(id) on delete cascade,
  doc_uid text not null,
  city text not null default '',
  level text not null default 'kommune' check (level in ('kommune', 'kreis', 'land', 'bund')),
  is_budget boolean not null default false,
  source_type text not null default 'archive_pdf',
  paper_type text not null default '',
  reference text not null default '',
  title text not null,
  publisher text not null default '',
  url text not null default '',
  doc_date text not null default '',
  page_no integer not null default 1,
  body_text text not null,
  tsv tsvector generated always as (to_tsvector('german', coalesce(title, '') || ' ' || coalesce(body_text, ''))) stored,
  indexed_at timestamptz not null default now(),
  unique (faction_id, doc_uid)
);
create index if not exists idx_library_docs_tsv on public.library_docs using gin(tsv);
create index if not exists idx_library_docs_faction on public.library_docs(faction_id, level, is_budget);

-- 5. Sitzungskalender (Rats- & Ausschusssitzungen pro Fraktion)
create table if not exists public.calendar_sessions (
  id bigserial primary key,
  faction_id uuid not null references public.factions(id) on delete cascade,
  city text not null default '',
  title text not null,
  committee text not null default '',
  session_date date not null,
  start_time text not null default '18:00',
  location text not null default '',
  notes text not null default '',
  ics_uid text not null default '',
  created_at timestamptz not null default now()
);

-- 6. Beschluss-Controlling / Tracker pro Fraktion (verknüpft mit Sitzungskalender)
create table if not exists public.tracked_motions (
  id bigserial primary key,
  faction_id uuid not null references public.factions(id) on delete cascade,
  session_id bigint references public.calendar_sessions(id) on delete set null,
  title text not null,
  motion_type text not null default 'Prüfantrag',
  reference text not null default '',
  committee text not null default '',
  status text not null default 'Entwurf',
  session_date text not null default '',
  followup_date text not null default '',
  notes text not null default '',
  updated_at timestamptz not null default now()
);

-- 7. Tages-Radar Briefings pro Fraktion
create table if not exists public.daily_briefings (
  id bigserial primary key,
  faction_id uuid not null references public.factions(id) on delete cascade,
  briefing_date date not null default current_date,
  city text not null default '',
  payload_json jsonb not null,
  created_at timestamptz not null default now()
);

-- 8. KI-Nutzungsprotokoll & monatliches Kontingent pro Fraktion
create table if not exists public.ai_usage_logs (
  id bigserial primary key,
  faction_id uuid not null references public.factions(id) on delete cascade,
  user_id uuid references auth.users(id) on delete set null,
  task_kind text not null default 'generate',
  provider text not null default 'local',
  model text not null default '',
  tokens_est integer not null default 0,
  created_at timestamptz not null default now()
);
create index if not exists idx_ai_usage_faction_month on public.ai_usage_logs(faction_id, created_at desc);

-- 9. Hilfsfunktion für RLS: Gehört der aktuelle Nutzer zur Fraktion?
create or replace function public.is_faction_member(target_faction uuid)
returns boolean
language sql
security definer
stable
as $$
  select exists (
    select 1 from public.faction_members fm
    where fm.faction_id = target_faction
      and fm.user_id = auth.uid()
  );
$$;

-- RLS für alle Tabellen aktivieren
alter table public.factions enable row level security;
alter table public.user_profiles enable row level security;
alter table public.faction_members enable row level security;
alter table public.library_docs enable row level security;
alter table public.calendar_sessions enable row level security;
alter table public.tracked_motions enable row level security;
alter table public.daily_briefings enable row level security;
alter table public.ai_usage_logs enable row level security;

-- Policies: Strikte Isolation pro Fraktion
create policy "own_profile_select" on public.user_profiles for select using (auth.uid() = user_id);
create policy "own_profile_upsert" on public.user_profiles for all using (auth.uid() = user_id) with check (auth.uid() = user_id);

create policy "faction_member_read" on public.factions for select using (public.is_faction_member(id));
create policy "faction_member_update" on public.factions for update using (public.is_faction_member(id));
create policy "members_read_own_faction" on public.faction_members for select using (public.is_faction_member(faction_id));

create policy "library_faction_isolation" on public.library_docs
  for all using (public.is_faction_member(faction_id)) with check (public.is_faction_member(faction_id));

create policy "calendar_faction_isolation" on public.calendar_sessions
  for all using (public.is_faction_member(faction_id)) with check (public.is_faction_member(faction_id));

create policy "motions_faction_isolation" on public.tracked_motions
  for all using (public.is_faction_member(faction_id)) with check (public.is_faction_member(faction_id));

create policy "briefings_faction_isolation" on public.daily_briefings
  for all using (public.is_faction_member(faction_id)) with check (public.is_faction_member(faction_id));

create policy "usage_faction_read" on public.ai_usage_logs
  for select using (public.is_faction_member(faction_id));

-- 9. Kontaktbuch (Fraktionsmitglieder, Sachkundige Bürger, Verwaltungskontakte & Presse/Vereine)
create table if not exists public.contacts (
  id bigint generated always as identity primary key,
  faction_id uuid not null references public.factions(id) on delete cascade,
  name text not null,
  category text not null default 'fraktion' check (category in ('fraktion', 'sachkundig', 'verwaltung', 'presse_vereine')),
  role_or_department text not null default '',
  committee text not null default '',
  email text not null default '',
  phone text not null default '',
  notes text not null default '',
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

alter table public.contacts enable row level security;

create policy "contacts_faction_all" on public.contacts
  for all using (public.is_faction_member(faction_id)) with check (public.is_faction_member(faction_id));

-- 10. Team-Kommentare an laufenden Anträgen
create table if not exists public.motion_comments (
  id bigint generated always as identity primary key,
  faction_id uuid not null references public.factions(id) on delete cascade,
  motion_id bigint not null references public.tracked_motions(id) on delete cascade,
  author_name text not null default '',
  body text not null,
  created_at timestamptz not null default now()
);

alter table public.motion_comments enable row level security;

create policy "motion_comments_faction_all" on public.motion_comments
  for all using (public.is_faction_member(faction_id)) with check (public.is_faction_member(faction_id));

-- 11. Fraktions-Aufgaben (To-Dos aus Fraktionssitzungen ohne formellen Antrag)
create table if not exists public.faction_tasks (
  id bigint generated always as identity primary key,
  faction_id uuid not null references public.factions(id) on delete cascade,
  title text not null,
  assignee text not null default '',
  due_date text not null default '',
  session_id bigint references public.calendar_sessions(id) on delete set null,
  done boolean not null default false,
  created_at timestamptz not null default now()
);

alter table public.faction_tasks enable row level security;

create policy "faction_tasks_faction_all" on public.faction_tasks
  for all using (public.is_faction_member(faction_id)) with check (public.is_faction_member(faction_id));

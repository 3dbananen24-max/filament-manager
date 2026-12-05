-- Filament-Manager: Cloud-Speicher für den Sync zwischen PC und Handy.
-- In Supabase unter "SQL Editor" einfügen und auf "Run" klicken.

create table if not exists public.filament_sync (
  user_id    uuid primary key default auth.uid() references auth.users(id) on delete cascade,
  data       jsonb not null,
  updated_at timestamptz not null default now()
);

-- Jeder darf nur seine eigenen Daten sehen und ändern.
alter table public.filament_sync enable row level security;

drop policy if exists "eigene Daten lesen"   on public.filament_sync;
drop policy if exists "eigene Daten anlegen" on public.filament_sync;
drop policy if exists "eigene Daten aendern" on public.filament_sync;

create policy "eigene Daten lesen"   on public.filament_sync for select using (auth.uid() = user_id);
create policy "eigene Daten anlegen" on public.filament_sync for insert with check (auth.uid() = user_id);
create policy "eigene Daten aendern" on public.filament_sync for update using (auth.uid() = user_id) with check (auth.uid() = user_id);

grant select, insert, update on public.filament_sync to authenticated;

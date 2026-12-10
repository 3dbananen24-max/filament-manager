-- Filament-Manager: Datei-Speicher für Aufträge (Slicer-Dateien, 3MF …)
-- Einmal in Supabase ausführen: links „SQL Editor“ → „New query“ → alles einfügen → „Run“.
-- Jeder sieht nur seine eigenen Dateien (Ordner = eigene Benutzer-ID). Max. 50 MB pro Datei.

insert into storage.buckets (id, name, public, file_size_limit)
values ('auftraege', 'auftraege', false, 52428800)
on conflict (id) do update set file_size_limit = excluded.file_size_limit;

drop policy if exists "auftraege lesen" on storage.objects;
drop policy if exists "auftraege hochladen" on storage.objects;
drop policy if exists "auftraege aendern" on storage.objects;
drop policy if exists "auftraege loeschen" on storage.objects;

create policy "auftraege lesen" on storage.objects for select to authenticated
  using (bucket_id = 'auftraege' and (storage.foldername(name))[1] = auth.uid()::text);

create policy "auftraege hochladen" on storage.objects for insert to authenticated
  with check (bucket_id = 'auftraege' and (storage.foldername(name))[1] = auth.uid()::text);

create policy "auftraege aendern" on storage.objects for update to authenticated
  using (bucket_id = 'auftraege' and (storage.foldername(name))[1] = auth.uid()::text);

create policy "auftraege loeschen" on storage.objects for delete to authenticated
  using (bucket_id = 'auftraege' and (storage.foldername(name))[1] = auth.uid()::text);

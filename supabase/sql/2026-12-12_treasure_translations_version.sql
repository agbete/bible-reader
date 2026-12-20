-- Version de la Bible de chaque titre de trésor (les titres sont des mots du verset dans cette version).
-- Les lignes existantes sont des mots de la King James (KJV).
-- Clé primaire : (trésor, version) au lieu de (trésor, langue), pour permettre plusieurs versions d'une même langue
-- (LSG et Darby en français, KJV et Darby 1890 en anglais).
-- Appliqué à la base locale le 12/12/2026 ; à appliquer au cloud lors de l'envoi de la base.

begin;

alter table public.treasure_translations
  add column version_id integer references public.bible_versions(id) on delete cascade;

update public.treasure_translations
set version_id = (select id from public.bible_versions where code = 'KJV')
where version_id is null;

alter table public.treasure_translations alter column version_id set not null;

alter table public.treasure_translations drop constraint treasure_translations_pkey;
alter table public.treasure_translations add constraint treasure_translations_pkey primary key (treasure_id, version_id);

create index if not exists idx_treasure_translations_version on public.treasure_translations (version_id);

commit;

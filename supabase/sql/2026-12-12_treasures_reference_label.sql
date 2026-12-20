-- Libellé des versets cités par un trésor, tel que l'écrit le Trésor de l'Écriture (saintebible.com/tsk),
-- sans le nom du livre : « 33:6,9 », « 102:25-30,40,45 », « 15:1-18:33 », « 1:11,2:1 ».
-- L'application y ajoute le nom du livre dans la langue de la version : « Psaume 33:6,9 ».
-- Rempli par scripts/reparer_tresors_tsk.py.
-- Appliqué à la base locale le 12/12/2026 ; à appliquer au cloud lors de l'envoi de la base.

alter table public.treasures add column if not exists reference_label text;

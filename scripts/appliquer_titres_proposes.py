"""Écrit dans la base LOCALE les titres proposés et les corrections assez sûres des références du site.

  python scripts/appliquer_titres_proposes.py               aperçu (rien n'est écrit)
  python scripts/appliquer_titres_proposes.py --appliquer   sauvegarde les tables, puis écrit en une transaction

Entrées : doc/Tresors/titres_proposes.csv, doc/Tresors/erreurs_site.csv (avis « correction assez sûre »).
Sortie : doc/Tresors/corrections_appliquees.csv, relu par reparer_tresors_tsk.py pour ne pas défaire ces corrections.
Si la bonne référence est déjà sous le verset, le trésor fautif (doublon) est supprimé.
"""
import csv
import io
import re
import subprocess
import sys

sys.stdout.reconfigure(encoding='utf-8')
CONTENEUR, KJV = 'supabase_db_bible-reader', 76
SAUVEGARDE = 'doc/Tresors/.cache_lots/sauvegarde_avant_titres_proposes.sql'
APPLIQUEES = 'doc/Tresors/corrections_appliquees.csv'


def psql(*args, entree=None):
    r = subprocess.run(['docker', 'exec', '-i', CONTENEUR, 'psql', '-U', 'postgres', '-v', 'ON_ERROR_STOP=1', '-q', *args],
                       input=entree, capture_output=True)
    if r.returncode:
        sys.exit('❌ Base (rien n’est écrit) : ' + r.stderr.decode('utf-8'))
    return r.stdout.decode('utf-8')


def lire_csv(chemin):
    with open(chemin, encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f, delimiter=';'))


def developper(ref, rang, ordre):
    """« EXO 28:4,13-29 » ou « EXO 21:1-23:33 » -> codes des versets, dans l'ordre."""
    livre, label = ref.split(' ', 1)
    chapitre, codes = None, []
    for part in label.split(','):
        m = re.fullmatch(r'(?:(\d+):)?(\d+)(?:-(?:(\d+):)?(\d+))?', part)
        chapitre = m[1] or chapitre
        debut = rang[f'{livre}.{chapitre}.{m[2]}']
        fin = rang[f'{livre}.{m[3] or chapitre}.{m[4]}'] if m[4] else debut
        assert fin >= debut, ref
        codes += ordre[debut:fin + 1]
    return list(dict.fromkeys(codes))


def main():
    versets = list(csv.reader(io.StringIO(psql('-c', "\\copy (select v.id, v.reference_code from verses v join chapters c on c.id=v.chapter_id "
              "join books b on b.id=c.book_id order by b.order_index, c.number, v.verse_number) to stdout with (format csv)"))))
    ids, ordre = {r: i for i, r in versets}, [r for _, r in versets]
    rang = {r: n for n, r in enumerate(ordre)}
    titres = lire_csv('doc/Tresors/titres_proposes.csv')
    erreurs = [e for e in lire_csv('doc/Tresors/erreurs_site.csv') if e['avis'] == 'correction assez sûre']
    supprimer = [e for e in erreurs if e['deja_presente']]
    corriger = [(e, developper(e['correction_proposee'], rang, ordre)) for e in erreurs if not e['deja_presente']]
    print(f'{len(titres):,} titres à écrire ; {len(corriger)} références à corriger ; {len(supprimer)} doublons à supprimer')
    if '--appliquer' not in sys.argv:
        return
    with open(SAUVEGARDE, 'wb') as f:
        subprocess.run(['docker', 'exec', CONTENEUR, 'pg_dump', '-U', 'postgres', '--data-only', '-t', 'public.treasures',
                        '-t', 'public.treasure_translations', '-t', 'public.treasure_verses', 'postgres'], stdout=f, check=True)

    def copie(lignes):
        t = io.StringIO()
        csv.writer(t, lineterminator='\n').writerows(lignes)
        return t.getvalue() + '\\.\n'
    s = ['begin;', 'create temp table tp (id int primary key, titre text) on commit drop;',
         'create temp table co (id int primary key, verset text, ancien text, nouveau text) on commit drop;',
         'create temp table cv (id int, verse_id int, ordre int) on commit drop;',
         'copy tp from stdin with (format csv);\n' + copie([t['treasure_id'], t['titre_propose']] for t in titres),
         'copy co from stdin with (format csv);\n' + copie(
             [e['treasure_ids'], e['verset_principal'], e['reference_du_site'].split(' ', 1)[1],
              '' if e['deja_presente'] else e['correction_proposee'].split(' ', 1)[1]] for e in erreurs),
         'copy cv from stdin with (format csv);\n' + copie(
             [e['treasure_ids'], ids[c], n] for e, codes in corriger for n, c in enumerate(codes)),
         f"""do $$ declare n int; begin
  update treasure_translations tt set title = tp.titre from tp where tt.treasure_id = tp.id and tt.version_id = {KJV} and tt.title = '';
  get diagnostics n = row_count;
  if n <> {len(titres)} then raise exception 'titres écrits : %', n; end if;
  select count(*) into n from co join treasures t on t.id = co.id and t.reference_label = co.ancien
    join verses v on v.id = t.source_verse_id and v.reference_code = co.verset;
  if n <> {len(erreurs)} then raise exception 'références retrouvées : %', n; end if;
  delete from treasures t using co where t.id = co.id and co.nouveau is null;
  get diagnostics n = row_count;
  if n <> {len(supprimer)} then raise exception 'doublons supprimés : %', n; end if;
  delete from treasure_verses tv using co where tv.treasure_id = co.id;
  insert into treasure_verses (treasure_id, target_verse_id, display_order) select id, verse_id, ordre from cv;
  update treasures t set reference_label = co.nouveau from co where t.id = co.id;
end $$;""", 'commit;']
    psql(entree='\n'.join(s).encode('utf-8'))
    with open(APPLIQUEES, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f, delimiter=';')
        w.writerow(['verset_principal', 'reference_du_site', 'correction', 'versets'])
        w.writerows([e['verset_principal'], e['reference_du_site'], '', ''] for e in supprimer)
        w.writerows([e['verset_principal'], e['reference_du_site'], e['correction_proposee'], ' '.join(c)] for e, c in corriger)
    print(f'✅ écrit ; sauvegarde : {SAUVEGARDE}')


if __name__ == '__main__':
    main()

"""Deuxième lot de corrections des références du site (validé le 20/12/2026), dans la base LOCALE :
  - les 34 corrections « moins sûres » de erreurs_site.csv (doublons supprimés ; Psaumes 8:1…12:1 -> Psaume 60:8-12) ;
  - groupe A : trésors en double d'un verset voisin, supprimés ;
  - groupe C : trésors rattachés au mauvais verset, déplacés (nouveau trésor, titre du nouveau verset).

  python scripts/corriger_erreurs_site_lot2.py               aperçu
  python scripts/corriger_erreurs_site_lot2.py --appliquer   sauvegarde, puis une transaction
Ajoute les corrections à doc/Tresors/corrections_appliquees.csv (relu par reparer_tresors_tsk.py).
"""
import csv
import io
import subprocess
import sys

sys.path.insert(0, 'scripts')
from appliquer_titres_proposes import developper, psql, CONTENEUR  # noqa: E402

sys.stdout.reconfigure(encoding='utf-8')
SAUVEGARDE = 'doc/Tresors/.cache_lots/sauvegarde_avant_lot2.sql'
DOUBLONS_VOISINS = [('1CH.8.10', '1CH.8.12'), ('CAN.6.7', 'CAN.6.6'), ('CAN.6.10', 'CAN.6.6'), ('ECC.3.10', 'ECC.3.9'),
                    ('PRO.14.12', 'PRO.14.11'), ('PRO.28.23', 'PRO.28.22'), ('JUG.8.6', 'JUG.8.24')]
# trésor -> (nouveau verset principal, titre en mots du nouveau verset KJV)
DEPLACEMENTS = {375198: ('EZE.40.16', 'upon each post were palm trees'), 375202: ('EZE.40.16', 'upon each post were palm trees'),
                375199: ('EZE.40.16', 'narrow windows'), 375200: ('EZE.40.16', 'the little chambers'),
                375201: ('EZE.40.16', 'the little chambers'),
                267230: ('1CH.25.1', 'the captains of the host'), 267231: ('1CH.25.1', 'the captains of the host'),
                267232: ('1CH.25.1', 'the captains of the host'), 267233: ('1CH.25.1', 'the captains of the host'),
                267226: ('1CH.24.31', 'cast lots'), 267227: ('1CH.24.31', 'cast lots')}
PSAUMES_FUSIONNES = [222460, 222461, 222462, 222463]  # Psaumes 9:1…12:1 sous Nombres 24:17, réunis dans 222459 -> Psaume 60:8-12


def q(requete):
    return list(csv.reader(io.StringIO(psql('-c', f"\\copy ({requete}) to stdout with (format csv)"))))


def main():
    versets = q("select v.id, v.reference_code, t.text from verses v join chapters c on c.id=v.chapter_id join books b on b.id=c.book_id "
                "left join verse_texts t on t.verse_id=v.id and t.version_id=76 order by b.order_index, c.number, v.verse_number")
    ids, ordre, kjv = {r: i for i, r, _ in versets}, [r for _, r, _ in versets], {r: t for _, r, t in versets}
    rang = {r: n for n, r in enumerate(ordre)}
    tres = {}
    for ref, tid, lab, titre, cites in q(
            "select v.reference_code, t.id, b.code || ' ' || t.reference_label, tt.title, string_agg(v2.reference_code, ' ' order by tv.display_order) "
            "from treasures t join verses v on v.id=t.source_verse_id join treasure_translations tt on tt.treasure_id=t.id and tt.version_id=76 "
            "join treasure_verses tv on tv.treasure_id=t.id join verses v2 on v2.id=tv.target_verse_id join chapters c on c.id=v2.chapter_id "
            "join books b on b.id=c.book_id and tv.display_order=0 group by v.reference_code, t.id, b.code, tt.title"):
        tres[int(tid)] = (ref, lab, titre)
    cites = {int(t): frozenset(c.split()) for t, c in q("select treasure_id, string_agg(v.reference_code, ' ') from treasure_verses tv "
                                                         "join verses v on v.id=tv.target_verse_id group by treasure_id")}
    par_verset = {}
    for tid, (ref, _, _) in tres.items():
        par_verset.setdefault(ref, []).append(tid)

    remplacer, supprimer = [], []  # (tid, nouveau libellé, versets) ; tid
    for e in csv.DictReader(open('doc/Tresors/erreurs_site.csv', encoding='utf-8-sig'), delimiter=';'):
        if e['avis'] != 'correction moins sûre':
            continue
        tid = int(e['treasure_ids'])
        assert tres[tid][0] == e['verset_principal'] and tres[tid][1] == e['reference_du_site'], e
        if e['deja_presente']:
            supprimer.append(tid)
        else:
            nouveau = 'PSA 60:8-12' if tid == 222459 else e['correction_proposee']
            remplacer.append((tid, nouveau, developper(nouveau, rang, ordre)))
    supprimer += PSAUMES_FUSIONNES
    for source, voisin in DOUBLONS_VOISINS:
        deja = {cites[t] for t in par_verset[voisin]}
        supprimer += [t for t in par_verset[source] if cites[t] in deja]
    for tid, (cible, titre) in DEPLACEMENTS.items():
        assert titre in kjv[cible], (cible, titre)
    # Une clé (verset, libellé) doit désigner un seul trésor, ou des trésors traités de la même façon
    toutes = [(t, 'r') for t, _, _ in remplacer] + [(t, 's') for t in supprimer] + [(t, 'd') for t in DEPLACEMENTS]
    cles = {}
    for t, action in toutes:
        cles.setdefault(tres[t][:2], set()).add(action)
    for t in par_verset_flat(par_verset):
        if tres[t][:2] in cles and t not in {x for x, _ in toutes}:
            sys.exit(f'❌ libellé partagé par un trésor non traité : {tres[t]}')
    print(f'{len(remplacer)} références corrigées ; {len(supprimer)} trésors supprimés ; {len(DEPLACEMENTS)} trésors déplacés')
    for t in supprimer:
        print('  supprimé :', *tres[t])
    if '--appliquer' not in sys.argv:
        return

    with open(SAUVEGARDE, 'wb') as f:
        subprocess.run(['docker', 'exec', CONTENEUR, 'pg_dump', '-U', 'postgres', '--data-only', '-t', 'public.treasures',
                        '-t', 'public.treasure_translations', '-t', 'public.treasure_verses', 'postgres'], stdout=f, check=True)
    s = ['begin;']
    for tid, nouveau, codes in remplacer:
        s.append(f'delete from treasure_verses where treasure_id = {tid};')
        s.append('insert into treasure_verses (treasure_id, target_verse_id, display_order) values '
                 + ', '.join(f'({tid}, {ids[c]}, {n})' for n, c in enumerate(codes)) + ';')
        s.append(f"update treasures set reference_label = '{nouveau.split(' ', 1)[1]}' where id = {tid};")
    for tid, (cible, titre) in DEPLACEMENTS.items():
        s.append(f"""with t as (insert into treasures (source_verse_id, reference_label) select {ids[cible]}, reference_label from treasures where id = {tid} returning id),
  tr as (insert into treasure_translations (treasure_id, language_id, title, version_id) select t.id, 4, '{titre}', 76 from t)
  insert into treasure_verses (treasure_id, target_verse_id, display_order) select t.id, tv.target_verse_id, tv.display_order from t, treasure_verses tv where tv.treasure_id = {tid};""")
    s.append(f"delete from treasures where id in ({','.join(map(str, supprimer + list(DEPLACEMENTS)))});")
    s.append('commit;')
    psql(entree='\n'.join(s).encode('utf-8'))
    with open('doc/Tresors/corrections_appliquees.csv', 'a', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f, delimiter=';', lineterminator='\r\n')
        for tid, nouveau, codes in remplacer:
            w.writerow([tres[tid][0], tres[tid][1], nouveau, ' '.join(codes)])
        for tid in dict.fromkeys(supprimer):
            w.writerow([tres[tid][0], tres[tid][1], '', ''])
        for tid, (cible, _) in DEPLACEMENTS.items():
            w.writerow([tres[tid][0], tres[tid][1], '→' + cible, ''])
    print(f'✅ écrit ; sauvegarde : {SAUVEGARDE}')


def par_verset_flat(par_verset):
    return [t for ts in par_verset.values() for t in ts]


if __name__ == '__main__':
    main()

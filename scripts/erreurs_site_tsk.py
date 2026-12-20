"""Erreurs probables du site (références des trésors), avec les textes KJV en regard pour en juger.

  python scripts/erreurs_site_tsk.py     lit doc/Tresors/erreurs_site.txt, écrit doc/Tresors/erreurs_site.csv

La base est seulement lue : aucune référence n'est corrigée ici.
"""
import csv
import io
import re
import subprocess
import sys

sys.stdout.reconfigure(encoding='utf-8')
AVIS = {'S': 'correction assez sûre', 'P': 'correction moins sûre', 'I': 'douteuse, correction inconnue',
        'V': 'rattachée au mauvais verset principal'}


def sql(requete):
    r = subprocess.run(['docker', 'exec', 'supabase_db_bible-reader', 'psql', '-U', 'postgres', '-c',
                        f"\\copy ({requete}) to stdout with (format csv)"], capture_output=True)
    if r.returncode:
        sys.exit(r.stderr.decode('utf-8'))
    return list(csv.reader(io.StringIO(r.stdout.decode('utf-8'))))


kjv = dict(sql("select v.reference_code, t.text from verses v join verse_texts t on t.verse_id=v.id and t.version_id=76"))
lignes = [l.strip().split('|') for l in open('doc/Tresors/erreurs_site.txt', encoding='utf-8') if l.strip() and l[0] != '#']
codes = ','.join(f"'{c}'" for c in sorted({l[0] for l in lignes}))
labels = {}
for ref, tid, lab in sql("select distinct v.reference_code, t.id, b.code || ' ' || t.reference_label from treasures t "
                         "join verses v on v.id=t.source_verse_id join treasure_verses tv on tv.treasure_id=t.id "
                         "join verses v2 on v2.id=tv.target_verse_id join chapters c on c.id=v2.chapter_id "
                         f"join books b on b.id=c.book_id where v.reference_code in ({codes})"):
    labels.setdefault(ref, {}).setdefault(lab, []).append(tid)


def premier(label):
    m = re.match(r'(\S+)[ .](\d+)[:.](\d+)', label)
    return kjv.get('.'.join(m.groups()), '') if m else ''


sortie, absents = [], []
for ref, site, corr, avis in lignes:
    presents = labels.get(ref, {})
    ids = []
    if re.match(r'\w{3} \d+:', site):
        for s in site.split('; '):
            if s not in presents:
                absents.append(f'{ref} {s} (présents : {[p for p in presents if p.split(":")[0] == s.split(":")[0]]})')
            ids += presents.get(s, [])
    if corr and not premier(corr):
        absents.append(f'{ref} correction introuvable : {corr}')
    doublon = 'oui' if avis != 'V' and corr in presents else ''
    sortie.append([ref, site, corr, AVIS[avis], doublon, kjv.get(ref, ''), premier(site), premier(corr) if corr else '', ' '.join(ids)])
with open('doc/Tresors/erreurs_site.csv', 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.writer(f, delimiter=';')
    w.writerow(['verset_principal', 'reference_du_site', 'correction_proposee', 'avis', 'deja_presente', 'texte_verset_principal',
                'texte_reference_du_site', 'texte_correction', 'treasure_ids'])
    w.writerows(sortie)
for a in AVIS.values():
    print(f'{sum(1 for l in sortie if l[3] == a):4}  {a}')
print('\n'.join(['⚠ à vérifier :'] + absents) if absents else 'toutes les références existent dans la base')
if '--voir' in sys.argv:
    for l in sortie:
        if l[2] and l[3] != AVIS['V']:
            print(f"{l[0]} [{l[5][:75]}] {l[1]}→{l[2]} [{l[7][:80]}]{' DOUBLON' if l[4] else ''}")

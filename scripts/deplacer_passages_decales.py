"""Passages du Trésor décalés dans la source (validé le 20/12/2026) : les listes de références sont rattachées
au verset précédent (Nombres 23:30-29:24, Lévitique 10:10-11) ou à l'avant-dernier (1 Rois 20:8-41, sauf 20:35).
Chaque trésor est déplacé sous son vrai verset principal (nouveau trésor, dans l'ordre du site), avec un titre de ce verset :
le mot-clé du Treasury s'il s'y trouve, sinon le titre choisi à la lecture (doc/Tresors/.cache_lots/decales/titres.txt).

  python scripts/deplacer_passages_decales.py preparer     plan + fichier de lecture (lecture.txt)
  python scripts/deplacer_passages_decales.py controler    contrôle titres.txt
  python scripts/deplacer_passages_decales.py appliquer    sauvegarde, puis une transaction
Les déplacements sont ajoutés à doc/Tresors/deplacements_appliques.csv (relu par reparer_tresors_tsk.py).
"""
import csv
import io
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, 'scripts')
sys.path.insert(0, 'doc/Tresors')
from appliquer_titres_proposes import psql, CONTENEUR  # noqa: E402
from reparer_tresors_tsk import etiquette  # noqa: E402

sys.stdout.reconfigure(encoding='utf-8')
csv.field_size_limit(10 ** 9)
D = 'doc/Tresors/.cache_lots/decales'
PASSAGES = [('NOM.23.30', 'NOM.29.24', 1, ()), ('1RO.20.8', '1RO.20.41', 2, ('1RO.20.35',)), ('LEV.10.10', 'LEV.10.11', 1, ())]


def q(requete):
    return list(csv.reader(io.StringIO(psql('-c', f"\\copy ({requete}) to stdout with (format csv)"))))


def dans_verset(titre, texte):
    return bool(titre) and re.search(r"(?<![A-Za-z'])" + re.escape(titre) + r"(?!'?[A-Za-z])", texte) is not None


def preparer():
    versets = q("select v.reference_code, t.text from verses v join chapters c on c.id=v.chapter_id join books b on b.id=c.book_id "
                "join verse_texts t on t.verse_id=v.id and t.version_id=76 order by b.order_index, c.number, v.verse_number")
    ordre, kjv = [r for r, _ in versets], dict(versets)
    pos = {r: i for i, r in enumerate(ordre)}
    cible = {}
    for a, b, d, sauf in PASSAGES:
        for r in ordre[pos[a]:pos[b] + 1]:
            if r not in sauf:
                cible[r] = ordre[pos[r] + d]
    liste = ','.join(f"'{r}'" for r in set(cible) | set(cible.values()))
    tres = q("select v.reference_code, t.id, coalesce(b.code || ' ' || t.reference_label, ''), "
             "(select string_agg(v2.reference_code, ' ' order by x.display_order) from treasure_verses x join verses v2 on v2.id=x.target_verse_id where x.treasure_id=t.id) "
             "from treasures t join verses v on v.id=t.source_verse_id "
             "join lateral (select x.target_verse_id from treasure_verses x where x.treasure_id=t.id order by x.display_order, x.id limit 1) tv on true "
             "join verses v0 on v0.id=tv.target_verse_id "
             "join chapters c on c.id=v0.chapter_id join books b on b.id=c.book_id "
             f"where v.reference_code in ({liste}) order by t.id")
    site = {}
    with open('doc/Tresors/tsk_site.csv', encoding='utf-8-sig', newline='') as f:
        for x in csv.DictReader(f, delimiter=';'):
            if x['verset_source'] in cible and x['versets']:
                cle = f"{x['versets'].split()[0].split('.')[0]} {etiquette(x['libelle'])}"
                site.setdefault((x['verset_source'], cle), set()).add(x['titre'])
    plan, deja = [], {}
    for ref, tid, cle, cites in tres:
        if ref not in cible:
            deja.setdefault(ref, set()).add(frozenset(cites.split()))
    for ref, tid, cle, cites in tres:
        if ref not in cible:
            continue
        dest = cible[ref]
        if dest not in cible and frozenset(cites.split()) in deja.get(dest, set()):
            plan.append({'id': int(tid), 'source': ref, 'cle': cle, 'dest': dest, 'action': 'doublon'})
            continue
        titres = {t for t in site.get((ref, cle), set()) if t}
        titre = next(iter(titres)) if len(titres) == 1 else ''
        titre = re.sub(r'\s*\[heb\].*$', '', titre).strip(' .,;')
        plan.append({'id': int(tid), 'source': ref, 'cle': cle, 'dest': dest, 'action': 'deplacer',
                     'titre': titre if dans_verset(titre, kjv[dest]) else ''})
    json.dump(plan, open(f'{D}/plan.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    textes = dict(q("select v.reference_code, t.text from verses v join verse_texts t on t.verse_id=v.id and t.version_id=76 "
                    "where v.reference_code in (" + ','.join(f"'{c}'" for p in plan for c in [p['dest']]) + ")"))
    cites_txt = {int(t): c for t, c in q("select x.treasure_id, string_agg(substr(kv.text, 1, 90), ' / ' order by x.display_order) "
                                         "from treasure_verses x join verse_texts kv on kv.verse_id=x.target_verse_id and kv.version_id=76 "
                                         "where x.treasure_id in (" + ','.join(str(p['id']) for p in plan) + ") group by x.treasure_id")}
    with open(f'{D}/lecture.txt', 'w', encoding='utf-8') as f:
        par_dest = {}
        for p in plan:
            if p['action'] == 'deplacer':
                par_dest.setdefault(p['dest'], []).append(p)
        n = 0
        for dest, ps in par_dest.items():
            a_choisir = [p for p in ps if not p['titre']]
            if not a_choisir:
                continue
            f.write(f"## {dest} {textes[dest]}\n   titres déjà pris : {sorted({p['titre'] for p in ps if p['titre']})}\n")
            for k, p in enumerate(a_choisir, 1):
                p['num'] = k
                n += 1
                f.write(f"{k}. {p['cle']}: {cites_txt.get(p['id'], '')[:200]}\n")
    json.dump(plan, open(f'{D}/plan.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print(f"{sum(p['action'] == 'deplacer' for p in plan)} à déplacer, dont {sum(bool(p.get('titre')) for p in plan)} avec le mot-clé du Treasury "
          f"et {n} titres à choisir ; {sum(p['action'] == 'doublon' for p in plan)} doublons à supprimer")


def charger_titres(plan, fichier=None):
    """titres.txt : « DEST | titre = 1,2 | autre titre = * » (numéros de lecture.txt).
    Avec un fichier partiel (controler FICHIER) : seuls les versets qu'il contient sont exigés."""
    kjv = dict(q("select v.reference_code, t.text from verses v join verse_texts t on t.verse_id=v.id and t.version_id=76 "
                 "where v.reference_code in (" + ','.join(f"'{p['dest']}'" for p in plan) + ")"))
    choix, erreurs = {}, []
    vus = set()
    for ligne in open(fichier or f'{D}/titres.txt', encoding='utf-8'):
        ligne = ligne.strip()
        if not ligne or ligne.startswith('#'):
            continue
        dest, *parts = [x.strip() for x in ligne.split(' | ')]
        vus.add(dest)
        for part in parts:
            titre, _, nums = part.rpartition(' = ')
            if not dans_verset(titre, kjv.get(dest, '')):
                erreurs.append(f'{dest} : « {titre} » absent du verset KJV')
            for n in nums.split(','):
                choix[(dest, n.strip().rstrip('?'))] = titre
    for p in plan:
        if p['action'] == 'deplacer' and not p['titre'] and (not fichier or p['dest'] in vus):
            p['titre'] = choix.get((p['dest'], str(p['num'])), choix.get((p['dest'], '*'), ''))
            if not p['titre']:
                erreurs.append(f"{p['dest']} n°{p['num']} ({p['cle']}) sans titre")
    if erreurs:
        sys.exit('❌ ' + '\n❌ '.join(erreurs[:40]))
    return plan


def appliquer(plan):
    ids = dict((r, i) for i, r in q("select id, reference_code from verses where reference_code in ("
                                    + ','.join(f"'{p['dest']}'" for p in plan) + ")"))
    with open('doc/Tresors/.cache_lots/sauvegarde_avant_decales.sql', 'wb') as f:
        subprocess.run(['docker', 'exec', CONTENEUR, 'pg_dump', '-U', 'postgres', '--data-only', '-t', 'public.treasures',
                        '-t', 'public.treasure_translations', '-t', 'public.treasure_verses', 'postgres'], stdout=f, check=True)
    lit = lambda s: "'" + s.replace("'", "''") + "'"  # noqa: E731
    s = ['begin;']
    for p in plan:  # dans l'ordre des id : l'ordre du site est gardé
        if p['action'] == 'deplacer':
            s.append(f"""with t as (insert into treasures (source_verse_id, reference_label) select {ids[p['dest']]}, reference_label from treasures where id = {p['id']} returning id),
  tr as (insert into treasure_translations (treasure_id, language_id, title, version_id) select t.id, 4, {lit(p['titre'])}, 76 from t)
  insert into treasure_verses (treasure_id, target_verse_id, display_order) select t.id, x.target_verse_id, x.display_order from t, treasure_verses x where x.treasure_id = {p['id']};""")
    s.append(f"delete from treasures where id in ({','.join(str(p['id']) for p in plan)});")
    s.append('commit;')
    psql(entree='\n'.join(s).encode('utf-8'))
    nouveau = not os.path.exists('doc/Tresors/deplacements_appliques.csv')
    with open('doc/Tresors/deplacements_appliques.csv', 'a', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f, delimiter=';', lineterminator='\r\n')
        if nouveau:
            w.writerow(['verset_principal', 'reference', 'nouveau_verset_principal'])
        w.writerows([p['source'], p['cle'], '' if p['action'] == 'doublon' else p['dest']] for p in plan)
    print(f"✅ {sum(p['action'] == 'deplacer' for p in plan)} trésors déplacés, {sum(p['action'] == 'doublon' for p in plan)} doublons supprimés")


if __name__ == '__main__':
    mode = sys.argv[1:2]
    if mode == ['preparer']:
        preparer()
    else:
        plan = charger_titres(json.load(open(f'{D}/plan.json', encoding='utf-8')), sys.argv[2] if len(sys.argv) > 2 else None)
        print('✅ titres contrôlés')
        if mode == ['appliquer']:
            appliquer(plan)

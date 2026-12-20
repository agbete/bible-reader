"""Titres KJV qui ne s'affichent pas (mot du Treasury absent du verset principal, nom propre écrit autrement, note) :
un titre en mots exacts du verset principal KJV, choisi à la lecture des versets cités. Renvois (« See on… ») et
descriptions (« (2) A son of Zerah… ») exclus.

  python scripts/titres_non_affiches.py decouper 6     répartit les versets en 6 parties (doc/Tresors/.cache_lots/non_affiches)
  python scripts/titres_non_affiches.py partie 3       contrôle partieNN/titres.txt
  python scripts/titres_non_affiches.py controler      contrôle toutes les parties, écrit doc/Tresors/titres_non_affiches.csv
  python scripts/titres_non_affiches.py appliquer      sauvegarde, puis écrit les titres (après accord)
Format de titres.txt : « REF | titre = 1,2? | autre titre = * » (numéros des lots, ? = à relire).
"""
import csv
import glob
import io
import os
import re
import subprocess
import sys
from collections import OrderedDict

sys.path.insert(0, 'scripts')
from appliquer_titres_proposes import psql, CONTENEUR  # noqa: E402
from noms_propres_strong import affiche  # noqa: E402

sys.stdout.reconfigure(encoding='utf-8')
D = 'doc/Tresors/.cache_lots/non_affiches'
SORTIE = 'doc/Tresors/titres_non_affiches.csv'


def q(requete):
    return list(csv.reader(io.StringIO(psql('-c', f"\\copy ({requete}) to stdout with (format csv)"))))


def exclu(titre):
    return re.match(r'(?i)\s*see\b', titre) or re.match(r'\s*\(\d+\)', titre)


def charger():
    """Versets principaux -> (texte KJV, titres affichés, [(id, libellé, titre actuel, textes cités)])."""
    lignes = q("select v.reference_code, kv.text, t.id, coalesce(b.code || ' ' || t.reference_label, ''), tt.title, "
               "(select string_agg(left(kc.text, 75), ' / ' order by x.display_order, x.id) from treasure_verses x "
               " join verse_texts kc on kc.verse_id = x.target_verse_id and kc.version_id = 76 where x.treasure_id = t.id) "
               "from treasures t join verses v on v.id = t.source_verse_id join chapters c0 on c0.id = v.chapter_id "
               "join books b0 on b0.id = c0.book_id join treasure_translations tt on tt.treasure_id = t.id and tt.version_id = 76 "
               "join verse_texts kv on kv.verse_id = v.id and kv.version_id = 76 "
               "join lateral (select x.target_verse_id from treasure_verses x where x.treasure_id = t.id order by x.display_order, x.id limit 1) p on true "
               "join verses vp on vp.id = p.target_verse_id join chapters c on c.id = vp.chapter_id join books b on b.id = c.book_id "
               "order by b0.order_index, c0.number, v.verse_number, t.id")
    versets = OrderedDict()
    for ref, texte, tid, lab, titre, cites in lignes:
        v = versets.setdefault(ref, [texte, [], []])
        if affiche(titre, texte):
            if titre not in v[1]:
                v[1].append(titre)
        elif not exclu(titre):
            v[2].append((tid, lab, titre, cites or ''))
    return OrderedDict((r, v) for r, v in versets.items() if v[2])


def bloc(ref, v):
    texte, affiches, tres = v
    b = f'## {ref} {texte}\n   titres déjà affichés : {affiches}\n'
    for n, (tid, lab, titre, cites) in enumerate(tres, 1):
        b += f'{n}. {lab} [Treasury : « {titre} »]: {cites[:190]}\n'
    return b


def decouper(versets, parties):
    blocs = [(r, bloc(r, v)) for r, v in versets.items()]
    total, cumul, groupes = sum(len(b) for _, b in blocs), 0, [[] for _ in range(parties)]
    for r, b in blocs:
        groupes[min(parties - 1, cumul * parties // total)].append((r, b))
        cumul += len(b)
    for k, g in enumerate(groupes, 1):
        d = f'{D}/partie{k:02d}'
        os.makedirs(d, exist_ok=True)
        lots, taille = [''], 0
        for r, b in g:
            if taille + len(b) > 45000 and lots[-1]:
                lots.append('')
                taille = 0
            lots[-1] += b
            taille += len(b)
        for n, l in enumerate(lots, 1):
            open(f'{d}/lot{n:02d}.txt', 'w', encoding='utf-8').write(l)
        open(f'{d}/versets.txt', 'w', encoding='utf-8').write('\n'.join(r for r, _ in g))
        if not os.path.exists(f'{d}/titres.txt'):
            open(f'{d}/titres.txt', 'w', encoding='utf-8').write('')
        print(f'partie{k:02d} : {len(g)} versets, {sum(len(versets[r][2]) for r, _ in g)} titres, {len(lots)} lots, {g[0][0]} -> {g[-1][0]}')


def dans_verset(titre, texte):
    return bool(titre) and re.search(r"(?<![A-Za-z'])" + re.escape(titre) + r"(?!'?[A-Za-z])", texte) is not None


def controler(versets, fichiers, attendus=None, sortie=None):
    erreurs, lignes, vus = [], [], set()
    for fichier in fichiers:
        for brut in open(fichier, encoding='utf-8'):
            brut = brut.strip()
            if not brut or brut.startswith('#'):
                continue
            ref, *parts = [p.strip() for p in brut.split(' | ')]
            if ref not in versets or ref in vus:
                erreurs.append(f'{ref} : verset inconnu ou en double')
                continue
            vus.add(ref)
            texte, _, tres = versets[ref]
            choix, reste = {}, None
            for p in parts:
                titre, _, nums = p.rpartition(' = ')
                if not dans_verset(titre, texte):
                    erreurs.append(f'{ref} : « {titre} » n’est pas dans le verset KJV')
                for n in nums.split(','):
                    n = n.strip()
                    if n == '*':
                        reste = titre
                        continue
                    if not n.rstrip('?').isdigit():
                        erreurs.append(f'{ref} : numéro illisible « {n} »')
                        continue
                    k = int(n.rstrip('?'))
                    if k in choix or not 1 <= k <= len(tres):
                        erreurs.append(f'{ref} : référence {k} en double ou inexistante')
                    choix[k] = (titre, 'à relire' if n.endswith('?') else '')
            for k, (tid, lab, ancien, _) in enumerate(tres, 1):
                titre, avis = choix.get(k, (reste, ''))
                if titre is None:
                    erreurs.append(f'{ref} : référence {k} ({lab}) sans titre')
                    continue
                lignes.append([ref, tid, lab, ancien, titre, avis, texte])
    if erreurs:
        sys.exit('❌ ' + '\n❌ '.join(erreurs[:60]))
    manquants = [r for r in (attendus or versets) if r not in vus]
    print(f'versets faits : {len(vus)} / {len(attendus or versets)}' + (f' ; prochain manquant : {manquants[0]}' if manquants else ' ; COMPLET'))
    if sortie:
        with open(sortie, 'w', encoding='utf-8-sig', newline='') as f:
            w = csv.writer(f, delimiter=';')
            w.writerow(['verset_principal', 'treasure_id', 'reference', 'titre_actuel', 'titre_propose', 'avis', 'texte_kjv'])
            w.writerows(lignes)
    print(f'✅ {len(lignes):,} titres, {sum(1 for l in lignes if l[5])} à relire' + (f' -> {sortie}' if sortie else ''))
    return lignes


def appliquer(lignes):
    with open(f'{D}/sauvegarde_avant_non_affiches.sql', 'wb') as f:
        subprocess.run(['docker', 'exec', CONTENEUR, 'pg_dump', '-U', 'postgres', '--data-only', '-t', 'public.treasure_translations',
                        'postgres'], stdout=f, check=True)
    t = io.StringIO()
    csv.writer(t, lineterminator='\n').writerows([l[1], l[3], l[4]] for l in lignes)
    psql(entree=f"""begin;
create temp table na (id int primary key, ancien text, nouveau text) on commit drop;
copy na from stdin with (format csv);
{t.getvalue()}\\.
do $$ declare n int; begin
 update treasure_translations tt set title = na.nouveau from na where tt.treasure_id = na.id and tt.version_id = 76 and tt.title = na.ancien;
 get diagnostics n = row_count; if n <> {len(lignes)} then raise exception 'titres écrits : %', n; end if;
end $$;
commit;
""".encode('utf-8'))
    print(f'✅ {len(lignes):,} titres écrits')


if __name__ == '__main__':
    versets = charger()
    mode = sys.argv[1:2]
    if mode == ['decouper']:
        decouper(versets, int(sys.argv[2]))
    elif mode == ['partie']:
        d = f'{D}/partie{int(sys.argv[2]):02d}'
        attendus = open(f'{d}/versets.txt', encoding='utf-8').read().split()
        controler({r: versets[r] for r in attendus}, [f'{d}/titres.txt'], attendus)
    elif mode in (['controler'], ['appliquer']):
        lignes = controler(versets, sorted(glob.glob(f'{D}/partie*/titres.txt')), sortie=SORTIE)
        if mode == ['appliquer']:
            appliquer([l for l in lignes if not l[5]])  # les « à relire » restent pour la correction des décalages
    else:
        sys.exit(__doc__)

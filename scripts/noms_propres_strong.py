"""Titres KJV qui ne s'affichent pas parce que le Treasury écrit un nom propre autrement que le verset
(« Jahaz » pour « Jahazah ») : le code Strong du nom donne son orthographe dans le verset principal KJV.

  python scripts/noms_propres_strong.py     écrit doc/Tresors/noms_propres_strong.csv (la base est seulement lue)
"""
import csv
import io
import re
import sys
from collections import Counter, defaultdict
from difflib import SequenceMatcher

sys.path.insert(0, 'scripts')
from appliquer_titres_proposes import psql  # noqa: E402

sys.stdout.reconfigure(encoding='utf-8')
SORTIE = 'doc/Tresors/noms_propres_strong.csv'
OUTILS = set('And The Then To In Of Upon Unto By For From With At Even Both Which That This O Lo Behold Thou He His I But Now So When'.split())


def q(requete):
    return list(csv.reader(io.StringIO(psql('-c', f"\\copy ({requete}) to stdout with (format csv)"))))


def norm(s):
    return re.sub(r'\s+', ' ', s.replace('’', "'")).strip()


def affiche(titre, texte):
    """Règle de l'application (utils/treasureGrouping.ts) : mots entiers, sans tenir compte des majuscules."""
    t = norm(titre)
    if not t or not re.search('[A-Za-z]', t):
        return False
    motif = r'[\s,;:.!?]+'.join(map(re.escape, t.split(' ')))
    return re.search(rf"(?<![A-Za-z0-9']){motif}(?!'?[A-Za-z0-9])", norm(texte), re.I) is not None


def noms(contenu):
    return [m for m in re.findall(r"[A-Z][A-Za-z'-]+", contenu) if m not in OUTILS]


def main():
    livres = [c for c, in q("select code from books order by order_index")]
    anglais = [c for c, in q("select livre_code from strong_code_bible_links where version='KJV' group by 1 order by min(id)")]
    assert len(livres) == len(anglais) == 66
    vers_fr = dict(zip(anglais, livres))
    codes_du_nom = defaultdict(Counter)      # « Jahaz » -> {h3096: 3}
    noms_du_verset = defaultdict(list)       # « JER.48.21 » -> [(h3096, « Jahazah »), …]
    for livre, ch, v, pa, contenu in q("select livre_code, chapitre, verset, data_pa, contenu from strong_code_bible_links "
                                       "where version='KJV' and data_lm ilike '%proper%'"):
        codes = re.findall(r'[hg]\d+', pa.lower())
        ref = f'{vers_fr[livre]}.{ch}.{v}'
        for nom in noms(contenu):
            for c in codes:
                codes_du_nom[nom][c] += 1
                noms_du_verset[ref].append((c, nom))
    lignes = q("select v.reference_code, t.id, tt.title, kv.text from treasure_translations tt join treasures t on t.id = tt.treasure_id "
               "join verses v on v.id = t.source_verse_id join verse_texts kv on kv.verse_id = t.source_verse_id and kv.version_id = 76 "
               "where tt.version_id = 76 order by t.id")
    sortie, stats = [], Counter()
    for ref, tid, titre, texte in lignes:
        if affiche(titre, texte) or re.match(r'(?i)see\b', titre) or not noms(titre):
            continue
        stats['titres examinés (contiennent un nom propre)'] += 1
        trouves = []
        for nom in noms(titre):
            for c in codes_du_nom.get(nom, {}):
                for c2, nom_verset in noms_du_verset.get(ref, []):
                    if c2 == c and affiche(nom_verset, texte):
                        trouves.append((nom, c, nom_verset))
        verset_noms = sorted({t[2] for t in trouves})
        if not verset_noms:  # 2e méthode : nom du verset à l'orthographe la plus proche (« Dodai » / « Dodo »)
            candidats = {n for _, n in noms_du_verset.get(ref, []) if affiche(n, texte)}
            proches = []
            for nom in noms(titre):
                notes = sorted(((SequenceMatcher(None, nom.lower(), c.lower()).ratio(), c) for c in candidats), reverse=True)
                if notes and notes[0][0] >= 0.6 and (len(notes) == 1 or notes[1][0] < notes[0][0]):
                    proches.append((nom, notes[0][1], notes[0][0]))
            if len({x[1] for x in proches}) == 1:
                stats['orthographe proche'] += 1
                sortie.append([ref, tid, titre, proches[0][1], 'orthographe proche', f'{proches[0][2]:.2f}', proches[0][1], texte])
                continue
        if len(verset_noms) == 1:
            avis = 'même code Strong'
        elif verset_noms:
            avis = 'plusieurs noms possibles'
        elif not any(n in codes_du_nom for n in noms(titre)):
            avis = 'nom inconnu de la KJV'
        else:
            avis = 'code absent du verset'
        stats[avis] += 1
        sortie.append([ref, tid, titre, verset_noms[0] if len(verset_noms) == 1 else '', avis,
                       ' '.join(sorted({f'{t[0]}={t[1].upper()}' for t in trouves})), ' / '.join(verset_noms), texte])
    with open(SORTIE, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f, delimiter=';')
        w.writerow(['verset_principal', 'treasure_id', 'titre_actuel', 'titre_propose', 'avis', 'codes', 'noms_du_verset', 'texte_kjv'])
        w.writerows(sortie)
    for k, v in stats.items():
        print(f'{v:6,}  {k}')
    print('->', SORTIE)


if __name__ == '__main__':
    main()

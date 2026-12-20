"""Titres proposés pour les trésors KJV sans titre, par lots, après lecture des versets cités.

  python scripts/titres_proposes.py lire 60 lot.txt   écrit les 60 prochains versets principaux à titrer et leurs références
  python scripts/titres_proposes.py controler      contrôle doc/Tresors/titres_proposes.txt et écrit titres_proposes.csv
  python scripts/titres_proposes.py decouper 16    répartit les versets restants en 16 parties (doc/Tresors/.cache_lots)
  python scripts/titres_proposes.py partie 3       contrôle les titres de la partie 3

titres_proposes.txt, une ligne par verset principal (numéros des références données par « lire », * = toutes les autres) :
  MAT.5.4 | they that mourn = 1,2,4 | they shall be comforted = * | Blessed = 23?,29
Un « ? » après un numéro signale un classement incertain, à relire.

Contrôles (la moindre erreur arrête l'écriture) : chaque titre est une suite de mots exacts du verset KJV principal,
majuscules comprises ; chaque référence a un titre et un seul. La base est seulement lue.
"""
import csv
import io
import re
import subprocess
import sys
from collections import OrderedDict

sys.stdout.reconfigure(encoding='utf-8')
csv.field_size_limit(10 ** 9)
ENTREE, SORTIE = 'doc/Tresors/titres_proposes.txt', 'doc/Tresors/titres_proposes.csv'


def charger():
    requete = ("select v.reference_code, kv.text, t.id, b.code || ' ' || t.reference_label, kc.text from treasures t "
               "join treasure_translations tt on tt.treasure_id=t.id and tt.version_id=76 and tt.title='' "
               "join verses v on v.id=t.source_verse_id join chapters c0 on c0.id=v.chapter_id join books b0 on b0.id=c0.book_id "
               "join verse_texts kv on kv.verse_id=v.id and kv.version_id=76 "
               "join treasure_verses tv on tv.treasure_id=t.id join verses v2 on v2.id=tv.target_verse_id "
               "join chapters c on c.id=v2.chapter_id join books b on b.id=c.book_id "
               "join verse_texts kc on kc.verse_id=v2.id and kc.version_id=76 "
               "order by b0.order_index, c0.number, v.verse_number, t.id, c.number, v2.verse_number")
    r = subprocess.run(['docker', 'exec', 'supabase_db_bible-reader', 'psql', '-U', 'postgres', '-c',
                        f"\\copy ({requete}) to stdout with (format csv)"], capture_output=True)
    if r.returncode:
        sys.exit(r.stderr.decode('utf-8'))
    versets = OrderedDict()
    for ref, texte, tid, lab, cite in csv.reader(io.StringIO(r.stdout.decode('utf-8'))):
        v = versets.setdefault(ref, (texte, OrderedDict()))
        v[1].setdefault(tid, (lab, []))[1].append(cite)
    return versets


def lire(versets, nombre, sortie):
    """Les `nombre` prochains versets principaux sans proposition, dans l'ordre biblique."""
    faits = {l.split(' | ')[0].strip() for l in open(ENTREE, encoding='utf-8') if l.strip() and not l.startswith('#')}
    restants = [x for x in versets.items() if x[0] not in faits]
    with open(sortie, 'w', encoding='utf-8') as f:
        for ref, (texte, tresors) in restants[:nombre]:
            f.write(f'## {ref} {texte}\n')
            for n, (lab, cites) in enumerate(tresors.values(), 1):
                part = 125 if len(cites) == 1 else 80 if len(cites) == 2 else 62
                f.write(f'{n}. {lab}: ' + ' / '.join(c[:part] for c in cites[:3]) + '\n')
    print(f'{min(nombre, len(restants))} versets écrits, {len(restants):,} restants')


def dans_verset(titre, texte):
    return bool(titre) and re.search(r"(?<![A-Za-z'])" + re.escape(titre) + r"(?!'?[A-Za-z])", texte) is not None


def controler(versets):
    erreurs, lignes, vus = [], [], set()
    for brut in open(ENTREE, encoding='utf-8'):
        brut = brut.strip()
        if not brut or brut.startswith('#'):
            continue
        ref, *parts = [p.strip() for p in brut.split(' | ')]
        if ref not in versets or ref in vus:
            erreurs.append(f'{ref} : verset inconnu ou en double')
            continue
        vus.add(ref)
        texte, tresors = versets[ref]
        choix, reste = {}, None
        for p in parts:
            titre, _, nums = p.rpartition(' = ')
            if not dans_verset(titre, texte):
                erreurs.append(f'{ref} : « {titre} » n’est pas dans le verset KJV')
            for n in nums.split(','):
                if n == '*':
                    reste = titre
                    continue
                k = int(n.rstrip('?'))
                if k in choix or not 1 <= k <= len(tresors):
                    erreurs.append(f'{ref} : référence {k} en double ou inexistante')
                choix[k] = (titre, 'à relire' if n.endswith('?') else '')
        for k, (tid, (lab, _)) in enumerate(tresors.items(), 1):
            titre, avis = choix.get(k, (reste, ''))
            if titre is None:
                erreurs.append(f'{ref} : référence {k} ({lab}) sans titre')
                continue
            lignes.append([ref, tid, lab, titre, avis, texte])
    if erreurs:
        sys.exit('❌ ' + '\n❌ '.join(erreurs))
    with open(SORTIE, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f, delimiter=';')
        w.writerow(['verset_principal', 'treasure_id', 'reference', 'titre_propose', 'avis', 'texte_kjv'])
        w.writerows(lignes)
    total = sum(len(t) for _, t in versets.values())
    print(f'✅ {len(vus):,} / {len(versets):,} versets, {len(lignes):,} / {total:,} trésors titrés, '
          f'{sum(1 for l in lignes if l[4])} à relire -> {SORTIE}')


LOTS = 'doc/Tresors/.cache_lots'


def decouper(versets, parties):
    """Versets restants répartis en parties de volume égal ; chaque partie en lots de 45 Ko au plus."""
    import os
    faits = {l.split(' | ')[0].strip() for l in open(ENTREE, encoding='utf-8') if l.strip() and not l.startswith('#')}
    blocs = []
    for ref, (texte, tresors) in versets.items():
        if ref in faits:
            continue
        b = f'## {ref} {texte}\n'
        for n, (lab, cites) in enumerate(tresors.values(), 1):
            part = 125 if len(cites) == 1 else 80 if len(cites) == 2 else 62
            b += f'{n}. {lab}: ' + ' / '.join(c[:part] for c in cites[:3]) + '\n'
        blocs.append((ref, b))
    total, cumul, groupes = sum(len(b) for _, b in blocs), 0, [[] for _ in range(parties)]
    for ref, b in blocs:
        groupes[min(parties - 1, cumul * parties // total)].append((ref, b))
        cumul += len(b)
    for k, groupe in enumerate(groupes, 1):
        d = f'{LOTS}/partie{k:02d}'
        os.makedirs(d, exist_ok=True)
        lots, taille = [''], 0
        for ref, b in groupe:
            if taille + len(b) > 45000 and lots[-1]:
                lots.append('')
                taille = 0
            lots[-1] += b
            taille += len(b)
        for n, l in enumerate(lots, 1):
            open(f'{d}/lot{n:02d}.txt', 'w', encoding='utf-8').write(l)
        open(f'{d}/versets.txt', 'w', encoding='utf-8').write('\n'.join(r for r, _ in groupe))
        print(f'partie{k:02d} : {len(groupe)} versets, {len(lots)} lots, {groupe[0][0]} -> {groupe[-1][0]}')


def controler_partie(versets, k):
    """Contrôle doc/Tresors/.cache_lots/partieKK/titres.txt ; liste les erreurs et les versets manquants."""
    global ENTREE, SORTIE
    d = f'{LOTS}/partie{int(k):02d}'
    attendus = open(f'{d}/versets.txt', encoding='utf-8').read().split()
    ENTREE, SORTIE = f'{d}/titres.txt', f'{d}/titres.csv'
    faits = [l.split(' | ')[0].strip() for l in open(ENTREE, encoding='utf-8') if l.strip() and not l.startswith('#')]
    hors = [r for r in faits if r not in set(attendus)]
    manquants = [r for r in attendus if r not in set(faits)]
    print(f'versets faits : {len(faits)} / {len(attendus)}' + (f' ; prochain manquant : {manquants[0]}' if manquants else ' ; COMPLET'))
    if hors:
        sys.exit('❌ versets hors de cette partie : ' + ', '.join(hors[:10]))
    controler(versets)


if __name__ == '__main__':
    donnees = charger()
    if sys.argv[1:2] == ['lire']:
        lire(donnees, int(sys.argv[2]), sys.argv[3])
    elif sys.argv[1:2] == ['controler']:
        controler(donnees)
    elif sys.argv[1:2] == ['decouper']:
        decouper(donnees, int(sys.argv[2]))
    elif sys.argv[1:2] == ['partie']:
        controler_partie(donnees, sys.argv[2])
    else:
        sys.exit(__doc__)

"""Répare les trésors de la base d'après le Trésor de l'Écriture du site (doc/Tresors/tsk_site.csv).

Une référence du site = un trésor de la base (même verset source, même rang dans l'ordre des id).
  1. Versets dont les trésors sont décalés par rapport au site (nombre différent, ou titre ET versets différents) :
     leurs trésors sont recréés dans l'ordre du site (titre aligné sur le verset KJV, versets cités, libellé).
  2. Trésors aux versets cités différents du site (références sur plusieurs chapitres « Marc 14:1-15:47 »,
     « Néhémie 1:11,2:1 », livres d'un chapitre « Philémon 1:9 »…) : versets remplacés par ceux du site.
  3. Titres abîmés par Excel (« 0,013194444 » pour « 0:19 ») : titre du site.
  4. Tous les trésors : treasures.reference_label = libellé du site sans le nom du livre (« 33:6,9 »).
Les références que le site écrit mal et qu'on ne peut pas lire (« Jérémie 7:19-12 ») gardent leurs versets (aucun).
Une seule transaction. Sauvegarde à faire avant (pg_dump des tables treasures, treasure_translations, treasure_verses).

Usage (depuis la racine du projet) :
  python scripts/reparer_tresors_tsk.py              aperçu (rien n'est écrit)
  python scripts/reparer_tresors_tsk.py --appliquer
"""
import csv
import io
import os
import re
import subprocess
import sys
from collections import Counter, defaultdict

sys.stdout.reconfigure(encoding='utf-8')
csv.field_size_limit(10 ** 9)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'doc', 'Tresors'))
from aligner_titres_tresors_kjv import nettoyer, chercher, SEUIL_AUTO, GENERIQUE  # noqa: E402
from extraireTSK import corriger_libelle  # noqa: E402

CONTENEUR = 'supabase_db_bible-reader'
KJV, ANGLAIS = 76, 4
# Erreurs du site confirmées : (verset principal, libellé du site) -> livre à la place de celui du site
LIVRES_CORRIGES = {('GEN.4.6', 'Jean 4:1-4,8-11'): ('JEA', 'JON')}  # Jonas, pas Jean


def psql_csv(requete):
    r = subprocess.run(['docker', 'exec', CONTENEUR, 'psql', '-U', 'postgres', '-c',
                        f"\\copy ({requete}) to stdout with (format csv)"], capture_output=True)
    if r.returncode != 0:
        sys.exit(f"❌ Base : {r.stderr.decode('utf-8')}")
    return list(csv.reader(io.StringIO(r.stdout.decode('utf-8'))))


def psql_script(script):
    r = subprocess.run(['docker', 'exec', '-i', CONTENEUR, 'psql', '-U', 'postgres', '-v', 'ON_ERROR_STOP=1', '-q'],
                       input=script.encode('utf-8'), capture_output=True)
    if r.returncode != 0:
        sys.exit(f"❌ Base : {r.stderr.decode('utf-8')}")
    return r.stdout.decode('utf-8')


def lit(s):
    return "'" + s.replace("'", "''") + "'"


def etiquette(libelle):
    """« Psaume 102:25-30,40,45 » -> « 102:25-30,40,45 » (libellé corrigé de ses fautes de frappe)."""
    m = re.match(r'^(.*?)\s(\d.*)$', corriger_libelle(libelle))
    return m.group(2) if m else ''


def titre_aligne(titre_site, texte_kjv):
    """Titre du site écrit comme dans le verset KJV (mêmes règles que aligner_titres_tresors_kjv.py)."""
    if not titre_site:
        return ''  # référence sans titre sur le site : titre vide (plus de « Référence croisée »)
    if titre_site in texte_kjv:
        return titre_site
    propre = nettoyer(titre_site)
    trouve = chercher(propre, texte_kjv) if propre else None
    return trouve[0] if trouve and trouve[1] >= SEUIL_AUTO else titre_site


def main():
    appliquer = '--appliquer' in sys.argv
    # Corrections déjà écrites par appliquer_titres_proposes.py : à garder, pas à défaire
    with open('doc/Tresors/corrections_appliquees.csv', encoding='utf-8-sig', newline='') as f:
        corrections = {(r['verset_principal'], r['reference_du_site']): (r['correction'], r['versets'].split())
                       for r in csv.DictReader(f, delimiter=';')}
    passages_decales = {}
    if os.path.exists('doc/Tresors/deplacements_appliques.csv'):
        with open('doc/Tresors/deplacements_appliques.csv', encoding='utf-8-sig', newline='') as f:
            passages_decales = {(r['verset_principal'], r['reference']): r['nouveau_verset_principal']
                                for r in csv.DictReader(f, delimiter=';')}
    with open('doc/Tresors/tsk_site.csv', encoding='utf-8-sig', newline='') as f:
        site = defaultdict(list)
        deplaces = []
        for r in csv.DictReader(f, delimiter=';'):
            cites = r['versets'].split()
            if (r['verset_source'], r['libelle']) in LIVRES_CORRIGES:
                faux, juste = LIVRES_CORRIGES[(r['verset_source'], r['libelle'])]
                cites = [c.replace(faux + '.', juste + '.', 1) for c in cites]
            libelle = r['libelle']
            cle = (r['verset_source'], f"{cites[0].split('.')[0]} {etiquette(libelle)}" if cites else libelle)
            if cle in corrections:
                if not corrections[cle][0]:
                    continue  # doublon supprimé : la bonne référence est déjà sous le verset
                if corrections[cle][0].startswith('→'):  # trésor déplacé sous un autre verset principal
                    deplaces.append((corrections[cle][0][1:], (r['titre'], libelle, cites)))
                    continue
                libelle, cites = corrections[cle]
            cle = (r['verset_source'], f"{cites[0].split('.')[0]} {etiquette(libelle)}" if cites else libelle)
            if cle in passages_decales:  # passage décalé dans la source : vrai verset principal (vide = doublon supprimé)
                if passages_decales[cle]:
                    deplaces.append((passages_decales[cle], (r['titre'], libelle, cites)))
                continue
            site[r['verset_source']].append((r['titre'], libelle, cites))
        for cible, ligne in deplaces:  # nouveaux trésors : après ceux du verset
            site[cible].append(ligne)
    id_verset = {ref: int(vid) for vid, ref in psql_csv('select id, reference_code from verses')}
    kjv = {int(vid): t for vid, t in psql_csv(f'select verse_id, text from verse_texts where version_id = {KJV}')}
    # Renvois du Treasury (« See on », « See on ver »… ou « See » absent du verset) : supprimés de la base, donc ignorés ici.
    renvoi = re.compile(r'(?i)^\s*see (on( ch| ver)?|the note on verse|note on|tsk notes on|more on)\W*$')
    for ref in site:
        texte = kjv.get(id_verset.get(ref), '')
        site[ref] = [l for l in site[ref] if not (renvoi.match(l[0]) or (
            re.fullmatch(r'(?i)\s*see\W*', l[0]) and not re.search(r'(?i)\bsee\b', texte)))]
    base = defaultdict(list)
    for ref, tid, titre, refs in psql_csv(
            "select v.reference_code, t.id, tt.title, coalesce(string_agg(v2.reference_code, ' ' order by tv.display_order, tv.id), '') "
            f"from treasures t join verses v on v.id = t.source_verse_id join treasure_translations tt on tt.treasure_id = t.id and tt.version_id = {KJV} "
            "left join treasure_verses tv on tv.treasure_id = t.id left join verses v2 on v2.id = tv.target_verse_id "
            "group by v.reference_code, t.id, tt.title order by t.id"):
        base[ref].append((int(tid), titre, refs.split() if refs else []))

    a_recreer, nouveaux_versets, nouveaux_titres, etiquettes = [], [], [], []
    stats = Counter()
    for ref in sorted(set(site) | set(base)):
        s, b = site.get(ref, []), base.get(ref, [])
        texte = kjv.get(id_verset[ref], '')
        decale = len(s) != len(b) or any(
            set(sv) != set(bv) and titre_aligne(st, texte) != bt and not (st == '' and bt == GENERIQUE)
            for (st, _, sv), (_, bt, bv) in zip(s, b))
        if decale:
            a_recreer.append(ref)
            stats['versets aux trésors recréés'] += 1
            stats['trésors recréés'] += len(s)
            continue
        for (st, lib, sv), (tid, bt, bv) in zip(s, b):
            etiquettes.append((tid, etiquette(lib)))
            unique = list(dict.fromkeys(sv))
            if sv and set(unique) != set(bv):
                nouveaux_versets.append((tid, unique))
                stats['trésors aux versets corrigés'] += 1
            if re.fullmatch(r'0,\d+', bt):  # heure Excel (« 0:19 » -> 0,013194444)
                nouveaux_titres.append((tid, st))
                stats['titres abîmés par Excel'] += 1
    print(' · '.join(f'{k} : {v:,}' for k, v in stats.items()))
    print('   versets recréés : ' + ', '.join(a_recreer))
    if not appliquer:
        print('Aperçu seulement : relancez avec --appliquer.')
        return

    lignes = ['begin;']
    # 1. Versets décalés : trésors recréés dans l'ordre du site (id croissants)
    for ref in a_recreer:
        src = id_verset[ref]
        lignes.append(f'delete from treasures where source_verse_id = {src};')
        for st, lib, sv in site[ref]:
            cibles = [id_verset[r] for r in dict.fromkeys(sv) if r in id_verset]
            valeurs = ', '.join(f'({v}, {o})' for o, v in enumerate(cibles))
            lignes.append(
                f"with t as (insert into treasures (source_verse_id, reference_label) values ({src}, {lit(etiquette(lib))}) returning id), "
                f"tr as (insert into treasure_translations (treasure_id, language_id, title, version_id) "
                f"select id, {ANGLAIS}, {lit(titre_aligne(st, kjv.get(src, '')))}, {KJV} from t) "
                + (f"insert into treasure_verses (treasure_id, target_verse_id, display_order) select t.id, x.v, x.o from t, (values {valeurs}) as x(v, o);"
                   if cibles else "select 1;"))
    # 2. Versets cités remplacés
    for tid, refs in nouveaux_versets:
        lignes.append(f'delete from treasure_verses where treasure_id = {tid};')
        valeurs = ', '.join(f'({tid}, {id_verset[r]}, {o})' for o, r in enumerate(refs) if r in id_verset)
        lignes.append(f'insert into treasure_verses (treasure_id, target_verse_id, display_order) values {valeurs};')
    # 3. Titres abîmés
    for tid, titre in nouveaux_titres:
        lignes.append(f'update treasure_translations set title = {lit(titre)} where treasure_id = {tid} and version_id = {KJV};')
    # 4. Libellés de tous les autres trésors
    donnees = io.StringIO()
    csv.writer(donnees, lineterminator='\n').writerows(etiquettes)
    lignes.append('create temp table etiquettes (id integer primary key, label text);')
    lignes.append('copy etiquettes from stdin with (format csv);\n' + donnees.getvalue() + '\\.')
    lignes.append('update treasures t set reference_label = e.label from etiquettes e where t.id = e.id;')
    lignes.append('commit;')
    psql_script('\n'.join(lignes) + '\n')
    print('✅ Réparation appliquée')


if __name__ == '__main__':
    main()

"""Aligne les titres des trésors (treasure_translations, version KJV) sur le texte KJV de leur verset source.

Chaque titre doit être écrit exactement comme dans le verset KJV de la base (verse_texts, version KJV) :
  1. Ajouts retirés : « [heb] … », « [heb », « , or, … », « etc », « (see note on … » :
       « faint [heb] melt » -> « faint », « undefiled, or, perfect » -> « undefiled », « if ye, etc » -> « If ye »
  2. Titre retrouvé dans le verset (sans tenir compte des majuscules) : il prend l'écriture exacte du verset
       (« the Lord » -> « the LORD »).
  3. Sinon, les mots les plus proches du verset, au même endroit dans la phrase :
       « statues » -> « statutes », « They have will said all » -> « they have well said all », « Gashmu » -> « Geshem ».
  4. Titre sans mot du verset (« See note on », « Compare ») -> « Référence croisée ».
  5. Pas d'équivalent assez sûr : titre inchangé, signalé « à vérifier ».

Écrit doc/tresors_titres_kjv_corrections.csv (ancien titre, nouveau titre, règle, confiance).
Avec --appliquer : sauvegarde des titres modifiés (dans ce même fichier) puis mise à jour en une seule transaction.

Usage (depuis la racine du projet) :
  python scripts/aligner_titres_tresors_kjv.py              aperçu (rien n'est écrit dans la base)
  python scripts/aligner_titres_tresors_kjv.py --appliquer
"""
import csv
import difflib
import io
import re
import subprocess
import sys
from collections import Counter

sys.stdout.reconfigure(encoding='utf-8')

CONTENEUR = 'supabase_db_bible-reader'
SORTIE = 'doc/tresors_titres_kjv_corrections.csv'
GENERIQUE = 'Référence croisée'
MOT = re.compile(r"[A-Za-z]+(?:['’-][A-Za-z]+)*")


def psql(sql=None, script=None):
    commande = ['docker', 'exec', '-i', CONTENEUR, 'psql', '-U', 'postgres', '-v', 'ON_ERROR_STOP=1']
    commande += ['-c', sql] if sql else ['-f', '-']
    r = subprocess.run(commande, input=script.encode('utf-8') if script else None, capture_output=True)
    if r.returncode != 0:
        sys.exit(f"❌ Erreur de la base :\n{r.stderr.decode('utf-8')}")
    return r.stdout.decode('utf-8')


def nettoyer(titre):
    """Retire les notes et renvois ajoutés au mot du verset."""
    t = titre
    t = t.split('[')[0]                                   # « faint [heb] melt », « for meat [heb »
    t = t.split('(')[0]                                   # « I call heaven (see note on »
    t = re.split(r',?\s+or,?\s', t)[0]                    # « undefiled, or, perfect, or sincere »
    t = re.sub(r',?\s*\betc\.?\s*$', '', t)               # « if ye, etc »
    t = re.sub(r'\s+\b(of|on|to|the|and|see|note)\s*$', '', t, flags=re.I)  # fin coupée (« praisers of »)
    t = t.strip(' ,.;:!?-–—')
    if not t or re.match(r'^(see|compare|cf)\b', t, re.I):
        return ''
    return t


def cle(s):
    return re.sub(r"[^a-z]", '', s.lower())


SEUIL_AUTO = 0.8  # en dessous : proposition à vérifier, titre inchangé


def chercher(titre, texte):
    """Titre -> (texte exact du verset, confiance, trouvé tel quel) ; None si rien d'assez proche."""
    # Recherche exacte, sans tenir compte des majuscules, sur des mots entiers
    m = re.search(r'(?<![A-Za-z])' + r'\W+'.join(re.escape(w) for w in titre.split()) + r'(?![A-Za-z])', texte, re.I)
    if m:
        return m.group(0), 1.0, True
    mots = list(MOT.finditer(texte))
    n = len(titre.split())
    cible = cle(titre)
    if not cible or not mots:
        return None
    meilleur = (0.0, None)
    for taille in {max(1, n - 1), n, n + 1}:
        for i in range(0, len(mots) - taille + 1):
            debut, fin = mots[i].start(), mots[i + taille - 1].end()
            candidat = texte[debut:fin]
            r = difflib.SequenceMatcher(None, cible, cle(candidat)).ratio()
            if taille != n:
                r -= 0.1  # même nombre de mots de préférence (« It is a light » -> « Is it a light », pas « it a light »)
            if r > meilleur[0]:
                meilleur = (r, candidat)
    ratio, candidat = meilleur
    nom_propre = titre[:1].isupper() and candidat and candidat[:1].isupper() and n == 1
    seuil = 0.5 if nom_propre else 0.75
    return (candidat, round(ratio, 2), False) if candidat and ratio >= seuil else None


def main():
    appliquer = '--appliquer' in sys.argv
    sortie = psql(sql=r"""\copy (select t.id, v.reference_code, tt.title, vt.text from treasures t
        join treasure_translations tt on tt.treasure_id = t.id and tt.version_id = 76
        join verses v on v.id = t.source_verse_id
        join chapters c on c.id = v.chapter_id join books b on b.id = c.book_id
        join verse_texts vt on vt.verse_id = v.id and vt.version_id = 76
        where tt.title <> 'Référence croisée'
        order by b.order_index, c.number, v.verse_number, t.id) to stdout with (format csv)""")
    lignes, stats = [], Counter()
    for tid, ref, titre, texte in csv.reader(io.StringIO(sortie)):
        if titre in texte:
            continue  # déjà écrit comme dans le verset
        propre = nettoyer(titre)
        if not propre:
            lignes.append([tid, ref, titre, GENERIQUE, 'sans mot du verset -> Référence croisée', 1.0, '', texte])
            stats['sans mot du verset'] += 1
            continue
        trouve = chercher(propre, texte)
        if not trouve:
            lignes.append([tid, ref, titre, titre, 'à vérifier (inchangé)', 0.0, '', texte])
            stats['à vérifier, sans proposition'] += 1
            continue
        nouveau, confiance, tel_quel = trouve
        if confiance < SEUIL_AUTO:
            lignes.append([tid, ref, titre, titre, 'à vérifier (inchangé)', confiance, nouveau, texte])
            stats['à vérifier, avec proposition'] += 1
            continue
        if propre != titre.strip():
            regle = 'ajout retiré' if tel_quel else 'ajout retiré + orthographe du verset'
        else:
            regle = 'majuscules du verset' if tel_quel else 'orthographe du verset'
        stats[regle] += 1
        lignes.append([tid, ref, titre, nouveau, regle, confiance, '', texte])

    with open(SORTIE, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f, delimiter=';')
        w.writerow(['treasure_id', 'reference', 'ancien_titre', 'nouveau_titre', 'regle', 'confiance', 'proposition',
                    'texte_kjv'])
        w.writerows(lignes)
    modifs = [l for l in lignes if l[3] != l[2]]
    print(f'✅ {len(lignes):,} titres différents du verset KJV -> {SORTIE}')
    for k, v in stats.most_common():
        print(f'   {k} : {v:,}')
    print(f'   titres à modifier : {len(modifs):,}')
    if not appliquer:
        print('Aperçu seulement : relancez avec --appliquer pour mettre à jour la table.')
        return
    donnees = io.StringIO()
    csv.writer(donnees, lineterminator='\n').writerows((l[0], l[3]) for l in modifs)
    psql(script="begin;\ncreate temp table nouveaux (treasure_id integer primary key, title text);\n"
                "copy nouveaux from stdin with (format csv);\n" + donnees.getvalue() + "\\.\n"
                "update treasure_translations tt set title = n.title from nouveaux n "
                "where tt.treasure_id = n.treasure_id and tt.version_id = 76;\ncommit;\n")
    print(f'✅ {len(modifs):,} titres mis à jour (anciens titres conservés dans {SORTIE})')


if __name__ == '__main__':
    main()

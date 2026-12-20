"""Trésors KJV sans titre : quel mot du verset principal chaque référence partage-t-elle ?

Pour chaque trésor sans titre, les mots du verset principal sont comparés aux versets cités :
  - même code Strong (H ou G) : lien fort ;
  - même racine anglaise (walked / walking) : lien moyen, utile entre Ancien et Nouveau Testament.
Un mot rare dans la Bible compte plus qu'un mot courant. Ce script ne choisit PAS les titres : il prépare la lecture.

Écrit doc/Tresors/sans_titre_analyse.csv (une ligne par trésor). La base est seulement lue.
Usage (depuis la racine du projet) : python scripts/analyser_tresors_sans_titre.py
"""
import csv
import io
import math
import re
import subprocess
import sys
from collections import Counter, defaultdict

sys.stdout.reconfigure(encoding='utf-8')
csv.field_size_limit(10 ** 9)
SORTIE = 'doc/Tresors/sans_titre_analyse.csv'
OSIS = ('Gen Exod Lev Num Deut Josh Judg Ruth 1Sam 2Sam 1Kgs 2Kgs 1Chr 2Chr Ezra Neh Esth Job Ps Prov Eccl Song '
        'Isa Jer Lam Ezek Dan Hos Joel Amos Obad Jonah Mic Nah Hab Zeph Hag Zech Mal Matt Mark Luke John Acts Rom '
        '1Cor 2Cor Gal Eph Phil Col 1Thess 2Thess 1Tim 2Tim Titus Phlm Heb Jas 1Pet 2Pet 1John 2John 3John Jude Rev').split()
OUTILS = set('''a an the of and to in on upon unto at by for from with into out up as that this these those which who whom
whose what is was were be been are am art being it its he him his she her they them their i me my mine we us our you ye
your thou thee thy thine not no nor or but so then there when shall will should would have has had hath did do does doth
also all even if than because over under before after through o oh let may might any every one said say saith came come
went go made make now yea therefore behold things thing man men'''.split())


def lire(requete):
    r = subprocess.run(['docker', 'exec', 'supabase_db_bible-reader', 'psql', '-U', 'postgres', '-c',
                        f"\\copy ({requete}) to stdout with (format csv)"], capture_output=True)
    if r.returncode:
        sys.exit(r.stderr.decode('utf-8'))
    return csv.reader(io.StringIO(r.stdout.decode('utf-8')))


def racine(m):
    for s in ('eth', 'est', 'ing', 'ed', 'es', 's'):
        if m.endswith(s) and len(m) - len(s) >= 4:
            return m[:-len(s)].rstrip('e')
    return m.rstrip('e') if len(m) > 4 else m


def mots(t):
    return [w for w in re.findall(r"[a-z]+", re.sub(r"['’]s\b", '', t.lower())) if w not in OUTILS]


def main():
    ref_id = {}
    textes = {}
    for vid, ordre, ref, ch, v, texte in lire(
            'select v.id, b.order_index, v.reference_code, c.number, v.verse_number, k.text from verses v '
            'join chapters c on c.id=v.chapter_id join books b on b.id=c.book_id '
            'join verse_texts k on k.verse_id=v.id and k.version_id=76'):
        ref_id[(OSIS[int(ordre) - 1], int(ch), int(v))] = int(vid)
        textes[int(vid)] = (ref, texte, int(ordre))
    codes = defaultdict(dict)  # verset -> {code: mot KJV}
    for livre, ch, v, ns, contenu in lire(
            "select livre_code, chapitre, verset, data_ns, contenu from strong_code_bible_links "
            "where version='KJV' and coalesce(data_ns,'')<>'' order by id"):
        vid = ref_id.get((livre, int(ch), int(v)))
        sens = mots(contenu)
        if vid and sens:
            serie = 'G' if OSIS.index(livre) >= 39 else 'H'
            for n in re.findall(r'\d+', ns):
                codes[vid].setdefault(serie + str(int(n)), sens[-1])
    racines = {vid: {racine(m): m for m in mots(t[1])} for vid, t in textes.items()}
    freq = Counter(c for d in codes.values() for c in d) + Counter(r for d in racines.values() for r in d)
    total = len(textes)

    def poids(x):
        return math.log(total / (1 + freq[x]))

    tresors = defaultdict(list)
    for sv, tid, lab, cible in lire(
            "select t.source_verse_id, t.id, t.reference_label, tv.target_verse_id from treasures t "
            "join treasure_translations tt on tt.treasure_id=t.id and tt.version_id=76 and tt.title='' "
            "join treasure_verses tv on tv.treasure_id=t.id order by t.source_verse_id, t.id, tv.display_order, tv.id"):
        tresors[(int(sv), int(tid), lab)].append(int(cible))
    stats, par_verset = Counter(), defaultdict(list)
    with open(SORTIE, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f, delimiter=';')
        w.writerow(['verset_principal', 'treasure_id', 'reference', 'mot_principal', 'autres_mots', 'lien', 'score', 'texte_kjv'])
        for (sv, tid, lab), cibles in tresors.items():
            score, lien = Counter(), {}
            for c, mot in codes[sv].items():
                if any(c in codes[x] for x in cibles):
                    score[racine(mot)] = max(score[racine(mot)], poids(c) * 1.2)
                    lien[racine(mot)] = (mot, 'Strong')
            for r, mot in racines[sv].items():
                if any(r in racines[x] for x in cibles):
                    score[r] = max(score[r], poids(r))
                    lien.setdefault(r, (mot, 'mot'))
            rang = score.most_common()
            if not rang:
                niveau = 'aucun'
            elif rang[0][1] < 3:
                niveau = 'faible'
            elif len(rang) > 1 and rang[1][1] > 0.8 * rang[0][1]:
                niveau = 'plusieurs'
            else:
                niveau = 'net'
            stats[niveau] += 1
            par_verset[sv].append(niveau)
            w.writerow([textes[sv][0], tid, f'{textes[cibles[0]][0].split(".")[0]} {lab}', lien[rang[0][0]][0] if rang else '',
                        ', '.join(lien[r][0] for r, _ in rang[1:4]), niveau, round(rang[0][1], 1) if rang else 0, textes[sv][1]])
    print(f'{len(tresors):,} trésors, {len(par_verset):,} versets :', dict(stats))
    print('versets dont toutes les références ont un lien net :', sum(all(n == 'net' for n in l) for l in par_verset.values()))


if __name__ == '__main__':
    main()

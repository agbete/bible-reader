"""Références illisibles du site (trésors sans verset cité) : propositions, avec les textes KJV pour en juger.
Écrit doc/Tresors/references_illisibles.csv. La base est seulement lue."""
import csv
import io
import sys

sys.path.insert(0, 'scripts')
from appliquer_titres_proposes import developper, psql  # noqa: E402

# id du trésor | proposition | avis | raison
LISTE = """207255|JER 7:10-12|sûre|0 devenu 9 : la maison qui porte mon nom, Silo
212105|HEB 9:21-25|sûre|15 pour 25 : aspersion du sang sur le tabernacle
216320|NOM 15:33-35|sûre|25 pour 35 : le coupable amené à Moïse
221129|NEH 10:37-39|sûre|29 pour 39 : la dîme des Lévites
236484|2CO 6:16-18|sûre|numéros inversés : le temple de Dieu et les idoles
250672|1RO 2:17-25|sûre|15 pour 25 : Adonija demande Abishag
250800|1CH 29:21-23|sûre|13 pour 23 : sacrifices et festin, Salomon roi
252118|JER 52:21-23|sûre|13 pour 23 : les deux colonnes d’airain
259620|1RO 12:26-32|sûre|22 pour 32 : les veaux d’or de Jéroboam (peut-être 26-33)
272195|PSA 33:16-20|sûre|10 pour 20 : le roi n’est pas sauvé par une grande armée
312514|PSA 89:29-35|moins sûre|25 pour 35 : l’alliance avec David tenue ; 20-25 est possible aussi
314448|DAN 3:20-25|sûre|0 devenu 9 : les trois hommes jetés dans la fournaise
322717|LUC 12:13-21|sûre|31 pour 13 : le riche insensé
325467|JOB 22:21-25|sûre|15 pour 25 : le Tout-Puissant sera ta défense
325666|EZE 22:6-13|sûre|1 ajouté : les péchés de Jérusalem
339818|DAN 2:10-12|sûre|0 devenu 9, et Daniel lu Exode : les devins incapables de répondre
339830|1CO 1:20-27|sûre|0 devenu 9 : Dieu rend folle la sagesse du monde
346439|JOS 24:16-24|moins sûre|26 pour 16 : le peuple promet de servir l’Éternel ; 24-26 est possible aussi
347285|LUC 21:20-24|sûre|0 devenu 9 : Jérusalem entourée d’armées
349165|JOE 1:10-12|moins sûre|0 devenu 9 : les champs ravagés ; 19,20 (pâturages brûlés) est possible aussi
353680|JER 32:28-35|sûre|38 pour 28 : la ville livrée et ôtée de devant ma face
368712|EXO 22:21-24|sûre|14 pour 24 : ne pas opprimer l’étranger, la veuve, l’orphelin
372602|JER 46:21-25|sûre|15 pour 25 : jugement de l’Égypte et de Pharaon
373078|JEA 8:21-24|sûre|14 pour 24 : vous mourrez dans vos péchés
375653|HEB 9:21-23|sûre|13 pour 23 : aspersion du sang
417621|GEN 46:8-27|sûre|7 perdu : la liste des fils de Jacob
539428|PSA 102:13-18|moins sûre|1 perdu : l’Éternel se lève et rebâtit Sion ; 13-16 est possible aussi"""


def q(requete):
    return list(csv.reader(io.StringIO(psql('-c', f"\\copy ({requete}) to stdout with (format csv)"))))


versets = q("select v.reference_code, t.text from verses v join chapters c on c.id=v.chapter_id join books b on b.id=c.book_id "
            "left join verse_texts t on t.verse_id=v.id and t.version_id=76 order by b.order_index, c.number, v.verse_number")
ordre, kjv = [r for r, _ in versets], dict(versets)
rang = {r: n for n, r in enumerate(ordre)}
base = {i: x for i, *x in q("select t.id, v.reference_code, t.reference_label, tt.title from treasures t join verses v on v.id=t.source_verse_id "
        "join treasure_translations tt on tt.treasure_id=t.id and tt.version_id=76 "
        "where not exists (select 1 from treasure_verses x where x.treasure_id=t.id)")}
lignes = [l.split('|') for l in LISTE.splitlines()]
assert {l[0] for l in lignes} == set(base), 'la liste ne correspond pas à la base'
with open('doc/Tresors/references_illisibles.csv', 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.writer(f, delimiter=';')
    w.writerow(['verset_principal', 'treasure_id', 'titre', 'reference_illisible', 'proposition', 'avis', 'raison', 'texte_verset_principal', 'texte_proposition'])
    for tid, prop, avis, raison in lignes:
        ref, lab, titre = base[tid]
        texte = ' / '.join(kjv[c] for c in developper(prop, rang, ordre))
        w.writerow([ref, tid, titre, lab, prop, avis, raison, kjv[ref], texte])
        print(f'{ref} [{titre}] {lab} -> {prop} ({avis}) {texte[:330]}')
print(len(lignes), 'références ->', f.name)
for c in ('DAN.4.7', 'DAN.5.8', 'EXO.4.7', 'EXO.5.6', 'JOE.1.19'):
    print(c, kjv[c][:150])

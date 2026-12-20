"""Trésor de l'Écriture (saintebible.com/tsk) : extraction de toutes les pages et comparaison avec la base.

1. Une page par verset (/tsk/<livre>/<chapitre>-<verset>.htm), 16 connexions, pages gardées dans .cache_tsk/
   (une relance reprend là où elle s'est arrêtée). Aucune page n'est sautée : une page en échec arrête le script.
2. Sur chaque page : titres (p.hdg, ex. « beginning. ») et références (p.tskverse2), dans l'ordre. Les références
   d'avant le premier titre n'ont pas de titre (dans la base : « Référence croisée »).
3. Chaque référence est développée en versets : « Psaume 33:6,9 » -> 33:6, 33:9 ; « Psaume 102:25-30,40,45 » ;
   « 2 Samuel 15:1-18:33 » (sur plusieurs chapitres) ; « Psaume 120-134 » (chapitres entiers).
4. Comparaison, verset par verset, avec les trésors de la base (dans l'ordre des id) : une référence du site =
   un trésor ; même titre (titre d'origine, sauvegarde du 13/11) et mêmes versets cités.

Sorties :
  tsk_site.csv          chaque référence du site : verset source, rang, titre, libellé (« Psaume 33:6,9 »), versets
  tsk_comparaison.csv   chaque écart avec la base
La base n'est pas modifiée.

Usage (depuis la racine du projet) : python doc/Tresors/extraireTSK.py
"""
import csv
import html
import io
import os
import re
import subprocess
import sys
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests

sys.stdout.reconfigure(encoding='utf-8')
csv.field_size_limit(10 ** 9)

DOSSIER = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(DOSSIER, '.cache_tsk')
RACINE = os.path.dirname(os.path.dirname(DOSSIER))
CONTENEUR = 'supabase_db_bible-reader'
SITE = 'https://saintebible.com'
CONNEXIONS = 16
SLUGS = ('genesis exodus leviticus numbers deuteronomy joshua judges ruth 1_samuel 2_samuel 1_kings 2_kings '
         '1_chronicles 2_chronicles ezra nehemiah esther job psalms proverbs ecclesiastes songs isaiah jeremiah '
         'lamentations ezekiel daniel hosea joel amos obadiah jonah micah nahum habakkuk zephaniah haggai zechariah '
         'malachi matthew mark luke john acts romans 1_corinthians 2_corinthians galatians ephesians philippians '
         'colossians 1_thessalonians 2_thessalonians 1_timothy 2_timothy titus philemon hebrews james 1_peter 2_peter '
         '1_john 2_john 3_john jude revelation').split()

session = requests.Session()
session.headers['User-Agent'] = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) bible-reader'
session.mount('https://', requests.adapters.HTTPAdapter(pool_maxsize=CONNEXIONS))


def psql_csv(requete):
    r = subprocess.run(['docker', 'exec', CONTENEUR, 'psql', '-U', 'postgres', '-c',
                        f"\\copy ({requete}) to stdout with (format csv)"], capture_output=True)
    if r.returncode != 0:
        sys.exit(f"❌ Base : {r.stderr.decode('utf-8')}")
    return list(csv.reader(io.StringIO(r.stdout.decode('utf-8'))))


def page(slug, ch, v):
    chemin = os.path.join(CACHE, slug, f'{ch}-{v}.htm')
    if os.path.exists(chemin):
        with open(chemin, encoding='utf-8') as f:
            return f.read()
    url = f'{SITE}/tsk/{slug}/{ch}-{v}.htm'
    for essai in range(6):
        try:
            r = session.get(url, timeout=60)
            if r.status_code in (200, 404):
                texte = r.content.decode('utf-8', errors='replace') if r.status_code == 200 else ''
                os.makedirs(os.path.dirname(chemin), exist_ok=True)
                with open(chemin + '.tmp', 'w', encoding='utf-8') as f:
                    f.write(texte)
                os.replace(chemin + '.tmp', chemin)
                return texte
        except requests.RequestException:
            pass
        time.sleep(2 ** essai)
    raise RuntimeError(f'{url} : page introuvable après 6 essais')


# Libellé : texte jusqu'à la balise suivante (le site oublie parfois de fermer le lien, Apocalypse 22:11)
BLOC = re.compile(r'<p class="hdg">(.*?)</p>|<p class="tskverse2"><span class="tskref"><a href="/([^/"]+)/(\d+)-(\d+)\.htm">([^<]*)', re.S)


def analyser(texte):
    """[(titre, slug, libellé)] dans l'ordre de la page ; titre '' avant le premier titre."""
    debut = texte.find('vheading2')
    if debut < 0:
        return []
    titre, sortie = '', []
    for m in BLOC.finditer(texte, debut):
        if m.group(1) is not None:
            titre = html.unescape(re.sub(r'<[^>]+>', '', m.group(1))).strip()
            titre = re.sub(r'\.$', '', titre)
        else:
            libelle = html.unescape(m.group(5)).strip()
            # Lien non fermé : le texte du verset suit le libellé (« Apocalypse 16:8Le quatrième… »)
            if re.search(r'\d[^\W\d_]', libelle):
                libelle = re.match(r'^(.*?\d)(?=[^\W\d_])', libelle).group(1)
            sortie.append((titre, m.group(2), libelle))
    return sortie


def corriger_libelle(libelle):
    """Fautes de frappe du site (5 libellés) : « 7:12-15-18 » -> « 7:12-18 », « 1:7,-9 » -> « 1:7-9 »,
    « 4:8-1-,26 » -> « 4:8-10,26 »… (au plus proche de l'intention), ponctuation finale retirée."""
    l = libelle.strip().rstrip('.:;,')
    l = l.replace(',-', '-')
    l = re.sub(r'(\d+)-(\d)-,', lambda m: f'{m.group(1)}-{m.group(2)}0,', l)
    l = re.sub(r'(\d+)-(\d+)-(\d+)', r'\1-\3', l)
    return l


def developper(libelle, nb_versets):
    """« Psaume 102:25-30,40,45 » -> [(102,25)…(102,30),(102,40),(102,45)] ; nb_versets : {chapitre: versets}."""
    try:
        return _developper(corriger_libelle(libelle), nb_versets)
    except (ValueError, IndexError):
        return None


def _developper(libelle, nb_versets):
    m = re.match(r'^(.*?)\s(\d+(?:[:,\-–]\s*\d+)*)$', libelle)
    if not m:
        return None
    reste = m.group(2).replace('–', '-').replace(' ', '')
    versets, chapitre = [], None
    for morceau in reste.split(','):
        a, _, b = morceau.partition('-')
        if ':' in a:
            ca, va = map(int, a.split(':'))
            chapitre = ca
        elif chapitre is None:  # chapitre entier : « Psaume 120 » ou « Psaume 120-134 »
            ca, va = int(a), None
        else:
            ca, va = chapitre, int(a)
        if not b:
            if va is None:
                versets += [(ca, x) for x in range(1, nb_versets.get(ca, 0) + 1)]
            else:
                versets.append((ca, va))
            continue
        if ':' in b:
            cb, vb = map(int, b.split(':'))
        elif va is None:
            cb, vb = int(b), None
        else:
            cb, vb = ca, int(b)
        c, v = ca, va or 1
        fin_v = vb if vb is not None else nb_versets.get(cb, 0)
        while (c, v) <= (cb, fin_v):
            if v > nb_versets.get(c, 0):
                c, v = c + 1, 1
                continue
            versets.append((c, v))
            v += 1
        if vb is not None:
            chapitre = cb
    return versets


def main():
    os.makedirs(CACHE, exist_ok=True)
    # Versets de la base (numérotation KJV, comme le site)
    lignes = psql_csv("select b.order_index, b.code, c.number, v.verse_number, v.id from verses v "
                      "join chapters c on c.id = v.chapter_id join books b on b.id = c.book_id "
                      "order by b.order_index, c.number, v.verse_number")
    versets = [(int(o), code, int(ch), int(v), int(vid)) for o, code, ch, v, vid in lignes]
    code_par_slug = {SLUGS[o - 1]: code for o, code, *_ in versets}
    nb = defaultdict(dict)  # code -> {chapitre: nombre de versets}
    for _, code, ch, v, _ in versets:
        nb[code][ch] = max(nb[code].get(ch, 0), v)

    print(f'1. Pages du site ({len(versets):,} versets, {CONNEXIONS} connexions)…', flush=True)
    pages, t0 = {}, time.time()
    with ThreadPoolExecutor(CONNEXIONS) as pool:
        futurs = {pool.submit(page, SLUGS[o - 1], ch, v): (code, ch, v) for o, code, ch, v, _ in versets}
        for n, f in enumerate(as_completed(futurs), 1):
            pages[futurs[f]] = f.result()  # une erreur arrête tout : rien n'est sauté
            if n % 2000 == 0 or n == len(futurs):
                print(f'   {n:,}/{len(futurs):,} ({time.time() - t0:.0f} s)', flush=True)

    print('2. Analyse des pages et développement des références…', flush=True)
    site = defaultdict(list)  # (code, ch, v) -> [(titre, libellé, [refs])]
    non_compris, corriges = [], []
    with open(os.path.join(DOSSIER, 'tsk_site.csv'), 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f, delimiter=';')
        w.writerow(['verset_source', 'rang', 'titre', 'libelle', 'versets'])
        for o, code, ch, v, _ in versets:
            for rang, (titre, slug, libelle) in enumerate(analyser(pages[(code, ch, v)]), 1):
                cible = code_par_slug.get(slug)
                refs = developper(libelle, nb[cible]) if cible else None
                if not refs:
                    non_compris.append(f'{code}.{ch}.{v} « {libelle} »')
                    refs = []
                elif corriger_libelle(libelle) != libelle.strip():
                    corriges.append(f'{code}.{ch}.{v} « {libelle} » lu « {corriger_libelle(libelle)} »')
                liste = [f'{cible}.{c}.{x}' for c, x in refs]
                site[(code, ch, v)].append((titre, libelle, liste))
                w.writerow([f'{code}.{ch}.{v}', rang, titre, libelle, ' '.join(liste)])

    print('3. Comparaison avec la base…', flush=True)
    # Titres d'origine (sauvegarde du 13/11, avant tout changement)
    origine = {}
    dump = os.path.join(RACINE, 'supabase', 'data.sql')
    with open(dump, encoding='utf-8') as fd:
        dans = False
        for ligne in fd:
            if ligne.startswith('COPY "public"."treasure_translations"'):
                dans = True
                continue
            if dans:
                if ligne.startswith('\\.'):
                    break
                p = ligne.rstrip('\n').split('\t')
                origine[p[0]] = p[2].replace('\\t', '\t').replace('\\\\', '\\')
    base = defaultdict(list)
    for vref, tid, refs in psql_csv(
            "select v.reference_code, t.id, coalesce(string_agg(v2.reference_code, ' ' order by tv.display_order, tv.id), '') "
            "from treasures t join verses v on v.id = t.source_verse_id left join treasure_verses tv on tv.treasure_id = t.id "
            "left join verses v2 on v2.id = tv.target_verse_id group by v.reference_code, t.id order by t.id"):
        base[vref].append((tid, origine.get(tid, ''), refs.split() if refs else []))

    stats, ecarts = Counter(), []
    for o, code, ch, v, _ in versets:
        cle = f'{code}.{ch}.{v}'
        s, b = site.get((code, ch, v), []), base.get(cle, [])
        stats['références du site'] += len(s)
        stats['trésors de la base'] += len(b)
        if len(s) != len(b):
            ecarts.append([cle, '', 'nombre de références différent', f'site {len(s)} / base {len(b)}', '', '', ''])
            stats['versets : nombre différent'] += 1
        for i, ((st, lib, sv), (tid, bt, bv)) in enumerate(zip(s, b), 1):
            titre_base = '' if bt == 'Référence croisée' else bt
            pb = []
            if st != titre_base:
                pb.append('titre')
            if sv != bv:
                pb.append('versets' if set(sv) != set(bv) else 'ordre des versets')
            if pb:
                stats['écart : ' + ' + '.join(pb)] += 1
                ecarts.append([cle, i, ' + '.join(pb), f'site « {st} » / base « {bt} » (trésor {tid})', lib,
                               ' '.join(sv), ' '.join(bv)])
            else:
                stats['identiques'] += 1
    with open(os.path.join(DOSSIER, 'tsk_comparaison.csv'), 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f, delimiter=';')
        w.writerow(['verset_source', 'rang', 'ecart', 'titres', 'libelle_site', 'versets_site', 'versets_base'])
        w.writerows(ecarts)
    print('✅ ' + ' · '.join(f'{k} : {v:,}' for k, v in stats.most_common()))
    for c in corriges:
        print(f'   libellé mal écrit sur le site : {c}')
    if non_compris:
        print(f'⚠️  {len(non_compris)} libellé(s) non compris : ' + ' | '.join(non_compris[:10]))


if __name__ == '__main__':
    main()

"""Relevé de l'indice des grues mobiles d'occasion en Europe.

Ce que fait le programme, à chaque lancement :
  1. Il lit toutes les annonces Mascus de grues tout-terrain et mobiles.
  2. Il garde Liebherr, Grove et Tadano (Faun et Demag compris), de 40 à 650 t, situées en Europe.
  3. Il calcule l'indice de la semaine (base 100 au 10/12/2026) et met à jour les fichiers de data/.
  4. Il régénère le site docs/index.html.

Usage :
  python releve.py            relevé complet puis site
  python releve.py --site     régénère seulement le site à partir de data/
"""
import csv, json, math, os, re, sys, time, statistics, urllib.request, datetime, pathlib

D = pathlib.Path(__file__).parent
DATA = D  # les fichiers de données sont à la racine du dépôt
MIN_ANNONCES = 150  # en dessous, on considère que Mascus a bloqué le relevé : on ne touche à rien

EU = set('FR DE NL BE LU IT ES PT AT CH PL CZ SK HU RO BG GR HR SI DK SE NO FI IE UK GB EE LV LT RS BA ME MK AL TR CY MT IS'.split())
MARQUES = re.compile(r'^(liebherr|grove|tadano|tadano faun|faun|demag|terex demag)$', re.I)
SEGMENTS = ['Tous', 'Liebherr', 'Grove', 'Tadano (Faun/Demag)']
BRANDS = SEGMENTS[1:]
CLASSES = ['40-60 t', '61-100 t', '101-200 t', '201-350 t', '351-650 t']
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml',
    'Accept-Language': 'fr-FR,fr;q=0.9,en;q=0.6',
}


# ---------- fichiers ----------
def lire(nom, sep=','):
    with open(DATA / nom, encoding='utf-8', newline='') as f:
        return [{k: (v or '') for k, v in r.items()} for r in csv.DictReader(f, delimiter=sep)]

def ecrire(nom, lignes, colonnes, sep=','):
    with open(DATA / nom, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=colonnes, delimiter=sep, extrasaction='ignore')
        w.writeheader()
        w.writerows(lignes)


# ---------- collecte ----------
def page(categorie, n):
    url = f'https://www.mascus.fr/travaux-publics/{categorie}' + (f'?page={n}' if n > 1 else '')
    for essai in range(3):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=40) as r:
                html = r.read().decode('utf-8', 'replace')
            m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
            if not m:
                return []
            j = json.loads(m.group(1))
            return (((j.get('props') or {}).get('pageProps') or {}).get('searchRes') or {}).get('searchData', {}).get('items') or []
        except Exception as e:
            print(f'  {categorie} page {n} : essai {essai + 1} échoué ({e})')
            time.sleep(5 * (essai + 1))
    raise RuntimeError(f'Mascus ne répond pas ({url})')

def collecter():
    items, vus = [], set()
    for cat in ['grues-tout-terrain', 'grues-mobiles']:
        for n in range(1, 91):
            lot = page(cat, n)
            print(f'{cat} page {n} : {len(lot)} annonces')
            if not lot:
                break
            for i in lot:
                if not MARQUES.match((i.get('brand') or '').strip()) or i.get('productId') in vus:
                    continue
                vus.add(i.get('productId'))
                items.append(i)
            time.sleep(0.6)
    return items


# ---------- calcul ----------
def capacite(marque, modele):
    m = re.sub(r'\s+', ' ', (modele or '').upper())
    b = (marque or '').upper()
    if re.search(r'FOR PARTS|TEILE|ONDERDELEN|OPHUG', m):
        return None
    x = re.search(r'\b(LTM|LTC|LTR|LTF|LTL|LRT)\s*-?\s*(1\d{3,4})', m)
    if x: return int(x.group(2)[1:])
    if b == 'LIEBHERR':
        x = re.match(r'(1\d{3,4})\b', m)
        if x: return int(x.group(1)[1:])
    x = re.search(r'\b(GMK|KMK)\s*-?\s*(\d)(\d{3})', m)
    if x: return int(x.group(3))
    for pat in (r'\bATF\s*-?\s*(\d{2,3})', r'\bRTF\s*-?\s*(\d{2,3})', r'\bAC\s*-?\s*\d\.(\d{3})', r'\bAC\s*-?\s*(\d{2,3})'):
        x = re.search(pat, m)
        if x: return int(x.group(1))
    x = re.search(r'\b(GR|TR)\s*-?\s*(\d{3,4})', m)
    if x: return round(int(x.group(2)) / 10)
    if b == 'GROVE':
        x = re.search(r'\b(RT|GRT|AT)\s*-?\s*(\d{3,4})', m)
        if x: return round(int(x.group(2)[1:]) * 0.907)
    return None

def groupe(b):
    b = b.lower()
    return 'Liebherr' if 'liebherr' in b else 'Grove' if 'grove' in b else 'Tadano (Faun/Demag)'

def classe(t):
    return '40-60 t' if t <= 60 else '61-100 t' if t <= 100 else '101-200 t' if t <= 200 else '201-350 t' if t <= 350 else '351-650 t'

def med(v):
    v = [float(x) for x in v if x not in (None, '')]
    return statistics.median(v) if v else None

def entier(x):
    return '' if x is None else str(round(x))

def calculer(items, jour):
    M = json.load(open(DATA / 'modele_reference.json', encoding='utf-8'))
    C, BASE = M['coefficients'], M['ratio_median_base_segments']
    an = int(jour[:4])
    toutes = []
    for i in items:
        cc = i.get('locationCountryCode')
        t = capacite(i.get('brand'), i.get('model'))
        if cc not in EU or not t or not 40 <= t <= 650:
            continue
        unite, compteur = i.get('meterReadoutUnit'), i.get('meterReadout')
        toutes.append({
            'code': (i.get('assetUrl') or '').rstrip('/').split('/')[-1].replace('.html', ''),
            'marque': groupe(i.get('brand') or ''), 'modele': re.sub(r'\s+', ' ', i.get('model') or '').strip()[:40],
            'capacite_t': t, 'classe': classe(t), 'annee': i.get('yearOfManufacture') or '',
            'heures': compteur if unite == 'h' and compteur else '', 'km': compteur if unite == 'km' and compteur else '',
            'pays': cc, 'prix_eur': i.get('priceEURO') if (i.get('priceEURO') or 0) > 0 else '',
            'vendeur': (i.get('companyName') or '').strip()[:30],
        })
    annonces = []
    for r in (x for x in toutes if x['prix_eur']):
        age = an - r['annee'] if r['annee'] else ''
        exclu = ''
        if re.search(r'damaged|accident|non working|as-is', r['modele'], re.I): exclu = 'endommagée / hors service'
        elif r['prix_eur'] / r['capacite_t'] < 700: exclu = 'prix anormalement bas'
        elif not r['annee']: exclu = 'année inconnue'
        ref = ''
        if not exclu:
            ref = round(math.exp(C['const'] + C['ln_capacite'] * math.log(r['capacite_t']) + C['age_ans'] * age
                                 + (C['grove'] if r['marque'] == 'Grove' else 0)
                                 + (C['tadano'] if r['marque'].startswith('Tadano') else 0)), -2)
        annonces.append({**r, 'age': age, 'exclu': exclu, 'prix_ref': ref, 'prix_par_tonne': round(r['prix_eur'] / r['capacite_t']),
                         'lien': f"https://www.mascus.fr/travaux-publics/grues-tout-terrain/a/{r['code']}.html",
                         'date_releve': jour, 'source': 'Mascus'})
    valides = [a for a in annonces if not a['exclu']]
    hist = []
    for s in SEGMENTS:
        v = valides if s == 'Tous' else [a for a in valides if a['marque'] == s]
        ratio = med([a['prix_eur'] / a['prix_ref'] for a in v])
        hist.append({'semaine': jour, 'segment': s, 'indice': '' if ratio is None else str(round(100 * ratio / BASE[s], 1)),
                     'annonces_total': str(len(toutes)) if s == 'Tous' else '', 'annonces_avec_prix': str(len(v)),
                     'prix_median_eur': entier(med([a['prix_eur'] for a in v]))})
    offre = []
    for c in CLASSES:
        for b in BRANDS:
            g = [r for r in toutes if r['marque'] == b and r['classe'] == c]
            if g:
                offre.append({'semaine': jour, 'marque': b, 'classe': c, 'annonces': len(g), 'avec_prix': sum(1 for r in g if r['prix_eur']),
                              'annee_mediane': entier(med([r['annee'] for r in g])), 'heures_mediane': entier(med([r['heures'] for r in g])),
                              'prix_median_eur': entier(med([r['prix_eur'] for r in g]))})
    def compte(cle):
        d = {}
        for r in toutes:
            if r[cle]: d[r[cle]] = d.get(r[cle], 0) + 1
        return sorted(d.items(), key=lambda x: -x[1])
    pays = [{'semaine': jour, 'pays': p, 'annonces': n} for p, n in compte('pays')]
    vendeurs = [{'semaine': jour, 'vendeur': v, 'annonces': n} for v, n in compte('vendeur')[:12]]
    return toutes, annonces, hist, offre, pays, vendeurs


def enregistrer(jour, annonces, hist, offre, pays, vendeurs):
    def remplacer(nom, nouvelles, colonnes):
        anciennes = [r for r in lire(nom) if r['semaine'] != jour]
        ecrire(nom, anciennes + nouvelles, colonnes)
    precedentes = lire('annonces_avec_prix.csv')
    remplacer('historique_indice.csv', hist, ['semaine', 'segment', 'indice', 'annonces_total', 'annonces_avec_prix', 'prix_median_eur'])
    remplacer('offre_par_segment.csv', offre, ['semaine', 'marque', 'classe', 'annonces', 'avec_prix', 'annee_mediane', 'heures_mediane', 'prix_median_eur'])
    remplacer('offre_par_pays.csv', pays, ['semaine', 'pays', 'annonces'])
    remplacer('principaux_vendeurs.csv', vendeurs, ['semaine', 'vendeur', 'annonces'])
    ecrire('annonces_avec_prix.csv', annonces, ['code', 'marque', 'modele', 'capacite_t', 'classe', 'annee', 'heures', 'km', 'pays', 'prix_eur',
                                                'vendeur', 'age', 'exclu', 'prix_ref', 'prix_par_tonne', 'lien', 'date_releve', 'source'])
    codes = {a['code'] for a in annonces}
    vendues = [p for p in precedentes if not p.get('exclu') and p['code'] not in codes and p.get('date_releve') != jour]
    nouvelles = [a for a in annonces if a['code'] not in {p['code'] for p in precedentes}]
    return vendues, nouvelles


# ---------- site ----------
def generer_site():
    data = {
        'historique': lire('historique_indice.csv'), 'annonces': lire('annonces_avec_prix.csv'),
        'offre': lire('offre_par_segment.csv'), 'pays': lire('offre_par_pays.csv'),
        'vendeurs': lire('principaux_vendeurs.csv'), 'veille': lire('veille_concurrence.csv', ';'),
        'modele': json.load(open(DATA / 'modele_reference.json', encoding='utf-8')),
    }
    html = (D / 'template.html').read_text(encoding='utf-8').replace('__MODE__', 'web')
    depot = os.environ.get('GITHUB_REPOSITORY')
    if depot:  # bouton réservé au propriétaire du dépôt : lance le relevé sur GitHub
        html = html.replace('<span class="web-badge">⟳ Mis à jour automatiquement chaque lundi</span>',
                            '<span class="web-badge">⟳ Mis à jour automatiquement chaque lundi</span>\n'
                            f'<a class="btn ghost web-only" href="https://github.com/{depot}/actions/workflows/releve.yml" target="_blank" rel="noopener">Lancer une mise à jour</a>', 1)
    payload = json.dumps(data, ensure_ascii=False).replace('</', '<\\/')
    (D / 'docs').mkdir(exist_ok=True)
    (D / 'docs' / 'index.html').write_text(html.replace('__DATA__', payload), encoding='utf-8')
    (D / 'docs' / '.nojekyll').write_text('')
    print('Site régénéré : docs/index.html')


def main():
    if '--site' in sys.argv:
        generer_site()
        return
    jour = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=1))).strftime('%Y-%m-%d')
    items = collecter()
    toutes, annonces, hist, offre, pays, vendeurs = calculer(items, jour)
    print(f'{len(toutes)} grues retenues, {len(annonces)} avec prix')
    if len(toutes) < MIN_ANNONCES:
        sys.exit(f'Relevé anormalement faible ({len(toutes)} grues) : Mascus a peut-être bloqué la collecte. Aucune donnée modifiée.')
    vendues, nouvelles = enregistrer(jour, annonces, hist, offre, pays, vendeurs)
    generer_site()
    tous = hist[0]
    resume = (f"## Relevé du {jour}\n\n- Indice : **{tous['indice']}** (base 100 au 10/12/2026)\n"
              f"- Grues en vente suivies : {len(toutes)} — annonces avec prix exploitables : {tous['annonces_avec_prix']}\n"
              f"- Annonces avec prix disparues depuis le relevé précédent (ventes probables) : {len(vendues)}\n"
              f"- Nouvelles annonces avec prix : {len(nouvelles)}\n"
              + ''.join(f"- {h['segment']} : {h['indice']}\n" for h in hist[1:]))
    print(resume)
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'], 'a', encoding='utf-8') as f:
            f.write(resume)


if __name__ == '__main__':
    main()

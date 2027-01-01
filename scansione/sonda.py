# sonda provvisoria, sesta parte: le etichette di wedotv e i canali YouTube da aggiungere
import collections, html, json, re, urllib.request
from concurrent.futures import ThreadPoolExecutor
import riconosci, scansiona, titoli
S = 'https://www.wedotv.com/'
def prova(f):
    try: f()
    except Exception as e: print('!!', f.__name__, type(e).__name__, str(e)[:200])
def visibile(t):
    t = re.sub(r'(?s)<(script|style|svg)[^>]*>.*?</\1>', ' ', t); return html.unescape(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', t)))
def wedo():
    t = scansiona.testo(S + 'it-it/murder-in-the-vineyard-1'); i = t.find('Lingue audio'); print('== etichette', re.sub(r'\s+', ' ', t[max(0, i - 900):i + 1600]))
    for m in (800, 1000, 1200, 1280, 1600, 1920):
        for e in ('jpg', 'webp'):
            try:
                with urllib.request.urlopen(urllib.request.Request('https://cdn-images.watch4.com/%d/3/4282204.%s' % (m, e), headers={'User-Agent': scansiona.AGENTE}), timeout=20) as r: print(m, e, r.status, r.headers.get('Content-Type'), len(r.read()))
            except Exception as x: print(m, e, x)
    it = list(dict.fromkeys(re.findall(r'<loc>(https://www\.wedotv\.com/it-it/[^<]+)', scansiona.testo(S + 'sitemap/movies.xml'))))
    def una(u):
        try: v = visibile(scansiona.testo(u)); p = lambda n: (re.search(n + r':\s*(.+?)\s*(?:Titolo originale|Classificazione per età|Genere|Lingue audio|Lingue dei sottotitoli|Cast|Regista|Punteggio IMDB|Paese|Anno|CONDIVIDI FILM)\b', v) or ['', ''])[1]; return u.rsplit('/', 1)[-1], p('Genere'), p('Lingue audio'), p('Lingue dei sottotitoli'), p('Anno'), p('Titolo originale')
        except Exception as e: return u, str(e)[:40], '', '', '', ''
    f = scansiona.insieme(una, it, 8); print('audio', collections.Counter(v[2] for v in f).most_common(15)); print('generi', collections.Counter(v[1] for v in f).most_common(50)); print('anno', collections.Counter(bool(v[4]) for v in f))
    print('non italiani', [(v[0], v[2], v[3]) for v in f if 'Italiano' not in v[2]][:40]); print('due generi', [v[:3] for v in f if ',' in v[1]][:5])
NUOVI = {'fchorror': ('Film&Clips Horror', 'eAvnOVayL-xmQUCnZvIVyw', 'horror'), 'grjngo': ('Grjngo', 'ZycS8foaGIQ0cb2Lg61u1g', 'western'), 'peplum': ('Western | Peplum', 'rScQ_gQ_aJs-A7ZfadxbLg', ''),
         'poliziottesco': ('Cinema Poliziottesco', 'qvAAKgK9kRJwlEIdMCCKwA', 'thriller'), 'docuvisione': ('DocuVisione', 'xHKHdQ8-s6k4NN_Coy7qBw', 'documentario'), 'fffmalavita': ('FFF Malavita', 'nlIHy-GFS1wu0lhUrgDikQ', 'thriller'),
         'fcprincipale': ('Film&Clips', 'NT5YLfnn2cQGIxGw8iOxJQ', '')}
def youtube():
    d = json.loads(scansiona.testo('https://raw.githubusercontent.com/mariorascato-create/RascatoAI/gh-pages/elenco/catalogo.json')); noti = {titoli.senza_accenti(s['t']) for s in d['film'].values()}; video = {x for i, s in d['film'].items() for x in [i] + (s.get('alt') or [])}
    riconosci.CANALI.update(NUOVI)
    for c, (n, k, g) in NUOVI.items():
        voci = scansiona._raccolta('UULF' + k) or []; buoni = []
        for v in voci:
            if (v.get('duration') or 0) < 50 * 60: continue
            s = riconosci.scheda(v.get('id'), v.get('title') or '', '', c, '')
            if s: buoni.append((s, v))
        ital = [(s, v) for s, v in buoni if re.search(r'ital|\bita\b|film\s*complet', v['title'], re.I)]; nuovi = [(s, v) for s, v in buoni if titoli.senza_accenti(s['t']) not in noti and 'yt:' + v['id'] not in video]
        print('\n==', n, 'video', len(voci), 'riconosciuti', len(buoni), 'con «italiano»', len(ital), 'titoli nuovi', len(nuovi), 'nuovi italiani', sum((s, v) in ital for s, v in nuovi), 'anni dal 2010', sum((s.get('a') or 0) >= 2010 for s, _ in nuovi))
        print('   riconosciuti:', ' ## '.join(v['title'] for _, v in buoni[:12])[:1500]); print('   nuovi:', ' ## '.join('%s (%s)' % (s['t'], s.get('a')) for s, _ in nuovi[:40])[:1800])
        scartati = [v.get('title') or '' for v in voci if (v.get('duration') or 0) >= 3000 and not riconosci.scheda(v.get('id'), v.get('title') or '', '', c, '')]; print('   scartati', len(scartati), ' ## '.join(scartati[:12])[:1200])
for f in (wedo, youtube): prova(f)

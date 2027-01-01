# sonda provvisoria: le liste a pagamento di Rakuten TV, i campi di una scheda, i film gratis aggiunti di recente
import collections, json, sys, urllib.request
sys.path.insert(0, 'scansione')
import recenti
R, C = recenti.RAKUTEN, recenti._CHI
def prendi(u):
    with urllib.request.urlopen(urllib.request.Request(u, headers=recenti._TESTA), timeout=60) as x: return json.loads(x.read())
d = prendi('%sgardens/store?%s' % (R, C))['data']['lists']
liste = [l for l in (d.get('data') if isinstance(d, dict) else d) if l]
tutti, dove = {}, collections.defaultdict(list)
for l in liste:
    n = 0
    try:
        pagine = 1; p = 1
        while p <= pagine and p <= 6:
            r = prendi('%slists/%s/contents?%s&page=%d&per_page=50' % (R, l['id'], C, p)); m = r['meta']['pagination']; pagine = m['total_pages']; n = m['count']; p += 1
            for s in r['data']:
                if s and s.get('type') == 'movies': tutti[s['id']] = s; dove[s['id']].append(l['id'])
    except Exception as e: print('   errore', l['id'], type(e).__name__, str(e)[:100])
    print('  ', l['id'], '|', l.get('name'), '|', l.get('category'), '|', n)
print('titoli diversi', len(tutti), collections.Counter(s.get('year') for s in tutti.values() if (s.get('year') or 0) >= 2018))
print('etichette', collections.Counter(s.get('label') for s in tutti.values()).most_common(25))
print('modi', collections.Counter(tuple(p.get('kind') for p in (s.get('labels') or {}).get('purchase_types') or []) for s in tutti.values()))
n = [s for s in tutti.values() if (s.get('year') or 0) >= 2025]
print(len(n), 'dal 2025:', '; '.join('%s (%s, %s)' % (s['title'], s['year'], s.get('label')) for s in sorted(n, key=lambda s: -((s.get('highlighted_score') or {}).get('amount_of_votes') or 0))))
s = prendi('%smovies/odissea?%s' % (R, C))['data']
print(json.dumps({k: s[k] for k in ('plot', 'actors', 'directors', 'original_title', 'order_options', 'images') if k in s}, ensure_ascii=False)[:5200])
r = prendi('%slists/free-recently-added/contents?%s&page=1&per_page=50' % (R, C)); print('gratis aggiunti di recente', r['meta'], '; '.join('%s (%s)' % (x['title'], x.get('year')) for x in r['data']))

# sonda provvisoria: nuove uscite di Rakuten TV e identificativi delle piattaforme su Wikidata
import json, re, sys, time, urllib.parse, urllib.request, collections
sys.path.insert(0, 'scansione')
import recenti
def prendi(u, testa=None, att=60):
    r = urllib.request.Request(u, headers=testa or recenti._TESTA)
    with urllib.request.urlopen(r, timeout=att) as x: return json.loads(x.read())
def prova(nome, f):
    try: f()
    except Exception as e: print('!!', nome, type(e).__name__, str(e)[:200])
R, C = recenti.RAKUTEN, recenti._CHI
def giardini():
    for g in ('home', 'store', 'movies', 'cinema', 'premium', 'new', 'subscription'):
        try:
            d = prendi('%sgardens/%s?%s' % (R, g, C))['data']
            print('== giardino', g, d.get('name'), len(d.get('lists') or {}))
            for l in ((d.get('lists') or {}).get('data') if isinstance(d.get('lists'), dict) else d.get('lists')) or []:
                print('   ', l.get('id'), '|', l.get('name'), '|', l.get('category'), '|', ((((l.get('contents') or {}).get('meta') or {}).get('pagination')) or {}).get('count'))
        except Exception as e: print('== giardino', g, type(e).__name__, str(e)[:120])
prova('giardini', giardini)
def nuove():
    d = prendi('%slists/cinema-le-migliori-nuove-uscite/contents?%s&page=1&per_page=100' % (R, C))
    print(d.get('meta')); v = d['data']
    for s in v[:100]:
        pt = [(p.get('kind'), p.get('label')) for p in (s.get('labels') or {}).get('purchase_types') or []]
        print('  ', s['id'], '|', s['title'], s.get('year'), s.get('duration'), '|', s.get('label'), '|', pt, '|', (s.get('highlighted_score') or {}).get('amount_of_votes'), [g['id'] for g in s.get('genres') or []], [r.get('name') for r in (s.get('labels') or {}).get('ribbons') or []])
    a = dict(v[0]); a.pop('genres', None); print(json.dumps(a, ensure_ascii=False)[:3500])
prova('nuove', nuove)
def scheda():
    d = prendi('%smovies/spider-man-brand-new-day?%s' % (R, C))['data']
    print(sorted(d)); print(json.dumps({k: d[k] for k in d if 'order' in k or 'price' in k or 'offer' in k or 'purchase' in k}, ensure_ascii=False)[:2500])
prova('scheda', scheda)
W = {'User-Agent': recenti._CONTATTO['User-Agent'], 'Accept': 'application/sparql-results+json'}
def wiki():
    q = '''SELECT ?f ?t ?n (MIN(?d) AS ?dal) (SAMPLE(?nf) AS ?netflix) (SAMPLE(?pv) AS ?prime) (SAMPLE(?di) AS ?disney) (SAMPLE(?im) AS ?imdb) (SAMPLE(?tm) AS ?tmdb) (GROUP_CONCAT(DISTINCT ?dl; separator=",") AS ?distr) WHERE {
 ?f wdt:P577 ?d . hint:Prior hint:rangeSafe true . FILTER(?d >= "2026-03-01T00:00:00Z"^^xsd:dateTime && ?d <= "2027-01-31T00:00:00Z"^^xsd:dateTime)
 ?f wdt:P31/wdt:P279* wd:Q11424 ; wikibase:sitelinks ?n . FILTER(?n >= 7)
 OPTIONAL { ?f rdfs:label ?t . FILTER(LANG(?t)="it") }
 OPTIONAL { ?f wdt:P1874 ?nf } OPTIONAL { ?f wdt:P8055 ?pv } OPTIONAL { ?f wdt:P7595 ?di } OPTIONAL { ?f wdt:P345 ?im } OPTIONAL { ?f wdt:P4947 ?tm }
 OPTIONAL { ?f wdt:P750 ?di2 . ?di2 rdfs:label ?dl . FILTER(LANG(?dl)="en") FILTER(?di2 IN (wd:Q907311, wd:Q82345560, wd:Q54958752, wd:Q16954203, wd:Q115371)) }
} GROUP BY ?f ?t ?n ORDER BY DESC(?n) LIMIT 400'''
    t = time.time(); d = prendi('https://query.wikidata.org/sparql?format=json&query=' + urllib.parse.quote(q), W, 70)['results']['bindings']
    print('wikidata', len(d), 'film in %.1f s' % (time.time() - t)); g = lambda r, k: (r.get(k) or {}).get('value', '')
    print(collections.Counter((bool(g(r, 'netflix')), bool(g(r, 'prime')), bool(g(r, 'disney')), g(r, 'distr')) for r in d).most_common(20))
    for r in d[:120]: print('  ', g(r, 'n'), g(r, 't'), g(r, 'dal')[:10], '| nf', g(r, 'netflix'), '| pv', g(r, 'prime'), '| d+', g(r, 'disney'), '|', g(r, 'distr'), '|', g(r, 'tmdb'))
prova('wiki', wiki)

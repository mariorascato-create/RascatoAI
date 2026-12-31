"""Seconda prova: quanti film offre davvero ogni fonte. Non salva nulla."""
import collections, gzip, json, re, subprocess, sys, time, urllib.error, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
def leggi(url, dati=None, testa=None, attesa=25):
    t = dict({'User-Agent': UA, 'Accept-Language': 'it-IT,it;q=0.9', 'Accept-Encoding': 'gzip'}, **(testa or {}))
    r = urllib.request.Request(url, data=json.dumps(dati).encode() if dati is not None else None, headers=t)
    if dati is not None: r.add_header('Content-Type', 'application/json')
    with urllib.request.urlopen(r, timeout=attesa) as x:
        g = x.read()
        if x.headers.get('Content-Encoding') == 'gzip': g = gzip.decompress(g)
        return g, dict((k.lower(), v) for k, v in x.headers.items())
j = lambda u, **k: json.loads(leggi(u, **k)[0])
def prova(nome, f):
    t = time.time()
    try: esito = f()
    except urllib.error.HTTPError as e: esito = 'HTTP %s %s' % (e.code, e.read()[:200])
    except Exception as e: esito = '%s: %s' % (type(e).__name__, str(e)[:200])
    print('[%5.1fs] %-22s %s' % (time.time() - t, nome, esito), flush=True)

def rai():
    d = j('https://www.raiplay.it/dl/RaiTV/RaiPlayMobile/Prod/Config/programmiAZ-elenco.json'); v = [x for l in d.values() for x in l]
    print('   tipologie', collections.Counter(x.get('tipology') for x in v).most_common(14)); film = [x for x in v if x.get('tipology') == 'Film']
    print('   stato', collections.Counter((x.get('status'), x.get('inOnda')) for x in film)); print('   campi', sorted(film[0]) if film else '-')
    print('   anni', collections.Counter((x.get('PLRanno') or '?')[:3] for x in film).most_common(12))
    def uno(x):
        s = re.search(r'/programmi/([\w-]+)', x['PathID']).group(1)
        try:
            p = j('https://www.raiplay.it/programmi/%s.json' % s); q = p.get('first_item_path') or ''; i = p.get('program_info') or {}
            if not q: return s, 'senza video', None, p
            w = j('https://www.raiplay.it' + q.replace('.html', '.json')); r = (w.get('rights_management') or {}).get('rights') or {}
            return s, 'drm' if r.get('drm') else 'chiaro', w, p
        except urllib.error.HTTPError as e: return s, 'http %d' % e.code, None, None
        except Exception as e: return s, type(e).__name__, None, None
    with ThreadPoolExecutor(8) as e: esiti = list(e.map(uno, film[::max(1, len(film) // 120)]))
    print('   campione', len(esiti), collections.Counter(x[1] for x in esiti))
    b = next((x for x in esiti if x[1] == 'chiaro'), None)
    if b: print('   programma', json.dumps({k: v for k, v in b[3].items() if k not in ('blocks',)}, ensure_ascii=False)[:2600]); print('   video', json.dumps({k: v for k, v in b[2].items() if k not in ('images', 'program_info')}, ensure_ascii=False)[:1500])
    return 'film in elenco %d' % len(film)

def mediaset():
    b = 'https://api-ott-prod-fe.mediaset.net/PROD/play/'
    g, t = leggi(b + 'idm/anonymous/login/v1.0', {'cid': 'dc4e7d82-89a5-4a96-acac-d3c7f2ca6d67', 'platform': 'pc', 'appName': 'web/mediasetplay-web/576ea90'})
    r = json.loads(g)['response']; h = {'t-apigw': t.get('t-apigw', ''), 't-cts': t.get('t-cts', '')}
    def q(nome, u, stampa=700):
        try:
            z = j(u, testa=h); x = z.get('response') or z
            e = x.get('entries') if isinstance(x, dict) else None
            if e is None and isinstance(x, dict) and x.get('blocks') is not None:
                print('   ', nome, 'blocchi', [(k.get('title'), len(k.get('items') or []), k.get('_viewAll')) for k in x['blocks']][:16], x.get('pagination')); e = [i for k in x['blocks'] for i in k.get('items') or []]
            print('   ', nome, 'voci', len(e or []), 'altri', x.get('hasMore') if isinstance(x, dict) else '', json.dumps((e or [z])[0], ensure_ascii=False)[:stampa])
        except urllib.error.HTTPError as k: print('   ', nome, 'HTTP', k.code, k.read()[:160])
        except Exception as k: print('   ', nome, type(k).__name__, str(k)[:160])
    ident = {'traceCid': r['traceCid'], 'cwId': r['cwId']}
    q('azlisting senza inOnda', b + 'rec/azlisting/v1.0?' + urllib.parse.urlencode(dict({'query': '*:*', 'categories': 'Cinema', 'hitsPerPage': 100, 'page': 1}, **ident)), 1800)
    q('catalogo filmCommedia', b + 'rec2/cataloguelisting/v1.0?' + urllib.parse.urlencode(dict({'platform': 'pc', 'uxReference': 'filmCommedia', 'hitsPerPage': 100, 'page': 1}, **ident)), 1800)
    u = b + 'reco/anonymous/v2.0?uxReference=%s&shortId=&query=&params=&contentId=&sid=62b41c3e-e72f-4b49-ac50-499b764b1d01&property=play&tenant=play-prod-v2&userContext=iwiAeyJwbGF0Zm9ybSI6IndlYiJ9Aw%%3D%%3D&aresContext=&clientId=G00ACCwObNtI1hELC00Y%%2F1lLGLO9DiMr61MsOinSApNJaWtOOU0CpThpZXaiw8YYOJa0mtUNXCoONJ7UmP4IHgM%%3D&page=1&hitsPerPage=24'
    for c in ('filmUltimiArrivi', 'filmPiuVisti24H', 'filmClustering', 'multipleBlockFilm'): q('reco ' + c, u % c, 1500)
    f = 'https://feed.entertainment.tv.theplatform.eu/f/PR1GhC/mediaset-prod-all-programs?'
    q('feed film', f + urllib.parse.urlencode({'byProgramType': 'movie', 'range': '1-20', 'count': 'true', 'sort': 'mediasetprogram$publishInfo_lastPublished|desc'}), 2600)
    q('feed film gratis', f + urllib.parse.urlencode({'byProgramType': 'movie', 'byCustomValue': '{channelsRights}{AVOD}', 'range': '1-5', 'count': 'true'}), 300)
    return 'accesso ok'

def rsi():
    d = j('https://il.srgssr.ch/integrationlayer/2.0/rsi/topicList/tv'); t = {x['title']: x['id'] for x in d['topicList']}; e = []; u = 'https://il.srgssr.ch/integrationlayer/2.0/rsi/mediaList/video/latestByTopic/%s?pageSize=100' % t['Film']
    for _ in range(6):
        x = j(u); e += x.get('mediaList') or []; u = x.get('next')
        if not u: break
    print('   blocchi', collections.Counter(m.get('blockReason') for m in e), collections.Counter(m.get('type') for m in e)); print('   durate >60 min', sum((m.get('duration') or 0) > 3600000 for m in e))
    print('   titoli', [(m.get('title'), round((m.get('duration') or 0) / 60000), m.get('blockReason')) for m in e if (m.get('duration') or 0) > 3600000][:40]); return 'voci %d' % len(e)

def arte():
    n = []
    for cod in ('CIN', 'CMG'):
        try:
            d = j('https://api.arte.tv/api/emac/v4/it/web/pages/' + cod); z = (d.get('value') or d).get('zones') or []
            for x in z:
                for v in ((x.get('content') or {}).get('data')) or []: n.append(v)
        except Exception as e: print('   ', cod, e)
    print('   ', [(v.get('title'), v.get('subtitle'), (v.get('duration') or 0) // 60 if isinstance(v.get('duration'), int) else v.get('durationLabel'), v.get('geoblocking'), v.get('audioVersions')) for v in n][:30]); return len(n)

for n, f in (('RaiPlay', rai), ('Mediaset', mediaset), ('RSI', rsi), ('ARTE', arte)): prova(n, f)

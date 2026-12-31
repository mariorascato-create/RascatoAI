"""Terza prova: raccoglie i dati veri delle fonti in un allegato temporaneo, per scrivere lo scanner."""
import collections, gzip, json, os, re, subprocess, sys, time, urllib.error, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
os.makedirs('dati', exist_ok=True)
def leggi(url, dati=None, testa=None, attesa=25):
    t = dict({'User-Agent': UA, 'Accept-Language': 'it-IT,it;q=0.9', 'Accept-Encoding': 'gzip'}, **(testa or {}))
    r = urllib.request.Request(url, data=json.dumps(dati).encode() if dati is not None else None, headers=t)
    if dati is not None: r.add_header('Content-Type', 'application/json')
    with urllib.request.urlopen(r, timeout=attesa) as x:
        g = x.read()
        if x.headers.get('Content-Encoding') == 'gzip': g = gzip.decompress(g)
        return g, dict((k.lower(), v) for k, v in x.headers.items())
j = lambda u, **k: json.loads(leggi(u, **k)[0])
salva = lambda n, d: json.dump(d, open('dati/%s.json' % n, 'w'), ensure_ascii=False)
def prova(nome, f):
    t = time.time()
    try: esito = f()
    except urllib.error.HTTPError as e: esito = 'HTTP %s %s' % (e.code, e.read()[:200])
    except Exception as e: esito = '%s: %s' % (type(e).__name__, str(e)[:200])
    print('[%5.1fs] %-14s %s' % (time.time() - t, nome, esito), flush=True)

def rai():
    d = j('https://www.raiplay.it/dl/RaiTV/RaiPlayMobile/Prod/Config/programmiAZ-elenco.json'); film = [x for l in d.values() for x in l if x.get('tipology') == 'Film']
    slug = {re.search(r'/programmi/([\w-]+)', x['PathID']).group(1): x for x in film}
    pag = leggi('https://www.raiplay.it/film/', attesa=60)[0].decode('utf-8', 'replace'); inpag = set(re.findall(r'/programmi/([\w-]+)', pag))
    ind = json.dumps(j('https://www.raiplay.it/tipologia/film/index.json')); inind = set(re.findall(r'/programmi/([\w-]+)', ind))
    tutti = sorted(set(slug) | inpag | inind); print('   A-Z', len(slug), 'pagina', len(inpag), 'indice', len(inind), 'fuori da A-Z', len((inpag | inind) - set(slug)), 'insieme', len(tutti))
    def uno(s):
        for n in (1, 2):
            try:
                p = j('https://www.raiplay.it/programmi/%s.json' % s); q = p.get('first_item_path') or ''; w = {}
                if q: w = j('https://www.raiplay.it' + q.replace('.html', '.json'))
                p.pop('blocks', None); return s, {'p': p, 'v': {k: w.get(k) for k in ('video', 'rights_management', 'login_required', 'form', 'date_published', 'availability', 'images', 'details')}}
            except urllib.error.HTTPError as e:
                if e.code in (404, 410): return s, e.code
            except Exception as e: pass
            time.sleep(1)
        return s, None
    with ThreadPoolExecutor(10) as e: es = dict(e.map(uno, tutti))
    ok = {s: v for s, v in es.items() if isinstance(v, dict)}; salva('rai', ok)
    c = collections.Counter('404' if v in (404, 410) else 'errore' if v is None else 'senza video' if not (v['v'].get('video') or {}).get('content_url') else 'drm' if ((v['v'].get('rights_management') or {}).get('rights') or {}).get('drm') else 'chiaro' for v in es.values())
    print('   tipologie', collections.Counter(t.get('nome') for v in ok.values() for t in (v['p'].get('program_info') or {}).get('typologies') or []).most_common(8)); return dict(c)
def rsi():
    t = {x['title']: x['id'] for x in j('https://il.srgssr.ch/integrationlayer/2.0/rsi/topicList/tv')['topicList']}; tot = {}
    for nome in ('Film', 'Documentari'):
        e = []; u = 'https://il.srgssr.ch/integrationlayer/2.0/rsi/mediaList/video/latestByTopic/%s?pageSize=100' % t[nome]
        for _ in range(10):
            x = j(u); e += x.get('mediaList') or []; u = x.get('next')
            if not u: break
        tot[nome] = [m for m in e if not m.get('blockReason')]
        print('   ', nome, len(e), 'liberi', len(tot[nome]), [(m['title'], round(m['duration'] / 60000)) for m in tot[nome] if m['duration'] > 2700000][:25])
    salva('rsi', tot); return 'ok'
def arte():
    tot = {}
    for cod in ('CIN', 'CMG', 'DOR', 'HIS', 'SCI'):
        try: d = j('https://api.arte.tv/api/emac/v4/it/web/pages/' + cod)
        except Exception as e: print('   ', cod, e); continue
        for z in (d.get('value') or d).get('zones') or []:
            c = z.get('content') or {}; v = list(c.get('data') or [])
            try:
                p = 1
                while p < 9:
                    x = j('https://api.arte.tv/api/emac/v4/it/web/zones/%s/content?page=%d&pageSize=100' % (z['id'], p)); x = x.get('value') or x; n = x.get('data') or []; v += n; p += 1
                    if not ((x.get('pagination') or {}).get('links') or {}).get('next') or not n: break
            except Exception as e: pass
            for m in v:
                if m.get('programId') and m.get('type') != 'collection': m['_zona'] = '%s / %s' % (cod, z.get('title')); tot[m['programId']] = m
        print('   ', cod, len(tot), [z.get('title') for z in (d.get('value') or d).get('zones') or []][:14])
    salva('arte', tot); m = next(iter(tot.values())); print('   esempio', json.dumps(m, ensure_ascii=False)[:900])
    lunghi = [m for m in tot.values() if (m.get('duration') or 0) > 3300]; print('   oltre 55 min', len(lunghi), [(m.get('title'), m.get('subtitle'), m['duration'] // 60, (m.get('geoblocking') or {}).get('code'), m['_zona']) for m in lunghi][:40])
    f = next((m for m in lunghi if 'film' in m['_zona'].lower() or 'ArteKino' in m['_zona']), m); c = j('https://api.arte.tv/api/player/v2/config/it/' + f['programId']); salva('arte_player', c)
    print('   flussi', [(s.get('url', '')[:90], [v.get('label') for v in s.get('versions') or []]) for s in c['data']['attributes']['streams']][:6]); return len(tot)
def mediaset():
    f = 'https://feed.entertainment.tv.theplatform.eu/f/PR1GhC/'
    for nome, u in (('v2 film', f + 'mediaset-prod-all-programs-v2?byProgramType=movie&range=1-3&count=true'), ('v1 film', f + 'mediaset-prod-all-programs?byProgramType=movie&range=1-3&count=true'), ('stazioni', f + 'mediaset-prod-all-stations?range=1-3&count=true'),
                    ('v2 cinema', f + 'mediaset-prod-all-programs-v2?byTags=category:Cinema&range=1-3&count=true')):
        try: d = j(u); print('   ', nome, 'totale', d.get('totalResults'), 'voci', len(d.get('entries') or []), json.dumps((d.get('entries') or [d])[0], ensure_ascii=False)[:2300])
        except urllib.error.HTTPError as k: print('   ', nome, 'HTTP', k.code, k.read()[:200])
        except Exception as k: print('   ', nome, type(k).__name__, str(k)[:200])
    h = leggi('https://mediasetinfinity.mediaset.it/film')[0].decode('utf-8', 'replace'); print('    pagina film', len(h), 'byte ·', sorted(set(re.findall(r'https://[\w.-]*(?:api|graph)[\w.-]*mediaset[\w./-]*', h)))[:12], '· schede', len(set(re.findall(r'href="(/(?:video|movie|film)[^"]+)"', h)))); open('dati/mediaset_film.html', 'w').write(h); return 'fatto'
def la7():
    h = leggi('https://www.la7play.it/film')[0].decode('utf-8', 'replace'); t = ''.join(json.loads('"' + m + '"') for m in re.findall(r'self\.__next_f\.push\(\[1,"((?:[^"\\]|\\.)*)"\]\)', h)); f = {}
    for m in re.finditer(r'\{"__typename":"NodeEventoSingolo"', t): x = json.JSONDecoder().raw_decode(t, m.start())[0]; f[x['id']] = x
    salva('la7', f); p = next(iter(f.values()))['path']; open('dati/la7_film.html', 'w').write(leggi('https://www.la7play.it' + p)[0].decode('utf-8', 'replace')); return len(f)
def youtube():
    sys.path.insert(0, 'scansione'); can = json.load(open('scansione/canali.json')); tot = {}
    def uno(v):
        r = subprocess.run([sys.executable, '-m', 'yt_dlp', '--flat-playlist', '-J', '--no-warnings', '--extractor-args', 'youtube:lang=it', 'https://www.youtube.com/playlist?list=' + v], capture_output=True, text=True, timeout=300)
        try: d = json.loads(r.stdout); return v, {'title': d.get('title'), 'channel': d.get('channel'), 'e': [{k: x.get(k) for k in ('id', 'title', 'duration', 'view_count', 'description', 'timestamp')} for x in d.get('entries') or []]}
        except Exception: return v, r.stderr[-160:]
    with ThreadPoolExecutor(4) as e:
        for v, d in e.map(uno, can): tot[v] = d
    salva('youtube', tot); male = {v: d for v, d in tot.items() if isinstance(d, str)}; print('   raccolte', len(tot), 'fallite', len(male), list(male.items())[:4])
    print('   video diversi', len({x['id'] for d in tot.values() if isinstance(d, dict) for x in d['e']}), 'oltre 55 min', len({x['id'] for d in tot.values() if isinstance(d, dict) for x in d['e'] if (x['duration'] or 0) > 3300})); return 'ok'
for n, f in (('RaiPlay', rai), ('LA7', la7), ('RSI', rsi), ('ARTE', arte), ('Mediaset', mediaset), ('YouTube', youtube)): prova(n, f)

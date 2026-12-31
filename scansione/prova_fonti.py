"""Prova una volta sola quali fonti rispondono dai server di GitHub. Non salva nulla."""
import gzip, json, re, subprocess, sys, time, urllib.error, urllib.parse, urllib.request
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'

def leggi(url, dati=None, testa=None, attesa=25):
    t = dict({'User-Agent': UA, 'Accept-Language': 'it-IT,it;q=0.9', 'Accept-Encoding': 'gzip'}, **(testa or {}))
    r = urllib.request.Request(url, data=json.dumps(dati).encode() if dati is not None else None, headers=t)
    if dati is not None: r.add_header('Content-Type', 'application/json')
    with urllib.request.urlopen(r, timeout=attesa) as x:
        g = x.read()
        if x.headers.get('Content-Encoding') == 'gzip': g = gzip.decompress(g)
        return g, dict((k.lower(), v) for k, v in x.headers.items()), x.geturl()

def prova(nome, f):
    t = time.time()
    try: esito = f()
    except urllib.error.HTTPError as e: esito = 'HTTP %s' % e.code
    except Exception as e: esito = '%s: %s' % (type(e).__name__, str(e)[:160])
    print('[%5.1fs] %-26s %s' % (time.time() - t, nome, esito), flush=True)

def rai_indice():
    d = json.loads(leggi('https://www.raiplay.it/tipologia/film/index.json')[0]); v = d.get('contents') or []
    return 'blocchi %d · %s' % (len(v), [(b.get('type'), b.get('name'), len(b.get('contents') or [])) for b in v][:30])
def rai_pagina():
    h = leggi('https://www.raiplay.it/film/')[0].decode('utf-8', 'replace'); return '%d byte, schede %d' % (len(h), len(set(re.findall(r'/programmi/([\w-]+)', h))))
def rai_film():
    d = json.loads(leggi('https://www.raiplay.it/programmi/elfme.json')[0]); p = d.get('first_item_path'); i = d.get('program_info') or {}
    v = json.loads(leggi('https://www.raiplay.it' + p.replace('.html', '.json'))[0]) if p else {}
    return 'scheda ok, anno %s, percorso %s, diritti %s, video %s' % (i.get('year'), p, json.dumps(v.get('rights_management'))[:260], str((v.get('video') or {}).get('content_url'))[:110])
def rai_az():
    d = json.loads(leggi('https://www.raiplay.it/dl/RaiTV/RaiPlayMobile/Prod/Config/programmiAZ-elenco.json')[0])
    n = sum(len(x) for x in d.values()) if isinstance(d, dict) else len(d); primo = next(iter(d.values())) if isinstance(d, dict) else d
    return 'voci %d · chiavi %s · esempio %s' % (n, list(d)[:5] if isinstance(d, dict) else '-', json.dumps(primo[0], ensure_ascii=False)[:420])
def la7():
    h = leggi('https://www.la7play.it/film')[0].decode('utf-8', 'replace')
    t = ''.join(json.loads('"' + m + '"') for m in re.findall(r'self\.__next_f\.push\(\[1,"((?:[^"\\]|\\.)*)"\]\)', h)); f = {}
    for m in re.finditer(r'\{"__typename":"NodeEventoSingolo"', t):
        x = json.JSONDecoder().raw_decode(t, m.start())[0]
        if x.get('path'): f[x['id']] = x
    e = next(iter(f.values()), {})
    return 'film %d · chiavi %s · %s' % (len(f), list(e)[:14], json.dumps(e, ensure_ascii=False)[:500])
def mediaset():
    b = 'https://api-ott-prod-fe.mediaset.net/PROD/play/'
    g, t, _ = leggi(b + 'idm/anonymous/login/v1.0', {'cid': 'dc4e7d82-89a5-4a96-acac-d3c7f2ca6d67', 'platform': 'pc', 'appName': 'web/mediasetplay-web/576ea90'})
    r = json.loads(g)['response']; h = {'t-apigw': t.get('t-apigw', ''), 't-cts': t.get('t-cts', '')}
    q = urllib.parse.urlencode({'query': '*:*', 'categories': 'Cinema', 'inOnda': 'false', 'hitsPerPage': 100, 'page': 1, 'traceCid': r['traceCid'], 'cwId': r['cwId']})
    d = json.loads(leggi(b + 'rec/azlisting/v1.0?' + q, testa=h)[0]); x = d.get('response') or {}; e = x.get('entries') or []
    print('      azlisting:', len(e), 'altri', x.get('hasMore'), json.dumps(e[0], ensure_ascii=False)[:900] if e else str(d)[:300])
    u = b + 'reco/anonymous/v2.0?uxReference=%s&shortId=&query=&params=&contentId=&sid=62b41c3e-e72f-4b49-ac50-499b764b1d01&property=play&tenant=play-prod-v2&userContext=iwiAeyJwbGF0Zm9ybSI6IndlYiJ9Aw%%3D%%3D&aresContext=&clientId=G00ACCwObNtI1hELC00Y%%2F1lLGLO9DiMr61MsOinSApNJaWtOOU0CpThpZXaiw8YYOJa0mtUNXCoONJ7UmP4IHgM%%3D&page=1&hitsPerPage=24'
    for c in ('filmUltimiArrivi', 'filmClustering', 'multipleBlockFilm', 'filmCommedia'):
        try:
            z = json.loads(leggi(u % c, testa=h)[0]); bl = (z.get('response') or {}).get('blocks') or []
            print('      reco', c, 'blocchi', len(bl), [(k.get('title'), len(k.get('items') or []), k.get('_viewAll')) for k in bl][:14])
            if c == 'filmUltimiArrivi' and bl and bl[0].get('items'): print('        esempio', json.dumps(bl[0]['items'][0], ensure_ascii=False)[:1500])
        except Exception as k: print('      reco', c, type(k).__name__, str(k)[:120])
    return 'accesso anonimo ok'
def yt_feed():
    x = leggi('https://www.youtube.com/feeds/videos.xml?playlist_id=UULF4rMaEpZKmKwQJHtMUi3IaA')[0].decode(); return 'voci %d' % x.count('<entry>')
def yt_tutto(c, nome):
    def f():
        r = subprocess.run([sys.executable, '-m', 'yt_dlp', '--flat-playlist', '-J', '--no-warnings', 'https://www.youtube.com/playlist?list=UULF' + c], capture_output=True, text=True, timeout=240)
        if r.returncode: return 'errore ' + r.stderr[-200:]
        e = json.loads(r.stdout).get('entries') or []; k = e[0] if e else {}
        return '%s: %d video · campi %s · %s' % (nome, len(e), [a for a in k if k[a] is not None][:14], (k.get('title'), k.get('duration'), k.get('view_count')))
    return f
def pluto():
    d = json.loads(leggi('https://api.pluto.tv/v3/vod/categories?includeItems=false&deviceType=web')[0]); c = d.get('categories') or []
    return '%d categorie: %s' % (len(c), [x.get('name') for x in c][:10])
def arte():
    d = json.loads(leggi('https://api.arte.tv/api/emac/v4/it/web/pages/CIN')[0]); z = (d.get('value') or d).get('zones') or []
    return 'zone %d · %s' % (len(z), [(x.get('title'), len(((x.get('content') or {}).get('data')) or [])) for x in z][:12])
def rsi():
    d = json.loads(leggi('https://il.srgssr.ch/integrationlayer/2.0/rsi/topicList/tv')[0]); return [t.get('title') for t in d.get('topicList') or []][:30]
def flusso(u):
    def f():
        g, t, _ = leggi(u, attesa=12); s = g[:4000].decode('utf-8', 'replace'); return '%s · %s · cifrato %s' % (t.get('content-type'), s.split('\n')[0][:30], 'EXT-X-KEY' in s or 'SESSION-KEY' in s)
    return f
print('indirizzo pubblico:', leggi('https://ipinfo.io/country')[0].decode().strip() if True else '')
for n, f in (('RaiPlay indice film', rai_indice), ('RaiPlay pagina film', rai_pagina), ('RaiPlay un film', rai_film), ('RaiPlay A-Z', rai_az), ('LA7 film', la7), ('Mediaset film', mediaset),
             ('YouTube feed', yt_feed), ('YouTube intero 1', yt_tutto('4rMaEpZKmKwQJHtMUi3IaA', 'Moviedome')), ('YouTube intero 2', yt_tutto('65LZ_Z4taPE_keEF25o6Pw', 'FilmIsNow')),
             ('Pluto TV', pluto), ('ARTE cinema', arte), ('RSI temi', rsi),
             ('DMAX', flusso('https://streaming.aurora.enhanced.live/live/mpc/enl0eG1mLmVncmVzcy5mZDJ2eHI=/out/v1/IT_SIMULCAST/DMAX/CMAF/index.m3u8')),
             ('Focus', flusso('https://live02-seg.msf.cdn.mediaset.net/live/ch-fu/fu-clr.isml/index.m3u8')),
             ('TV8', flusso('https://hlslive-web-gcdn-skycdn-it.akamaized.net/TACT/12221/web/master.m3u8'))):
    prova(n, f)

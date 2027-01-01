# sonda provvisoria: perché due torrent non passano il controllo
import json, urllib.request, urllib.error
import liberi, scansiona as s
for n in ('tears-of-steel', 'aaron-swartz', 'valkaama'):
    o = json.load(open('scansione/liberi.json', encoding='utf-8'))[n]; g = s.scarica(o['torrent']); t = liberi._leggi(g)[0]
    print('\n##', n, t.get(b'url-list'), t[b'info'][b'name'], t[b'info'].get(b'length')); print([f for f in liberi.contenuto(g)[2] if f[0].endswith(('.mkv', '.mp4', '.srt', '.webm'))][:14])
    lista = t.get(b'url-list') or []
    for c in [x.decode() for x in (lista if isinstance(lista, list) else [lista])][:5]:
        u = liberi._indirizzo(c.replace('http://', 'https://'), t[b'info'][b'name'].decode() + '/' + o['video'])
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': s.AGENTE, 'Range': 'bytes=0-0'}), timeout=30) as r: print('   ', r.status, dict(r.headers).get('Content-Range'), r.headers.get('Content-Length'), r.geturl()[:160])
        except urllib.error.HTTPError as e: print('   ', e.code, u[:160], dict(e.headers))
        except OSError as e: print('   ', e, u[:160])
v = s.dati('https://peertube.uno/api/v1/videos/db322ccb-3fb0-47b9-9017-ff8b0587ddff'); print(json.dumps(v.get('files'), ensure_ascii=False)[:1500]); print(json.dumps((v.get('streamingPlaylists') or [{}])[0], ensure_ascii=False)[:1800])

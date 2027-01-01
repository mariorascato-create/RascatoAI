# sonda provvisoria: tutti i film liberi
import json, urllib.request
import liberi, scansiona as s
u = json.load(open('scansione/liberi.json', encoding='utf-8'))['aaron-swartz']
print(liberi._leggi(s.scarica(u['torrent']))[0].get(b'url-list'), liberi.contenuto(s.scarica(u['torrent']))[2])
for c in (u['copia'], 'https://peertube.uno/download/streaming-playlists/hls/videos/db322ccb-3fb0-47b9-9017-ff8b0587ddff-356-fragmented.mp4', 'https://peertube.uno/static/streaming-playlists/hls/db322ccb-3fb0-47b9-9017-ff8b0587ddff/master.m3u8'):
    for a in (s.AGENTE, 'Kodi/21.0', 'Mozilla/5.0 (Linux; Android 14; Mobile) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36'):
        try:
            with urllib.request.urlopen(urllib.request.Request(c, headers={'User-Agent': a, 'Range': 'bytes=0-300'}), timeout=40) as r: print(r.status, r.headers.get('Content-Range'), r.headers.get('Content-Type'), r.geturl()[:150], r.read(80))
        except Exception as e: print(type(e).__name__, str(e)[:100], c[-60:], a[:12])
print('ELENCO' + json.dumps(liberi.leggi(s.scarica, s.insieme, s.AGENTE), ensure_ascii=False, separators=(',', ':')))

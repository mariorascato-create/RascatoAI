import base64, gzip, re, sys, collections
sys.path[:0] = ['strumenti', 'scansione']
import archivio, scansiona as s, liberi
film = archivio.principale('archivio.json')
b = base64.b64encode(gzip.compress(open('archivio.json', 'rb').read(), 9)).decode()
for i in range(0, len(b), 4000): print('DATI ' + b[i:i + 4000])
print('\n## LICENZA LIBERA')
for q, f in film.items():
    l = [x for x in f['licenza'] if re.search('creative commons|cc0|free art', x, re.I)]
    if l and not (f['minuti'] and max(f['minuti']) < 3): print('  ', q, sorted(f['nome'])[:1], min(f['anno']) if f['anno'] else '', max(f['minuti']) if f['minuti'] else '?', l[:2], sorted(f['copie'])[:3], sorted(f['tmdb'])[:1])
print('\n## BLENDER')
import urllib.parse
for t in ('Sprite Fright', 'Elephants Dream', 'Charge Blender', 'Agent 327 Barbershop', 'Glass Half', 'Daily Dweebs', 'Singularity Blender'):
    u = 'https://archive.org/advancedsearch.php?' + urllib.parse.urlencode([('q', 'mediatype:movies AND title:(%s)' % t.replace(' ', ' AND ')), ('rows', 8), ('output', 'json'), ('sort[]', 'downloads desc')] + [('fl[]', c) for c in ('identifier', 'title', 'creator', 'licenseurl', 'downloads')])
    try: print(t, [(x['identifier'], x.get('title'), x.get('creator'), x.get('licenseurl'), x.get('downloads')) for x in s.dati(u, attesa=50)['response']['docs']])
    except Exception as e: print(t, 'ERRORE', str(e)[:100])
print('\n## PUBLIC DOMAIN TORRENTS')
try:
    p = s.testo('https://www.publicdomaintorrents.info/nshowcat.html?category=ALL', attesa=60); v = re.findall(r'nshowmovie\.html\?movieid=(\d+)[^>]*>([^<]+)<', p); print('film', len(v), v[:12])
    m = s.testo('https://www.publicdomaintorrents.info/nshowmovie.html?movieid=' + v[5][0]); l = re.findall(r'href="?([^" >]*torrent[^" >]*)', m, re.I); print(v[5], l[:8])
    for x in l:
        if 'btdownload' in x or x.endswith('.torrent'):
            g = s.scarica(urllib.parse.urljoin('https://www.publicdomaintorrents.info/', x.replace('&amp;', '&'))); print('torrent', x[:120], liberi.contenuto(g)[:3]); break
except Exception as e: print('ERRORE', type(e).__name__, str(e)[:200])

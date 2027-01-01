# sonda provvisoria: torrent ufficiali di WebTorrent e Blender, film liberi con sottotitoli italiani, PeerTube in italiano
import json, re, urllib.parse, urllib.request
import scansiona as s
A = 'https://archive.org/'
def prova(f, *a):
    try: f(*a)
    except Exception as e: print('!!', f.__name__, a[:1], type(e).__name__, str(e)[:200], flush=True)
def leggi(b, i=0):
    c = b[i:i + 1]
    if c == b'i': j = b.index(b'e', i); return int(b[i + 1:j]), j + 1
    if c in (b'l', b'd'):
        fuori, i = [], i + 1
        while b[i:i + 1] != b'e': v, i = leggi(b, i); fuori.append(v)
        return (dict(zip(fuori[::2], fuori[1::2])) if c == b'd' else fuori), i + 1
    j = b.index(b':', i); n = int(b[i:j]); return b[j + 1:j + 1 + n], j + 1 + n
def torrent(u):
    t = leggi(s.scarica(u))[0]; i = t[b'info']; print('\n$$', u, '| nome', i[b'name'].decode(), '| copie dirette', t.get(b'url-list'), '| annuncio', t.get(b'announce')); print('   ', [(b'/'.join(f[b'path']).decode(), f[b'length'] // 1048576) for f in i.get(b'files', [])][:22], i.get(b'length'))
    base = t.get(b'url-list'); base = (base[0] if isinstance(base, list) else base or b'').decode()
    for f in i.get(b'files', [])[:30]:
        n = b'/'.join(f[b'path']).decode()
        if re.search(r'\.(mp4|webm|mkv)$|it\.srt$|poster', n):
            d = base + urllib.parse.quote(i[b'name'].decode() + '/' + n)
            try:
                with urllib.request.urlopen(urllib.request.Request(d, headers={'User-Agent': s.AGENTE, 'Range': 'bytes=0-99'}), timeout=25) as r: print('     ok', r.status, r.headers.get('Content-Type'), r.headers.get('Content-Range'), d)
            except Exception as e: print('     no', e, d)
def dentro(i):
    d = s.dati(A + 'metadata/' + i, attesa=60); m = d.get('metadata') or {}; ff = d.get('files') or []
    print('\n##', i, '|', m.get('title'), '|', m.get('creator'), '|', m.get('year') or m.get('date'), '|', m.get('licenseurl'), '|', m.get('runtime')); print('   video:', [(f['name'][-60:], f.get('format'), '%d MB' % (int(f.get('size') or 0) // 1048576), f.get('length'), f.get('height')) for f in ff if re.search(r'\.(mp4|mkv|avi|webm|m4v)$', f['name'], re.I)][:7]); print('   sottotitoli:', [f['name'][-60:] for f in ff if re.search(r'\.(srt|vtt|sub|ass|idx)$', f['name'], re.I)][:40])
def peertube():
    for altro in ('&licenceOneOf=1&licenceOneOf=2&licenceOneOf=3&licenceOneOf=4&licenceOneOf=5&licenceOneOf=6&licenceOneOf=7', '&categoryOneOf=2'):
        r = s.dati('https://sepiasearch.org/api/v1/search/videos?languageOneOf=it&durationMin=3000&count=60&sort=-views' + altro, attesa=60); print('\n@@ PeerTube in italiano', r.get('total'))
        for v in r.get('data') or []: print('  ', v.get('name', '')[:80], '|', v.get('duration', 0) // 60, 'min |', (v.get('licence') or {}).get('label'), '|', (v.get('category') or {}).get('label'), '|', (v.get('account') or {}).get('displayName'), '|', v.get('views'), '|', v.get('url'))
for n in ('big-buck-bunny', 'cosmos-laundromat', 'sintel', 'tears-of-steel'): prova(torrent, 'https://webtorrent.io/torrents/%s.torrent' % n)
for i in ('Sita_Sings_the_Blues_Files', 'StarWreckInThePirkining', 'wing_it', 'coffee-run', 'charge-blender-open-movie-1608p', 'hero_20260106', 'Caminandes1LlamaDrama', 'Caminandes2GranDillama', 'TheInternetsOwnBoyTheStoryOfAaronSwartz', 'TheInternetsOwnBoy', 'the-internets-own-boy', 'agent327operationbarbershop'): prova(dentro, i)
prova(peertube)

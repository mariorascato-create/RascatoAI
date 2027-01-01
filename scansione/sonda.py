# sonda provvisoria, quarta parte: com'è fatta una scheda di wedotv e in che lingua parla il film
import collections, html, json, re, urllib.request
from concurrent.futures import ThreadPoolExecutor
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'
def prendi(u, att=30):
    r = urllib.request.Request(u, headers={'User-Agent': UA, 'Accept-Language': 'it-IT,it;q=0.9'})
    with urllib.request.urlopen(r, timeout=att) as x: return x.read().decode('utf-8', 'replace')
def prova(f):
    try: f()
    except Exception as e: print('!!', f.__name__, type(e).__name__, str(e)[:200])
S = 'https://www.wedotv.com/'
def regole(): print('== robots'); print(prendi(S + 'robots.txt')[:900])
def schede():
    for n in ('jumper-senza-confini', 'sotto-il-sole-dellamore', 'birdman'):
        try: t = prendi(S + 'it-it/' + n)
        except Exception as e: print(n, e); continue
        print('\n==', n, len(t))
        for b in re.findall(r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', t, re.S): print(re.sub(r'\s+', ' ', b)[:2600]); print('--')
        for p in (r'm3u8', r'\.mpd', r'\.mp4', r'vmap|vast|adTag|ads?Url'):
            m = list(re.finditer(p, t)); print(p, len(m), [re.sub(r'\s+', ' ', t[max(0, x.start() - 200):x.start() + 60]) for x in m[:2]])
        print('lingue', re.findall(r'(?i)(?:audio|lingua|language|sottotitol)[^<>]{0,80}', t)[:12])
def lingue():
    x = prendi(S + 'sitemap/movies.xml'); it = list(dict.fromkeys(re.findall(r'<loc>(https://www\.wedotv\.com/it-it/[^<]+)', x)))
    def una(u):
        try:
            t = prendi(u).replace('\\/', '/'); f = re.findall(r'https://[^"\'\s\\]+\.m3u8[^"\'\s\\]*', t)
            if not f: return u, 'nessun flusso', ''
            m = prendi(html.unescape(f[0])); a = sorted(set(re.findall(r'TYPE=AUDIO[^\n]*?LANGUAGE="([^"]+)"', m))); s = sorted(set(re.findall(r'TYPE=SUBTITLES[^\n]*?LANGUAGE="([^"]+)"', m)))
            return u, ','.join(a) or 'audio senza nome', ','.join(s), f[0], m[:700]
        except Exception as e: return u, type(e).__name__ + str(e)[:50], ''
    with ThreadPoolExecutor(6) as s: f = list(s.map(una, it))
    print('\n== lingue', len(f)); print(collections.Counter(v[1] for v in f).most_common(12)); print(collections.Counter(v[2] for v in f).most_common(8))
    for v in f[:2]: print(v)
    for lingua in {v[1] for v in f} - {'it'}: print(lingua, [v[0].rsplit('/', 1)[-1] for v in f if v[1] == lingua][:25])
for f in (regole, schede, lingue): prova(f)

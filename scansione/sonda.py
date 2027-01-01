# sonda provvisoria, terza parte: le schede di wedotv e le lingue di JustWatch TV Free
import collections, json, re, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'
def prendi(u, att=30):
    r = urllib.request.Request(u, headers={'User-Agent': UA, 'Accept-Language': 'it-IT,it;q=0.9'})
    with urllib.request.urlopen(r, timeout=att) as x: return x.read().decode('utf-8', 'replace')
def prova(f):
    try: f()
    except Exception as e: print('!!', f.__name__, type(e).__name__, str(e)[:200])
def wedo():
    x = prendi('https://www.wedotv.com/sitemap/movies.xml?0912261157'); print('== sitemap film', len(x)); print(x[:1500])
    tutti = re.findall(r'(?:<loc>|href=")(https://www\.wedotv\.com/[^"<]+)', x); print(len(tutti), collections.Counter(u.split('/')[3] for u in tutti).most_common(30))
    it = list(dict.fromkeys(u for u in tutti if '/it-it/' in u)); print('it-it', len(it), it[:8])
    def scheda(u):
        try:
            t = prendi(u); g = [json.loads(b) for b in re.findall(r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', t, re.S)[:1]]
            m = next((v for v in (g[0].get('@graph') or [g[0]]) if v.get('@type') == 'Movie'), {})
            return u, m.get('name'), m.get('datePublished', '')[:4], m.get('duration'), m.get('inLanguage'), [o for o in [m.get('offers'), m.get('potentialAction')] if o], sorted(set(re.findall(r'https://[\w./-]+\.(?:m3u8|mpd|mp4)', t))), t
        except Exception as e: return u, str(e)[:60], '', '', '', [], [], ''
    with ThreadPoolExecutor(8) as s: f = list(s.map(scheda, it[:900]))
    print('lette', len(f), 'lingua', collections.Counter(v[4] for v in f).most_common(6), 'con flusso', sum(bool(v[6]) for v in f)); print('anni', sorted(collections.Counter(v[2][:3] + '0' for v in f if v[2]).items()))
    print('dal 2018:', '; '.join('%s (%s %s)' % (v[1], v[2], v[4]) for v in sorted(f, key=lambda v: v[2], reverse=True) if v[2] >= '2018')[:3500])
    print('altri:', '; '.join('%s (%s %s)' % (v[1], v[2], v[4]) for v in f if '1990' <= v[2] < '2018')[:4500])
    v = next((v for v in f if 'jumper' in v[0]), f[0]); t = v[7]; print('\nFLUSSI', v[0], v[6], v[5])
    for p in ('data-video', 'player', 'playUrl', 'stream', 'data-id', 'app-link', 'al:android', 'intent://', 'vast', 'apple-itunes-app', 'google-play-app'):
        for m in list(re.finditer(p, t))[:3]: print('  ', p, '→', re.sub(r'\s+', ' ', t[max(0, m.start() - 90):m.start() + 230]))
def jw():
    t = prendi('https://www.justwatch.com/it/provider/justwatch-tv-free?content_type=movie'); print('\n== justwatch')
    for p in ('audioLanguages', 'totalCount', 'deeplink', 'standardWebURL', 'firetv', 'fire_tv', 'androidTv'):
        m = list(re.finditer(p, t)); print(p, len(m), [re.sub(r'\s+', ' ', t[x.start() - 40:x.start() + 160]) for x in m[:2]])
for f in (wedo, jw): prova(f)

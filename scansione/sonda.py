# sonda provvisoria, quinta parte: i generi di wedotv
import collections, re, urllib.request
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'
S = 'https://www.wedotv.com/'
def prendi(u, att=30):
    r = urllib.request.Request(u, headers={'User-Agent': UA, 'Accept-Language': 'it-IT,it;q=0.9'})
    with urllib.request.urlopen(r, timeout=att) as x: return x.read().decode('utf-8', 'replace')
def prova(f):
    try: f()
    except Exception as e: print('!!', f.__name__, type(e).__name__, str(e)[:200])
def visibile(t):
    t = re.sub(r'(?s)<(script|style|svg)[^>]*>.*?</\1>', ' ', t); return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', t))
def generi():
    print(prendi(S + 'sitemap.xml')[:1500])
    x = prendi(S + 'sitemap/genres.xml'); g = list(dict.fromkeys(re.findall(r'<loc>(https://www\.wedotv\.com/it-it[^<]*)', x))); print('== generi it', len(g), g[:60])
    film = set(re.findall(r'<loc>https://www\.wedotv\.com/it-it/([^<]+)', prendi(S + 'sitemap/movies.xml')))
    for u in g[:60]:
        try: t = prendi(u)
        except Exception as e: print(u, e); continue
        d = [s for s in dict.fromkeys(re.findall(r'href="(?:https://www\.wedotv\.com)?/it-it/([^"#?/]+)"', t)) if s in film]
        print(u.rsplit('/', 1)[-1], len(t), len(d), (re.findall(r'<title>(.*?)</title>', t, re.S) or [''])[0].strip()[:70], d[:4])
def schede():
    for n in ('jumper-senza-confini', 'murder-in-the-vineyard-1', '30-years-of-unhappiness'):
        t = prendi(S + 'it-it/' + n); i = t.find('id="start-player-button"'); print('\n==', n); print('PRIMA', visibile(t[max(0, i - 6000):i])[-900:]); print('DOPO', visibile(t[i:i + 9000])[:1500])
        print('HTML', re.sub(r'\s+', ' ', t[max(0, i - 2500):i + 200]))
for f in (generi, schede): prova(f)

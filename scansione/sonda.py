# sonda provvisoria: canali YouTube e piattaforme gratuite della lista di Mario
import json, re, subprocess, sys, urllib.parse, urllib.request
sys.path.insert(0, 'scansione')
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'
def prendi(u, testa=None, dati=None, att=25):
    r = urllib.request.Request(u, data=dati, headers=dict({'User-Agent': UA, 'Accept-Language': 'it-IT,it;q=0.9', 'Cookie': 'CONSENT=YES+1; SOCS=CAI'}, **(testa or {})))
    with urllib.request.urlopen(r, timeout=att) as x: return x.geturl(), x.status, x.read().decode('utf-8', 'replace')
def canali(nome):
    try: t = prendi('https://www.youtube.com/results?search_query=%s&sp=EgIQAg%%3D%%3D&hl=it&gl=IT' % urllib.parse.quote(nome))[2]
    except Exception as e: print('!!', nome, e); return
    m = re.search(r'ytInitialData\s*=\s*(\{.*?\});</script>', t, re.S)
    if not m: print('!! niente dati', nome, len(t)); return
    trovati = []
    def scava(x):
        if isinstance(x, dict):
            if 'channelRenderer' in x:
                c = x['channelRenderer']; testo = lambda k: ''.join(r.get('text', '') for r in (c.get(k) or {}).get('runs', [])) or (c.get(k) or {}).get('simpleText', '')
                trovati.append((testo('title'), c.get('channelId'), testo('videoCountText'), testo('subscriberCountText'), testo('descriptionSnippet')[:110]))
            for v in x.values(): scava(v)
        elif isinstance(x, list):
            for v in x: scava(v)
    scava(json.loads(m.group(1)))
    print('##', nome); [print('    ', ' | '.join(str(y) for y in t)) for t in trovati[:5]]
for n in ('Film&Clips', 'CiNENET Italia', 'Film Italia film completi', 'Film Stream Italia', 'Film&Clips Horror', 'Screamtime IT', 'Grjngo Italia film western completi', 'Western e Peplum', 'Cinema Poliziottesco', 'Film&Clips Kidz', 'DocuVisione', 'Film&Clips documentari', 'wedotv movies italiano', 'Plaion Pictures film completi italiano', 'Minerva Pictures film completi'): canali(n)
def sito(nome, *indirizzi):
    print('\n==', nome)
    for u in indirizzi:
        try:
            dove, stato, t = prendi(u); print('  ', stato, dove, len(t), 'byte')
            if u.endswith('robots.txt'): print('      ' + t[:700].replace('\n', ' ¶ '))
            else:
                print('      titolo:', re.sub(r'\s+', ' ', (re.search(r'<title[^>]*>(.*?)</title>', t, re.S) or [0, ''])[1])[:150]); print('      api:', sorted(set(re.findall(r'https?://[\w.-]*(?:api|graphql|cdn|content)[\w./-]*', t)))[:12])
                l = re.findall(r'href="(/[^"#?]{3,90})"', t); print('      legami:', len(l), list(dict.fromkeys(l))[:26])
                if '__NEXT_DATA__' in t: print('      NEXT_DATA', len(re.search(r'__NEXT_DATA__[^>]*>(.*?)</script>', t, re.S)[1]))
        except Exception as e: print('  ', u, type(e).__name__, str(e)[:120])
sito('wedotv', 'https://it-it.wedotv.com/robots.txt', 'https://it-it.wedotv.com/', 'https://it-it.wedotv.com/movies', 'https://it-it.wedotv.com/film')
sito('Serially', 'https://www.serially.it/robots.txt', 'https://www.serially.it/', 'https://www.serially.it/film')
sito('CHILI', 'https://it.chili.com/robots.txt', 'https://it.chili.com/', 'https://it.chili.com/free', 'https://it.chili.com/gratis')
sito('Filmzie', 'https://filmzie.com/robots.txt', 'https://filmzie.com/')
sito('Play2000', 'https://www.play2000.it/robots.txt', 'https://www.play2000.it/')
sito('JustWatch', 'https://www.justwatch.com/robots.txt', 'https://www.justwatch.com/it/provider/justwatch-tv')
sito('CG TV', 'https://www.cgtv.it/', 'https://www.cgentertainment.it/')

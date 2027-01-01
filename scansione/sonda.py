# sonda provvisoria, seconda parte: cataloghi di wedotv, JustWatch TV Free, Serially e dei canali YouTube mancanti
import collections, html, json, re, sys, urllib.parse, urllib.request
sys.path.insert(0, 'scansione')
import scansiona, riconosci
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'
def prendi(u, att=30):
    r = urllib.request.Request(u, headers={'User-Agent': UA, 'Accept-Language': 'it-IT,it;q=0.9', 'Cookie': 'CONSENT=YES+1; SOCS=CAI'})
    with urllib.request.urlopen(r, timeout=att) as x: return x.read().decode('utf-8', 'replace')
def prova(f):
    try: f()
    except Exception as e: print('!!', f.__name__, type(e).__name__, str(e)[:200])
def wedo():
    print('\n== wedotv robots:', re.sub(r'\s*\n\s*', ' ¶ ', prendi('https://it-it.wedotv.com/robots.txt')[700:]))
    t = prendi('https://www.wedotv.com/it-it/movies')
    print('script json:', [(len(x), x[:160]) for x in re.findall(r'<script[^>]*type="application/(?:ld\+)?json"[^>]*>(.*?)</script>', t, re.S)][:6])
    i = t.find('main.m3u8'); print('intorno al flusso:', re.sub(r'\s+', ' ', t[max(0, i - 2600):i + 900]))
    for s in ('https://www.wedotv.com/sitemap.xml', 'https://www.wedotv.com/it-it/sitemap.xml'):
        try:
            x = prendi(s); l = re.findall(r'<loc>(.*?)</loc>', x); print(s, len(l), l[:4], [y for y in l if '/it-it/' in y][:12], sum('/it-it/' in y for y in l))
        except Exception as e: print(s, e)
    t = prendi('https://www.wedotv.com/it-it/jumper-senza-confini'); j = re.findall(r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', t, re.S); print('scheda film', len(t), [x[:900] for x in j][:3]); print(re.sub(r'<[^>]+>|\s+', ' ', t)[:1500])
def jw():
    t = prendi('https://www.justwatch.com/it/provider/justwatch-tv-free?content_type=movie')
    print('\n== justwatch', len(t)); f = re.findall(r'href="(/it/film/[^"?#]+)"', t); print(len(f), len(set(f)), list(dict.fromkeys(f))[:200])
    m = re.search(r'window\.__APOLLO_STATE__\s*=\s*(\{.*?\})\s*;?\s*</script>', t, re.S); print('stato', bool(m), len(m.group(1)) if m else 0)
    if m:
        s = json.loads(m.group(1)); s = s.get('defaultClient', s); tipi = collections.Counter(k.split(':')[0] for k in s); print(tipi.most_common(12))
        k = next((k for k in s if k.startswith('Movie:')), None); print(json.dumps(s.get(k), ensure_ascii=False)[:2600])
def serially():
    x = prendi('https://serially.it/sitemap.xml'); l = re.findall(r'<loc>(.*?)</loc>', x); print('\n== serially', len(l), collections.Counter(urllib.parse.urlsplit(y).path.split('/')[1] for y in l).most_common(12), l[:30])
def youtube():
    nuovi = {'Film&Clips': 'NT5YLfnn2cQGIxGw8iOxJQ', 'CiNENET': '4km-BG0SXRUCbhSOFhJApA', 'Film Italia': 'GZEVg9Smbogc9Fffo88nug', 'Film Stream Italia': 'BOCk_ek-4KUrMRE8ysZSKQ', 'Horror': 'eAvnOVayL-xmQUCnZvIVyw', 'Grjngo': 'ZycS8foaGIQ0cb2Lg61u1g', 'Western Peplum': 'rScQ_gQ_aJs-A7ZfadxbLg', 'Poliziottesco': 'qvAAKgK9kRJwlEIdMCCKwA', 'FFF Malavita': 'nlIHy-GFS1wu0lhUrgDikQ', 'Kidz': 'hdp4YlG64mqKGqpZ9LEpzA', 'DocuVisione': 'xHKHdQ8-s6k4NN_Coy7qBw', 'Thriller Vision': '0ZpKs0pROuPSclxe7PZMkA', 'Film Up': 'u_ZKjbjYAYX-FoDX0hrMPQ', 'Grande Cinema Italiano': 'kCvLSWRn0yHrnYy4eAb7zQ', 'Italia Film Channel': '7pl2UNBCwORXM7im2uLRlw', 'Stream Italia': 'vpdTOOXQHIqG5WZtFr-ihQ'}
    for nome, c in nuovi.items():
        try:
            t = prendi('https://www.youtube.com/channel/UC%s/about?hl=it&gl=IT' % c); d = re.search(r'"channelMetadataRenderer":\{"title":"(.*?)","description":"(.*?)","rss', t); d = d.group(2).encode().decode('unicode_escape', 'replace').encode('latin-1', 'replace').decode('utf-8', 'replace') if d else ''
        except Exception as e: d = 'about: %s' % e
        v = scansiona._raccolta('UULF' + c) or []; lunghi = [x for x in v if (x.get('duration') or 0) > 3300]
        print('\n##', nome, len(v), 'video,', len(lunghi), 'lunghi |', re.sub(r'\s+', ' ', d)[:700]); print('   ', ' // '.join((x.get('title') or '')[:95] for x in lunghi[:9]))
for f in (wedo, jw, serially, youtube): prova(f)

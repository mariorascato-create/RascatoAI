# sonda provvisoria, settima parte: prova del lettore di wedotv e titoli grezzi dei canali da aggiungere
import json, os, time
import scansiona, wedotv
os.makedirs('esce', exist_ok=True)
def prova(nome, f):
    t = time.time()
    try: r = f(); json.dump(r, open('esce/%s.json' % nome, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':')); print(nome, len(r), '%.1f s' % (time.time() - t), flush=True)
    except Exception as e: print('!!', nome, type(e).__name__, str(e)[:300], '%.1f s' % (time.time() - t), flush=True)
prova('wedotv', lambda: wedotv.leggi(scansiona.testo, scansiona.insieme, scansiona.pulito, scansiona.anno, scansiona.MINIMO))
for c, k in {'fchorror': 'eAvnOVayL-xmQUCnZvIVyw', 'grjngo': 'ZycS8foaGIQ0cb2Lg61u1g', 'peplum': 'rScQ_gQ_aJs-A7ZfadxbLg', 'poliziottesco': 'qvAAKgK9kRJwlEIdMCCKwA',
             'docuvisione': 'xHKHdQ8-s6k4NN_Coy7qBw', 'fffmalavita': 'nlIHy-GFS1wu0lhUrgDikQ', 'fcprincipale': 'NT5YLfnn2cQGIxGw8iOxJQ'}.items():
    prova('yt_' + c, lambda: [[v.get('id'), v.get('title'), int(v.get('duration') or 0), v.get('view_count') or 0] for v in scansiona._raccolta('UULF' + k) or []])

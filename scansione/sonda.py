"""Prova provvisoria: che cosa rispondono le fonti dei canali TV e dei film recenti dai server di GitHub."""
import gzip, json, re, sys, time, urllib.parse, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
AG='Mozilla/5.0 (Linux; Android 14; Mobile) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36'
def prendi(u,attesa=20,n=4000000,**h):
    r=urllib.request.Request(u,headers={'User-Agent':AG,'Accept':'*/*','Accept-Language':'it-IT,it;q=0.9','Accept-Encoding':'gzip',**h})
    try:
        with urllib.request.urlopen(r,timeout=attesa) as x:
            b=x.read(n)
            if x.headers.get('Content-Encoding')=='gzip': b=gzip.decompress(b)
            return x.status,b.decode('utf-8','replace'),x.geturl()
    except urllib.error.HTTPError as e: return e.code,e.read(300).decode('utf-8','replace'),u
    except Exception as e: return 0,str(e)[:160],u
def mostra(nome,u,n=900,**h):
    s,t,f=prendi(u,**h); print('\n### %s [%s] %s byte'%(nome,s,len(t))); print(' '.join(t.split())[:n]); return t
t=mostra('dirette rai','https://www.raiplay.it/dirette.json',1200)
try:
    for c in json.loads(t).get('contents',[]): print('  ',c.get('channel'),'|',c.get('path_id'),'|',(c.get('video') or {}).get('content_url'),'|',(c.get('rights_management') or {}).get('rights'))
except Exception as e: print('no',e)
t=mostra('onair rai','https://www.raiplay.it/palinsesto/onAir.json',300)
try:
    for c in json.loads(t).get('on_air',[])[:20]: print('  ',c.get('channel'),'|',json.dumps({k:v for k,v in (c.get('currentItem') or {}).items() if k in('name','episode_title','image','hour','duration','description','time_published')},ensure_ascii=False)[:260])
except Exception as e: print('no',e)
t=mostra('stazioni mediaset','https://feed.entertainment.tv.theplatform.eu/f/PR1GhC/mediaset-prod-all-stations?form=cjson&range=1-80',200)
try:
    for c in json.loads(t).get('entries',[]):
        ti=c.get('tuningInstruction') or {}; u=[(x.get('format'),x.get('assetTypes'),x.get('publicUrls')) for v in ti.values() for x in v]
        print('  ',c.get('title'),'|',c.get('callSign'),'|',json.dumps(u)[:420])
except Exception as e: print('no',e)
for c in ('C5','I1','FU'): mostra('nownext '+c,'https://static3.mediasetplay.mediaset.it/apigw/nownext/%s.json'%c,700)
mostra('nownext v2','https://api-ott-prod-fe.mediaset.net/PROD/play/alive/nownext/v1.0?channelId=C5',700)
ora=int(time.time()*1000)
mostra('listings','https://api-ott-prod-fe.mediaset.net/PROD/play/alive/allListingFeedEpg/v1.0?byListingTime=%d~%d&byCallSign=C5'%(ora,ora+1000),900)
mostra('listings tp','https://feed.entertainment.tv.theplatform.eu/f/PR1GhC/mediaset-prod-all-listings?form=cjson&byListingTime=%d~%d&range=1-3'%(ora,ora+1000),900)
for i in (1,2,7): mostra('sky %d'%i,'https://apid.sky.it/vdp/v1/getLivestream?id=%d&isMobile=false'%i,500)
D='https://streaming.aurora.enhanced.live/live/mpc/enl0eG1mLmVncmVzcy5mZDJ2eHI=/out/v1/IT_SIMULCAST/%s/CMAF/index.m3u8'
for c in ('NOVE','REALTIME','DMAX','GIALLO','FOODNETWORK','TURBO','HGTV','DISCOVERYCHANNEL','K2','FRISBEE','WARNERTV','DISCOVERY'): s,t,_=prendi(D%c); print('disco',c,s,' '.join(t.split())[:150])
for c in ('c5','i1','r4','fu','lb','ki','ts'): s,t,_=prendi('https://live02-seg.msf.cdn.mediaset.net/live/ch-%s/%s-clr.isml/index.m3u8'%(c,c)); print('mediaset',c,s,' '.join(t.split())[:150])
s,t,_=prendi('https://mediapolis.rai.it/relinker/relinkerServlet.htm?cont=2606803&output=64',**{'User-Agent':'Rai'}); print('relinker rai1',s,' '.join(t.split())[:700])
R='classification_id=36&device_identifier=web&device_stream_audio_quality=2.0&device_stream_hdr_type=NONE&device_stream_video_quality=FHD&locale=it&market_code=it'
for g in ('free','gratis','free-movies','avod','movies-free'): mostra('rakuten '+g,'https://gizmo.rakuten.tv/v3/gardens/%s?%s'%(g,R),500)
mostra('rakuten avod movies','https://gizmo.rakuten.tv/v3/avod/movies?%s&page=1&per_page=5'%R,500)
mostra('rakuten ricerca liste','https://gizmo.rakuten.tv/v3/lists?%s&page=1&per_page=5'%R,500)
mostra('rakuten mercati','https://gizmo.rakuten.tv/v3/me/start?%s'%R,900)
q='SELECT ?f ?t ?d ?m WHERE { VALUES ?t {"Padella calibro 38"@it "Bellissima"@it "Undisputed - Boyka"@it "Abigail"@it "Flow - Un mondo da salvare"@it} ?f rdfs:label ?t ; wdt:P31/wdt:P279* wd:Q11424 . OPTIONAL{?f wdt:P577 ?d} OPTIONAL{?f wdt:P2047 ?m} } LIMIT 50'
mostra('wikidata','https://query.wikidata.org/sparql?format=json&query='+urllib.parse.quote(q),1500,**{'User-Agent':'RascatoTV/1.0 (https://github.com/mariorascato-create/RascatoAI)'})

"""Prova provvisoria, seconda parte."""
import gzip, json, re, sys, time, urllib.parse, urllib.request, urllib.error
AG='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
def prendi(u,attesa=20,n=6000000,dati=None,**h):
    r=urllib.request.Request(u,data=dati,headers={'User-Agent':AG,'Accept':'*/*','Accept-Language':'it-IT,it;q=0.9',**h})
    try:
        with urllib.request.urlopen(r,timeout=attesa) as x: return x.status,x.read(n).decode('utf-8','replace'),x.geturl()
    except urllib.error.HTTPError as e: return e.code,e.read(600).decode('utf-8','replace'),u
    except Exception as e: return 0,str(e)[:160],u
def mostra(nome,u,n=900,**h):
    s,t,f=prendi(u,**h); print('\n### %s [%s] %s byte'%(nome,s,len(t))); print(' '.join(t.split())[:n]); return t
def scheletro(x,p='',lim=[0]):
    if lim[0]>120: return
    if isinstance(x,dict):
        for k,v in x.items():
            if isinstance(v,(dict,list)): scheletro(v,p+'.'+k,lim)
            else: lim[0]+=1; print('   %s.%s = %s'%(p,k,str(v)[:110]))
    elif isinstance(x,list) and x: scheletro(x[0],p+'[0]',lim)
t=mostra('nownext C5','https://static3.mediasetplay.mediaset.it/apigw/nownext/C5.json',50)
try: scheletro(json.loads(t)['response']['currentListing'],'',[0]); print(list(json.loads(t)['response']))
except Exception as e: print('no',e)
ora=int(time.time()*1000)
t=mostra('tutti i canali insieme','https://api-ott-prod-fe.mediaset.net/PROD/play/alive/allListingFeedEpg/v1.0?byListingTime=%d~%d'%(ora,ora+1000),150)
try:
    r=json.loads(t)['response']['entries']; print(len(r),[(e.get('guid'),[l.get('mediasetlisting$epgTitle') for l in e.get('listings') or []][:2]) for e in r][:40])
except Exception as e: print('no',e)
t=mostra('listing C5','https://api-ott-prod-fe.mediaset.net/PROD/play/alive/allListingFeedEpg/v1.0?byListingTime=%d~%d&byCallSign=C5|I1|FU'%(ora,ora+1000),150)
try: r=json.loads(t)['response']['entries']; print(len(r)); scheletro(r[0],'',[0])
except Exception as e: print('no',e)
R='classification_id=36&device_identifier=web&device_stream_audio_quality=2.0&device_stream_hdr_type=NONE&device_stream_video_quality=FHD&locale=it&market_code=it'
mostra('rakuten free','https://gizmo.rakuten.tv/v3/gardens/free?'+R,600)
mostra('rakuten start','https://gizmo.rakuten.tv/v3/me/start?'+R,600)
for p in ('https://www.rakuten.tv/it/gratis','https://www.rakuten.tv/it/film/gratis','https://www.rakuten.tv/it?tab=free','https://www.rakuten.tv/it/gardens/free','https://www.rakuten.tv/it/free'):
    s,t,f=prendi(p); print('\n### pagina',p,s,f,len(t)); print(sorted(set(re.findall(r'gizmo[^"\']{0,140}|/it/gardens/[\w-]+|"garden[^"]*":"[^"]*"|classificationId[^,]{0,30}',t)))[:40])
for g in ('avod-it','free-it','gratis-it','rakuten-tv-gratis','home-avod','home','movies'): 
    s,t,f=prendi('https://gizmo.rakuten.tv/v3/gardens/%s?%s&device_stream_audio_quality=2.0&disable_dash_legacy_packages=false'%(g,R)); print('garden',g,s,' '.join(t.split())[:260])
for u in ('https://raw.githubusercontent.com/Free-TV/IPTV/master/playlists/playlist_italy.m3u8','https://raw.githubusercontent.com/Free-TV/IPTV/master/playlist.m3u8','https://iptv-org.github.io/iptv/countries/it.m3u','https://raw.githubusercontent.com/Free-TV/IPTV/master/lists/italy.md'):
    s,t,f=prendi(u); print('\nlista',u,s,len(t),t.count('#EXTINF')); print(t[:500])

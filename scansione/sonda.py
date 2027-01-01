"""Prova provvisoria, terza parte: chi risponde fra i canali, e i film gratuiti di Rakuten TV."""
import json, re, subprocess, sys, urllib.parse, urllib.request, urllib.error
print(subprocess.run([sys.executable,'scansione/canali.py'],capture_output=True,text=True).stdout)
AG='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
def prendi(u,**h):
    try:
        with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':AG,'Accept':'application/json','Origin':'https://www.rakuten.tv','Referer':'https://www.rakuten.tv/',**h}),timeout=25) as x: return x.status,x.read(8000000).decode('utf-8','replace')
    except urllib.error.HTTPError as e: return e.code,e.read(500).decode('utf-8','replace')
    except Exception as e: return 0,str(e)
B='classification_id=36&device_identifier=web&device_stream_audio_quality=2.0&device_stream_hdr_type=NONE&device_stream_video_quality=FHD&disable_dash_legacy_packages=false&locale=it&market_code=it&user_status=visitor'
for g in ('free','home','gratis','avod'):
    s,t=prendi('https://gizmo.rakuten.tv/v3/gardens/%s?%s'%(g,B)); print('\n### garden',g,s,len(t))
    try:
        d=json.loads(t)['data']; print(list(d)[:20]); 
        for l in d.get('lists',[])[:60]: print('   ',l.get('id'),'|',l.get('name'),'|',l.get('content_type'),'|',(l.get('contents') or {}).get('meta'))
        uno=next((x for l in d.get('lists',[]) for x in (l.get('contents') or {}).get('data',[]) if x.get('type')=='movies'),None)
        print(json.dumps(uno,ensure_ascii=False)[:2500])
    except Exception as e: print('no',e,t[:300])

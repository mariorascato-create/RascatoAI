import os,sys,unittest,tempfile,json,runpy
from pathlib import Path
from unittest.mock import patch,MagicMock
root=Path(__file__).parent/'plugin.video.kodicinemaitalia'
sys.path.insert(0,str(root))
from resources.lib import cinema,sepia,streamcheck
uid='12345678-1234-1234-1234-123456789012'
host='video.example.org'
key='sepia:'+host+':'+uid
doc=dict(name='Film italiano',channel={'host':host},uuid=uid,licence={'id':1},privacy={'id':1},
         category={'id':2},language={'id':'it'},duration=4800,nsfw=False,isLocal=True,
         files=[dict(fileUrl='https://'+host+'/film.mp4',hasVideo=True,hasAudio=True)])
def sample(h,p,span):
    a,b=span
    prefix=b'0000ftyp' if a==0 else str(a).encode()
    return 206,'bytes %d-%d/3000000'%span,prefix.ljust(sepia.BLOCK,b'x')
class Check(unittest.TestCase):
 def test_ranges(self):
    f=MagicMock(side_effect=sample)
    self.assertTrue(sepia.samples(host,'/film.mp4',f))
    self.assertEqual(f.call_count,4)
 def test_mid_fails(self):
    def broken(h,p,span):
        return (403,'',b'') if span[0]==1500000 else sample(h,p,span)
    self.assertFalse(sepia.samples(host,'/film.mp4',broken))
 def test_no_html(self):
    self.assertFalse(sepia.samples(host,'/film.mp4',lambda *a:(200,'',b'<html>')))
 def test_no_private(self):
    for ip in ['127.0.0.1','10.1.1.1','::1','169.254.169.254']:
        with patch.object(sepia.socket,'getaddrinfo',return_value=[(0,0,0,0,(ip,443))]):
            with self.assertRaises(ValueError): sepia.public_ip(host)
 def test_reject(self):
    for v in [dict(doc,isLocal=False),dict(doc,duration=15),dict(doc,licence={'id':9}),dict(doc,language={'id':'en'}),dict(doc,nsfw=True),dict(doc,files=[dict(doc['files'][0],fileUrl='https://bad.example/x.mp4')]),dict(doc,files=[dict(doc['files'][0],hasAudio=False)])]:
        self.assertIsNone(sepia.resolve(key,lambda *a:v,lambda *a:True))
 def test_only_good(self):
    def scan(ok):
        with patch.object(sepia,'request',return_value=doc):
            return sepia.discover(0,lambda:False,lambda url:{'data':[doc]},lambda ident,fetch:sepia.resolve(ident,fetch,lambda *a:ok))
    self.assertIn(key,scan(True))
    self.assertEqual(scan(False),{})
 def test_expiry(self):
    self.assertTrue(cinema.ready(cinema.status(True,{},1),10))
    self.assertFalse(cinema.ready(cinema.status(True,{},1),21601))
    self.assertFalse(cinema.ready({'ok':True,'at':1},10))
    self.assertFalse(cinema.ready(cinema.status(False,{},1),10))
 def test_hls(self):
    chunk=(bytes([71])+bytes(187))*10
    def load(u,*args):
        return (b'#EXTM3U\na\nb\nc\n' if u.endswith('list') else chunk,u)
    f={'url':'https://example.org/list','tipo':'hls'}
    self.assertTrue(streamcheck.reachable(f,load,True))
    self.assertFalse(streamcheck.reachable(f,lambda u,*a:(b'<html>',u) if u.endswith('/b') else load(u),True))
 def test_local_search(self):
    mocks={name:MagicMock() for name in ('xbmc','xbmcaddon','xbmcgui','xbmcvfs','xbmcplugin')}
    with tempfile.TemporaryDirectory() as d,patch.dict(sys.modules,mocks):
        mocks['xbmcvfs'].translatePath.return_value=d
        mocks['xbmc'].getInfoLabel.return_value='21.0'
        from resources.lib import menu
        with patch.object(cinema,'catalog',return_value={'rai:1':{'t':'Roma domani','a':2025},'rai:2':{'t':'Roma','a':1972}}),patch.object(cinema,'verify',side_effect=AssertionError),patch.object(menu.voci,'riga',side_effect=lambda k,*a,**kw:k),patch.object(menu.Pagine,'chiudi') as close:
            menu.Pagine(1,{'q':'Roma'}).film_visione()
            self.assertEqual(close.call_args.args[0],['rai:2','rai:1'])

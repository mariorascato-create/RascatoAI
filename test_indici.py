import os,sys,unittest
from unittest.mock import patch,MagicMock
from urllib.parse import urlsplit,parse_qs
sys.path.insert(0,os.path.join(os.path.dirname(__file__),'plugin.video.kodicinemaitalia'))
from resources.lib import indici as i,sepia,cinema
from resources.tvlib import sources
class Indici(unittest.TestCase):
 def test_federated(self):
    for domain in sepia.FEDERATI:
        fetch=MagicMock(return_value={'data':[]})
        sepia.discover(0,lambda:False,fetch=fetch,portal=domain)
        u=urlsplit(fetch.call_args.args[0])
        self.assertEqual(u.hostname,domain)
        self.assertEqual(parse_qs(u.query)['searchTarget'],['local'])
    with self.assertRaises(ValueError): sepia.discover(0,lambda:False,portal='localhost')
 def test_isolation(self):
    with patch.object(i,'arte',side_effect=OSError),patch.object(sepia,'discover',return_value={'sepia:test':{}}):
        rows,errors=i.scan(0,lambda:False,set())
        self.assertIn('sepia:test',rows)
        self.assertEqual(errors,['ARTE'])
        self.assertEqual(i.scan(1,lambda:True,set()),({},[]))
 def test_arte(self):
    stream={'versions':[{'eStat':{'ml5':'VO-STE[ITA]'}}],'protocol':'HLS','url':'https://example.org/a.m3u8'}
    data={'metadata':{'duration':{'seconds':5300},'title':'Opera'},'rights':{'begin':'2026'},'streams':[stream]}
    def read(probe=True):
        return i.arte_info('123456-000-A',lambda url:{'data':{'attributes':data}},lambda f:probe)
    self.assertIn('sottotitoli',read()[0]['fn'])
    self.assertIsNone(read(False))
    data['restriction']={'geoblocking':{'restrictedArea':True}}
    self.assertIsNone(read())
    data.pop('restriction')
    stream['drm']=True
    self.assertIsNone(read())
    stream.pop('drm')
    stream['versions'][0]['eStat']['ml5']='VF'
    self.assertIsNone(read())
 def test_arte_dedup(self):
    resolve=MagicMock(return_value=({'t':'Film'},{}))
    rows=i.arte(0,lambda:False,set(),lambda url:'/it/videos/123456-000-A/'*2,resolve)
    self.assertEqual(len(rows),1)
    resolve.assert_called_once()
 def test_loc(self):
    data={'item':{'title':'Opera','date':'1920','rights_advisory':'No known restrictions on publication.'},'resources':[{'files':[[{'url':'https://tile.loc.gov/movie.mp4'}]]}]}
    self.assertEqual(i.loc_item(data,lambda url:True)['a'],1920)
    self.assertIsNone(i.loc_item(data,lambda url:False))
    data['item']['rights_advisory']='Not public domain'
    self.assertIsNone(i.loc_item(data,lambda url:True))
    self.assertFalse(i.loc_url('https://tile.loc.gov.example.org/a.mp4'))
 def test_wd(self):
    d={'results':{'bindings':[dict(aid={'value':'abc'},title={'value':'Opera'},date={'value':'1920'})]}}
    videos=[dict(length=120,name='clip.mp4',url='https://example.org/f'),dict(length=2500,name='film.mp4',url='https://example.org/g')]
    with patch.object(sources,'ia_files',return_value=(videos,{'mediatype':'movies'})),patch.object(i.streamcheck,'steady',return_value=True) as test:
        row=i.wikidata(0,lambda:False,set(),lambda url:d)['archive:abc']
        self.assertEqual(cinema.resolve('archive:abc',row)['url'],videos[1]['url'])
        test.return_value=False
        self.assertEqual(i.wikidata(1,lambda:False,set(),lambda url:d),{})
 def test_hls_failure(self):
    def fetch(u,*args):
        if u.endswith('/list'):return b'#EXTM3U\na\nb\nc\nd\ne\nf\n',u
        if u.endswith('/d'):return b'error',u
        return (b'G'+bytes(187))*10,u
    self.assertFalse(i.streamcheck.reachable(dict(tipo='hls',url='https://example.org/list'),fetch,True))

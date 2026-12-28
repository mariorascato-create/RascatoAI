import os,sys,json,base64,unittest,tempfile,runpy
from urllib.parse import unquote
from unittest.mock import patch,MagicMock
from pathlib import Path
root=Path(__file__).parent/'plugin.video.kodicinemaitalia'
sys.path.insert(0,str(root))
from resources.lib import reti,videoaperti as va

class Reti(unittest.TestCase):
 def test_stream(self):
    for k in reti.PORTALI:
        url=reti.indirizzo(k)
        self.assertTrue(url.startswith('plugin://plugin.video.s4me/?'))
        obj=json.loads(base64.b64decode(unquote(url.split('?')[1])))
        self.assertEqual((obj['channel'],obj['action']),(k,'mainlist'))
    with self.assertRaises(KeyError): reti.indirizzo('other')
    with self.assertRaises(ValueError): reti.indirizzo('cinetecadibologna',True)
 def test_manifests(self):
    with tempfile.TemporaryDirectory() as folder:
        d=Path(folder)/'channels'
        d.mkdir()
        for code in ('mediasetplay','plutotv','discoveryplus','other'):
            (d/(code+'.py')).touch()
            (d/(code+'.json')).write_text(json.dumps(dict(id=code,active=code!='plutotv',categories=['live'])))
        (d/'discoveryplus.json').write_text('{')
        self.assertEqual(reti.moduli(folder),{'mediasetplay':True})
 def test_kodi_tv(self):
    mocks={name:MagicMock() for name in ('xbmc','xbmcaddon','xbmcgui','xbmcvfs','xbmcplugin')}
    with tempfile.TemporaryDirectory() as d,patch.dict(sys.modules,mocks),patch.object(sys,'argv',['plugin://test','4','?action=tv_mediaset']),patch.object(reti,'disponibili',return_value={'mediasetplay':True}):
        mocks['xbmcvfs'].translatePath.return_value=d
        mocks['xbmc'].getCondVisibility.return_value=True
        runpy.run_path(str(root/'tv_main.py'),run_name='__main__')
        urls=[a.args[1] for a in mocks['xbmcplugin'].addDirectoryItem.call_args_list]
        self.assertIn(reti.indirizzo('mediasetplay',True),urls)
        self.assertIn('plugin://plugin.video.videomediaset/?mode=canali_live',urls)
        self.assertEqual(len([s for s in urls if 'action=mediaset_live' in s]),15)
 def test_mediaset(self):
    self.assertEqual(len(set(reti.DIRETTE.values())),15)
    self.assertTrue(reti.sito('Canale 5').endswith('/diretta/canale5_cC5'))
    with self.assertRaises(KeyError): reti.sito('https://invalid.example')
 def test_peer(self):
    host=va.HOSTS[0]
    uid='abcd1234-1234-1234-1234-123456789012'
    v=dict(uuid=uid,name='Opera',isLocal=True,privacy={'id':1},category={'id':2},nsfw=False,duration=7200,licence={'id':1},files=[dict(fileUrl='https://'+host+'/film.mp4')])
    def fetch(url):
        self.assertIn('categoryOneOf%5B%5D=2',url)
        return {'data':[v,dict(v,name='Trailer'),dict(v,licence={'id':9}),dict(v,nsfw=True),dict(v,category={'id':1})]}
    rows=va.discover(0,fetch)
    self.assertEqual(len(rows),1)
    key=next(iter(rows))
    self.assertEqual(va.resolve(key,lambda u:v,lambda f:True)['tipo'],'file')
    self.assertIsNone(va.resolve(key,lambda u:v,lambda f:False))
    self.assertIsNone(va.resolve(key,lambda u:dict(v,licence={'id':9}),lambda f:True))
    self.assertIsNone(va.resolve(key,lambda u:dict(v,files=[dict(fileUrl='https://example.org/a')]),lambda f:True))

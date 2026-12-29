import os,sys,unittest,tempfile,io
from pathlib import Path
from unittest.mock import patch,MagicMock
from urllib.parse import urlsplit,parse_qs
root=Path(__file__).resolve().parent/'plugin.video.kodicinemaitalia'

class Avvio(unittest.TestCase):
 def setUp(self):
    tmp=tempfile.TemporaryDirectory()
    self.addCleanup(tmp.cleanup)
    mocks={name:MagicMock() for name in ('xbmc','xbmcaddon','xbmcgui','xbmcvfs','xbmcplugin')}
    ctx=patch.dict(sys.modules,mocks)
    ctx.start()
    self.addCleanup(ctx.stop)
    for name in list(sys.modules):
        if name=='resources' or name.startswith('resources.'): del sys.modules[name]
    sys.path.insert(0,str(root))
    self.addCleanup(sys.path.pop,0)
    mocks['xbmcvfs'].translatePath.side_effect=lambda s:s
    addon=mocks['xbmcaddon'].Addon.return_value
    addon.getAddonInfo.side_effect=lambda s:{'path':str(root),'profile':tmp.name,'version':'3.2.10'}.get(s,'')
    addon.getSetting.return_value=''
    mocks['xbmc'].getInfoLabel.return_value='21.0'
    mocks['xbmcgui'].Window.return_value.getProperty.return_value=''
    mocks['xbmcgui'].DialogProgress.return_value.iscanceled.return_value=False
    self.plugin=mocks['xbmcplugin']
    from resources.lib import avviofilm,cinema,menu,riproduci
    self.a,self.c,self.m,self.r=avviofilm,cinema,menu,riproduci
 def test_empty(self):
    self.assertFalse(self.c.catalog())
    self.assertEqual(len(self.a.bundled()),19)
    self.assertGreaterEqual(len(self.a.candidates()),327)
 def test_fail(self):
    rows=list(self.a.candidates().items())
    self.assertEqual(self.a.run(rows,lambda:False,lambda *a:None,lambda *a:False),({},9))
    self.assertFalse(self.c.catalog())
 def test_cancel(self):
    self.assertEqual(self.a.run(list(self.a.candidates().items()),lambda:True,lambda *a:None),({},0))
 def test_open(self):
    video=Path(os.environ['TEST_VIDEO']).read_bytes() if os.environ.get('TEST_VIDEO') else b'0000ftyp'+b'a'*65000+b'b'*70000
    class Reply(io.BytesIO):
        status=206
        def geturl(self):return 'https://example.org/film.mp4'
    def read(request,**kwargs):
        if 'wikimedia.org' not in request.full_url: raise OSError()
        return Reply(video)
    with patch('urllib.request.urlopen',side_effect=read):
        self.m.Pagine(1,{}).film_visione()
        rows=self.plugin.addDirectoryItems.call_args.args[1]
        k=parse_qs(urlsplit(rows[0][0]).query)['id'][0]
        self.assertIn(k,self.c.catalog())
        self.r.guarda(1,k)
        self.assertTrue(self.plugin.setResolvedUrl.call_args.args[1])
 def test_query(self):
    with patch.object(self.c,'verify',return_value=True) as test:
        self.m.Pagine(1,{'q':'Elf Me'}).film_visione()
        self.assertIn('rai:elfme',self.c.catalog())
        self.assertEqual(test.call_args.args[0],'rai:elfme')
 def test_native_video(self):
    from resources.lib import streamcheck
    row=next(iter(self.a.bundled().values()))
    f=sys.modules['xbmcvfs'].File.return_value
    f.size.return_value=2000000
    f.readBytes.return_value=(Path(os.environ['TEST_VIDEO']).read_bytes()[:131072] if os.environ.get('TEST_VIDEO') else b'0000ftyp'+b'a'*65528+b'b'*65536)
    with patch.object(streamcheck,'steady',side_effect=TimeoutError()):
        self.assertTrue(streamcheck.public_file({'tipo':'file','url':row['url']}))
        f.close.assert_called_once()
        f.readBytes.return_value=b'<html>'+bytes(131066)
        self.assertFalse(streamcheck.public_file({'tipo':'file','url':row['url']}))
        self.assertFalse(streamcheck.public_file({'tipo':'file','url':'https://example.org/a'}))
        self.assertEqual(f.close.call_count,2)
 def test_diagnose(self):
    from urllib.error import HTTPError
    with patch('urllib.request.urlopen',side_effect=HTTPError('https://example.org/?secret',403,'Forbidden',{},None)):
        self.m.Pagine(1,{}).film_visione()
    self.assertIn('HTTP 403',self.a.summary())
    self.assertNotIn('secret',self.a.summary())
    self.assertFalse(self.c.catalog())
 def test_second_open(self):
    with patch.object(self.c,'verify',return_value=True) as calls:
        self.m.Pagine(1,{}).film_visione()
        first=set(self.c.catalog())
        self.assertEqual(len(first),12)
        self.m.Pagine(1,{'continua':'1'}).film_visione()
        self.assertEqual(len(self.c.catalog()),36)
        self.assertEqual(calls.call_count,36)
        self.assertIn('Schede controllate: 36 su 327',self.a.report())
 def test_small_catalog(self):
    called=[]
    def probe(k,row):
        called.append(k)
        return len(called)==1
    with patch.object(self.c,'verify',side_effect=probe):
        self.m.Pagine(1,{}).film_visione()
    self.assertEqual(len(self.c.catalog()),1)
    with patch.object(self.c,'verify',return_value=True) as more:
        self.m.Pagine(1,{}).film_visione()
        self.assertEqual(len(self.c.catalog()),7)
        self.assertFalse(set(called)&{x.args[0] for x in more.call_args_list})
 def test_progress(self):
    with patch.object(self.c,'verify',return_value=True):
        self.a.advance({},lambda:False)
        self.assertEqual(len(self.c.catalog()),24)
        self.a.advance(self.c.state(),lambda:False)
        self.assertEqual(len(self.c.catalog()),48)
        self.m.comando('stato_video',{})
        text=sys.modules['xbmcgui'].Dialog.return_value.textviewer.call_args.args[1]
        self.assertIn('Schede controllate: 48 su 327',text)
        self.assertIn('Ancora da controllare: 279',text)
 def test_mixed_checks(self):
    with patch.object(self.c,'verify',return_value=True):
        self.m.Pagine(1,{}).film_visione()
        self.a.advance({},lambda:False)
        self.assertEqual(len(self.c.catalog()),36)
        self.assertIn('Schede controllate: 36 su 327',self.a.report())
 def test_stop_service(self):
    with patch.object(self.c,'verify',return_value=True) as probe:
        self.a.advance({},lambda:probe.call_count>=3)
        self.assertEqual(len(self.c.catalog()),3)

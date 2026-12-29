import os,sys,unittest,tempfile,io
from unittest.mock import patch,MagicMock
sys.path.insert(0,os.path.join(os.path.dirname(__file__),'plugin.video.kodicinemaitalia'))
from resources.lib import cinema,sepia,scarica
from test_sepia import doc,host,key
class Espansione(unittest.TestCase):
 def setUp(self):
    mocks={name:MagicMock() for name in ("xbmc","xbmcaddon","xbmcgui","xbmcvfs","xbmcplugin")}
    mocks["xbmc"].getInfoLabel.return_value="21.0"
    tmp=tempfile.TemporaryDirectory()
    self.addCleanup(tmp.cleanup)
    mocks["xbmcvfs"].translatePath.return_value=tmp.name
    p=patch.dict(sys.modules,mocks)
    p.start()
    self.addCleanup(p.stop)
 def test_expand(self):
    data={}
    with patch.object(sepia,'request',return_value=doc),patch.object(sepia,'_resolve',return_value=True):
        found=sepia.expand(data,lambda:False,set(),lambda *args:{'data':[doc,doc]})
        self.assertIn(key,found)
        self.assertEqual(data['network_hosts'],[host])
 def test_stop(self):
    get=MagicMock()
    sepia.expand({},lambda:True,set(),get)
    get.assert_not_called()
 def test_bad_host(self):
    data={}
    sepia.expand(data,lambda:False,set(),lambda *args:{'data':[dict(doc,channel={'host':'localhost'})]})
    self.assertFalse(data['network_hosts'])
 def test_anno(self):
    films={'a':dict(t='Un film',a=2024,c='Claudio Bisio',g=['commedia']),'b':dict(t='Altra',a=2009,c='Claudio Bisio',g=['commedia'])}
    for q in ('Bisio 2024','2024','commedia Bisio 2024'):
        self.assertEqual([k for k,v in cinema.rapida(films,q)],['a'])
 def test_titolo(self):
    self.assertEqual(cinema.rapida({'x':dict(t='1917',a=2019)},'1917')[0][0],'x')
 def test_permesso(self):
    self.assertIsNone(scarica.scegli(key,lambda *a:doc))
    self.assertTrue(scarica.scegli(key,lambda *a:dict(doc,downloadEnabled=True)))
    self.assertIsNone(scarica.scegli(key,lambda *a:dict(doc,downloadEnabled=True,licence={'id':9})))
 def test_copia(self):
    r=MagicMock(status=200)
    r.getheader.return_value='1000000'
    dialog=MagicMock()
    with tempfile.TemporaryDirectory() as d:
        for cancel,size in [(True,1000000),(False,800000),(False,1000000)]:
            dialog.iscanceled.return_value=cancel
            r.read=io.BytesIO(b'0000ftyp'.ljust(size,b'a')).read
            if size<1000000:
                with self.assertRaises(ValueError):scarica.copia(r,d,'film.mp4',dialog)
            else:self.assertEqual(scarica.copia(r,d,'film.mp4',dialog),not cancel)
            self.assertEqual(os.listdir(d),['film.mp4'] if not cancel and size==1000000 else [])
 def test_cineteca(self):
    from resources.lib import indici
    listing='<a href="/video/dettaglio/23">Napoli (1954)</a>'
    self.assertEqual(indici.cineteca(0,lambda:False,set(),lambda u:listing,lambda code:True)['cine:23']['a'],1954)
    for path in ('/demo.flv','//other.it/file.mp4','/trailer.mp4','https://other.it/video.mp4'):
        self.assertIsNone(indici.cine_file('23',lambda u:'filename: "'+path+'"',lambda *a:True))
    self.assertTrue(indici.cine_file('23',lambda u:'filename: "/film.mp4"',lambda *a:True))

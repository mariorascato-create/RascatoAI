import os,sys,unittest,tempfile,importlib
from unittest.mock import patch,MagicMock
from pathlib import Path
import xml.etree.ElementTree as ET
root=Path(__file__).parent/'plugin.video.kodicinemaitalia'
sys.path.insert(0,str(root))
from resources.lib import cinema
from resources.tvlib import scanner
class Automatico(unittest.TestCase):
 def test_defaults(self):
    settings=ET.parse(root/'resources/settings.xml')
    for key,value in [('ricerca','0'),('scan_auto','true'),('aggiorna_programma','true'),('scan_hours','1')]:
        self.assertEqual(settings.find(".//setting[@id='%s']/default"%key).text,value)
    self.assertTrue((root/ET.parse(root/'addon.xml').find("extension[@point='xbmc.service']").get('library')).exists())
 def test_new(self):
    new={}
    doc=dict(identifier='film',title='Film',year=2020)
    cinema.import_recent(new,[doc,doc,{},None],1)
    cinema.import_recent(new,[doc],2)
    self.assertEqual(list(new),['archive:film'])
    self.assertEqual(new['archive:film']['n'],1)
 def test_background(self):
    from resources import lib
    base=MagicMock()
    base.ADDON.getSetting.return_value=''
    base.scelta.return_value=0
    base.appunto.return_value=''
    guard=MagicMock()
    guard.occupato.return_value=False
    with patch.object(lib,'base',base,create=True),patch.object(scanner,'scan') as tv,patch.object(scanner,'last_report',return_value=None),patch.object(cinema,'scan') as video:
        from resources.tvlib import background as bg
        with patch.object(bg,'base',base),patch.object(bg.net,'set_cache_dir'),patch.object(bg.time,'time') as now,patch.object(bg,'last_direct',None),patch.object(bg,'last_tv',None):
            now.return_value=10000
            bg.tick(guard)
            bg.tick(guard)
            self.assertEqual((video.call_count,tv.call_count),(1,1))
            now.return_value+=120
            bg.tick(guard)
            self.assertEqual(video.call_count,2)
            now.return_value+=300
            guard.occupato.return_value=True
            bg.tick(guard)
            self.assertEqual(video.call_count,2)
            guard.occupato.return_value=False
            bg.tick(guard)
            self.assertEqual((video.call_count,tv.call_count),(3,2))
            now.return_value+=400
            base.scelta.return_value=2
            base.ADDON.getSetting.return_value='false'
            bg.tick(guard)
            self.assertEqual((video.call_count,tv.call_count),(3,2))
 def test_retry(self):
    with tempfile.TemporaryDirectory() as d,patch.object(scanner.S,'IA_COLLECTIONS',[('test','query')]),patch.object(scanner.S,'ia_count',side_effect=OSError):
        scanner.scan(d,dict(iptvorg=False,freetv=False),[])
        data=scanner._load(os.path.join(d,'scansione.json'),{})
        self.assertLess(data['ia_since'],data['time'])
 def test_cycle(self):
    from resources import lib
    from resources.tvlib import sources
    base=MagicMock()
    base.percorso.side_effect=lambda name:name
    base.leggi.return_value={'time':100,'films':[{'title':'Prova','identifier':'testfilm','year':2018}]}
    catalog=MagicMock()
    catalog.carica.return_value={}
    base.ADDON.getSetting.return_value=''
    data={}
    with patch('resources.lib.indici.scan',return_value=({},[])),patch('resources.lib.sepia.discover',return_value={}),patch('resources.lib.videoaperti.discover',return_value={}),patch.object(lib,'base',base,create=True),patch.object(lib,'catalogo',catalog,create=True),patch.object(cinema,'state',return_value=data),patch.object(cinema,'registry',return_value={'feed:123':{'t':'Prova2','a':2020}}) as feed,patch.object(cinema,'commons',return_value={}),patch.object(sources,'ia_search',return_value=([],0)),patch.object(cinema,'verify',return_value=True),patch.object(cinema.time,'time') as now:
        now.return_value=10000
        cinema.scan()
        self.assertEqual(set(data['checks']),{'archive:testfilm','feed:123'})
        now.return_value+=120
        cinema.scan()
        self.assertEqual(feed.call_count,1)
        now.return_value+=780
        feed.return_value=None
        cinema.scan()
        self.assertIn('feed:123',data['new'])
        self.assertIn('Registro fonti',data['errors'])
        now.return_value+=300
        feed.return_value={}
        cinema.scan()
        self.assertEqual(feed.call_count,3)
        self.assertNotIn('feed:123',data['new'])

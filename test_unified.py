import os,sys,unittest,types,runpy,tempfile,xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import patch,MagicMock
from datetime import date
ROOT=Path(__file__).parent/'plugin.video.kodicinemaitalia'
sys.path.insert(0,str(ROOT))
from resources.tvlib import catalog,sources
from resources.lib import openfilms
class IntegrationTests(unittest.TestCase):
 def test_digital_and_offers(self):
    self.assertEqual(catalog.offer_params('digital')['with_release_type'],'4|6')
    self.assertEqual(catalog.offer_params('italian')['with_original_language'],'it')
    self.assertEqual(catalog.offer_params('production')['with_origin_country'],'IT')
    self.assertEqual(catalog.offer_params('free')['with_watch_monetization_types'],'free|ads')
    self.assertEqual(catalog.offer_params('rent')['with_watch_monetization_types'],'rent|buy')
    self.assertEqual(catalog.offer_params('subscription')['with_watch_monetization_types'],'flatrate')
 def test_license_rechecked_and_quality(self):
    payload={'metadata':{'licenseurl':'https://creativecommons.org/licenses/by/4.0/'},'files':[{'name':'film.mp4','height':'1080','width':'1920','size':'3000'},{'name':'film4k.mp4','height':'2160','width':'3840','size':'3000'}]}
    with patch.object(sources.net,'fetch_json',return_value=payload) as api:
        rows,meta=sources.ia_files('film')
        self.assertEqual([x['quality'] for x in rows],['4K','1080p'])
        self.assertFalse(api.call_args.kwargs['stale'])
    with patch.object(sources.net,'fetch_json',return_value=dict(payload,metadata={})):
        self.assertFalse(sources.ia_files('film')[0])
 def test_official_links(self):
    self.assertEqual(openfilms.provider_url('Netflix','A & B'),'https://www.netflix.com/search?q=A%20%26%20B')
    self.assertEqual(openfilms.provider_url('non autorizzato','film'),'')
    self.assertTrue(openfilms.FILMS['tears']['torrent'])
    self.assertTrue(all(v['url'].startswith('https://') for v in openfilms.FILMS.values()))
 def test_one_addon_settings(self):
    a=ET.parse(ROOT/'addon.xml').getroot()
    self.assertEqual((a.get('id'),a.get('version')),('plugin.video.kodicinemaitalia','3.0.11'))
    self.assertEqual(len([v for v in a.findall('extension') if v.get('point')=='xbmc.service']),1)
    ids=[v.get('id') for v in ET.parse(ROOT/'resources/settings.xml').iter('setting')]
    self.assertEqual(len(ids),len(set(ids)))
    self.assertIn('tmdb_key',ids)
    self.assertIn('src_iptvorg',ids)
    self.assertIn('aggiorna_programma',ids)
 def test_dispatch(self):
    fake_menu=types.ModuleType('resources.lib.menu')
    fake_menu.avvia=MagicMock()
    fake_tv=types.ModuleType('tv_main')
    fake_tv.ARGS={'tv':'1','action':'tv_menu'}
    fake_tv.router=MagicMock()
    import resources.lib
    with patch.dict(sys.modules,{'resources.lib.menu':fake_menu,'tv_main':fake_tv}),patch.object(resources.lib,'menu',fake_menu,create=True):
        with patch.object(sys,'argv',['plugin://plugin.video.kodicinemaitalia/','1','?tv=1&action=tv_menu']):
            runpy.run_path(str(ROOT/'default.py'),run_name='__main__')
        fake_tv.router.assert_called_once()
        with patch.object(sys,'argv',['plugin://plugin.video.kodicinemaitalia/','1','?pagina=novita']):
            runpy.run_path(str(ROOT/'default.py'),run_name='__main__')
        fake_menu.avvia.assert_called_once()
if __name__=='__main__': unittest.main()

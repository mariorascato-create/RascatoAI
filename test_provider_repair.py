import os,sys,types,unittest,importlib
from unittest.mock import patch,MagicMock
sys.path.insert(0,os.path.join(os.path.dirname(__file__),'plugin.video.kodicinemaitalia'))
from resources.lib import openfilms
class ProviderRepair(unittest.TestCase):
    def test_group_actual_app_not_channels(self):
        def p(id,name): return {'provider_id':id,'provider_name':name}
        rows=openfilms.offerte_azioni({'flatrate':[p(1,'Amazon Prime Video'),p(2,'Amazon Prime Video with Ads'),p(3,'Infinity Selection Amazon Channel')],'rent':[p(4,'Amazon Video')]})
        self.assertEqual(len(rows),2)
        self.assertEqual(rows[0]['types'],['Abbonamento','Noleggio'])
        self.assertEqual(rows[1]['code'],'')
    def test_no_fake_provider(self):
        self.assertFalse(openfilms.offerte_azioni({'free':[{'provider_name':'fake'},None]}))
    def test_android_does_not_send_web_search_to_app(self):
        from resources.lib import __path__
        base=MagicMock()
        base.su_android.return_value=True
        ext=MagicMock()
        modules={'xbmcgui':MagicMock(),'resources.lib.base':base,'resources.lib.componenti':MagicMock(),'resources.lib.esterno':ext}
        import resources.lib
        with patch.dict(sys.modules,modules),patch.object(resources.lib,'base',base,create=True),patch.object(resources.lib,'componenti',modules['resources.lib.componenti'],create=True),patch.object(resources.lib,'esterno',ext,create=True):
            spec=importlib.util.spec_from_file_location('provider_test',os.path.join(__path__[0],'fonti','piattaforme.py'))
            mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
            mod.apri('netflix','Zemsta')
            ext.apri_app.assert_called_once_with(mod.SERVIZI['netflix'][1],'Netflix','Zemsta')
            ext.apri.assert_not_called()
            base.su_android.return_value=False
            mod.apri('netflix','Zemsta')
            ext.apri.assert_called_once()

import sys, unittest
from pathlib import Path
from unittest.mock import MagicMock
sys.path.insert(0,str(Path(__file__).parent/'plugin.video.kodicinemaitalia'))
from resources.lib import tmdb_config
class ConfigTests(unittest.TestCase):
    def test_initializes_empty(self):
        addon=MagicMock()
        addon.getSetting.return_value=' '
        result=tmdb_config.configura(addon)
        self.assertRegex(result,r'^[0-9a-f]{32}$')
        addon.setSetting.assert_called_once_with('tmdb_key',result)
    def test_preserves_existing(self):
        addon=MagicMock()
        addon.getSetting.return_value='personal-key'
        self.assertEqual(tmdb_config.configura(addon),'personal-key')
        addon.setSetting.assert_not_called()
if __name__=='__main__': unittest.main()

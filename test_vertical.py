from pathlib import Path
import sys,unittest,types,importlib.util
from unittest.mock import MagicMock,patch
path=Path(__file__).parent/'plugin.video.kodicinemaitalia/resources/lib/viewmode.py'
class TestVertical(unittest.TestCase):
 def run_test(self,skin,expected):
    fake=types.ModuleType('xbmc'); fake.getSkinDir=lambda:skin; fake.getCondVisibility=lambda x:False; fake.executebuiltin=MagicMock()
    with patch.dict(sys.modules,{'xbmc':fake}):
        spec=importlib.util.spec_from_file_location('viewmode',path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);m.vertical()
    if expected: fake.executebuiltin.assert_called_once_with('Container.SetViewMode(50)')
    else: fake.executebuiltin.assert_not_called()
 def test_estuary(self): self.run_test('skin.estuary',True)
 def test_other_skin(self): self.run_test('skin.other',False)
if __name__=='__main__': unittest.main()

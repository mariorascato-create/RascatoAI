import os,sys,time,unittest
from unittest.mock import MagicMock
sys.path.insert(0,os.path.join(os.path.dirname(__file__),'plugin.video.kodicinemaitalia'))
from resources.lib import ricerca_vocale as voice
class VoiceTests(unittest.TestCase):
    def test_title(self):
        self.assertEqual(voice.interpreta('Cerca titolo: Matrix')[:2],('titolo','Matrix'))
    def test_actor(self):
        self.assertEqual(voice.interpreta('Mostrami film con Tom Cruise')[:2],('attore','Tom Cruise'))
    def test_genre(self):
        self.assertEqual(voice.interpreta("film d'azione"),('genere','azione','azione','28'))
    def test_automatic(self):
        self.assertEqual(voice.interpreta('Cerca film Matrix'),('auto','Matrix','',''))
        self.assertEqual(voice.interpreta('Horror'),('genere','Horror','horror','27'))
    def test_android_triggers_only_on_keyboard(self):
        xbmc=MagicMock()
        key=xbmc.Keyboard.return_value
        key.doModal.side_effect=lambda:time.sleep(.12)
        key.getText.return_value='film con Tom Cruise'
        key.isConfirmed.return_value=True
        xbmc.getCondVisibility.return_value=True
        self.assertEqual(voice.dettatura(xbmc,True),'film con Tom Cruise')
        xbmc.executebuiltin.assert_called_once_with('Action(VoiceRecognizer,virtualkeyboard)')
    def test_cancel_no_voice(self):
        xbmc=MagicMock()
        xbmc.Keyboard.return_value.isConfirmed.return_value=False
        self.assertEqual(voice.dettatura(xbmc,False),'')
        xbmc.executebuiltin.assert_not_called()
    def test_android_keyboard_not_active(self):
        xbmc=MagicMock()
        xbmc.getCondVisibility.return_value=False
        xbmc.Keyboard.return_value.isConfirmed.return_value=False
        self.assertEqual(voice.dettatura(xbmc,True),'')
        xbmc.executebuiltin.assert_not_called()
if __name__=='__main__': unittest.main()

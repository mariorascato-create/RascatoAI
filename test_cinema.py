import os,sys,unittest
from unittest.mock import patch,MagicMock
sys.path.insert(0,os.path.join(os.path.dirname(__file__),'plugin.video.kodicinemaitalia'))
from resources.lib import cinema as c,ricerca_vocale as voice
class Cinema(unittest.TestCase):
 def test_actor(self):
    row={'c':'Mario Rossi, Paolo Bianchi'}
    self.assertFalse(c.actors_match(row,'Mario Bianchi'))
    self.assertTrue(c.actors_match(row,'Rossi Mario'))
 def test_failure(self):
    bad=c.status(False,{},100)
    self.assertGreater(bad['retry'],100)
    self.assertNotIn('retry',c.status(True,bad,1100))
 def test_video_only(self):
    rows=[(str(n),{}) for n in range(10)]
    self.assertEqual(c.verified_page(rows,checker=lambda k,v:k=='9')[0],[rows[-1]])
 def test_cast(self):
    row={'t':'Film','a':2020}
    movies=[{'id':1,'title':'Film','release_date':'2020-03-01'}]
    def api(path,key,args):
        if path.startswith('/search'):return {'results':movies}
        return dict(movies[0],credits={'cast':[{'name':'Mario Rossi'}]},genres=[{'id':35}])
    self.assertEqual(c.enrich(row,'key',api)['c'],'Mario Rossi')
    movies.append(dict(movies[0],id=2))
    self.assertEqual(c.enrich(row,'key',api),row)
 def test_licence(self):
    self.assertEqual(list(c.feed_rows({'sources':[{'url':'https://example.org/a'}]})),[])
 def test_android(self):
    addon=MagicMock();addon.getSetting.return_value=''
    with patch.object(voice,'dettatura',return_value='film') as fn:
        self.assertEqual(voice.avvia(None,None,addon,True),'film')
        fn.assert_called_once_with(None,True)
 def test_archive(self):
    self.assertEqual(c.archive_row({'identifier':'abcd','title':'Film (2020)','year':'2020'})[1]['t'],'Film')

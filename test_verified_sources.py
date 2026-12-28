import os,sys,unittest
sys.path.insert(0,os.path.join(os.path.dirname(__file__),'plugin.video.kodicinemaitalia'))
from resources.lib import streamcheck,openfilms
from resources.tvlib import sources
class VerifiedSources(unittest.TestCase):
    def test_file_fallback(self):
        files=[{'url':'https://example.org/a'},{'url':'https://example.org/b'}]
        def probe(f):
            if f['url'].endswith('/a'): raise OSError()
            return True
        self.assertEqual(streamcheck.first_file(files,probe),files[1])
    def test_catalog_doc_requires_real_media(self):
        d={'identifier':'item'}
        loader=lambda *a,**kw: ([{'url':'https://example.org/a'}],{})
        self.assertIsNone(streamcheck.archive_doc(d,loader=loader,checker=lambda f:False))
        self.assertIsNotNone(streamcheck.archive_doc(d,loader=loader,checker=lambda f:True))
    def test_no_files_no_title(self):
        self.assertIsNone(streamcheck.archive_doc({'identifier':'item'}, loader=lambda *a,**kw:([],{}),checker=lambda f:True))
    def test_skip_empty_batch(self):
        rows=[('rai:'+str(i),{}) for i in range(10)]
        found,next_offset=streamcheck.checked_window(rows,0,4,2,lambda i:i=='rai:7')
        self.assertEqual(found,[rows[7]])
        self.assertEqual(next_offset,8)
    def test_external_only_if_present(self):
        rows=[('rai:a',{}),('yt:missing',{}),('yt:ok',{}),('la7:s',{}),('la7:gone',{}),('pluto:p',{})]
        result=streamcheck.available_rows(rows,lambda i:False,lambda i:i=='ok',lambda:{'s':{}})
        self.assertEqual([i for i,f in result],['yt:ok','la7:s','pluto:p'])
    def test_official_link(self):
        self.assertTrue(openfilms.FILMS['tears']['videos'][0]['url'].startswith('https://download.blender.org/'))
    def test_preserve_archive_collections(self):
        self.assertGreaterEqual(len(sources.IA_COLLECTIONS),15)
        self.assertTrue(all('licenseurl' in q for _,q in sources.IA_COLLECTIONS))
if __name__=='__main__': unittest.main()

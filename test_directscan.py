import os,sys,unittest
from datetime import date
sys.path.insert(0,os.path.join(os.path.dirname(__file__),'plugin.video.kodicinemaitalia'))
from resources.tvlib import directscan
class DirectScanTests(unittest.TestCase):
    def test_only_real_video_and_dedup(self):
        def fetch(*a,**kw):
            return [{'identifier':'yes'},{'identifier':'dead'}],2
        def verify(rows):
            return [(d,{'url':'https://example.org/a'}) for d in rows if d['identifier']=='yes']
        self.assertEqual(directscan.collect(fetch=fetch,verify=verify),[{'identifier':'yes'}])
    def test_paused(self):
        self.assertEqual(directscan.collect(lambda:True,fetch=lambda *a: self.fail('unexpected network')),[])
    def test_recent_and_licensed(self):
        q=directscan.queries(date(2026,12,28))
        self.assertIn('year:[2020 TO 2026]',q[0])
        self.assertIn('Italian',q[0])
        self.assertTrue(all('licenseurl' in x for x in q))

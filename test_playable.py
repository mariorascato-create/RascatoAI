import os, sys, unittest
from unittest.mock import patch
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'plugin.video.kodicinemaitalia'))
from resources.lib import streamcheck, visioni
from resources.tvlib import catalog, sources

class PlayableTests(unittest.TestCase):
    def test_video_not_html(self):
        flow={'tipo':'file','url':'https://example.org/file.mp4'}
        self.assertTrue(streamcheck.reachable(flow,lambda *a:(b'\x00\x00\x00\x20ftypisom'+b'\x00'*32, a[0])))
        self.assertFalse(streamcheck.reachable(flow,lambda *a:(b'<html>Access denied</html>', a[0])))
    def test_hls_video_segment(self):
        data={'https://example.org/master':b'#EXTM3U\n#EXT-X-STREAM-INF:BANDWIDTH=400\nvariant\n',
              'https://example.org/variant':b'#EXTM3U\n#EXTINF:4,\nsegment\n',
              'https://example.org/segment':bytes([0x47])+bytes(187)+bytes([0x47])+bytes(187)+bytes([0x47])+bytes(187)}
        self.assertTrue(streamcheck.reachable({'tipo':'hls','url':'https://example.org/master'},lambda u,*a:(data[u],u)))
    def test_encrypted_not_verified(self):
        self.assertFalse(streamcheck.reachable({'tipo':'hls','url':'https://example.org/video'},lambda *a:(b'#EXTM3U\n#EXT-X-KEY:METHOD=AES-128\nsegment\n',a[0])))
    def test_only_checked(self):
        self.assertEqual(streamcheck.checked([('rai:a',{}),('rai:b',{})],lambda i:i=='rai:b'),[('rai:b',{})])
    def test_match_exact_year(self):
        idx=visioni.indice({'rai:a':{'t':'Film','a':2024},'rai:b':{'t':'Film','a':2023},'rai:c':{'t':'Film'},'pluto:a':{'t':'Film','a':2024}})
        self.assertEqual([i for i,f in visioni.corrispondenze({'title':'Film','release_date':'2024-01-01'},idx)],['rai:a'])
    def test_availability_errors_not_no_offer(self):
        provider={'provider_id':8,'provider_name':'Test'}
        def api(path,key,**kw):
            if '/4/' in path: raise TimeoutError()
            return {'results':{'IT':{'free':[provider]}}} if '/2/' in path else {'results':{'US':{'free':[provider]}}}
        with patch.object(sources,'tmdb',side_effect=api):
            rows,failed=catalog.available_movies('test',[{'id':i} for i in [1,2,3,4]],'IT',[3])
            self.assertEqual([x['id'] for x in rows],[3,2])
            self.assertEqual(failed,1)

if __name__=='__main__': unittest.main()

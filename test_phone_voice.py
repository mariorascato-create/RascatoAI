import os,sys,unittest,threading,urllib.request,urllib.parse,urllib.error
sys.path.insert(0,os.path.join(os.path.dirname(__file__),'plugin.video.kodicinemaitalia'))
from resources.lib import ricerca_telefono as phone
class PhoneTest(unittest.TestCase):
    def setUp(self):
        self.server=phone.Ricevitore(('127.0.0.1',0),pin='123456')
        self.worker=threading.Thread(target=self.server.serve_forever,daemon=True)
        self.worker.start()
        self.url='http://127.0.0.1:%d'%self.server.server_address[1]
    def tearDown(self):
        self.server.shutdown(); self.server.server_close(); self.worker.join()
    def send(self,pin,text,origin=None):
        req=urllib.request.Request(self.url+'/cerca',data=urllib.parse.urlencode({'q':text,'pin':pin}).encode())
        if origin: req.add_header('Origin',origin)
        try:
            with urllib.request.urlopen(req,timeout=3) as r: return r.status
        except urllib.error.HTTPError as e: return e.code
    def test_page(self):
        with urllib.request.urlopen(self.url,timeout=3) as r:
            self.assertIn(b'microfono della tastiera',r.read())
            self.assertEqual(r.headers.get('Cache-Control'),'no-store')
    def test_correct_pin(self):
        self.assertEqual(self.send('123456','film con Tom Cruise'),200)
        self.assertEqual(self.server.result,'film con Tom Cruise')
        self.assertEqual(self.send('123456','seconda richiesta'),403)
    def test_wrong_pin(self):
        self.assertEqual(self.send('111111','film horror'),403)
        self.assertEqual(self.server.result,'')
    def test_cross_origin(self):
        self.assertEqual(self.send('123456','film horror','https://example.org'),403)
        self.assertEqual(self.server.result,'')
    def test_limit(self):
        self.assertEqual(self.send('123456','a'*200),400)
    def test_private_address(self):
        self.assertEqual(phone.ip_locale('192.168.1.40'),'192.168.1.40')
        self.assertEqual(phone.ip_locale('8.8.8.8'),'')
        self.assertEqual(phone.ip_locale('0.0.0.0'),'')
        self.assertEqual(phone.ip_locale('127.0.0.1'),'')
    def test_rate_limit(self):
        for i in range(phone.MAX_ATTEMPTS):
            self.assertEqual(self.send('111111','film'),403)
        self.assertEqual(self.send('123456','film'),403)
        self.assertEqual(self.server.result,'')
if __name__=='__main__': unittest.main()

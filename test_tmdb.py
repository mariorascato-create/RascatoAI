import os,sys,unittest
from datetime import date
from unittest.mock import patch
sys.path.insert(0,os.path.join(os.path.dirname(__file__),'plugin.video.kodicinemaitalia'))
from resources.lib import tmdb

class Tests(unittest.TestCase):
    def test_old_year(self):
        path,p=tmdb.parametri(year=1985,genre=28,disponibili=True,page=3,oggi=date(2026,12,28))
        self.assertEqual(path,'/discover/movie')
        self.assertEqual(p['primary_release_year'],1985)
        self.assertEqual(p['primary_release_date.lte'],'1985-12-31')
        self.assertEqual(p['watch_region'],'IT')
        self.assertEqual(p['page'],3)
        self.assertEqual(p['with_genres'],28)
    def test_recent(self):
        _,p=tmdb.parametri(oggi=date(2026,12,28))
        self.assertEqual(p['primary_release_date.gte'],'2026-09-29')
    def test_title(self):
        p,q=tmdb.parametri(q='Film',year=2020,page=2)
        self.assertEqual(p,'/search/movie')
        self.assertEqual(q['primary_release_year'],2020)
    def test_filter(self):
        a={'id':1,'title':'Uno','release_date':'2020-01-01'}
        rows=tmdb.filtra([a,a,dict(a,id=2,release_date='2019-01-01'),dict(a,id=3,adult=True)],2020,date(2026,12,28))
        self.assertEqual(rows,[a])
    def test_provider(self):
        with patch.object(tmdb,'richiesta',return_value={'results':[{'provider_id':1,'provider_name':'A'},{'provider_id':1,'provider_name':'A'}]}):
            self.assertEqual(len(tmdb.piattaforme('test')),1)
    def test_offers(self):
        self.assertEqual(tmdb.offerte({'watch/providers':{'results':{'IT':{'free':[{'provider_name':'A'}]}}}}),[('Gratis','A')])
    def test_validation(self):
        with self.assertRaises(ValueError): tmdb.anno('2030',date(2026,12,28))
        with self.assertRaises(ValueError): tmdb.anno('abc')

if __name__=='__main__': unittest.main()

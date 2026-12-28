import os,sys,json,unittest,importlib.util
from pathlib import Path
from unittest.mock import MagicMock
ROOT=Path(__file__).parent/'plugin.video.kodicinemaitalia'
sys.path.insert(0,str(ROOT))
from resources.lib import ricerca_alexa,ricerca_vocale
spec=importlib.util.spec_from_file_location('skill',ROOT/'resources/alexa/lambda_function.py')
skill=importlib.util.module_from_spec(spec);spec.loader.exec_module(skill)
class Store:
    def __init__(self):self.item=None
    def arm(self,sid,now):self.item={'session':sid,'expires':now+skill.TTL}
    def read(self):return self.item
    def cancel(self,sid):
        if self.item and self.item['session']==sid: self.item=None
    def deliver(self,q,now):
        if skill.expired(now,self.item) or 'query' in self.item:return False
        self.item['query']=q;return True
TOKEN='a'*32
SID='s'*24
def api(action,token=TOKEN,sid=SID):
    return {'requestContext':{'http':{'method':'POST'}},'headers':{'Authorization':'Bearer '+token},'body':json.dumps({'action':action,'session':sid})}
def event(q,owner='owner',app='skillid'):
    return {'context':{'System':{'application':{'applicationId':app},'user':{'userId':owner}}},'request':{'type':'IntentRequest','intent':{'name':'CercaIntent','slots':{'query':{'value':q}}}}}
class AlexaTests(unittest.TestCase):
    def setUp(self):self.store=Store()
    def call(self,action,now=100,**kw):return skill.handle_api(api(action,**kw),self.store,TOKEN,now)
    def test_round_trip(self):
        self.assertEqual(self.call('arm')['statusCode'],200)
        reply=skill.handle_skill(event('film con Tom Cruise'),self.store,'skillid','owner',101)
        self.assertIn('inviata',reply['response']['outputSpeech']['text'])
        self.assertEqual(json.loads(self.call('poll',now=102)['body'])['query'],'film con Tom Cruise')
        self.call('cancel'); self.assertIsNone(self.store.read())
    def test_unauthorized(self):
        self.assertEqual(self.call('arm',token='wrong')['statusCode'],403)
        self.assertIsNone(self.store.read())
        self.call('arm')
        skill.handle_skill(event('film',owner='other'),self.store,'skillid','owner',101)
        self.assertNotIn('query',self.store.read())
    def test_expired(self):
        self.call('arm')
        self.assertFalse(json.loads(self.call('poll',now=999)['body'])['ok'])
        skill.handle_skill(event('film'),self.store,'skillid','owner',999)
        self.assertNotIn('query',self.store.read())
    def test_wrong_session_and_cancel(self):
        self.call('arm')
        self.assertFalse(json.loads(self.call('poll',sid='b'*24)['body'])['ok'])
        self.call('cancel',sid='b'*24)
        self.assertIsNotNone(self.store.read())
    def test_https_only(self):
        self.assertFalse(ricerca_alexa.valid('http://example.org',TOKEN))
        self.assertTrue(ricerca_alexa.valid('https://example.org',TOKEN))
        self.assertFalse(ricerca_alexa.valid('https://example.org?token=q',TOKEN))
    def test_year(self):
        self.assertEqual(ricerca_vocale.interpreta('film del 2025')[:2],('anno','2025'))
        self.assertEqual(ricerca_vocale.interpreta('1917')[:2],('auto','1917'))
    def test_skill_model(self):
        model=json.loads((ROOT/'resources/alexa/it-IT.json').read_text())
        self.assertEqual(model['interactionModel']['languageModel']['invocationName'],'rascato cinema')
        self.assertEqual(model['interactionModel']['languageModel']['intents'][0]['slots'][0]['type'],'AMAZON.SearchQuery')
if __name__=='__main__':unittest.main()

class PlatformTests(unittest.TestCase):
    def test_subscriptions(self):
        from resources.lib.openfilms import codice_provider
        for service,code in [('Netflix','netflix'),('Amazon Prime Video','prime'),('Mediaset Infinity','infinity'),('Infinity+','infinity'),('Disney Plus','disney')]:
            self.assertEqual(codice_provider(service),code)
        self.assertEqual(codice_provider('Amazon Channel unknown'),'')

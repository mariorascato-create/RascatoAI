"""LA7: i film gratuiti di la7play.it, letti e riprodotti con il componente «LA7 Play» di Kodi."""
import re
import time
import urllib.parse

from resources.lib import componenti, titoli

ELENCO = 'plugin://%s/?mode=film' % componenti.LA7
BASE = 'https://www.la7play.it/film/'


def pagina(slug):
    return BASE + slug


def riproduci_con_kodi(slug, titolo, immagine=''):
    return 'plugin://%s/?%s' % (componenti.LA7, urllib.parse.urlencode(
        {'mode': 'film', 'play': BASE + slug, 'titolo': titolo, 'thumb': immagine}))


def elenco():
    """{slug: scheda} dei film che LA7 offre oggi."""
    film = {}
    for voce in componenti.cartella(ELENCO):
        dati = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(voce.get('file') or '').query))
        slug = re.search(r'/film/([\w%.-]+)/?$', dati.get('play', ''))
        titolo = dati.get('titolo') or re.sub(r'\[/?I\]|\s*-?\s*\(\d\d\.\d\d\.\d{4}\)', '', voce.get('label') or '')
        if not slug or not titolo.strip():
            continue
        scheda = {'t': titoli.ordina(titolo.strip()), 'f': 'la7'}
        if dati.get('thumb'):
            scheda['img'] = dati['thumb']
        data = re.search(r'\((\d\d)\.(\d\d)\.(\d{4})\)', voce.get('label') or '')
        if data:
            try:
                scheda['p'] = int(time.mktime((int(data.group(3)), int(data.group(2)), int(data.group(1)), 12, 0, 0, 0, 0, -1)))
            except (ValueError, OverflowError):
                pass
        film[slug.group(1)] = scheda
    return film

"""wedotv: i film gratis, senza registrazione. Si vedono dentro Kodi, con il flusso che il suo sito dà a chi preme Guarda."""
import re
import time
import urllib.parse

from resources.lib import rete

SITO = 'https://www.wedotv.com'
APP = ('ag.video_solutions.wedotv', '*wedotv*', '*wedo.tv*', '*watch4*')


def pagina(codice):
    return SITO + '/it-it/' + codice


def flusso(codice):
    """Chiede il film come fa il sito: la pagina dice il numero del video, e con quello si ha il flusso."""
    testo = rete.testo(pagina(codice))
    numero = re.search(r'id="start-player-button"[^>]*data-video-id="(\d+)"', testo) or re.search(r'data-video-id="(\d+)"', testo)
    if not numero:
        raise rete.ErroreRete('la pagina di wedotv non indica il video', 500)
    edizione = re.search(r'/(v\d[\d.]*)/modules/player/', testo)
    dati = rete.dati('%s/api-%s/player_video.php?%s' % (SITO, edizione.group(1) if edizione else 'v2.0.2', urllib.parse.urlencode(
        {'video_id': numero.group(1), '_cb': int(time.time() * 1000)})))
    url = str((dati if isinstance(dati, dict) else {}).get('video_source') or '')
    if not url.startswith('http'):
        raise rete.ErroreRete('wedotv non indica il flusso del film', 500)
    return {'url': url, 'tipo': 'hls' if '.m3u8' in url else 'dash' if '.mpd' in url else 'file',
            'sottotitoli': [s['src'] for s in dati.get('subtitles') or [] if s.get('src') and str(s.get('srclang')).startswith('it')]}

"""Richieste di rete: compressione, certificati, errori leggibili."""
import gzip
import http.client
import json
import os
import socket
import ssl
import urllib.error
import urllib.parse
import urllib.request
import zlib

import xbmcvfs

AGENTE = ('Mozilla/5.0 (Linux; Android 14; Mobile) AppleWebKit/537.36 (KHTML, like Gecko) '
          'Chrome/131.0.0.0 Mobile Safari/537.36')
LIMITE = 12000000
_contesto = None
# La ricerca continua lo sostituisce: vero quando bisogna smettere subito.
interrotto = lambda: False


class ErroreRete(Exception):
    """codice: numero HTTP, oppure 0 se il sito non è stato raggiunto."""

    def __init__(self, messaggio, codice=0):
        super().__init__(messaggio)
        self.codice = codice


def contesto():
    global _contesto
    if _contesto is None:
        _contesto = ssl.create_default_context()
        kodi = xbmcvfs.translatePath('special://xbmc/system/certs/cacert.pem')
        if os.path.isfile(kodi):
            _contesto.load_verify_locations(cafile=kodi)
    return _contesto


def _dove(url):
    p = urllib.parse.urlsplit(url)
    return p.netloc + p.path


def scarica(url, agente=AGENTE, attesa=10, tentativi=2, solo_testa=False, inizio=0, altre=None):
    """Restituisce (byte, indirizzo finale). Alza ErroreRete con il motivo vero. inizio: bastano i primi byte; altre: intestazioni in più."""
    intestazioni = {'User-Agent': agente, 'Accept': '*/*', 'Accept-Language': 'it-IT,it;q=0.9',
                    'Accept-Encoding': 'gzip'}
    if inizio:
        intestazioni.update({'Range': 'bytes=0-%d' % (inizio - 1), 'Accept-Encoding': 'identity'})
    intestazioni.update(altre or {})
    ultimo = None
    for _ in range(tentativi):
        if interrotto():
            break
        richiesta = urllib.request.Request(url, headers=intestazioni, method='HEAD' if solo_testa else 'GET')
        try:
            with urllib.request.urlopen(richiesta, timeout=attesa, context=contesto()) as r:
                grezzo = r.read(inizio or LIMITE + 1)
                if len(grezzo) > LIMITE:
                    raise ErroreRete('risposta troppo grande da ' + _dove(url))
                if r.headers.get('Content-Encoding', '').lower() == 'gzip':
                    grezzo = zlib.decompress(grezzo, 16 + zlib.MAX_WBITS) if grezzo else b''
                return grezzo, r.geturl()
        except urllib.error.HTTPError as e:
            ultimo = ErroreRete('HTTP %s da %s' % (e.code, _dove(url)), e.code)
            if e.code < 500:
                break
        except (urllib.error.URLError, socket.timeout, ConnectionError, ssl.SSLError, zlib.error,
                gzip.BadGzipFile, http.client.HTTPException, OSError) as e:
            motivo = getattr(e, 'reason', e)
            ultimo = ErroreRete('%s non raggiungibile (%s)' % (urllib.parse.urlsplit(url).netloc, motivo))
    raise ultimo or ErroreRete('ricerca interrotta')


def testo(url, **altro):
    return scarica(url, **altro)[0].decode('utf-8', errors='replace')


def dati(url, **altro):
    grezzo = scarica(url, **altro)[0]
    try:
        return json.loads(grezzo.decode('utf-8', errors='replace'))
    except ValueError:
        raise ErroreRete('risposta non leggibile da ' + _dove(url))

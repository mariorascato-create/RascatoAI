"""Mediaset Infinity: i film gratuiti. Se il flusso è libero si vede in Kodi, se è protetto si apre nella sua app."""
import re
import urllib.parse
import xml.etree.ElementTree as ET

from resources.lib import rete

_FLUSSO = 'https://link.theplatform.eu/s/PR1GhC/media/guid/2702976343/%s?'
_TIPI = ('MPEG4', 'M3U', 'MPEG-DASH')
_QUALITA = 'geoNo:HD,browser,geoIT|geoNo:HD,geoIT|geoNo:SD,browser,geoIT|geoNo:SD,geoIT|geoNo|HD|SD'
APP = ('it.mediaset.infinitytv', 'it.fabbricadigitale.android.videomediaset', '*mediaset*infinity*')


class Protetto(Exception):
    """Il film ha una protezione DRM: si vede solo nell'app o nel sito di Mediaset."""


def pagina(codice, scheda=None):
    dove = str((scheda or {}).get('web') or '')
    return 'https:' + dove if dove.startswith('//') else dove or 'https://mediasetinfinity.mediaset.it/film'


def _cifrato(url):
    """Vero se il manifesto dichiara una protezione, o non si legge: quei flussi non si toccano."""
    try:
        manifesto = rete.testo(url, tentativi=1)
    except rete.ErroreRete:
        return True
    return bool(re.search(r'<ContentProtection|SAMPLE-AES|com\.apple\.streamingkeydelivery|EXT-X-SESSION-KEY', manifesto))


def flusso(codice):
    """Chiede a Mediaset la versione senza protezione. Alza Protetto se non esiste."""
    ultimo = None
    for tipo in _TIPI:
        indirizzo = _FLUSSO % urllib.parse.quote(codice) + urllib.parse.urlencode(
            {'mbr': 'true', 'format': 'SMIL', 'formats': tipo, 'assetTypes': _QUALITA})
        try:
            smil = rete.testo(indirizzo, tentativi=1)
            radice = ET.fromstring(smil)
        except (rete.ErroreRete, ET.ParseError) as e:
            ultimo = e
            continue
        if 'GeoLocationBlocked' in smil:
            raise rete.ErroreRete('Mediaset mostra i film solo dall\'Italia', 451)
        if 'isException' in smil:
            continue
        voci = [(int(n.get('system-bitrate') or n.get('width') or 0), n.get('src')) for n in radice.iter() if n.tag.rsplit('}', 1)[-1] in ('video', 'ref') and n.get('src')]
        for _, url in sorted(voci, reverse=True):
            if re.search(r'sampleaes|widevine|_fp_|/cortesia/', url, re.I):
                continue
            url = url.replace('http://', 'https://', 1)
            tipo_flusso = 'hls' if '.m3u8' in url else 'dash' if '.mpd' in url else 'file'
            if tipo_flusso != 'file' and _cifrato(url):
                continue
            return {'url': url, 'sottotitoli': [], 'tipo': tipo_flusso}
    if ultimo is not None:
        raise ultimo if isinstance(ultimo, rete.ErroreRete) else rete.ErroreRete('risposta di Mediaset non leggibile')
    raise Protetto('film protetto')

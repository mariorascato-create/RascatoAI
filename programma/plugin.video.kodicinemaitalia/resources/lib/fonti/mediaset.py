"""Mediaset Infinity: i film gratuiti. Se il flusso è libero si vede in Kodi, se è protetto si apre nella sua app."""
import re
import urllib.parse
import xml.etree.ElementTree as ET

from resources.lib import rete

_FLUSSO = 'https://link.theplatform.eu/s/PR1GhC/media/guid/2702976343/%s?'
_TIPI = ('MPEG4', 'M3U', 'MPEG-DASH')
_QUALITA = 'geoNo:HD,browser,geoIT|geoNo:HD,geoIT|geoNo:SD,browser,geoIT|geoNo:SD,geoIT|geoNo|HD|SD'
APP = ('it.mediaset.infinitytv', 'it.fabbricadigitale.android.videomediaset', '*mediaset*infinity*')


_PROTEZIONE = re.compile(r'<ContentProtection|SAMPLE-AES|com\.apple\.streamingkeydelivery|skd://|com\.widevine|com\.microsoft\.playready|urn:uuid:edef8ba9', re.I)


class Protetto(Exception):
    """Il film ha una protezione DRM: si vede solo nell'app o nel sito di Mediaset."""


def pagina(codice, scheda=None):
    dove = str((scheda or {}).get('web') or '')
    return 'https:' + dove if dove.startswith('//') else dove or 'https://mediasetinfinity.mediaset.it/film'


def _figli(manifesto):
    """Una qualità e un audio dell'elenco principale: spesso la protezione è scritta solo nei loro elenchi."""
    qualita = re.findall(r'#EXT-X-STREAM-INF[^\n]*\n(?:#[^\n]*\n|\s*\n)*([^#\s][^\n]*)', manifesto)
    return [x.strip() for x in qualita[:1] + re.findall(r'#EXT-X-MEDIA:[^\n]*TYPE=AUDIO[^\n]*URI="([^"]+)"', manifesto)[:1]]


def _libero(url, tipo):
    """Vero se il film si legge davvero, falso se è protetto: quei flussi non si toccano. Alza ErroreRete se non risponde."""
    if tipo == 'file':
        rete.scarica(url, tentativi=1, inizio=1500)
        return True
    grezzo, dove = rete.scarica(url, tentativi=1)
    manifesto = grezzo.decode('utf-8', 'replace')
    if _PROTEZIONE.search(manifesto):
        return False
    if tipo == 'dash':
        return True
    if '#EXTM3U' not in manifesto:
        raise rete.ErroreRete('flusso non leggibile', 500)
    for figlio in _figli(manifesto) or [dove]:
        grezzo, qui = rete.scarica(urllib.parse.urljoin(dove, figlio), tentativi=1)
        voci = grezzo.decode('utf-8', 'replace')
        if _PROTEZIONE.search(voci):
            return False
        pezzo = next((r.strip() for r in voci.splitlines() if r.strip() and not r.startswith('#')), '')
        if pezzo:
            rete.scarica(urllib.parse.urljoin(qui, pezzo), tentativi=1, inizio=1500)
    return True


def flusso(codice):
    """Chiede a Mediaset la versione senza protezione. Alza Protetto se non esiste."""
    ultimo, protetto = None, False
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
            if re.search(r'sampleaes|widevine|playready|_fp_|/cortesia/', url, re.I):
                protetto = protetto or '/cortesia/' not in url
                continue
            url = url.replace('http://', 'https://', 1)
            tipo_flusso = 'hls' if '.m3u8' in url else 'dash' if '.mpd' in url else 'file'
            try:
                if _libero(url, tipo_flusso):
                    return {'url': url, 'sottotitoli': [], 'tipo': tipo_flusso}
                protetto = True
            except rete.ErroreRete as e:
                ultimo = e
    if ultimo is not None and not protetto:
        raise ultimo if isinstance(ultimo, rete.ErroreRete) else rete.ErroreRete('risposta di Mediaset non leggibile')
    raise Protetto('film protetto')

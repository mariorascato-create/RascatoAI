"""YouTube: i film dei canali di chi ne ha i diritti. L'elenco lo prepara la scansione notturna."""
import json
import re
import urllib.parse

from resources.lib import componenti, rete

_COMPUTER = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
_CONTINUA = re.compile(r'прям\w+ (?:еф|эф|трансл)|24/7|онлайн|наживо|\blive\b|телемарафон|directo?\b|diretta', re.I)


def pagina(video):
    return 'https://www.youtube.com/watch?v=' + video


def riproduci_con_kodi(video):
    return 'plugin://%s/play/?video_id=%s' % (componenti.YOUTUBE, urllib.parse.quote(video))


def esiste(video):
    """Falso solo se YouTube dichiara che il video non c'è più o è privato; None se non ha risposto."""
    try:
        rete.scarica('https://www.youtube.com/oembed?format=json&url=' + urllib.parse.quote(pagina(video), safe=''),
                     attesa=8, tentativi=1)
    except rete.ErroreRete as e:
        return False if e.codice in (400, 403, 404, 410) else True if e.codice == 401 else None
    return True


# --- i canali TV che trasmettono su YouTube -------------------------------

def _dirette(testo):
    """[(video, titolo)] di ciò che è in onda adesso, dalla pagina «Dal vivo» di un canale."""
    m = re.search(r'var ytInitialData = (\{.*?\});</script>', testo, re.S)
    fuori, resto = [], [json.loads(m.group(1))] if m else []
    while resto:
        x = resto.pop()
        if isinstance(x, dict):
            video = x.get('videoId') if 'thumbnailOverlays' in x else x.get('contentId') if 'contentImage' in x else ''
            if video and re.search(r'BADGE_STYLE_LIVE|"style": ?"LIVE"', json.dumps(x)):
                titolo = ''.join(r.get('text', '') for r in (x.get('title') or {}).get('runs') or []) or \
                    (((x.get('metadata') or {}).get('lockupMetadataViewModel') or {}).get('title') or {}).get('content') or ''
                fuori.append((video, titolo))
                continue
            resto.extend(reversed(list(x.values())))
        elif isinstance(x, list):
            resto.extend(reversed(x))
    return list(dict.fromkeys(fuori))


def in_onda(canale):
    """Il video che un canale TV trasmette adesso. Se la pagina non si legge vale quello trovato dalla scansione."""
    try:
        # SOCS=CAI è la risposta «Rifiuta tutto» alla richiesta sui cookie: senza, in Italia arriva quella e non la pagina.
        trovate = _dirette(rete.testo('https://www.youtube.com/%s/streams' % urllib.parse.quote(canale['u'][3:], safe='@/'), agente=_COMPUTER,
                                      attesa=10, tentativi=1, altre={'Cookie': 'SOCS=CAI', 'Accept-Language': 'uk,en'}))
    except (rete.ErroreRete, ValueError, AttributeError, TypeError):
        trovate = []
    parole = canale.get('w', '')
    if trovate:  # fra più dirette dello stesso canale tiene quella continua: lo dice il titolo
        return max(trovate, key=lambda v: (bool(parole and re.search(parole, v[1], re.I)), len({p.lower() for p in _CONTINUA.findall(v[1])})))[0]
    if not canale.get('v'):
        raise rete.ErroreRete('il canale in questo momento non trasmette', 404)
    return canale['v']

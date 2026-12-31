"""YouTube: i film dei canali di chi ne ha i diritti. L'elenco lo prepara la scansione notturna."""
import urllib.parse

from resources.lib import componenti, rete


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

"""Netflix, Prime Video, Disney+ e Mediaset Infinity: i film si vedono nelle loro app, con l'account di chi guarda."""
import urllib.parse

import xbmcgui

from resources.lib import base, esterno
from resources.lib.fonti import mediaset

# Netflix sulle TV apre la scheda richiesta solo se sa da dove arriva la chiamata.
_ORIGINE_NETFLIX = '[{"key":"source","value":"30","type":"string"}]'
# codice: nome, app per TV e telefono, pagina iniziale, pagine di ricerca (la prima è il sito)
SERVIZI = {
    'netflix': ('Netflix', ('com.netflix.ninja', 'com.netflix.mediaclient'), 'https://www.netflix.com/browse',
                ('https://www.netflix.com/search?q=%s',)),
    'prime': ('Prime Video', ('com.amazon.firebat', 'com.amazon.avod.thirdpartyclient', 'com.amazon.amazonvideo.livingroom', 'com.amazon.avod'),
              'https://www.primevideo.com/', ('https://www.primevideo.com/search/?phrase=%s', 'https://www.amazon.com/gp/video/search/?phrase=%s')),
    'disney': ('Disney+', ('com.disney.disneyplus',), 'https://www.disneyplus.com/', ('https://www.disneyplus.com/browse/search?q=%s',)),
    'infinity': ('Mediaset Infinity', mediaset.APP, 'https://mediasetinfinity.mediaset.it/film', ()),
}


def nome(codice):
    return SERVIZI[codice][0]


def attive():
    """Le piattaforme che chi guarda vuole vedere nel programma."""
    return [c for c in SERVIZI if base.opzione('piattaforma_' + c)]


def nomi():
    """«Mediaset Infinity», oppure «Netflix, Prime Video, Mediaset Infinity»."""
    return ', '.join(nome(c) for c in attive())


def apri(codice, testo=''):
    """Apre la piattaforma, sulla ricerca del titolo quando l'app lo permette."""
    chi, pacchetti, inizio, ricerche = SERVIZI[codice]
    indirizzi = [r % urllib.parse.quote(testo) for r in ricerche] if testo else []
    if testo and base.su_android():
        # Non tutte le app per TV accettano una ricerca già scritta: meglio saperlo prima di uscire da Kodi.
        if not xbmcgui.Dialog().yesno(base.NOME, 'Apro %s.[CR][CR]Se si ferma sulla pagina iniziale, cerca lì: [B]%s[/B]' % (chi, testo),
                                      nolabel='Annulla', yeslabel='Apri'):
            return
    esterno.apri(indirizzi or [inizio], pacchetti, chi, _ORIGINE_NETFLIX if codice == 'netflix' else '')

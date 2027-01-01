"""Netflix, Prime Video, Disney+, Mediaset Infinity e Infinity+: i film si vedono nelle loro app, con l'account di chi guarda."""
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
    'infinityplus': ('Infinity+', mediaset.APP, 'https://mediasetinfinity.mediaset.it/film', ()),
}


def nome(codice):
    return SERVIZI[codice][0]


def attive():
    """Le piattaforme che chi guarda vuole vedere nel programma."""
    return [c for c in SERVIZI if base.opzione('piattaforma_' + c)]


def app_di(codice):
    """Come si chiama la sua app: Infinity+ sta dentro quella di Mediaset Infinity."""
    return nome('infinity' if codice == 'infinityplus' else codice)


def da_cercare():
    """Le piattaforme in cui cercare un titolo, una volta sola per app."""
    return [c for c in attive() if c != 'infinityplus' or 'infinity' not in attive()]


def nomi():
    """«Mediaset Infinity», oppure «Netflix, Prime Video, Mediaset Infinity»."""
    return ', '.join(nome(c) for c in attive())


def apri(codice, testo=''):
    """Apre la piattaforma, sulla ricerca del titolo quando l'app lo permette. Vero se si è aperta."""
    chi, pacchetti, inizio, ricerche = SERVIZI[codice]
    indirizzi = [r % urllib.parse.quote(testo) for r in ricerche] if testo else []
    if testo and base.su_android():
        # Non tutte le app per TV accettano una ricerca già scritta: meglio saperlo prima di uscire da Kodi.
        if not xbmcgui.Dialog().yesno(base.NOME, 'Apro %s.[CR][CR]Se si ferma sulla pagina iniziale, cerca lì: [B]%s[/B]' % (chi, testo),
                                      nolabel='Annulla', yeslabel='Apri'):
            return False
    return esterno.apri(indirizzi or [inizio], pacchetti, chi, _ORIGINE_NETFLIX if codice == 'netflix' else '') == esterno.APERTA


def _scheda(codice, numero):
    """L'indirizzo della scheda del film, quello che anche l'app capisce."""
    if codice == 'netflix':
        return 'https://www.netflix.com/title/' + numero
    if codice == 'prime':
        return 'https://www.primevideo.com/detail/%s/' % numero
    return 'https://www.disneyplus.com/' + ('browse/entity-' if len(numero) > 30 else 'movies/film/') + numero


def apri_film(codice, scheda):
    """Apre il film nell'app della piattaforma; se non se ne conosce il codice, la apre sulla ricerca del titolo."""
    chi, pacchetti, _, _ = SERVIZI[codice]
    if scheda.get('web'):     # Infinity+: l'indirizzo della scheda lo dà Mediaset
        return esterno.apri([mediaset.pagina('', scheda)], pacchetti, app_di(codice)) == esterno.APERTA
    if not scheda.get('cod'):
        return apri(codice, scheda.get('t') or '')
    return esterno.apri([_scheda(codice, scheda['cod'])], pacchetti, chi, _ORIGINE_NETFLIX if codice == 'netflix' else '') == esterno.APERTA

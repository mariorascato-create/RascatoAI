"""Le app gratuite che fanno vedere una parte dei film: dice quali ci sono e fa installare quelle che mancano."""
import xbmcgui

from resources.lib import base, catalogo, esterno, voci
from resources.lib.fonti import mediaset, pluto, rakuten, wedotv

# fonte, pacchetti, la sua opzione (se si può spegnere)
_APP = (('rak', rakuten.APP, 'rakuten'), ('wedo', wedotv.APP, 'wedotv'), ('mds', mediaset.APP, ''), ('yt', esterno.YOUTUBE, ''), ('pluto', pluto.APP, 'pluto'))


def servono():
    """[(fonte, nome, pacchetti)] delle app che servono alle fonti accese."""
    return [(codice, catalogo.FONTI[codice], pacchetti) for codice, pacchetti, opzione in _APP if not (opzione and not base.opzione(opzione))]


def _di_riserva(codice):
    """Vero se i film di questa fonte si vedono dentro Kodi, e la sua app serve solo quando uno non parte."""
    return codice in ('wedo', 'pluto') or codice == 'yt' and base.scelta('apri_youtube') != 1 or codice == 'mds' and not any(catalogo.protezioni().values())


def mancano(presenti):
    """Le app che mancano di sicuro e senza le quali i film non si vedono."""
    return [v for v in servono() if not _di_riserva(v[0]) and esterno.manca(v[2], presenti)]


def _quanti(film):
    conto = {}
    for ident in film:
        conto[catalogo.tipo(ident)] = conto.get(catalogo.tipo(ident), 0) + 1
    return conto


def _riga(codice, nome, pacchetti, presenti, conto):
    quanti = '%s film' % base.numero(conto[codice]) if conto.get(codice) else 'i suoi film'
    if _di_riserva(codice):
        quanti = 'i film che dentro Kodi non partono'
    if codice == 'mds':
        quanti = 'i film protetti'
    if not presenti:
        testo, icona = 'Premi per aprirla o per installarla. Serve per %s.' % quanti, 'info'
    elif esterno.trova(pacchetti, presenti):
        testo, icona = 'C\'è già. Premi per aprirla.', 'app_si'
    else:
        testo, icona = 'Da installare, è gratuita. Serve per %s.' % quanti, 'app_no'
    voce = xbmcgui.ListItem(nome, testo, offscreen=True)
    figura = voci.icona(icona)
    voce.setArt({'icon': figura, 'thumb': figura})
    return voce


def pagina():
    """L'elenco delle app: si preme su quella che manca e si apre la sua pagina nel negozio."""
    conto, posto = _quanti(catalogo.carica()), -1
    while True:
        presenti, scelte = esterno.installate(), servono()
        if posto < 0:
            posto = next((scelte.index(v) for v in mancano(presenti)), 0)
        posto = xbmcgui.Dialog().select('App gratuite per i film', [_riga(*v, presenti, conto) for v in scelte], preselect=posto, useDetails=True)
        if posto < 0:
            return
        _, nome, pacchetti = scelte[posto]
        app = esterno.trova(pacchetti, presenti)
        if app and not esterno.apri_app(app):
            xbmcgui.Dialog().ok(base.NOME, 'La app %s non si è aperta.[CR][CR]Premi il tasto Home e aprila da lì.' % nome)
        elif app or esterno.negozio(pacchetti, nome, presenti):
            esterno.aspetta_ritorno()
            if not app and esterno.trova(pacchetti):
                posto = -1     # installata: il fuoco passa alla prossima che manca

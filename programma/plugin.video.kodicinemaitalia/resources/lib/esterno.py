"""Apre un film fuori da Kodi: nella sua app su Android e Fire TV, nel sito sul PC."""
import os
import re
import webbrowser

import xbmc
import xbmcgui
import xbmcvfs

from resources.lib import base, componenti

YOUTUBE = ('com.amazon.firetv.youtube', 'com.google.android.youtube.tv', 'com.google.android.youtube')
# Il negozio delle app: sulla Fire Stick quello di Amazon, altrove Google Play.
_GOOGLE, _AMAZON = ('com.android.vending', 'market://details?id=%s'), ('com.amazon.venezia', 'amzn://apps/android?%s')
_ASIN = {'ag.video_solutions.wedotv': 'B09X1TL7G3'}     # il codice nel negozio di Amazon, quando si conosce
_REGISTRO = xbmcvfs.translatePath('special://logpath/kodi.log')
_APP = 'androidapp://sources/apps/'


def installate():
    """{pacchetto: nome} delle app presenti sul dispositivo; vuoto sul PC o se Kodi non le vede."""
    if not base.su_android():
        return {}
    try:
        return {v['file'][len(_APP):].strip('/'): v.get('label') or '' for v in componenti.cartella(_APP) if (v.get('file') or '').startswith(_APP)}
    except componenti.ErroreComponente as e:
        base.registra('Apertura', 'elenco delle app non disponibile', e)
        return {}


def trova(pacchetti, nome='', presenti=None):
    """Il pacchetto dell'app installata: prima fra quelli conosciuti, poi dal nome che si legge sul dispositivo."""
    presenti = installate() if presenti is None else presenti
    conosciuta = next((p for p in pacchetti if p in presenti), '')
    uguale = lambda n: re.match(re.escape(nome.lower()) + r'\s*(?:$|[-–:|])', n.strip().lower())
    return conosciuta or next((p for p, n in sorted(presenti.items()) if nome and uguale(n)), '')


def _lunghezza_registro():
    try:
        return os.path.getsize(_REGISTRO)
    except OSError:
        return 0


def _avvia(app, indirizzo='', extra=''):
    """Lancia l'app. Falso se il registro di Kodi dice che non ha accettato l'indirizzo."""
    da = _lunghezza_registro()
    if indirizzo:
        altro = ',"","%s"' % extra.replace('"', '\\"') if extra and base.versione_kodi() >= 20 else ''
        xbmc.executebuiltin('StartAndroidActivity("%s","android.intent.action.VIEW","","%s"%s)' % (app, indirizzo, altro))
    else:
        xbmc.executebuiltin('StartAndroidActivity("%s")' % app)
    xbmc.sleep(1200)
    try:
        with open(_REGISTRO, 'rb') as f:
            f.seek(da)
            return ('launching ' + app).encode() not in f.read(300000)
    except OSError:
        return True


def _nel_negozio(pacchetti, nome, presenti):
    """L'app manca: propone la sua pagina nel negozio del dispositivo."""
    negozio = _GOOGLE if _GOOGLE[0] in presenti else _AMAZON if any(p.startswith('com.amazon.') for p in presenti) else None
    if negozio and pacchetti and xbmcgui.Dialog().yesno(base.NOME, 'Su questo dispositivo non trovo la app %s.[CR][CR]Apro la sua pagina nel negozio delle app, così la installi?' % nome,
                                                        nolabel='No', yeslabel='Apri'):
        primo = pacchetti[0]
        if _avvia(negozio[0], negozio[1] % (pacchetti[-1] if negozio is _GOOGLE else 'asin=' + _ASIN[primo] if primo in _ASIN else 'p=' + primo)):
            return
        negozio = None
    if not negozio:
        xbmcgui.Dialog().ok(base.NOME, 'Su questo dispositivo non trovo la app %s.[CR][CR]Cercala nel negozio delle app, installala e riprova.' % nome)


def apri(indirizzi, pacchetti=(), nome='', extra=''):
    """Apre il primo indirizzo che l'app accetta; se non ne accetta nessuno la apre dalla pagina iniziale."""
    base.registra('Apertura', ' '.join(indirizzi))
    if not base.su_android():
        if not webbrowser.open(indirizzi[0]):
            xbmcgui.Dialog().ok(base.NOME, 'Non riesco ad aprire il sito. L\'indirizzo è:[CR]' + indirizzi[0])
        return
    presenti = installate()
    app = trova(pacchetti, nome, presenti)
    if nome and presenti and not app:
        _nel_negozio(pacchetti, nome, presenti)
        return
    app = app or (pacchetti[0] if pacchetti else '')
    if any(_avvia(app, i, extra) for i in indirizzi) or not app:
        return
    base.registra('Apertura', app + ' non accetta gli indirizzi: la apro dalla pagina iniziale')
    _avvia(app)

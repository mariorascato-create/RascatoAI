"""Apre un film fuori da Kodi: nella sua app su Android e Fire TV, nel sito sul PC.

Su Android niente resta in silenzio: o l'app si apre, o una finestra dice perché e che cosa fare.
"""
import fnmatch
import os
import time
import urllib.parse
import webbrowser

import xbmc
import xbmcgui
import xbmcvfs

from resources.lib import base

# I pacchetti di un'app: prima quello della TV, per ultimo quello del telefono; con * si riconoscono nomi simili.
YOUTUBE = ('com.amazon.firetv.youtube', 'com.google.android.youtube.tv', 'com.google.android.youtube')
# La parte dell'app che riceve gli indirizzi: si nomina solo se Android non la trova da solo.
_CLASSI = {'com.amazon.firetv.youtube': 'dev.cobalt.app.MainActivity'}
_ASIN = {'ag.video_solutions.wedotv': 'B09X1TL7G3'}     # il codice nel negozio di Amazon, quando si conosce
_PLAY = 'com.android.vending'
_APP = 'androidapp://sources/apps/'
_REGISTRO = xbmcvfs.translatePath('special://logpath/kodi.log')
_PRIORITA = '/proc/self/oom_score_adj'     # Android scrive 0 per l'app in primo piano, un numero più alto per le altre
_GRUPPO = '/proc/self/cpuset'              # e mette l'app in primo piano nel gruppo «top-app»
_A_PARTE = '268435456'                     # FLAG_ACTIVITY_NEW_TASK: riaprendo Kodi si ritrova Kodi
APERTA, RIFIUTATA, FERMA = 'aperta', 'rifiutata', 'ferma'
QUI = 'qui'                                # chi guarda preferisce vedere il film dentro Kodi
PAZIENZA = 8                               # secondi concessi a un'app per comparire
SILENZIO = 1.5                             # se non si può sapere chi è davanti, dopo questi secondi senza errori l'app si dà per aperta


# --- quali app ci sono ----------------------------------------------------

def installate(adesso=True):
    """I pacchetti delle app presenti; vuoto sul PC o se Kodi non li sa. adesso=False: l'ultima lettura, senza far aspettare chi guarda."""
    if not base.su_android():
        return set()
    if not adesso:
        return set(base.appunto('app').split())
    try:
        presenti = {nome.strip('/') for nome in xbmcvfs.listdir(_APP)[1]} - {''}
    except (RuntimeError, OSError, IndexError, TypeError) as e:
        base.registra('Apertura', 'elenco delle app non leggibile', e)
        presenti = set()
    base.appunto('app', ' '.join(sorted(presenti)))
    return presenti


def trova(pacchetti, presenti=None):
    """Il pacchetto dell'app installata, oppure una stringa vuota."""
    presenti = installate() if presenti is None else presenti
    return next((p for modello in pacchetti for p in sorted(presenti) if fnmatch.fnmatchcase(p, modello)), '')


def manca(pacchetti, presenti=None):
    """Vero solo se si sa quali app ci sono e questa non c'è."""
    presenti = installate() if presenti is None else presenti
    return bool(presenti) and not trova(pacchetti, presenti)


# --- aprire ---------------------------------------------------------------

def _davanti():
    """Vero se Kodi è in primo piano, falso se davanti c'è un'altra app, None se non si può sapere."""
    esito = None
    try:
        with open(_PRIORITA) as f:
            esito = int(f.read()) <= 0
    except (OSError, ValueError):
        pass
    try:
        with open(_GRUPPO) as f:
            gruppo = f.read().strip().rsplit('/', 1)[-1]
        if gruppo == 'top-app':
            return esito is not False
        if gruppo in ('foreground', 'background', 'system-background', 'restricted'):
            return False
    except OSError:
        pass
    return esito


def _lunghezza_registro():
    try:
        return os.path.getsize(_REGISTRO)
    except OSError:
        return 0


def _rifiutata(app, da):
    """Vero se dopo quel punto il registro di Kodi dice che Android non ha trovato chi apre l'indirizzo."""
    try:
        with open(_REGISTRO, 'rb') as f:
            f.seek(da)
            return ('ExceptionOccurred launching ' + app).encode() in f.read(300000)
    except OSError:
        return False


def _avvia(app, indirizzo='', extra='', classe=''):
    """Chiede ad Android di aprire l'app e guarda com'è andata. Senza app decide Android chi apre l'indirizzo."""
    prima, da, inizio = _davanti(), _lunghezza_registro(), time.time()
    if indirizzo:
        parti = [app, 'android.intent.action.VIEW', '', indirizzo]
        if base.versione_kodi() >= 20:
            parti += [_A_PARTE, extra, '', '', classe]
        xbmc.executebuiltin('StartAndroidActivity(%s)' % ','.join('"%s"' % p.replace('"', '\\"') for p in parti))
    else:
        xbmc.executebuiltin('StartAndroidActivity("%s")' % app)
    controllo, esito = xbmc.Monitor(), FERMA
    while time.time() - inizio < PAZIENZA and not controllo.waitForAbort(0.25):
        if _rifiutata(app, da):
            esito = RIFIUTATA
            break
        if prima and _davanti() is False or not prima and time.time() - inizio > SILENZIO:
            esito = APERTA     # Kodi non è più davanti; oppure non si può sapere, ma nessuno si è lamentato
            break
    base.registra('Apertura', '%s %s: %s' % (app or 'Android', '(%s)' % classe if classe else '', esito))
    return esito


def _senza_modelli(pacchetti):
    return [p for p in pacchetti if '*' not in p]


def negozio(pacchetti, nome, presenti=None):
    """Apre la pagina dell'app nel negozio del dispositivo. Vero se il negozio si è aperto."""
    presenti = installate() if presenti is None else presenti
    fissi, parola = _senza_modelli(pacchetti), urllib.parse.quote(nome)
    # Se chi guarda torna a chiederla, la pagina diretta non è servita: la seconda volta si apre la ricerca.
    gia = base.appunto('negozio ' + nome)
    base.appunto('negozio ' + nome, '' if gia else 'si')
    amazon = 'amzn://apps/android?' + ('s=' + parola if gia else 'asin=' + _ASIN[fissi[0]] if fissi[0] in _ASIN else 'p=' + fissi[0])
    google = 'market://' + ('search?c=apps&q=' + parola if gia else 'details?id=' + fissi[-1])
    for indirizzo in (google, amazon) if _PLAY in presenti else (amazon, google):
        esito = _avvia('', indirizzo)
        if esito == APERTA:
            return True
        if esito == FERMA:
            break
    xbmcgui.Dialog().ok(base.NOME, 'Il negozio delle app non si apre da qui.[CR]Premi il tasto Home, scegli Cerca, scrivi [B]%s[/B] e scarica la app. Poi riapri Kodi.' % nome)
    return False


def aspetta_ritorno(massimo=1800):
    """Aspetta che Kodi torni in primo piano. Se non si può sapere, lo chiede a chi guarda."""
    if _davanti() is None:
        xbmcgui.Dialog().ok(base.NOME, 'Quando hai finito torna qui e premi OK.')
        return
    controllo, fine = xbmc.Monitor(), time.time() + massimo
    while _davanti() is False and time.time() < fine and not controllo.waitForAbort(1):
        pass


def _manca(pacchetti, nome, qui, presenti):
    """L'app non c'è: propone di installarla e, quando si può, di vedere il film dentro Kodi."""
    testo = 'Serve la app %s, che qui manca. È gratuita.[CR][CR]' % nome
    if qui:
        scelta = xbmcgui.Dialog().yesnocustom(base.NOME, testo + 'La installi, o guardi il film qui dentro Kodi?', 'Guarda qui', nolabel='Annulla', yeslabel='Installa', **base.subito_si())
        if scelta == 2:
            return QUI
        voglio = scelta == 1
    else:
        voglio = xbmcgui.Dialog().yesno(base.NOME, testo + 'Apro la sua pagina nel negozio? Dopo averla installata riapri Kodi.', nolabel='Annulla', yeslabel='Installa', **base.subito_si())
    if voglio:
        negozio(pacchetti, nome, presenti)
    return ''


def _non_si_apre(nome, qui):
    """L'app c'è ma non compare: quasi sempre aspetta che la si apra a mano la prima volta."""
    testo = 'La app %s non si è aperta.[CR]Premi il tasto Home, aprila tu una volta e accetta quello che chiede. Poi torna qui e riprova.' % nome
    if not qui:
        xbmcgui.Dialog().ok(base.NOME, testo)
        return ''
    return QUI if xbmcgui.Dialog().yesno(base.NOME, testo, nolabel='Chiudi', yeslabel='Guarda qui') else ''


def apri(indirizzi, pacchetti=(), nome='', extra='', qui=False):
    """Apre il primo indirizzo che l'app accetta; se non ne accetta nessuno la apre dalla pagina iniziale.

    qui: il film si può vedere anche dentro Kodi. Restituisce APERTA, QUI se chi guarda lo preferisce dentro Kodi, oppure niente.
    """
    indirizzi = [i for i in indirizzi if i]
    if not indirizzi and not pacchetti:
        xbmcgui.Dialog().ok(base.NOME, 'Questo film si vede solo dentro Kodi.')
        return ''
    if not base.su_android():
        base.registra('Apertura', ' '.join(indirizzi))
        if webbrowser.open(indirizzi[0]):
            return APERTA
        xbmcgui.Dialog().ok(base.NOME, 'Non riesco ad aprire il sito. L\'indirizzo è:[CR]' + indirizzi[0])
        return ''
    presenti = installate()
    app = trova(pacchetti, presenti)
    base.registra('Apertura', '%s, %s, %d app lette: %s' % (nome or 'sito', app or ('manca' if presenti and pacchetti else 'app non indicata'), len(presenti), ' '.join(indirizzi)))
    if pacchetti and presenti and not app:
        return _manca(pacchetti, nome, qui, presenti)
    if nome:
        base.avvisa('Apro %s...' % nome, durata=2500)
    for pacchetto in [app] if app else _senza_modelli(pacchetti) or ['']:
        for indirizzo in indirizzi:
            for classe in ('', _CLASSI.get(pacchetto, '')) if pacchetto in _CLASSI and base.versione_kodi() >= 20 else ('',):
                esito = _avvia(pacchetto, indirizzo, extra, classe)
                if esito == APERTA:
                    return APERTA
                if esito == FERMA:
                    return _non_si_apre(nome, qui) if nome else ''
    if app:  # c'è, ma non vuole l'indirizzo del film
        if _avvia(app) == APERTA:
            return APERTA
        return _non_si_apre(nome, qui)
    if pacchetti:
        return _manca(pacchetti, nome, qui, presenti)
    xbmcgui.Dialog().ok(base.NOME, 'Su questo dispositivo nessuna app apre la pagina di questo film.')
    return ''


def apri_app(pacchetto):
    """Apre un'app dalla sua pagina iniziale."""
    return _avvia(pacchetto) == APERTA

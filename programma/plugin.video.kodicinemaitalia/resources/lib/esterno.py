"""Apre un film fuori da Kodi: nella sua app su Android e Fire TV, nel sito sul PC.

Su Android niente resta in silenzio: o l'app si apre, o una finestra dice perché e che cosa fare.
"""
import fnmatch
import os
import re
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
_CLASSI = {'com.amazon.firetv.youtube': 'dev.cobalt.app.MainActivity', 'tv.wuaki.apptv': 'tv.wuaki.apptv.activity.TVLaunchActivity',
           'it.rainet.androidtv': 'it.rainet.androidtv.ui.MainLeanbackActivity'}
_ASIN = {'ag.video_solutions.wedotv': 'B09X1TL7G3'}     # il codice nel negozio di Amazon, quando si conosce
_PLAY = 'com.android.vending'
_APP = 'androidapp://sources/apps/'
_REGISTRO = xbmcvfs.translatePath('special://logpath/kodi.log')
_PRIORITA = '/proc/self/oom_score_adj'     # Android scrive 0 per l'app in primo piano, un numero più alto per le altre
_GRUPPO = '/proc/self/cpuset'              # e mette l'app in primo piano nel gruppo «top-app»
_A_PARTE = '268435456'                     # FLAG_ACTIVITY_NEW_TASK: riaprendo Kodi si ritrova Kodi
_DA_CAPO = '268468224'                     # anche CLEAR_TASK: un'app già aperta riparte e legge l'indirizzo del film
_IMPARATE = base.percorso('app.json')      # i nomi veri delle app, imparati da ciò che si installa
_DI_SISTEMA = ('com.amazon.', 'com.android.', 'android', 'org.xbmc.', 'com.google.')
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
    return next((p for modello in pacchetti for p in sorted(presenti) if fnmatch.fnmatchcase(p, modello)), '') or _imparata(pacchetti, presenti)


def _imparata(pacchetti, presenti):
    """La stessa app può avere un altro nome sulla Fire Stick: se dopo il negozio ne è comparsa una sola nuova, è lei."""
    if not presenti or not pacchetti or not os.path.exists(_IMPARATE):
        return ''
    sapute, chi = base.leggi(_IMPARATE, {}), pacchetti[0]
    gia = (sapute.get('nomi') or {}).get(chi)
    if gia:
        return gia if gia in presenti else ''
    prima = (sapute.get('prima') or {}).get(chi)
    nuove = [p for p in presenti if p not in prima and not p.startswith(_DI_SISTEMA)] if prima else []
    if len(nuove) != 1:
        return ''
    sapute.setdefault('nomi', {})[chi] = nuove[0]
    base.salva(_IMPARATE, sapute)
    base.registra('Apertura', 'la app %s qui si chiama %s' % (chi, nuove[0]))
    return nuove[0]


def _ricorda(pacchetti, presenti):
    """Prima di andare al negozio annota le app che ci sono: al ritorno si riconosce quella nuova."""
    if presenti:
        sapute = base.leggi(_IMPARATE, {})
        sapute.setdefault('prima', {}).setdefault(pacchetti[0], sorted(presenti))
        base.salva(_IMPARATE, sapute)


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
            parti += [_A_PARTE if app in YOUTUBE else _DA_CAPO, extra, '', '', classe]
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


def rifiuto_di_youtube(da):
    """Il componente YouTube ha già detto di no? «paese» se il video è bloccato in Italia, «altro» se non va per altri motivi, niente se ci sta ancora provando."""
    try:
        with open(_REGISTRO, 'rb') as f:
            f.seek(max(0, _lunghezza_registro() - 120000))
            testo = f.read().decode('utf-8', 'replace')
    except OSError:
        return ''
    inizio, righe = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(float(da))), testo.splitlines()
    posto = next((n for n, r in enumerate(righe) if re.match(r'\d{4}-\d\d-\d\d \d\d:\d\d:\d\d', r) and r[:19] >= inizio), len(righe))
    dopo = '\n'.join(righe[posto:])     # il motivo sta nelle righe sotto, senza la data
    if not re.search(r'error\s*<[^>]*>:?\s*\[plugin\.video\.youtube\]\s*yt_play', dopo, re.I):
        return ''
    return 'paese' if re.search(r'in your country|nel tuo paese', dopo, re.I) else 'altro'


def errori_di_kodi(da):
    """Che cosa ha scritto Kodi nel suo registro da quel momento: serve a sapere perché un film non parte."""
    try:
        with open(_REGISTRO, 'rb') as f:
            f.seek(max(0, _lunghezza_registro() - 200000))
            righe = f.read().decode('utf-8', 'replace').splitlines()
    except OSError:
        return ''
    inizio, trovate = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(float(da) - 1)), []
    for riga in righe:
        m = re.match(r'(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)\S*\s+T:\d+\s+(?:error|warning|fatal)\s*<[^>]*>:?\s*(.*)', riga, re.I)
        if m and m.group(1) >= inizio and re.search(r'curl|inputstream|videoplayer|player|demux|codec|drm|licen|http', m.group(2), re.I):
            trovate.append(re.sub(r'(https?://[^/\s\]]+)[^\s\]]*', r'\1/...', m.group(2)).replace('AddOnLog: ', ''))
    return ' / '.join(dict.fromkeys(trovate[:6]))[:500]


def _senza_modelli(pacchetti):
    return [p for p in pacchetti if '*' not in p]


def negozio(pacchetti, nome, presenti=None):
    """Apre la pagina dell'app nel negozio del dispositivo. Vero se il negozio si è aperto."""
    presenti = installate() if presenti is None else presenti
    fissi, parola = _senza_modelli(pacchetti), urllib.parse.quote(nome)
    _ricorda(pacchetti, presenti)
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
            classi = ('', _CLASSI[pacchetto]) if pacchetto in _CLASSI and base.versione_kodi() >= 20 else ('',)
            for classe in classi if indirizzo.startswith('http') else classi[::-1]:     # un indirizzo tutto suo va dato alla parte giusta dell'app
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

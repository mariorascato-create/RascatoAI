"""Il servizio che lavora mentre Kodi è aperto: scarica l'elenco dei film, aggiorna il programma, avvisa."""
import time

import xbmc
import xbmcgui

from resources.lib import base

RESPIRO = 60              # secondi tra un controllo e l'altro
AVVIO_FILM = 45           # secondi lasciati liberi a un film appena scelto
NESSUNA_FINESTRA = 9999   # ciò che risponde Kodi quando non c'è nessuna finestra di dialogo
BLOCCO = 25               # secondi fermi prima di dire che un film di YouTube è bloccato
PARTENZA = 15             # secondi concessi a un film o a un canale per partire


def _errore_di_kodi():
    """Vero se Kodi mostra il suo «Riproduzione non riuscita». Kodi non avvisa in altro modo: si riconosce la finestra."""
    return xbmc.getCondVisibility('Window.IsActive(okdialog)') and xbmc.getInfoLabel('Control.GetLabel(1)') != base.NOME


class Sorvegliante(xbmc.Monitor):

    def __init__(self):
        super().__init__()
        self.lettore = xbmc.Player()
        self.punto, self.fermo_da = None, 0

    def occupato(self):
        """Non si lavora mentre si guarda un film o se ne sta aprendo uno: la connessione serve a quello."""
        if self.abortRequested() or self.lettore.isPlaying():
            return True
        avvio = base.appunto('avvio')
        return bool(avvio) and 0 <= time.time() - int(avvio) < AVVIO_FILM

    def _youtube_bloccato(self):
        """Il codice del film di YouTube in visione qui dentro se è fermo da troppo tempo, altrimenti niente."""
        ident = base.appunto('in_visione')
        try:
            if not ident.startswith('yt:') or not self.lettore.isPlayingVideo() or xbmc.getCondVisibility('Player.Paused'):
                self.punto = None
                return ''
            punto = self.lettore.getTime()
        except RuntimeError:  # il film è finito proprio adesso
            self.punto = None
            return ''
        if self.punto is None or abs(punto - self.punto) > 0.3:
            self.punto, self.fermo_da = punto, time.time()
            return ''
        return ident if time.time() - self.fermo_da >= BLOCCO else ''

    def guarda_blocchi(self):
        """Se YouTube smette di mandare il film dentro Kodi, propone di aprirlo fuori."""
        ident = self._youtube_bloccato()
        if not ident:
            return
        base.registra('YouTube', '%s si è bloccato a %d secondi' % (ident, self.punto))
        self.punto = None
        base.appunto('in_visione', '')  # una sola domanda per film
        from resources.lib import riproduci
        riproduci.proponi_app(ident, 'YouTube ha smesso di mandare il film dentro Kodi.')

    def guarda_partenze(self):
        """Se un film o un canale chiesto qui dentro non parte, dice perché e propone un'altra strada."""
        ident, quando = base.appunto('in_visione'), base.appunto('partenza')
        if not quando:
            return
        from resources.lib import esterno
        quando = float(quando)
        guasto, passati = _errore_di_kodi(), time.time() - quando
        rifiutato = not guasto and passati > 1 and ident.startswith(('yt:', 'tv:m')) and bool(esterno.rifiuto_di_youtube(quando))
        if not guasto and not rifiutato:
            try:
                if self.lettore.isPlayingVideo() and self.lettore.getTime() > 0:
                    base.appunto('partenza', '')  # è partito
                    return
            except RuntimeError:
                pass
            aspetta = self.lettore.isPlaying() or xbmc.getCondVisibility('Window.IsActive(busydialog) | Window.IsActive(busydialognocancel)')
            if passati < PARTENZA or aspetta and passati < 4 * PARTENZA:
                return
            if aspetta or xbmc.getGlobalIdleTime() < passati - 2:  # sta ancora caricando, oppure chi guarda ha premuto un tasto: avrà cambiato idea
                base.appunto('partenza', '')
                return
        base.appunto('partenza', '')
        base.appunto('in_visione', '')
        from resources.lib import riproduci
        riproduci.non_parte(ident, quando, guasto)


def _finestra_aperta():
    """Vero se sopra alla pagina c'è una finestra di dialogo: chi guarda sta rispondendo a qualcosa."""
    return xbmcgui.getCurrentWindowDialogId() != NESSUNA_FINESTRA


def _versione_nuova(guardia, primo_giro=False):
    """Vero se il programma è stato aggiornato, da solo o a mano."""
    from resources.lib import versione
    if base.appunto('riparti'):
        base.appunto('riparti', '')
        return True
    aperto = base.appunto('appena aperto')
    base.appunto('appena aperto', '')
    try:
        if guardia.occupato():
            return False
        if base.appunto('cinema'):
            # I file non si cambiano sotto a chi sta scegliendo un film, a meno che non abbia appena aperto il programma:
            # in quel caso si aggiorna subito, e la pagina si riapre da sola con la versione nuova.
            return bool(aperto) and versione.da_controllare(True) and versione.da_solo(lambda: guardia.occupato() or _finestra_aperta())
        return versione.da_controllare(primo_giro) and versione.da_solo(guardia.occupato)
    except Exception as e:  # un aggiornamento andato male non deve fermare il resto
        base.registra('Versione', 'aggiornamento non riuscito', e)
        return False


def _annuncia(nuovi):
    if not nuovi or not base.opzione('avvisi'):
        return
    testo = nuovi[0] if len(nuovi) == 1 else ', '.join(nuovi[:2]) + (' e altri' if len(nuovi) > 2 else '')
    base.avvisa(testo, 'Un film nuovo' if len(nuovi) == 1 else 'Film nuovi')


def _riapri_se_vecchia(guardia):
    """Dopo un aggiornamento la pagina già aperta usa ancora i comandi vecchi: la chiude e la riapre con quelli nuovi."""
    from resources.lib import menu
    libera = 0
    while menu.cinema_vecchia():
        # Si aspetta che chi guarda abbia chiuso le finestre di dialogo e non stia vedendo nulla.
        # Due volte di fila, perché dopo un aggiornamento chiesto a mano la pagina si sta già chiudendo da sola.
        libera = 0 if guardia.lettore.isPlaying() or _finestra_aperta() else libera + 1
        if libera < 3:
            if guardia.waitForAbort(0.8):
                return
            guardia.guarda_blocchi()
            guardia.guarda_partenze()
            continue
        base.registra('Versione', 'la pagina aperta era di una versione precedente: la riapro')
        base.avvisa('Riapro il programma con la versione %s.' % base.VERSIONE, durata=4000)
        if menu.chiudi_vecchia():
            xbmc.executebuiltin('RunPlugin(plugin://%s/?azione=cinema)' % base.ID)
        return


def avvia():
    """Lavora finché Kodi è aperto. Restituisce vero se deve ripartire con il codice nuovo."""
    from resources.lib import menu
    menu.prima_volta()
    guardia = Sorvegliante()
    _riapri_se_vecchia(guardia)
    attesa, primo_giro = 10, True
    while True:
        fine = time.time() + attesa
        while time.time() < fine:
            if guardia.waitForAbort(0.5 if base.appunto('partenza') else 2):
                return False
            guardia.guarda_blocchi()
            guardia.guarda_partenze()
            if base.appunto('riparti') or base.appunto('appena aperto'):
                break
        appena_aperto, attesa = base.appunto('appena aperto'), RESPIRO
        if _versione_nuova(guardia, primo_giro):
            return True
        primo_giro = False
        if appena_aperto:
            attesa = 20  # mentre la pagina si apre la Fire Stick ha già il suo da fare: il resto può aspettare
            continue
        if guardia.occupato():
            continue
        from resources.lib import aggiorna, catalogo, elenco
        try:
            if elenco.da_controllare():
                nuovi = elenco.aggiorna()
                if nuovi is not None:
                    catalogo.dimentica()
                    catalogo.riammetti()
                    catalogo.dimentica()  # il servizio non tiene in memoria migliaia di schede
                    _annuncia(nuovi)
            if not guardia.occupato():
                aggiorna.giro(guardia.occupato, elenco.fermo())
        except elenco.ErroreElenco:
            pass  # già annotato nel registro: si riprova più tardi
        except Exception as e:  # il servizio non deve mai morire: annota e riprova
            base.registra('Servizio', 'giro interrotto', e)
            attesa = 300

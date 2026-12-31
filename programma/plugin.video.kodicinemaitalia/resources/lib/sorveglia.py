"""Il servizio che lavora mentre Kodi è aperto: scarica l'elenco dei film, aggiorna il programma, avvisa."""
import time

import xbmc
import xbmcgui

from resources.lib import base

RESPIRO = 60              # secondi tra un controllo e l'altro
AVVIO_FILM = 45           # secondi lasciati liberi a un film appena scelto
BLOCCO = 25               # secondi fermi prima di dire che un film di YouTube è bloccato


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
        if xbmcgui.Dialog().yesno(base.NOME, 'YouTube ha smesso di mandare il film.[CR][CR]Lo apro %s?' % (
                'nella app YouTube' if base.su_android() else 'nel sito di YouTube'), nolabel='Aspetto', yeslabel='Apri', autoclose=60000):
            xbmc.executebuiltin('PlayerControl(Stop)')
            from resources.lib import riproduci
            riproduci.apri_fuori(ident)


def _versione_nuova(guardia):
    """Vero se il programma è stato aggiornato, da solo o a mano."""
    from resources.lib import versione
    if base.appunto('riparti'):
        base.appunto('riparti', '')
        return True
    try:
        # Con la grafica cinema aperta si aspetta: i file non si cambiano sotto a chi sta scegliendo un film.
        return not guardia.occupato() and not base.appunto('cinema') and versione.da_controllare() and versione.da_solo()
    except Exception as e:  # un aggiornamento andato male non deve fermare il resto
        base.registra('Versione', 'aggiornamento non riuscito', e)
        return False


def _annuncia(nuovi):
    if not nuovi or not base.opzione('avvisi'):
        return
    testo = nuovi[0] if len(nuovi) == 1 else ', '.join(nuovi[:2]) + (' e altri' if len(nuovi) > 2 else '')
    base.avvisa(testo, 'Un film nuovo' if len(nuovi) == 1 else 'Film nuovi')


def avvia():
    """Lavora finché Kodi è aperto. Restituisce vero se deve ripartire con il codice nuovo."""
    from resources.lib import menu
    menu.prima_volta()
    guardia = Sorvegliante()
    attesa = 10
    while True:
        fine = time.time() + attesa
        while time.time() < fine:
            if guardia.waitForAbort(2):
                return False
            guardia.guarda_blocchi()
            if base.appunto('riparti'):
                break
        attesa = RESPIRO
        if _versione_nuova(guardia):
            return True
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

"""La grafica cinema: la prima pagina con le file di film, la griglia con i filtri e la scheda di ogni film.

I disegni sono in resources/skins/Default; qui si decide che cosa mostrare e che cosa succede quando si preme.
"""
import json
import os
import threading
import time

import xbmc
import xbmcgui

from resources.lib import base, catalogo, elenco, esterno, generi, immagini, menu, misure, voci
from resources.lib.fonti import piattaforme, tv

FIGURE = os.path.join(base.RADICE, 'resources', 'skins', 'Default', 'media')
FIANCO, FILTRI, GRIGLIA, SIMILI, PRIMA_FILA, APPOGGIO = 50, 60, 500, 400, 1000, 9000
QUANTE_FILE = 25     # le liste pronte in rascato-casa.xml
GUARDA, PREFERITO, COPIA, NASCONDI, TRAMA = 301, 302, 303, 304, 305
INDIETRO, INFO, MENU, PLAY = (9, 10, 92, 216), 11, 117, (79, 229)
PEZZO = 60                 # quante schede si aggiungono alla volta in una griglia
FERMO = 0.28               # secondi di sosta su un film prima di cambiare lo sfondo


def figura(nome):
    return os.path.join(FIGURE, nome)


def _dati(scheda, quanti_generi=3):
    """«1999 · 1 h 52 min · Commedia, Romantico»"""
    parti = [str(scheda['a'])] if scheda.get('a') else []
    if scheda.get('d'):
        parti.append(voci.durata(scheda['d']))
    nomi = [generi.NOMI[g] for g in scheda.get('g') or [] if g in generi.NOMI]
    if nomi:
        parti.append(', '.join(nomi[:quanti_generi]))
    if scheda.get('ln') not in (None, '', 'italiano', 'muto'):
        parti.append('In ' + scheda['ln'])
    return '  ·  '.join(parti)


def _fonte(ident, scheda):
    testo = catalogo.nome_fonte(ident, scheda).upper()
    if scheda.get('s'):
        testo += '  ·  SOTTOTITOLI IN ITALIANO'
    return testo


def _voce(ident, scheda, dove=True):
    """Una scheda per le file e le griglie. dove: scrive anche in quale app si vede."""
    voce = xbmcgui.ListItem(scheda.get('t') or 'Senza titolo', offscreen=True)
    carta = immagini.carta(ident, scheda)
    if not carta and catalogo.tipo(ident) in catalogo.ABBONAMENTI:     # senza figura il titolo si scrive sulla tessera
        carta, righe = figura('tv_%s.jpg' % catalogo.ABBONAMENTI[catalogo.tipo(ident)]), misure.righe(misure.accorcia(scheda.get('t') or '', 30, 270, 2, True), 30, 270, True)
        voce.setProperty('genere2' if len(righe) > 1 else 'genere', '[CR]'.join(righe[:2]))
        voce.setLabel('  ·  '.join(x for x in (catalogo.FONTI[catalogo.tipo(ident)] if dove else '', _dati(scheda, 2)) if x))
        dove = False
    voce.setArt({'thumb': carta})
    voce.setProperty('id', ident)
    if dove and not catalogo.dentro_kodi(ident):
        voce.setProperty('dove', catalogo.FONTI[catalogo.tipo(ident)])
    if catalogo.nuovo(scheda):
        voce.setProperty('nuovo', '1')
    return voce


def _veste_canale(voce, canale):
    """Scrive sulla tessera che cosa va in onda adesso, se si sa."""
    programma = tv.adesso(canale)
    voce.setLabel(programma.get('t') or canale.get('d') or ('In diretta' if canale['g'] not in tv.VICINE else tv.NOMI[canale['g']]))
    voce.setArt({'thumb': programma.get('img') or canale.get('f') or figura('tv_%s.jpg' % canale['g'])})


def _voce_canale(canale):
    """La tessera di un canale TV."""
    voce = xbmcgui.ListItem('', offscreen=True)
    voce.setProperty('id', 'tv:' + canale['i'])
    voce.setProperty('canale', canale['n'])
    voce.setProperty('numero', str(canale.get('c') or ''))
    _veste_canale(voce, canale)
    return voce


def _ora(quando):
    return time.strftime('%H:%M', time.localtime(quando))


def _voce_sera(ident, f, subito):
    """La tessera di un film di stasera: la rete, l'ora e il titolo. subito: si può vedere quando si vuole."""
    canale = tv.trova(f['c'])
    voce = xbmcgui.ListItem(f['t'] if subito else '%s  %s' % (_ora(f['da']), f['t']), offscreen=True)
    voce.setProperty('id', ident)
    voce.setProperty('canale', 'Quando vuoi' if subito else canale['n'])
    voce.setProperty('numero', '' if subito else str(canale.get('c') or ''))
    voce.setArt({'thumb': tv.figura_rai(f.get('img', '')) or figura('tv_%s.jpg' % canale['g'])})
    return voce


def _voce_piattaforma(sigla, quanti):
    """La tessera di una piattaforma: apre la pagina con i suoi film."""
    voce = xbmcgui.ListItem('%s film' % base.numero(quanti) if quanti else 'Apri', offscreen=True)
    voce.setProperty('canale', catalogo.FONTI[sigla])
    voce.setProperty('pagina', 'fonte:' + sigla)
    voce.setArt({'thumb': figura('tv_%s.jpg' % catalogo.ABBONAMENTI.get(sigla, 'mediaset'))})
    return voce


def guarda_canale(ident):
    xbmc.executebuiltin('PlayMedia("%s")' % voci.indirizzo(azione='canale', id=ident[3:]))


def _voce_pagina(testo, chiave, sotto=''):
    voce = xbmcgui.ListItem(sotto, offscreen=True)
    voce.setProperty('tutti', testo)
    voce.setProperty('pagina', chiave)
    return voce


class Pagina(xbmcgui.WindowXML):
    """Ciò che le tre pagine hanno in comune: il fianco, lo sfondo che segue il film scelto, le proprietà."""
    FILE = ''
    QUI = ''
    TITOLO, RIGHE = 850, (780, 4)     # spazio per il titolo; larghezza e righe della trama

    def __new__(cls, *args, **kwargs):
        return super().__new__(cls, cls.FILE, base.RADICE, 'Default', '1080i')

    def __init__(self, *args, **kwargs):
        super().__init__()
        self.film, self.viva, self.attiva, self.occhio, self.esci = {}, False, False, None, False
        self.raccontato, self.avviata = None, False
        self.sera = {}                          # i film in onda stasera, nella prima pagina
        self.canali, self.tessere = {}, {}      # i canali TV in pagina e le loro tessere, da aggiornare con ciò che va in onda

    # --- vita della pagina ---

    def apri(self):
        self.viva = True
        self.doModal()
        self.viva = False
        if self.occhio:
            self.occhio.join(2)
        return self.esci

    def onInit(self):
        self.attiva = True
        base.appunto('finestra', xbmcgui.getCurrentWindowId())  # serve a ritrovarla se si esce con il tasto Home di Kodi
        if not self.avviata:
            self.avviata = True
            self._fianco()
            self.prepara()
            self.occhio = threading.Thread(target=self._guarda)
            self.occhio.start()
        else:
            self.ritorno()

    def prepara(self):
        """La prima volta: riempie la pagina."""

    def ritorno(self):
        """Si torna qui da un'altra pagina o da un film."""

    def _fianco(self):
        lista = self.getControl(FIANCO)
        if lista.size():
            return
        righe = []
        for nome, disegno, chiave in (('Cerca', 'i_cerca.png', 'cerca'), ('Inizio', 'i_casa.png', 'casa'), ('TV', 'i_tv.png', 'tv'), ('Generi', 'i_generi.png', 'generi'),
                                      ('Preferiti', 'i_preferiti.png', 'preferiti'), ('Visti', 'i_visti.png', 'visti'), ('Impostazioni', 'i_impostazioni.png', 'impostazioni')):
            voce = xbmcgui.ListItem(nome, offscreen=True)
            voce.setArt({'icon': figura(disegno)})
            voce.setProperty('pagina', chiave)
            if chiave == self.QUI:
                voce.setProperty('qui', '1')
            righe.append(voce)
        lista.addItems(righe)
        lista.selectItem(next((i for i, v in enumerate(righe) if v.getProperty('qui')), 1))

    # --- il film su cui ci si ferma ---

    def scelto(self):
        """L'identificativo del film con il fuoco, oppure una stringa vuota."""
        return ''

    def _guarda(self):
        """Segue il fuoco: i testi cambiano subito, lo sfondo solo quando ci si ferma."""
        controllo, ultimo, da, dipinto, battito = xbmc.Monitor(), None, 0, None, 0
        while self.viva and not controllo.abortRequested():
            adesso = time.time()
            if adesso - battito > 2:
                battito = adesso
                base.appunto('cinema', int(adesso))
            if self.attiva:
                try:
                    ident = self.scelto()
                except RuntimeError:  # nessun comando ha il fuoco in questo istante
                    ident = ''
                if ident and ident != ultimo:
                    ultimo, da = ident, adesso
                    self.racconta(ident)
                if ultimo and ultimo != dipinto and adesso - da >= FERMO:
                    dipinto = ultimo
                    canale = self.canali.get(ultimo)
                    self.setProperty('sfondo', tv.adesso(canale).get('img', '') if canale else tv.figura_rai(self.sera[ultimo].get('img', '')) if ultimo in self.sera else
                                     immagini.sfondo(ultimo, self.film.get(ultimo) or {}))
                self.battito()
            if controllo.waitForAbort(0.1):
                break

    def battito(self):
        """Un lavoro leggero da fare di continuo."""

    # --- i canali TV ---

    def tessera(self, canale):
        ident, voce = 'tv:' + canale['i'], _voce_canale(canale)
        self.canali[ident] = canale
        self.tessere.setdefault(ident, []).append(voce)
        return voce

    def segui_onda(self):
        """Ogni pochi minuti chiede che cosa va in onda e aggiorna le tessere, senza fermare la pagina."""
        def lavora():
            controllo = xbmc.Monitor()
            while self.viva and not controllo.abortRequested():
                if self.attiva and not xbmc.Player().isPlaying():
                    tv.aggiorna_onda(list(self.canali.values()), self._onda_arrivata, lambda: self.viva)
                    self._onda_arrivata(None)
                for _ in range(60):
                    if not self.viva or controllo.waitForAbort(1):
                        return
        threading.Thread(target=lavora).start()

    def _onda_arrivata(self, sigle):
        for ident, canale in list(self.canali.items()):
            if canale.get('o') and (sigle is None or canale['o'] in sigle):
                for voce in self.tessere.get(ident, ()):
                    _veste_canale(voce, canale)
                if ident == self.raccontato:
                    self.racconta(ident)
                    self.setProperty('sfondo', tv.adesso(canale).get('img', ''))

    def _racconta_canale(self, canale):
        programma = tv.adesso(canale)
        ore = lambda quando: time.strftime('%H:%M', time.localtime(quando))
        breve = misure.accorcia(programma.get('d') or '', 25, *self.RIGHE)
        titolo = misure.accorcia(programma.get('t') or canale['n'], 52, self.TITOLO, 2, True)
        self.setProperty('due', '1' if len(misure.righe(titolo, 52, self.TITOLO, True)) > 1 else '')
        self.setProperty('fonte', 'IN DIRETTA  ·  ' + (canale['n'] if programma.get('t') else tv.NOMI[canale['g']]).upper())
        self.setProperty('titolo', titolo)
        self.setProperty('dati', 'Dalle %s alle %s' % (ore(programma['da']), ore(programma['a'])) if programma.get('da') else 'Canale %d' % canale['c'] if canale.get('c') else canale.get('d') or tv.NOMI[canale['g']])
        self.setProperty('trama', breve)
        self.setProperty('cast', '')

    def _racconta_sera(self, f):
        titolo = misure.accorcia(f['t'], 52, self.TITOLO, 2, True)
        self.setProperty('due', '1' if len(misure.righe(titolo, 52, self.TITOLO, True)) > 1 else '')
        copia, rete = f.get('k') if f.get('k') in self.film else '', tv.trova(f['c'])['n']
        self.setProperty('fonte', 'QUANDO VUOI  ·  ' + catalogo.FONTI[catalogo.tipo(copia)].upper() if copia else '%s  ·  %s' % ('IN ONDA ADESSO' if f['da'] <= time.time() else 'STASERA IN TV', rete.upper()))
        self.setProperty('titolo', titolo)
        self.setProperty('dati', ('Gratis e dall\'inizio, all\'ora che vuoi tu' if copia else 'Dalle %s alle %s' % (_ora(f['da']), _ora(f['al']))) + ('  ·  %d' % f['a'] if f.get('a') else ''))
        self.setProperty('trama', misure.accorcia(f.get('tr') or '', 25, *self.RIGHE))
        self.setProperty('cast', 'Va anche in TV alle %s su %s.' % (_ora(f['da']), rete) if copia and f['da'] > time.time() else '')

    def _apri_sera(self, f):
        """Se il film è anche in elenco si apre la sua scheda: si vede quando si vuole. Altrimenti parte il canale, o si dice quando comincia."""
        if f.get('k') in self.film:
            self.apri_film(f['k'])
        elif f['da'] - 120 <= time.time() or xbmcgui.Dialog().yesno(
                base.NOME, '«%s» comincia alle %s su %s.[CR][CR]Apro il canale adesso?' % (f['t'], _ora(f['da']), tv.trova(f['c'])['n']), nolabel='No', yeslabel='Apri'):
            guarda_canale('tv:' + f['c'])

    def racconta(self, ident):
        self.raccontato = ident
        if ident in self.canali:
            self._racconta_canale(self.canali[ident])
            return
        if ident in self.sera:
            self._racconta_sera(self.sera[ident])
            return
        scheda = self.film.get(ident) or {}
        titolo, intera = misure.accorcia(scheda.get('t') or '', 52, self.TITOLO, 2, True), scheda.get('tr') or ''
        breve = misure.accorcia(intera, 25, *self.RIGHE)
        self.setProperty('due', '1' if len(misure.righe(titolo, 52, self.TITOLO, True)) > 1 else '')
        self.setProperty('fonte', _fonte(ident, scheda))
        self.setProperty('titolo', titolo)
        self.setProperty('dati', _dati(scheda))
        self.setProperty('trama', breve)
        self.setProperty('lunga', '1' if breve.endswith('…') and len(breve) < len(intera) else '')
        self.setProperty('cast', 'Con ' + scheda['c'] if scheda.get('c') else '')

    # --- andare altrove ---

    def _altra(self, pagina):
        """Apre un'altra pagina sopra questa; al ritorno questa riprende."""
        self.attiva = False
        esci = pagina.apri()
        self.attiva = True
        if esci:
            self.esci = esci
            self.chiudi()

    def chiudi(self):
        self.viva = False
        self.close()

    def apri_film(self, ident):
        if ident.startswith('tv:'):
            guarda_canale(ident)
        elif ident in self.sera:
            self._apri_sera(self.sera[ident])
        elif ident:
            self._altra(Film(ident=ident, film=self.film))

    def apri_pagina(self, chiave):
        if chiave == 'cerca':
            testo = menu.chiedi_ricerca()
            if testo:
                self._altra(Griglia(chiave='cerca:' + testo, film=self.film))
        elif chiave == 'casa':
            self.verso_casa()
        elif chiave == 'tv':
            self._altra(Tv(film=self.film))
        elif chiave == 'impostazioni':
            cambiato = menu.impostazioni()
            if base.appunto('riapri'):     # il programma si è aggiornato: tutte le pagine si chiudono e si riaprono con quello nuovo
                self.esci = 'riapri'
                self.chiudi()
            elif cambiato:
                catalogo.dimentica()
                self.rileggi()
        elif chiave:
            self._altra(Griglia(chiave=chiave, film=self.film))

    def verso_casa(self):
        self.esci = 'casa'
        self.chiudi()

    def rileggi(self):
        """Dopo un cambiamento delle impostazioni o dell'elenco."""

    def menu_rapido(self, ident):
        """Tenendo premuto OK, o con il tasto menu."""
        if not ident:
            return
        if ident in self.canali:
            self._menu_canale(ident)
            return
        if ident in self.sera:
            self._apri_sera(self.sera[ident])
            return
        scheda, nei_preferiti = self.film.get(ident) or {}, ident in catalogo.preferiti()
        scelta = xbmcgui.Dialog().contextmenu(['Guarda', 'Togli dai preferiti' if nei_preferiti else 'Aggiungi ai preferiti', 'Apri fuori da Kodi', 'Nascondi questo film'])
        if scelta == 0:
            avvia_film(ident, self.film)
        elif scelta == 1:
            if nei_preferiti:
                catalogo.scorda_preferito(ident)
            else:
                catalogo.segna_preferito(ident, scheda)
            base.avvisa(('Tolto dai preferiti: ' if nei_preferiti else 'Aggiunto ai preferiti: ') + (scheda.get('t') or ''), durata=2500)
        elif scelta == 2:
            from resources.lib import riproduci
            _una_alla_volta(riproduci.apri_fuori, ident, scheda)
        elif scelta == 3:
            catalogo.togli(ident, 'mano')
            base.avvisa('Nascosto: ' + (scheda.get('t') or ''), durata=2500)
            self.nascosto(ident)

    def _menu_canale(self, ident):
        canale, scelto = self.canali[ident], ident[3:] in tv.miei()
        scelta = xbmcgui.Dialog().contextmenu(['Guarda', 'Togli dai miei canali' if scelto else 'Aggiungi ai miei canali'])
        if scelta == 0:
            guarda_canale(ident)
        elif scelta == 1:
            tv.segna(ident[3:], not scelto)
            base.avvisa(('Tolto dai tuoi canali: ' if scelto else 'Aggiunto ai tuoi canali: ') + canale['n'], durata=2500)

    def nascosto(self, ident):
        self.film.pop(ident, None)

    def onAction(self, azione):
        codice = azione.getId()
        if codice in INDIETRO:
            self.indietro()
        elif codice in (MENU, INFO) or codice in PLAY and not xbmc.Player().isPlaying():
            try:
                ident = self.scelto()
            except RuntimeError:
                ident = ''
            if codice in PLAY and ident:  # il tasto Play del telecomando salta la scheda
                guarda_canale(ident) if ident in self.canali else self.apri_film(ident) if ident in self.sera else avvia_film(ident, self.film)
            elif codice not in PLAY:
                self.menu_rapido(ident)

    def indietro(self):
        self.chiudi()


_apertura = threading.Lock()


def _una_alla_volta(lavoro, *dati):
    """Apre un'altra app senza fermare la pagina. Se si preme più volte vale la prima."""
    def fai():
        if _apertura.acquire(False):
            try:
                lavoro(*dati)
            except Exception as e:  # chi ha premuto deve sapere che cosa è successo
                base.registra('Apertura', 'non riuscita', e)
                xbmcgui.Dialog().ok(base.NOME, 'Il film non si apre.[CR][CR]%s: %s' % (type(e).__name__, e))
            finally:
                _apertura.release()
    threading.Thread(target=fai).start()


def avvia_film(ident, film):
    """Passa a chi riproduce la scheda e le altre copie: così non deve rileggere tutto l'elenco."""
    from resources.lib import riproduci
    scheda = film.get(ident)
    if scheda:
        copie = [i for i in catalogo.altre_copie(film, ident, scheda) if i != ident][:4]
        scelti = {ident: dict(scheda, alt=copie)}
        scelti.update((i, film[i]) for i in copie if i in film)
        base.appunto('scelto', json.dumps(scelti))
    if riproduci.in_app(ident):  # non è Kodi a riprodurlo: se glielo si chiede dice che la riproduzione non è riuscita
        _una_alla_volta(riproduci.guarda, -1, ident)
    else:
        xbmc.executebuiltin('PlayMedia("%s")' % voci.indirizzo(azione='guarda', id=ident))


class Casa(Pagina):
    """La prima pagina."""
    FILE = 'rascato-casa.xml'
    QUI = 'casa'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.file, self.fila, self.segue = [], 0, False

    def prepara(self):
        self.setProperty('attesa', 'Preparo i film')
        threading.Thread(target=self._riempi).start()

    def _riempi(self):
        try:
            self._scarica_se_serve()
            self.film = catalogo.carica()
            self.film.aggiungi(catalogo.i_preferiti())
            self.file = self._le_file()
            for posto, (nome, elenco_film, chiave, quanti) in enumerate(self.file):
                if not self.viva:
                    return
                self._fila(posto, nome, elenco_film, chiave, quanti)
                if posto == 1:
                    self._mostra()
            for posto in range(len(self.file), QUANTE_FILE):
                self.setProperty('fila%d' % posto, '')
                self.getControl(PRIMA_FILA + posto).reset()
            if len(self.file) < 2:
                self._mostra()
            esterno.installate()     # la prima lettura è lenta: farla adesso rende subito pronte le schede dei film
        except Exception as e:  # la pagina deve aprirsi comunque
            base.registra('Grafica', 'prima pagina incompleta', e)
            self.setProperty('attesa', '')
            if not self.file:
                xbmcgui.Dialog().ok(base.NOME, 'Non riesco a preparare la pagina.[CR][CR]%s: %s' % (type(e).__name__, e))
                self.chiudi()

    def _le_file(self):
        """La TV per prima, poi i film."""
        tutti = tv.canali()
        scelti = tv.del_gruppo('miei', tutti)
        prime = scelti + [c for c in tv.del_gruppo('nazionali', tutti) if c not in scelti]
        file = [('TV in diretta', [('tv:' + c['i'], c) for c in prime[:40]], 'tv', len(tutti))] if prime else []
        accese, primi = catalogo.file_abbonamenti(self.film)
        if accese:
            file.append(('Le tue piattaforme', primi, 'piattaforme', accese))
        sera = tv.stasera(self.film)
        if sera:
            file.append(('Film stasera in TV', [('st:%s:%d' % (f['c'], f['da']), f) for f in sera], 'stasera', len(sera)))
        return (file + catalogo.file_casa(self.film))[:QUANTE_FILE]

    def _scarica_se_serve(self):
        """La primissima volta aspetta l'elenco di oggi; dopo ci pensa il servizio."""
        if not os.path.exists(elenco.FILE):
            self.setProperty('attesa', 'Scarico l\'elenco dei film di oggi')
            try:
                elenco.aggiorna()
            except elenco.ErroreElenco:
                pass  # si parte con quello dentro il programma
            catalogo.dimentica()
        if elenco.piattaforme_da_scaricare() or elenco.appena_aggiornato() and piattaforme.attive():
            self.setProperty('attesa', 'Scarico i film delle tue piattaforme')
            elenco.aggiorna_piattaforme()

    def _conta(self):
        """I contatori in alto a destra."""
        self.setProperty('conto_film', '%s film' % base.numero(catalogo.quanti(self.film) + catalogo.quanti_in_abbonamento()))
        canali = catalogo.canali_tv()
        self.setProperty('conto_tv', '%s canali TV' % base.numero(canali) if canali else '')

    def _mostra(self):
        self._conta()
        if not self.segue:
            self.segue = True
            self.segui_onda()
        self.setProperty('attesa', '')
        for _ in range(20):
            if not self.viva:
                return
            self.setFocusId(PRIMA_FILA)
            xbmc.sleep(40)
            if self.getFocusId() == PRIMA_FILA:
                return

    def _fila(self, posto, nome, elenco_film, chiave, quanti):
        lista = self.getControl(PRIMA_FILA + posto)
        if chiave == 'tv':
            self.canali, self.tessere = {}, {}
            righe = [self.tessera(c) for _, c in elenco_film] + [_voce_pagina('Tutti i canali[CR]%s' % base.numero(quanti), 'tv')]
        elif chiave == 'stasera':
            self.sera = dict(elenco_film)
            righe = [_voce_sera(i, f, f.get('k') in self.film) for i, f in elenco_film]
        elif chiave == 'piattaforme':
            self.film.aggiungi(elenco_film)
            righe = [_voce_piattaforma(s, n) for s, n in quanti] + [_voce(i, s) for i, s in elenco_film]
        else:
            for ident, scheda in elenco_film:
                self.film.setdefault(ident, scheda)
            righe = [_voce(i, s) for i, s in elenco_film]
            if quanti > len(elenco_film):
                righe.append(_voce_pagina('Vedi tutti[CR]%s film' % base.numero(quanti), chiave))
        lista.reset()
        lista.addItems(righe)
        self.setProperty('fila%d' % posto, nome)

    def ritorno(self):
        """Rientrando da un film: le file personali possono essere cambiate, le altre restano dove sono."""
        if self.file and not self.getControl(PRIMA_FILA).size():
            self._fianco()
            for posto, f in enumerate(self.file):
                self._fila(posto, *f)
        self._personali()
        self._conta()
        self.setProperty('riga', str(self.fila))
        self.setFocusId(PRIMA_FILA + self.fila)

    def _personali(self):
        """Aggiorna «Visti di recente» e «I miei preferiti» se compaiono già; altrimenti rifà la pagina."""
        chiavi = [f[2] for f in self.file]
        voluti = [('visti', catalogo.ultimi_visti(self.film)), ('preferiti', catalogo.i_preferiti())]
        if any(bool(v) != (k in chiavi) for k, v in voluti):
            prima = chiavi[self.fila] if self.fila < len(chiavi) else ''
            self.file = self._le_file()
            for posto, f in enumerate(self.file):
                self._fila(posto, *f)
            self.fila = next((i for i, f in enumerate(self.file) if f[2] == prima), 0)
            return
        for chiave, elenco_film in voluti:
            if chiave in chiavi:
                posto = chiavi.index(chiave)
                nuova = (self.file[posto][0], elenco_film[:20], chiave, len(elenco_film))
                if [i for i, _ in nuova[1]] != [i for i, _ in self.file[posto][1]]:
                    self.file[posto] = nuova
                    self._fila(posto, *nuova)

    def rileggi(self):
        self.setProperty('attesa', 'Preparo i film')
        self.fila = 0
        self.setProperty('riga', '0')
        threading.Thread(target=self._riempi).start()

    def nascosto(self, ident):
        super().nascosto(ident)
        for posto, (nome, elenco_film, chiave, quanti) in enumerate(self.file):
            if any(i == ident for i, _ in elenco_film):
                self.file[posto] = (nome, [v for v in elenco_film if v[0] != ident], chiave, max(0, quanti - 1))
                lista = self.getControl(PRIMA_FILA + posto)
                dove = lista.getSelectedPosition()
                self._fila(posto, *self.file[posto])
                lista.selectItem(max(0, min(dove, lista.size() - 1)))
        self._conta()

    def _lista(self):
        codice = self.getFocusId()
        return self.getControl(codice) if PRIMA_FILA <= codice < PRIMA_FILA + QUANTE_FILE else None

    def scelto(self):
        lista = self._lista()
        if lista is None:
            return ''
        self.fila = lista.getId() - PRIMA_FILA
        voce = lista.getSelectedItem()
        return voce.getProperty('id') if voce else ''

    def onFocus(self, codice):
        if codice == APPOGGIO:
            self.setFocusId(PRIMA_FILA + self.fila)

    def onClick(self, codice):
        if codice == FIANCO:
            self.apri_pagina(self.getControl(FIANCO).getSelectedItem().getProperty('pagina'))
        elif PRIMA_FILA <= codice < PRIMA_FILA + QUANTE_FILE:
            voce = self.getControl(codice).getSelectedItem()
            if voce and voce.getProperty('pagina'):
                self.apri_pagina(voce.getProperty('pagina'))
            elif voce:
                self.apri_film(voce.getProperty('id'))

    def _altra(self, pagina):
        super()._altra(pagina)
        if self.esci == 'casa':  # chi ha chiesto «Inizio» da un'altra pagina torna qui
            self.esci = False

    def chiudi(self):
        if self.esci != 'casa':
            super().chiudi()

    def verso_casa(self):
        self.fila = 0
        self.setProperty('riga', '0')
        self.getControl(PRIMA_FILA).selectItem(0)
        self.setFocusId(PRIMA_FILA)

    def indietro(self):
        """Dalle file più in basso si torna prima in cima."""
        if self.fila > 0 and self.getFocusId() != FIANCO:
            self.verso_casa()
        else:
            self.chiudi()


class Griglia(Pagina):
    """Una pagina intera di film con i filtri in alto."""
    FILE = 'rascato-griglia.xml'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.chiave, self.film = kwargs['chiave'], kwargs['film']
        self.QUI = {'generi': 'generi', 'preferiti': 'preferiti', 'visti': 'visti'}.get(self.chiave.partition(':')[0], 'cerca' if self.chiave.startswith('cerca:') else '')
        self.tutti, self.mostrati, self.filtro, self.messi, self.posto = [], [], '', 0, 0

    def prepara(self):
        if self.chiave == 'generi':
            self._generi()
            return
        self.setProperty('attesa', 'Cerco' if self.chiave.startswith('cerca:') else 'Preparo i film')
        if self.chiave.startswith('cerca:') and catalogo.dal_anno():
            self.film = catalogo.carica(ogni_epoca=True)  # la ricerca trova anche i film più vecchi
        if self.chiave.startswith('cerca:') or self._piattaforma():
            if self._piattaforma() in elenco.piattaforme_da_scaricare():
                self.setProperty('attesa', 'Scarico i film')
                elenco.aggiorna_piattaforme()
            self.film.fuori = catalogo.abbonamenti()
        titolo, self.tutti = catalogo.pagina(self.film, self.chiave)
        self.setProperty('pagina', titolo)
        self._filtri()
        self.setProperty('attesa', '')
        self._riempi()

    def _piattaforma(self):
        """Il codice della piattaforma in abbonamento di cui questa è la pagina."""
        return catalogo.ABBONAMENTI.get(self.chiave.partition(':')[2], '') if self.chiave.startswith('fonte:') else ''

    def _generi(self):
        """Le tessere dei generi; in alto le piattaforme in abbonamento accese e i portali gratuiti."""
        self.setProperty('pagina', 'Generi e portali')
        self.setProperty('quanti', '%s film in tutto' % base.numero(catalogo.quanti(self.film) + catalogo.quanti_in_abbonamento()))
        presenti, righe = set(catalogo.tipo(i) for i in self.film), []
        accese = [s for s, c in catalogo.ABBONAMENTI.items() if c in piattaforme.attive()]
        for codice, nome in [(s, catalogo.FONTI[s]) for s in accese] + list(catalogo.FONTI.items()):
            if codice in accese and not any(r.getProperty('pagina') == 'fonte:' + codice for r in righe) or codice in presenti and codice not in accese:
                voce = xbmcgui.ListItem({'mds': 'Mediaset'}.get(codice, nome), offscreen=True)
                voce.setProperty('pagina', 'fonte:' + codice)
                righe.append(voce)
        self.getControl(FILTRI).reset()
        self.getControl(FILTRI).addItems(righe)
        righe = []
        for codice, nome in tuple(generi.GENERI) + (('tutti', 'Tutti i film'),):
            quanti = catalogo.quanti(self.film) if codice == 'tutti' else len(catalogo.del_genere(self.film, codice))
            if quanti:
                voce = xbmcgui.ListItem('%s film' % base.numero(quanti), offscreen=True)
                voce.setArt({'thumb': figura('genere_%s.jpg' % codice)})
                due = misure.righe(nome, 30, 270, True)  # nelle griglie Kodi non va a capo da solo
                voce.setProperty('genere2' if len(due) > 1 else 'genere', '[CR]'.join(due))
                voce.setProperty('pagina', 'tutti' if codice == 'tutti' else 'genere:' + codice)
                righe.append(voce)
        self.getControl(GRIGLIA).addItems(righe)
        self.setFocusId(GRIGLIA)

    def _filtri(self):
        """Da dove si vedono e di che anni sono. Nella ricerca ci sono anche le piattaforme in abbonamento."""
        filtri = [('Tutti', '')]
        dentro = sum(catalogo.dentro_kodi(i) for i, _ in self.tutti)
        if 0 < dentro < len(self.tutti):
            filtri.append(('Dentro Kodi', 'dentro'))
        if self.chiave.startswith('cerca:'):
            filtri += [(catalogo.FONTI[s], 'da:' + s) for s in catalogo.ABBONAMENTI if any(catalogo.tipo(i) == s for i, _ in self.tutti)]
        if self._piattaforma():
            filtri.append(('Apri %s ›' % piattaforme.nome(self._piattaforma()), 'fuori:' + self._piattaforma()))
            filtri += [(nome, 'gen:' + g) for g, nome in generi.GENERI if sum(g in (s.get('g') or ()) for _, s in self.tutti) >= 8]
        decenni = catalogo.periodi(self.tutti)
        if len(decenni) > 1:
            filtri += [(catalogo.nome_periodo(p), 'anni:' + p) for p, n in decenni]
        if self.chiave.startswith('cerca:'):
            filtri += [('Cerca su %s ›' % piattaforme.nome(c).replace('Mediaset ', ''), 'fuori:' + c) for c in piattaforme.da_cercare()]
        righe = []
        for nome, chiave in filtri:
            voce = xbmcgui.ListItem(nome, offscreen=True)
            voce.setProperty('filtro', chiave)
            righe.append(voce)
        righe[0].setProperty('scelta', '1')
        lista = self.getControl(FILTRI)
        lista.reset()
        if len(righe) > 1:
            lista.addItems(righe)

    def _passa(self, ident, scheda):
        """Vero se il film rispetta il filtro scelto in alto."""
        che, _, valore = self.filtro.partition(':')
        return not che or (catalogo.dentro_kodi(ident) if che == 'dentro' else catalogo.tipo(ident) == valore if che == 'da' else
                           valore in (scheda.get('g') or ()) if che == 'gen' else catalogo.periodo(scheda) == valore)

    def _riempi(self):
        filtro = self.filtro
        self.mostrati = [v for v in self.tutti if self._passa(*v)]
        self.film.aggiungi(self.mostrati)
        self.messi = 0
        griglia = self.getControl(GRIGLIA)
        griglia.reset()
        # Chi cerca «Focus» forse vuole il canale: le sue dirette stanno davanti ai film.
        canali = tv.cerca(self.chiave[6:]) if self.chiave.startswith('cerca:') and not filtro else []
        self.canali, self.tessere = {}, {}
        griglia.addItems([self.tessera(c) for c in canali])
        self._altri()
        self.setProperty('quanti', '%s film' % base.numero(len(self.mostrati)) if self.mostrati else '')
        vuoto = {'preferiti': 'Nessun preferito.[CR]Tieni premuto OK su un film per aggiungerlo.', 'visti': 'Non hai ancora aperto nessun film.'}.get(
            self.chiave, 'I film di %s non sono ancora arrivati.[CR]Premi «Apri» qui sopra, oppure riprova più tardi.' % piattaforme.nome(self._piattaforma()) if self._piattaforma() else 'Nessun film trovato.[CR]Prova con una parola sola, oppure con il nome di un attore.' if self.chiave.startswith('cerca:') else 'Qui non c\'è ancora nessun film.')
        self.setProperty('vuoto', '' if self.mostrati or canali else vuoto)
        self.setFocusId(GRIGLIA if self.mostrati or canali else FILTRI if self.getControl(FILTRI).size() else FIANCO)

    def _altri(self):
        """Aggiunge il pezzo successivo: una griglia da mille film si apre subito e cresce scorrendo."""
        pezzo = self.mostrati[self.messi:self.messi + PEZZO]
        if pezzo:
            self.messi += len(pezzo)
            self.getControl(GRIGLIA).addItems([_voce(i, s, not self._piattaforma()) for i, s in pezzo])

    def battito(self):
        if self.messi < len(self.mostrati) and self.getFocusId() == GRIGLIA and self.getControl(GRIGLIA).getSelectedPosition() > self.messi - 25:
            self._altri()

    def ritorno(self):
        griglia = self.getControl(GRIGLIA)
        self._fianco()
        if not griglia.size():
            if self.chiave == 'generi':
                self._generi()
            else:
                self._filtri()
                self._riempi()
                while self.messi <= self.posto and self.messi < len(self.mostrati):
                    self._altri()
        elif self.chiave in ('preferiti', 'visti'):
            nuovi = catalogo.pagina(self.film, self.chiave)[1]
            if [i for i, _ in nuovi] != [i for i, _ in self.tutti]:
                self.tutti = nuovi
                self._riempi()
        if griglia.size():
            griglia.selectItem(min(self.posto, griglia.size() - 1))
            self.setFocusId(GRIGLIA)

    def rileggi(self):
        self.film = catalogo.carica()
        if self.chiave == 'generi':
            self.getControl(GRIGLIA).reset()
            self._generi()
            return
        self.tutti = catalogo.pagina(self.film, self.chiave)[1]
        self.filtro = ''
        self._filtri()
        self._riempi()

    def nascosto(self, ident):
        super().nascosto(ident)
        self.posto = max(0, self.getControl(GRIGLIA).getSelectedPosition())
        self.tutti = [v for v in self.tutti if v[0] != ident]
        self._riempi()
        while self.messi <= self.posto and self.messi < len(self.mostrati):
            self._altri()
        self.getControl(GRIGLIA).selectItem(self.posto)

    def scelto(self):
        if self.getFocusId() != GRIGLIA:
            return ''
        voce = self.getControl(GRIGLIA).getSelectedItem()
        return voce.getProperty('id') if voce else ''

    def racconta(self, ident):
        pass  # qui i titoli sono già sotto le schede

    def onClick(self, codice):
        if codice == FIANCO:
            self.apri_pagina(self.getControl(FIANCO).getSelectedItem().getProperty('pagina'))
        elif codice == GRIGLIA:
            self.posto = self.getControl(GRIGLIA).getSelectedPosition()
            voce = self.getControl(GRIGLIA).getSelectedItem()
            if voce and voce.getProperty('pagina'):
                self.apri_pagina(voce.getProperty('pagina'))
            elif voce:
                self.apri_film(voce.getProperty('id'))
        elif codice == FILTRI:
            self._filtra()

    def _filtra(self):
        lista = self.getControl(FILTRI)
        if lista.getSelectedItem().getProperty('pagina'):
            self.apri_pagina(lista.getSelectedItem().getProperty('pagina'))
            return
        scelta = lista.getSelectedItem().getProperty('filtro')
        if scelta.startswith('fuori:'):
            piattaforme.apri(scelta[6:], self.chiave.partition(':')[2])
            return
        for posto in range(lista.size()):
            voce = lista.getListItem(posto)
            voce.setProperty('scelta', '1' if voce.getProperty('filtro') == scelta else '')
        self.filtro = scelta
        self._riempi()

    def indietro(self):
        """Da una griglia lunga si torna prima in cima, poi alla pagina di prima."""
        griglia = self.getControl(GRIGLIA)
        if self.getFocusId() == GRIGLIA and griglia.getSelectedPosition() >= 10:
            griglia.selectItem(0)
        else:
            self.chiudi()


class Tv(Pagina):
    """Tutti i canali TV, con i gruppi in alto. Si preme e parte la diretta."""
    FILE = 'rascato-griglia.xml'
    QUI = 'tv'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.film, self.tutti, self.gruppo, self.posto = kwargs['film'], [], '', 0

    def prepara(self):
        self.tutti = tv.canali()
        self.setProperty('pagina', 'TV in diretta')
        self._gruppi()
        self._riempi('miei' if tv.miei() else 'nazionali')
        self.segui_onda()

    def _gruppi(self):
        righe = []
        for codice, nome in tv.GRUPPI:
            if tv.del_gruppo(codice, self.tutti):
                voce = xbmcgui.ListItem(nome, offscreen=True)
                voce.setProperty('gruppo', codice)
                righe.append(voce)
        lista = self.getControl(FILTRI)
        lista.reset()
        lista.addItems(righe)

    def _riempi(self, gruppo):
        self.gruppo, self.canali, self.tessere = gruppo, {}, {}
        scelti = tv.del_gruppo(gruppo, self.tutti)
        lista = self.getControl(FILTRI)
        for posto in range(lista.size()):
            voce = lista.getListItem(posto)
            voce.setProperty('scelta', '1' if voce.getProperty('gruppo') == gruppo else '')
            if voce.getProperty('gruppo') == gruppo:
                lista.selectItem(posto)
        griglia = self.getControl(GRIGLIA)
        griglia.reset()
        griglia.addItems([self.tessera(c) for c in scelti])
        self.setProperty('quanti', '1 canale' if len(scelti) == 1 else '%d canali' % len(scelti) if scelti else '')
        self.setProperty('vuoto', '' if scelti else 'L\'elenco dei canali non è ancora arrivato.[CR]Impostazioni, Aggiorna l\'elenco adesso.')
        self.setFocusId(GRIGLIA if scelti else FIANCO)

    def scelto(self):
        if self.getFocusId() != GRIGLIA:
            return ''
        voce = self.getControl(GRIGLIA).getSelectedItem()
        return voce.getProperty('id') if voce else ''

    def racconta(self, ident):
        self.raccontato = ident

    def ritorno(self):
        self._fianco()
        if not self.getControl(GRIGLIA).size():
            self._gruppi()
            self._riempi(self.gruppo)
        griglia = self.getControl(GRIGLIA)
        if griglia.size():
            griglia.selectItem(min(self.posto, griglia.size() - 1))
            self.setFocusId(GRIGLIA)

    def _menu_canale(self, ident):
        super()._menu_canale(ident)
        self.posto = max(0, self.getControl(GRIGLIA).getSelectedPosition())
        self._gruppi()
        self._riempi(self.gruppo if tv.del_gruppo(self.gruppo, self.tutti) else 'nazionali')
        griglia = self.getControl(GRIGLIA)
        griglia.selectItem(min(self.posto, max(0, griglia.size() - 1)))

    def rileggi(self):
        self.tutti = tv.canali()
        self._gruppi()
        self._riempi(self.gruppo)

    def onClick(self, codice):
        if codice == FIANCO:
            self.apri_pagina(self.getControl(FIANCO).getSelectedItem().getProperty('pagina'))
        elif codice == GRIGLIA:
            self.posto = self.getControl(GRIGLIA).getSelectedPosition()
            voce = self.getControl(GRIGLIA).getSelectedItem()
            if voce:
                guarda_canale(voce.getProperty('id'))
        elif codice == FILTRI:
            self._riempi(self.getControl(FILTRI).getSelectedItem().getProperty('gruppo'))

    def indietro(self):
        griglia = self.getControl(GRIGLIA)
        if self.getFocusId() == GRIGLIA and griglia.getSelectedPosition() >= 10:
            griglia.selectItem(0)
        else:
            self.chiudi()


class Film(Pagina):
    """La scheda di un film."""
    FILE = 'rascato-film.xml'
    TITOLO, RIGHE = 1190, (970, 5)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.ident, self.film, self.passati = kwargs['ident'], kwargs['film'], []
        self.fuori, self.manca, self.riletto = False, False, 0

    def _fianco(self):
        pass  # qui il fianco non c'è

    def prepara(self):
        self.mostra(self.ident)

    def mostra(self, ident):
        from resources.lib import riproduci
        self.ident = ident
        scheda = self.film.get(ident) or catalogo.preferiti().get(ident) or catalogo.visti().get(ident) or {}
        self.setProperty('sfondo', immagini.sfondo(ident, scheda))
        self.setProperty('locandina', immagini.locandina(ident, scheda))
        codice = catalogo.ABBONAMENTI.get(catalogo.tipo(ident))
        self.setProperty('figura', immagini.carta(ident, scheda) or (figura('tv_%s.jpg' % codice) if codice else ''))
        self.racconta(ident)
        self.setProperty('dati', _dati(scheda, 5))
        self.setProperty('regia', 'Regia di ' + scheda['r'] if scheda.get('r') else '')
        self.fuori, self.manca, self.riletto = riproduci.in_app(ident), riproduci.manca_app(ident, adesso=False), 0
        self._guarda_o_installa(scheda)
        copie = [i for i in catalogo.altre_copie(self.film, ident, scheda) if i != ident]
        self.copia = next((i for i in copie if catalogo.tipo(i) != catalogo.tipo(ident)), copie[0] if copie else '')
        self.setProperty('copia', 'Copia su ' + catalogo.FONTI.get(catalogo.tipo(self.copia), '') if self.copia else '')
        self._cuore()
        lista = self.getControl(SIMILI)
        lista.reset()
        vicini = catalogo.simili(self.film, ident, scheda)
        self.setProperty('simili', '1' if len(vicini) >= 4 else '')
        if len(vicini) >= 4:
            lista.addItems([_voce(i, s) for i, s in vicini])
        self.setFocusId(GUARDA)

    def _guarda_o_installa(self, scheda):
        """Il pulsante dice che cosa succede davvero: il film parte, si apre la sua app, oppure l'app va installata."""
        ident = self.ident
        codice = catalogo.ABBONAMENTI.get(catalogo.tipo(ident))
        nome, fuori = piattaforme.app_di(codice) if codice else catalogo.FONTI.get(catalogo.tipo(ident), ''), self.fuori
        if fuori and self.manca:
            youtube = catalogo.tipo(ident) == 'yt'
            self.setProperty('guarda', 'Guarda' if youtube else 'Installa ' + nome)
            abbonamento = catalogo.tipo(ident) in catalogo.ABBONAMENTI
            self.setProperty('nota', 'Si vede con il tuo abbonamento nella app %s, che qui manca. Premi per installarla, poi riapri Kodi.' % nome if abbonamento else 'La app YouTube qui manca: premi e scegli se installarla o vedere il film dentro Kodi.' if youtube else
                             'Si vede gratis nella app %s, che qui manca. Premi per installarla, poi riapri Kodi.' % nome)
            return
        self.setProperty('guarda', 'Apri in %s' % nome if fuori else 'Guarda')
        self.setProperty('nota', self._nota(ident, scheda, nome, fuori))

    def battito(self):
        """Chi torna dal negozio trova il pulsante già cambiato."""
        if time.time() - self.riletto < 4:
            return
        from resources.lib import riproduci
        ident, self.riletto = self.ident, time.time()
        adesso = riproduci.in_app(ident), riproduci.manca_app(ident)
        if adesso != (self.fuori, self.manca) and ident == self.ident:
            self.fuori, self.manca = adesso
            self._guarda_o_installa(self.film.get(ident) or {})

    @staticmethod
    def _nota(ident, scheda, nome, fuori):
        if fuori and catalogo.tipo(ident) == 'mds':
            return 'Mediaset protegge questo film: si vede nella sua app, con il tuo account gratuito. Se l\'app si ferma alla pagina iniziale, cerca lì il titolo.'
        if catalogo.tipo(ident) in catalogo.ABBONAMENTI:
            return 'Si apre %s %s, con il tuo abbonamento.%s' % ('nella app' if base.su_android() else 'nel sito di', nome, ' Se l\'app si ferma alla pagina iniziale, cerca lì il titolo.' if base.su_android() else '')
        if fuori and catalogo.tipo(ident) == 'rak':
            return 'Gratis, con la pubblicità, nella app %s. Se l\'app si ferma alla pagina iniziale, cerca lì il titolo.' % nome if base.su_android() else \
                'Gratis, con la pubblicità, nel sito di %s.' % nome
        if fuori:
            return 'Il film si apre nella app %s. Per tornare qui premi il tasto Home e riapri Kodi.' % nome if base.su_android() else 'Il film si apre nel sito di %s.' % nome
        tipo = catalogo.tipo(ident)
        if tipo == 'yt':
            return 'Si vede dentro Kodi, con il componente gratuito YouTube.'
        if tipo == 'pluto':
            return 'Si vede dentro Kodi, gratis, con la pubblicità di Pluto TV.'
        if tipo == 'wedo':
            return 'Si vede dentro Kodi, gratis e senza registrazione.'
        if tipo == 'lib':
            return 'Opera libera, licenza %s. Viene dal torrent ufficiale e si vede dentro Kodi.' % (scheda.get('li') or 'Creative Commons')
        if tipo == 'ia':
            lingua = scheda.get('ln') or 'muto'
            return 'Film %sdi pubblico dominio%s, da Internet Archive. Si vede dentro Kodi.' % ('muto ' if lingua == 'muto' else '', '' if lingua == 'muto' else ', in ' + lingua)
        if tipo == 'mds':
            return 'Si vede dentro Kodi.' if ident in catalogo.protezioni() else 'Se Mediaset lo protegge, si apre nella app Mediaset Infinity con il tuo account gratuito.'
        if scheda.get('fin') and 0 < scheda['fin'] - time.time() < 10 * 86400:
            return 'Disponibile fino al %s.' % time.strftime('%d/%m', time.localtime(scheda['fin']))
        return 'Si vede dentro Kodi.'

    def _cuore(self):
        self.setProperty('preferito', 'Togli dai preferiti' if self.ident in catalogo.preferiti() else 'Aggiungi ai preferiti')

    def scelto(self):
        return ''

    def ritorno(self):
        self._cuore()
        if not self.getControl(SIMILI).size():
            self.mostra(self.ident)

    def menu_rapido(self, ident):
        pass

    def onClick(self, codice):
        if codice == GUARDA and self.manca and catalogo.tipo(self.ident) != 'yt':
            from resources.lib import riproduci
            _una_alla_volta(esterno.negozio, *riproduci.app(self.ident))     # il pulsante dice già «Installa»: niente altre domande
        elif codice == GUARDA:
            avvia_film(self.ident, self.film)
        elif codice == TRAMA:
            scheda = self.film.get(self.ident) or {}
            xbmcgui.Dialog().textviewer(scheda.get('t') or '', scheda.get('tr') or '')
        elif codice == COPIA and self.copia:
            avvia_film(self.copia, self.film)
        elif codice == PREFERITO:
            if self.ident in catalogo.preferiti():
                catalogo.scorda_preferito(self.ident)
            else:
                catalogo.segna_preferito(self.ident, self.film.get(self.ident) or {})
            self._cuore()
        elif codice == NASCONDI:
            if xbmcgui.Dialog().yesno(base.NOME, 'Non mostro più questo film?[CR][CR]Lo rimetti quando vuoi da Impostazioni.', nolabel='No', yeslabel='Nascondi'):
                catalogo.togli(self.ident, 'mano')
                self.film.pop(self.ident, None)
                self.chiudi()
        elif codice == SIMILI:
            voce = self.getControl(SIMILI).getSelectedItem()
            if voce:
                self.passati.append(self.ident)
                self.mostra(voce.getProperty('id'))

    def indietro(self):
        if self.passati:
            self.mostra(self.passati.pop())
        else:
            self.chiudi()


def avvia():
    """Apre la prima pagina e resta finché non si esce."""
    Casa().apri()

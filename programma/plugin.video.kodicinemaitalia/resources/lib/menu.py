"""L'ingresso del programma: apre la grafica cinema, oppure l'elenco classico, ed esegue i comandi."""
import os
import time
import urllib.parse

import xbmc
import xbmcaddon
import xbmcgui
import xbmcplugin

from resources.lib import base, catalogo, componenti, voci
from resources.lib.fonti import piattaforme

PER_PAGINA = 150
AVVIO = base.percorso('avvio.json')


# --- elenco classico ------------------------------------------------------

class Pagine:
    """Le stesse cose della grafica cinema, con gli elenchi normali di Kodi."""

    def __init__(self, maniglia, parametri):
        self.maniglia, self.parametri = maniglia, parametri

    def chiudi(self, righe, titolo='', contenuto='', vista=0, memoria=True):
        if titolo:
            xbmcplugin.setPluginCategory(self.maniglia, titolo)
        if contenuto:
            xbmcplugin.setContent(self.maniglia, contenuto)
        xbmcplugin.addDirectoryItems(self.maniglia, righe, len(righe))
        xbmcplugin.addSortMethod(self.maniglia, xbmcplugin.SORT_METHOD_UNSORTED)
        xbmcplugin.endOfDirectory(self.maniglia, succeeded=True, cacheToDisc=memoria)
        if vista and xbmc.getSkinDir() == 'skin.estuary':
            for _ in range(20):
                if not xbmc.getCondVisibility('Container.IsUpdating'):
                    break
                xbmc.sleep(50)
            xbmc.executebuiltin('Container.SetViewMode(%d)' % vista)

    def radice(self):
        film = catalogo.carica()
        righe = [voci.voce_menu('Apri la grafica cinema', 'film', 'Locandine, file di film e scheda completa.', cartella=False, azione='cinema'),
                 voci.voce_menu('Cerca un film', 'cerca', 'Scrivi titolo, attore, regista, genere o anni.', cartella=False, azione='cerca')]
        if catalogo.canali_tv():
            righe.append(voci.voce_menu('TV in diretta  [COLOR FF9FB2BE]%d[/COLOR]' % catalogo.canali_tv(), 'tv', 'Le reti italiane che si vedono gratis, le TV ucraine e quelle dal resto del mondo.', pagina='tv'))
        for nome, _, chiave, quanti in catalogo.file_casa(film, 40, True):
            codice = chiave.partition(':')[2] if chiave.startswith('genere:') else {'ultime': 'novita', 'recenti': 'film', 'novita': 'novita', 'visti': 'visti', 'preferiti': 'preferiti'}.get(chiave, 'portali')
            righe.append(voci.voce_menu('%s  [COLOR FF9FB2BE]%s[/COLOR]' % (nome, base.numero(quanti)) if quanti else nome, codice, pagina='film', k=chiave))
        righe.append(voci.voce_menu('Tutti i film  [COLOR FF9FB2BE]%s[/COLOR]' % base.numero(catalogo.quanti(film)), 'tutti', pagina='film', k='tutti'))
        if piattaforme.attive():
            righe.append(voci.voce_menu(piattaforme.nomi(), 'portali', 'Si aprono nelle loro app, con il tuo account.', pagina='piattaforme'))
        righe.append(voci.voce_menu('Impostazioni', 'impostazioni', cartella=False, azione='impostazioni'))
        self.chiudi(righe, base.NOME, memoria=False)

    def film(self):
        """Una pagina di film: genere, fonte, raccolta, ricerca, preferiti."""
        chiave = self.parametri.get('k', 'tutti')
        titolo, elenco = catalogo.pagina(catalogo.carica(), chiave)
        numero = max(1, int(self.parametri.get('n') or 1))
        pagine = max(1, (len(elenco) + PER_PAGINA - 1) // PER_PAGINA)
        righe = [voci.riga(i, s, chiave == 'preferiti', True) for i, s in elenco[(numero - 1) * PER_PAGINA:numero * PER_PAGINA]]
        if numero < pagine:
            righe.append(voci.voce_menu('Avanti (pagina %d di %d)' % (numero + 1, pagine), 'avanti', pagina='film', k=chiave, n=numero + 1))
        if chiave.startswith('cerca:'):
            testo = chiave.partition(':')[2]
            righe += [voci.voce_menu('Cerca «%s» su %s' % (testo, piattaforme.nome(c)), 'portali', cartella=False, azione='piattaforma', s=c, q=testo) for c in piattaforme.da_cercare()]
        if not righe:
            righe = [voci.voce_menu('Qui non c\'è ancora nessun film.', 'info', cartella=False, azione='niente')]
        self.chiudi(righe, titolo, 'videos', {0: 54, 1: 55}.get(base.scelta('aspetto'), 0), memoria=False)

    def tv(self):
        """I canali in diretta: prima i gruppi, poi i canali di un gruppo."""
        from resources.lib.fonti import tv
        gruppo = self.parametri.get('k')
        if not gruppo:
            self.chiudi([voci.voce_menu('%s  [COLOR FF9FB2BE]%d[/COLOR]' % (nome, len(tv.del_gruppo(codice))), 'tv', pagina='tv', k=codice)
                         for codice, nome in tv.GRUPPI if tv.del_gruppo(codice)], 'TV in diretta')
            return
        righe = []
        for c in tv.del_gruppo(gruppo):
            voce = voci.canale(c)
            voce.setLabel('%d  %s' % (c['c'], c['n']) if c.get('c') else c['n'])
            voce.setProperty('IsPlayable', 'true')
            righe.append((voci.indirizzo(azione='canale', id=c['i']), voce, False))
        self.chiudi(righe, dict(tv.GRUPPI).get(gruppo, 'TV in diretta'), 'videos')

    def piattaforme(self):
        self.chiudi([voci.voce_menu('Apri ' + piattaforme.nome(c), 'portali', cartella=False, azione='piattaforma', s=c) for c in piattaforme.da_cercare()],
                    piattaforme.nomi())


# --- comandi --------------------------------------------------------------

def _leggi_file(nome):
    with open(os.path.join(base.RADICE, nome), encoding='utf-8') as f:
        return f.read()


def chiedi_ricerca():
    return xbmcgui.Dialog().input('Titolo, attore, regista, genere o anni', type=xbmcgui.INPUT_ALPHANUM).strip()


def prima_volta():
    """Dopo l'installazione o un aggiornamento: ripulisce ciò che le versioni 3 hanno lasciato e riporta i canali preferiti."""
    prima = str(base.leggi(AVVIO, {}).get('versione') or '')
    if prima == base.VERSIONE:
        return
    from resources.lib import migrazione
    try:
        if not prima.startswith('4.'):
            migrazione.esegui()
        migrazione.canali_preferiti()
        migrazione.infinity_plus(prima)
    except OSError as e:  # un file bloccato non deve impedire di aprire il programma
        base.registra('Versione', 'pulizia incompleta', e)
    base.salva(AVVIO, {'versione': base.VERSIONE, 'quando': int(time.time())})


def aggiorna_elenco():
    """Scarica subito l'elenco dei film e dice com'è andata."""
    from resources.lib import elenco
    attesa = xbmcgui.DialogProgress()
    attesa.create(base.NOME, 'Scarico l\'elenco dei film...')
    try:
        nuovi = elenco.aggiorna()
        errore = ''
    except elenco.ErroreElenco as e:
        nuovi, errore = None, str(e)
    attesa.close()
    catalogo.dimentica()
    if errore:
        xbmcgui.Dialog().ok(base.NOME, 'Non sono riuscito a scaricare l\'elenco. Quello che hai continua a funzionare.[CR][CR]' + errore)
        return False
    creato = elenco.stato().get('creato') or 0
    quando = time.strftime('%d/%m alle %H:%M', time.localtime(creato)) if creato else 'data non indicata'
    xbmcgui.Dialog().ok(base.NOME, '%s[CR][CR]In elenco: %s film e %d canali TV. Ultima scansione: %s.' % (
        'Avevi già l\'elenco più recente.' if nuovi is None else 'Elenco aggiornato.', base.numero(catalogo.quanti(catalogo.carica())), catalogo.canali_tv(), quando))
    return nuovi is not None


def aggiorna_programma():
    """Il controllo chiesto a mano: dice sempre com'è andata."""
    from resources.lib import versione
    attesa = xbmcgui.DialogProgress()
    attesa.create(base.NOME, 'Controllo se c\'è una versione nuova...')
    try:
        sito, scheda = versione.pubblicata()
        attesa.close()
        if not versione.piu_nuova(scheda):
            xbmcgui.Dialog().ok(base.NOME, 'Hai già l\'ultima versione, la %s.' % base.VERSIONE)
            return
        novita = ''.join('[CR]- ' + n for n in scheda.get('novita') or [])
        if not xbmcgui.Dialog().yesno(base.NOME, 'C\'è la versione %s.%s[CR][CR]La installo?' % (scheda['versione'], novita),
                                      nolabel='Non ora', yeslabel='Installa'):
            return
        attesa.create(base.NOME, 'Scarico la versione %s...' % scheda['versione'])
        versione.installa(sito, scheda)
        attesa.close()
    except versione.ErroreAggiornamento as e:
        attesa.close()
        base.registra('Versione', 'aggiornamento a mano non riuscito', e)
        xbmcgui.Dialog().ok(base.NOME, 'Non sono riuscito ad aggiornare il programma. Quello che hai continua a funzionare.[CR][CR]%s' % e)
        return
    base.appunto('riparti', 'si')
    aperta = bool(base.appunto('cinema'))
    xbmcgui.Dialog().ok(base.NOME, 'Fatto: ora hai la versione %s.[CR]%s' % (scheda['versione'], 'Premi OK: il programma si riapre da solo.' if aperta else 'Esci dal programma e riaprilo.'))
    if aperta:
        base.appunto('riapri', 'si')     # la pagina aperta è ancora quella vecchia


def impostazioni():
    """Il menu delle impostazioni. Restituisce vero se l'elenco dei film può essere cambiato."""
    tolti = len(base.leggi(catalogo.TOLTI, {}))
    scelte = [('Aggiorna l\'elenco adesso', 'elenco'), ('Controllo funzionamento', 'controllo'), ('Opzioni', 'opzioni'),
              ('Aggiorna il programma (hai la %s)' % base.VERSIONE, 'versione')]
    if base.su_android():
        from resources.lib import app, esterno
        assenti = len(app.mancano(esterno.installate()))
        scelte.insert(1, ('App gratuite per i film' + (' (%s)' % ('ne manca una' if assenti == 1 else 'ne mancano %d' % assenti) if assenti else ''), 'app'))
    if componenti.mancanti():
        scelte.append(('Installa il componente ' + ' e '.join(componenti.NOMI[c] for c in componenti.mancanti()), 'componenti'))
    if tolti:
        scelte.append(('Rimetti i film nascosti (%d)' % tolti, 'rimetti'))
    scelte += [('Svuota i visti di recente', 'svuota'), ('Come funziona', 'guida'), ('Registro errori', 'registro')]
    posto = xbmcgui.Dialog().select('Impostazioni', [t for t, _ in scelte])
    if posto < 0:
        return False
    comando(scelte[posto][1], {})
    if scelte[posto][1] == 'opzioni':
        from resources.lib import elenco
        if elenco.piattaforme_da_scaricare():     # ne è stata accesa una
            base.avvisa('Scarico i film delle tue piattaforme...', durata=4000)
            elenco.aggiorna_piattaforme()
    return scelte[posto][1] in ('elenco', 'opzioni', 'rimetti', 'svuota')


def comando(azione, parametri):
    ident = parametri.get('id', '')
    if azione == 'cinema':
        apri_cinema()
    elif azione == 'cerca':
        testo = chiedi_ricerca()
        if testo:
            xbmc.executebuiltin('Container.Update(%s)' % voci.indirizzo(pagina='film', k='cerca:' + testo))
    elif azione == 'preferito':
        scheda = catalogo.carica(con_tolti=True).get(ident) or catalogo.visti().get(ident)
        if scheda:
            catalogo.segna_preferito(ident, scheda)
            base.avvisa('Aggiunto ai preferiti: ' + scheda.get('t', ''), durata=3000)
    elif azione == 'scorda':
        catalogo.scorda_preferito(ident)
        xbmc.executebuiltin('Container.Refresh')
    elif azione == 'togli':
        catalogo.togli(ident, 'mano')
        xbmc.executebuiltin('Container.Refresh')
    elif azione == 'rimetti':
        catalogo.rimetti_tutti()
        base.avvisa('I film nascosti sono di nuovo in elenco.', durata=3000)
    elif azione == 'svuota':
        catalogo.svuota_visti()
        base.avvisa('Elenco dei visti svuotato.', durata=3000)
    elif azione == 'apri':
        from resources.lib import riproduci
        riproduci.apri_fuori(ident)
    elif azione == 'piattaforma' and parametri.get('s') in piattaforme.SERVIZI:
        piattaforme.apri(parametri['s'], parametri.get('q', ''))
    elif azione == 'impostazioni':
        if impostazioni():
            xbmc.executebuiltin('Container.Refresh')
    elif azione == 'elenco':
        aggiorna_elenco()
    elif azione == 'controllo':
        from resources.lib import controllo
        controllo.esegui()
    elif azione == 'versione':
        aggiorna_programma()
    elif azione == 'app':
        from resources.lib import app
        app.pagina()
    elif azione == 'opzioni':
        xbmcaddon.Addon(base.ID).openSettings()
    elif azione == 'componenti':
        if componenti.chiedi_e_installa(componenti.mancanti(), 'Completo il programma.'):
            base.avvisa('Tutto pronto.', durata=3000)
    elif azione == 'guida':
        xbmcgui.Dialog().textviewer('Come funziona', _leggi_file('LEGGIMI.txt'))
    elif azione == 'registro':
        xbmcgui.Dialog().textviewer('Registro errori', base.testo_registro() or 'Nessun errore registrato.')


def _cinema_aperta():
    battito = base.appunto('cinema')
    return bool(battito) and 0 <= time.time() - int(battito) < 5


def cinema_vecchia():
    """Vero se la pagina aperta è quella di prima di un aggiornamento: userebbe ancora i comandi vecchi."""
    return _cinema_aperta() and base.appunto('cinema versione') != base.VERSIONE


def chiudi_vecchia():
    """Torna indietro una pagina alla volta finché il programma vecchio si chiude. Vero se si è chiuso."""
    controllo = xbmc.Monitor()
    for _ in range(14):
        if not _cinema_aperta():
            return True
        finestra = base.appunto('finestra')
        if finestra and xbmcgui.getCurrentWindowId() != int(finestra):
            xbmc.executebuiltin('ActivateWindow(%s)' % finestra, True)
            xbmc.sleep(300)
        xbmc.executebuiltin('Action(Back)')
        if controllo.waitForAbort(0.8):
            return False
    return not _cinema_aperta()


def apri_cinema():
    """La grafica cinema. Se per qualche motivo non si apre, resta l'elenco classico."""
    if cinema_vecchia():
        chiudi_vecchia()
    elif _cinema_aperta():
        # È già aperta, forse dietro alla pagina iniziale di Kodi: la riporta davanti.
        xbmc.executebuiltin('ActivateWindow(%s)' % base.appunto('finestra'))
        return
    base.appunto('cinema', int(time.time()))
    base.appunto('cinema versione', base.VERSIONE)
    base.appunto('appena aperto', 'si')  # il servizio controlla subito se c'è una versione nuova
    try:
        from resources.lib import schermo
        schermo.avvia()
    except Exception as e:  # la grafica non deve mai impedire di vedere un film
        base.registra('Grafica', 'non si apre, uso l\'elenco classico', e)
        xbmc.executebuiltin('ActivateWindow(Videos,%s,return)' % voci.indirizzo(pagina='classico'))
    finally:
        base.appunto('cinema', '')
    if base.appunto('riapri'):
        base.appunto('riapri', '')
        xbmc.executebuiltin('RunPlugin(%s)' % voci.indirizzo(azione='cinema'))


def avvia(argomenti):
    """argomenti: indirizzo, maniglia e parametri passati da Kodi."""
    maniglia = int(argomenti[1])
    parametri = dict(urllib.parse.parse_qsl(argomenti[2].lstrip('?')))
    prima_volta()
    azione = parametri.get('azione')
    if azione == 'guarda':
        from resources.lib import riproduci
        riproduci.guarda(maniglia, parametri.get('id', ''))
        return
    if azione == 'canale':
        from resources.lib import riproduci
        riproduci.guarda_canale(maniglia, parametri.get('id', ''))
        return
    if azione:
        comando(azione, parametri)
        return
    pagina = parametri.get('pagina')
    if not pagina:
        if base.opzione('cinema'):
            # Kodi non deve aspettare un elenco: la pagina la disegna il programma.
            xbmcplugin.endOfDirectory(maniglia, succeeded=False, cacheToDisc=False)
            apri_cinema()
            return
    pagine = Pagine(maniglia, parametri)
    {'film': pagine.film, 'tv': pagine.tv, 'piattaforme': pagine.piattaforme}.get(pagina, pagine.radice)()

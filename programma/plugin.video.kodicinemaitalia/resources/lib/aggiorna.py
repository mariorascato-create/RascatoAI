"""Il lavoro che resta alla Fire Stick: Pluto TV, i film protetti di Mediaset e, se la scansione notturna si ferma, RaiPlay e LA7."""
import threading
import time

from resources.lib import base, catalogo, componenti, rete
from resources.lib.fonti import la7, mediaset, pluto, raiplay

STATO = base.percorso('ricerca.json')
ORA, GIORNO = 3600, 86400
OGNI = {'pluto': 3 * GIORNO, 'rai': 6 * ORA, 'la7': 6 * ORA, 'mds': 6 * ORA, 'ptv': 6 * ORA}


def in_parallelo(funzione, elenco, quanti=4):
    """Esegue la funzione su ogni voce con pochi lavoratori; l'ordine dei risultati resta."""
    elenco = list(elenco)
    risultati, indice, blocco = [None] * len(elenco), [0], threading.Lock()

    def lavora():
        while True:
            with blocco:
                posto = indice[0]
                indice[0] += 1
            if posto >= len(elenco):
                return
            risultati[posto] = funzione(elenco[posto])

    operai = [threading.Thread(target=lavora) for _ in range(min(quanti, len(elenco)))]
    for operaio in operai:
        operaio.daemon = True
        operaio.start()
    for operaio in operai:
        operaio.join()
    return risultati


def _da_fare(quando, voce):
    passato = time.time() - (quando.get(voce) or 0)
    return passato >= OGNI[voce] or passato < 0


def _protezioni(fermo):
    """Chiede a Mediaset quali dei suoi film si vedono anche qui: così la scheda lo dice prima che si prema."""
    note, film = catalogo.protezioni(), catalogo.carica(ogni_epoca=True)
    nuovi = sorted((i for i in film if i.startswith('mds:') and i not in note), key=lambda i: -(film[i].get('a') or 0))

    def uno(ident):
        if fermo():
            return None
        try:
            mediaset.flusso(ident[4:])
            return 0
        except mediaset.Protetto:
            return 1
        except rete.ErroreRete:
            return None

    for da in range(0, len(nuovi), 30):
        esiti = {i: e for i, e in zip(nuovi[da:da + 30], in_parallelo(uno, nuovi[da:da + 30], 2)) if e is not None}
        catalogo.segna_protezioni(esiti)
        if fermo() or not esiti:     # parte un film, oppure Mediaset non risponde a questa connessione
            break


def giro(fermo, elenco_fermo):
    """Legge ciò che tocca a questo dispositivo. fermo(): vero quando bisogna smettere (parte un film)."""
    stato = base.leggi(STATO, {})
    quando, trovati = stato.setdefault('quando', {}), base.leggi(catalogo.TROVATI, {})
    film, cambiato = trovati.setdefault('film', {}), False

    def sostituisci(sigla, nuovi):
        for ident in [i for i in film if i.startswith(sigla + ':')]:
            film.pop(ident)
        film.update({'%s:%s' % (sigla, k): v for k, v in nuovi.items()})

    if base.opzione('pluto') and _da_fare(quando, 'pluto') and not fermo():
        quando['pluto'] = int(time.time()) - OGNI['pluto'] + 6 * ORA  # se non riesce, riprova fra sei ore
        try:
            nuovi, problemi = pluto.elenco(in_parallelo, fermo)
            if len(nuovi) >= 50 and not fermo():
                sostituisci('pluto', nuovi)
                quando['pluto'], cambiato = int(time.time()), True
                stato['letto'] = quando['pluto']
            elif problemi:
                base.registra('Pluto TV', 'elenco non letto', problemi[0])
        except rete.ErroreRete as e:
            base.registra('Pluto TV', 'elenco non letto', e)
    if base.opzione('pluto') and _da_fare(quando, 'ptv') and not fermo():
        quando['ptv'] = int(time.time()) - OGNI['ptv'] + ORA  # se non riesce, riprova fra un'ora
        try:
            if pluto.aggiorna_canali():
                quando['ptv'] = int(time.time())
        except (rete.ErroreRete, AttributeError, TypeError) as e:
            base.registra('Pluto TV', 'canali in diretta non letti', e)
    if _da_fare(quando, 'mds') and not fermo():
        _protezioni(fermo)
        quando['mds'] = int(time.time()) if not fermo() else 0
    if elenco_fermo and _da_fare(quando, 'rai') and not fermo():
        quando['rai'] = int(time.time())
        nuovi, problemi = raiplay.elenco(in_parallelo)
        if len(nuovi) >= 50:
            sostituisci('rai', nuovi)
            cambiato = True
        elif problemi:
            base.registra('RaiPlay', 'elenco non letto', problemi[0])
    if elenco_fermo and base.presente(componenti.LA7) and _da_fare(quando, 'la7') and not fermo():
        quando['la7'] = int(time.time())
        try:
            nuovi = la7.elenco()
            if len(nuovi) >= 5:
                sostituisci('la7', nuovi)
                cambiato = True
        except componenti.ErroreComponente as e:
            base.registra('LA7', 'elenco non letto', e)
    if cambiato:
        trovati['quando'] = int(time.time())
        base.salva(catalogo.TROVATI, trovati)
    base.salva(STATO, stato)

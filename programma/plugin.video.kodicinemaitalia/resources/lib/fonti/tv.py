"""La TV in diretta: i canali dell'elenco, che cosa va in onda adesso e il flusso di chi trasmette."""
import os
import threading
import time

from resources.lib import base, catalogo, rete, titoli
from resources.lib.fonti import pluto, raiplay, youtube

GRUPPI = (('tutti', 'Tutti'), ('miei', 'I miei'), ('nazionali', 'Nazionali'), ('pluto', 'Pluto TV'), ('ucraina', 'Ucraina'), ('russo', 'In russo'), ('mondo', 'Dal mondo'),
          ('film', 'Film e serie'), ('notizie', 'Notizie'), ('bambini', 'Bambini'), ('cultura', 'Cultura'), ('sport', 'Sport'), ('musica', 'Musica'), ('campania', 'Campania'), ('locali', 'Altre regioni'))
NOMI = {'rai': 'Rai', 'mediaset': 'Mediaset', 'discovery': 'Discovery', 'la7': 'LA7', 'altre': 'TV nazionale', 'campania': 'Campania', 'locali': 'TV locale',
        'ucraina': 'Ucraina', 'russo': 'In russo', 'mondo': 'Dal mondo', 'pluto': 'Pluto TV'}
VICINE, ESTERE = ('campania', 'locali'), ('ucraina', 'russo', 'mondo')
MIEI = base.percorso('canali.json')
_ONDA_RAI = 'https://www.raiplay.it/palinsesto/onAir.json'
_ONDA_MEDIASET = 'https://static3.mediasetplay.mediaset.it/apigw/nownext/%s.json'
VALE = 240                  # secondi prima di richiedere che cosa c'è in onda
_onda, _blocco = {}, threading.Lock()
_pluto = {}                 # i canali di Pluto TV già letti e di quando è il file


def canali():
    """Tutti i canali: prima quelli con il numero del telecomando, in fondo le TV dal mondo nell'ordine della scansione."""
    return sorted(catalogo._base().get('tv') or [], key=lambda c: (c['g'] in VICINE, c['g'] == 'locali', c.get('c') or 9999, c['n'].lower())) \
        + _di_pluto() + list(catalogo._base().get('mondo') or [])


def _di_pluto():
    """I canali di Pluto TV: li legge il servizio, perché cambiano secondo il Paese da cui ci si collega."""
    if not base.opzione('pluto') or not os.path.exists(pluto.TV):
        return []
    di_quando = os.path.getmtime(pluto.TV)
    if _pluto.get('quando') != di_quando:
        _pluto.update(quando=di_quando, canali=base.leggi(pluto.TV, {}).get('canali') or [])
    return _pluto['canali']


def trova(ident):
    return next((c for c in canali() if c['i'] == ident), None)


def miei():
    return base.leggi(MIEI, [])


def segna(ident, tieni):
    scelti = [i for i in miei() if i != ident]
    base.salva(MIEI, scelti + [ident] if tieni else scelti)


def del_gruppo(codice, tutti=None):
    tutti = canali() if tutti is None else tutti
    if codice == 'miei':
        scelti = miei()
        return sorted((c for c in tutti if c['i'] in scelti), key=lambda c: scelti.index(c['i']))
    if codice == 'nazionali':
        return [c for c in tutti if c['g'] not in VICINE + ESTERE + ('pluto',) and (c.get('c') or 999) < 100]
    if codice in VICINE + ESTERE + ('pluto',):
        return [c for c in tutti if c['g'] == codice]
    return [c for c in tutti if c.get('t') == codice] if codice != 'tutti' else tutti


TARDI = 22                  # un film che comincia dopo quest'ora interessa solo se si può vedere quando si vuole


def stasera(film):
    """I film di questa sera: prima quelli che sono anche in elenco, da vedere quando si vuole, poi quelli in onda a un'ora comoda."""
    oggi = [f for f in catalogo._base().get('stasera') or [] if trova(f['c'])]
    subito = list({f['k']: f for f in reversed(oggi) if f.get('k') in film and f['al'] > time.time() - 43200}.values())[::-1]
    return subito + [f for f in oggi if f.get('k') not in film and f['al'] > time.time() and 12 <= time.localtime(f['da']).tm_hour < TARDI]


def cerca(testo, massimo=5):
    """I canali che si chiamano come il testo: «focus», «rai 1», «canale 21»."""
    chiave = titoli.senza_accenti(testo)
    if len(chiave) < 2:
        return []
    trovati = [c for c in canali() if (titoli.senza_accenti(c['n']) + ' ').startswith(chiave + ' ') or titoli.senza_accenti(c['n']).replace(' ', '') == chiave.replace(' ', '')]
    return trovati[:massimo]


# --- che cosa c'è in onda --------------------------------------------------

def figura_rai(percorso):
    return 'https://www.raiplay.it/cropgd/640x360' + percorso if percorso.startswith('/') else percorso


def adesso(canale):
    """Il programma in onda già conosciuto: {'t': titolo, 'd': trama, 'da': inizio, 'a': fine, 'img': figura}, oppure vuoto."""
    if canale['g'] == 'pluto':
        ora = time.time()
        return next(({'t': t, 'd': d, 'da': da, 'a': a, 'img': img} for da, a, t, d, img in canale.get('p') or [] if da <= ora < a), {})
    programma = _onda.get(canale.get('o') or '') or {}
    return programma if programma.get('a', 0) > time.time() else {}


def _ora_di_oggi(testo):
    """«21:30» come secondi; un orario più avanti di quattro ore era di ieri sera."""
    ore, minuti = (int(x) for x in testo.split(':')[:2])
    oggi = list(time.localtime())
    oggi[3:6] = [ore, minuti, 0]
    quando = time.mktime(tuple(oggi[:8]) + (-1,))
    return quando - 86400 if quando > time.time() + 4 * 3600 else quando


def _leggi_rai():
    fuori = {}
    for c in rete.dati(_ONDA_RAI, attesa=8, tentativi=1).get('on_air') or []:
        v = c.get('currentItem') or {}
        try:
            ore, minuti, secondi = (int(x) for x in str(v.get('duration') or '01:00:00').split(':'))
            da = _ora_di_oggi(v.get('hour') or '')
        except ValueError:
            continue
        figura = str(v.get('image') or '')
        fuori[c.get('channel')] = {'t': str(v.get('name') or '').strip(), 'd': str(v.get('description') or '').strip(), 'da': da, 'a': da + ore * 3600 + minuti * 60 + secondi,
                                   'img': figura_rai(figura)}
    return fuori


def _leggi_mediaset(sigla):
    v = (rete.dati(_ONDA_MEDIASET % sigla, attesa=8, tentativi=1).get('response') or {}).get('currentListing') or {}
    figure = [f for f in ((v.get('program') or {}).get('thumbnails') or {}).values() if f.get('url') and (f.get('width') or 0) >= 480 and (f.get('width') or 0) > (f.get('height') or 0)]
    return {'t': str(v.get('mediasetlisting$epgTitle') or (v.get('program') or {}).get('title') or '').strip(), 'd': str(v.get('description') or '').strip(),
            'da': (v.get('startTime') or 0) / 1000, 'a': (v.get('endTime') or 0) / 1000, 'img': min(figure, key=lambda f: f['width'])['url'] if figure else ''}


def aggiorna_onda(elenco, pronto, vivo):
    """Chiede i programmi in onda dei canali dati. pronto(sigle) viene chiamato man mano che arrivano."""
    sigle, ora = {c['o']: c['g'] for c in elenco if c.get('o')}, time.time()
    vecchie = [s for s in sigle if ora - (_onda.get(s) or {}).get('letto', 0) > VALE]
    compiti = [None] if any(sigle[s] == 'rai' for s in vecchie) else []
    compiti += [s for s in vecchie if sigle[s] == 'mediaset']

    def lavora():
        while vivo():
            with _blocco:
                if not compiti:
                    return
                sigla = compiti.pop(0)
            try:
                arrivati = _leggi_rai() if sigla is None else {sigla: _leggi_mediaset(sigla)}
            except (rete.ErroreRete, AttributeError, TypeError, ValueError):
                continue
            for nome, programma in arrivati.items():
                _onda[nome] = dict(programma, letto=time.time())
            if vivo():
                pronto(list(arrivati))

    operai = [threading.Thread(target=lavora) for _ in range(min(4, len(compiti)))]
    for operaio in operai:
        operaio.daemon = True
        operaio.start()
    for operaio in operai:
        operaio.join(30)


# --- il flusso -------------------------------------------------------------

def flusso(canale):
    """Il flusso della diretta. Alza ErroreRete con il motivo, o raiplay.Protetto."""
    url = canale['u']
    if url.startswith('rai:'):
        return dict(raiplay.flusso('/dirette/%s.json' % url[4:], diretta=True), adattivo=True)
    if url.startswith('pluto:'):
        return pluto.flusso(url[6:], 'channel')
    if url.startswith('yt:'):
        return {'video': youtube.in_onda(canale)}
    nazionale = canale['g'] not in VICINE
    rete.testo(url, attesa=10, tentativi=2 if nazionale else 1)  # se non risponde si sa subito, e con il motivo
    # Le locali hanno flussi semplici e a volte imperfetti: il lettore interno di Kodi li digerisce meglio.
    return {'url': url, 'tipo': 'dash' if '.mpd' in url else 'hls', 'sottotitoli': [], 'adattivo': nazionale and not canale.get('k')}

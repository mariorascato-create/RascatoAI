"""Prova ogni fonte dal dispositivo e scrive un resoconto leggibile."""
import time

import xbmc
import xbmcaddon
import xbmcgui

from resources.lib import aggiorna, app, base, catalogo, componenti, elenco, esterno, rete, versione
from resources.lib.fonti import archivio_libero, arte, la7, mediaset, piattaforme, pluto, raiplay, tv

PROVATI = 4     # film provati per ogni fonte prima di dire che non va


def _film(sigla):
    voci = [(i, s) for i, s in catalogo.carica().items() if i.startswith(sigla + ':')]
    if not voci:
        raise rete.ErroreRete('nessun film in elenco')
    return voci


def _elenco():
    scheda = elenco._pubblicato()[1]
    fatto = time.strftime('%d/%m alle %H:%M', time.localtime(scheda.get('creato') or 0))
    return '%s film, scansione del %s' % (base.numero(scheda.get('film') or 0), fatto)


def _prova(sigla, chiedi, protetto):
    """Chiede il flusso di qualche film finché uno è pronto."""
    esiti = []
    for ident, scheda in _film(sigla)[:PROVATI]:
        try:
            flusso = chiedi(ident.split(':', 1)[1])
            if flusso['tipo'] == 'hls' and '#EXTM3U' not in rete.testo(flusso['url']):
                raise rete.ErroreRete('flusso non leggibile')
            return '«%s» pronto (%s)' % (scheda['t'], flusso['tipo'])
        except protetto:
            esiti.append('protetto')
        except rete.ErroreRete as e:
            esiti.append(str(e))
    if all(e == 'protetto' for e in esiti):
        return 'risponde; i film provati sono protetti e si aprono con la loro app'
    raise rete.ErroreRete('; '.join(dict.fromkeys(e for e in esiti if e != 'protetto')))


def _raiplay():
    return _prova('rai', lambda slug: raiplay.flusso(raiplay.scheda(slug)[1]), raiplay.Protetto)


def _la7():
    if not base.presente(componenti.LA7):
        raise componenti.ErroreComponente('manca il componente LA7 Play: si installa al primo film di LA7')
    return '%d film' % len(la7.elenco())


def _diretta(nomi):
    """Prova le dirette date e dice quali rispondono."""
    buone, male = [], []
    for nome in nomi:
        canale = next((c for c in tv.canali() if c['n'] == nome), None)
        try:
            if canale is None:
                raise rete.ErroreRete('non è in elenco')
            tv.flusso(canale)
            buone.append(nome)
        except (rete.ErroreRete, raiplay.Protetto) as e:
            chiuso = getattr(e, 'codice', 0) in (403, 451) and canale and canale['g'] not in tv.ESTERE
            male.append('%s: %s' % (nome, 'solo da una connessione italiana, senza VPN' if chiuso else e))
    if male:
        raise rete.ErroreRete('; '.join(male) + ('. Vanno: ' + ', '.join(buone) if buone else ''))
    return ', '.join(buone)


def _versione(addon_id):
    if not base.presente(addon_id):
        raise componenti.ErroreComponente('non installato')
    return 'versione ' + xbmcaddon.Addon(addon_id).getAddonInfo('version')


def _youtube():
    if base.su_android() and base.scelta('apri_youtube') == 1:
        presenti = esterno.installate()
        if not presenti:
            raise componenti.ErroreComponente('non riesco a leggere quali app ci sono')
        app = esterno.trova(esterno.YOUTUBE, presenti)
        if not app:
            raise componenti.ErroreComponente('manca la app YouTube: installala da Impostazioni, App gratuite per i film')
        return 'si apre nella sua app (%s)' % app
    if not base.presente(componenti.YOUTUBE):
        raise componenti.ErroreComponente('manca il componente YouTube: si installa al primo film di YouTube, o da Impostazioni')
    return 'dentro Kodi, ' + _versione(componenti.YOUTUBE)


def _liberi():
    """Chiede il primo byte di qualche film libero, finché una copia diretta risponde."""
    male = []
    for _, scheda in _film('lib')[:PROVATI]:
        try:
            rete.scarica(scheda['u'], solo_testa=True)
            return '«%s» pronto' % scheda['t']
        except rete.ErroreRete as e:
            male.append(str(e))
    raise rete.ErroreRete('; '.join(dict.fromkeys(male)))


def _pluto():
    if not any(i.startswith('pluto:') for i in catalogo.carica()):
        categorie = rete.dati(pluto.API + '?includeItems=false&deviceType=web&offset=400&page=1').get('categories') or []
        return 'risponde con %d sezioni; i suoi film arrivano in elenco entro qualche minuto' % len(categorie)
    return _prova('pluto', pluto.flusso, pluto.Protetto)


def _app():
    if not base.su_android():
        return 'sul PC si aprono i siti'
    presenti = esterno.installate()
    if not presenti:
        raise componenti.ErroreComponente('non riesco a leggere quali app ci sono')
    servono = [(nome, pacchetti) for codice, nome, pacchetti in app.servono() if codice != 'yt']
    servono += [(piattaforme.nome(c), piattaforme.SERVIZI[c][1]) for c in piattaforme.attive() if c != 'infinity']
    return '%s. Ne leggo %d in tutto' % (', '.join('%s %s' % (nome, 'c\'è' if esterno.trova(pacchetti, presenti) else 'manca') for nome, pacchetti in servono), len(presenti))


def _programma():
    scheda = versione.pubblicata()[1]
    return ('c\'è la versione %s' if versione.piu_nuova(scheda) else 'hai l\'ultima versione, in linea c\'è la %s') % scheda['versione']


PROVE = (
    ('Elenco dei film', _elenco),
    ('TV Rai', lambda: _diretta(('Rai 1', 'Rai Movie', 'Rai News 24'))),
    ('TV Mediaset', lambda: _diretta(('Canale 5', 'Iris', 'Focus'))),
    ('TV Discovery', lambda: _diretta(('Nove', 'DMAX', 'Real Time'))),
    ('TV8 e Cielo', lambda: _diretta(('TV8', 'Cielo'))),
    ('TV locali', lambda: _diretta(tuple(c['n'] for c in tv.del_gruppo('campania')[:3]))),
    ('Canali di Pluto TV', lambda: _diretta(tuple(c['n'] for c in tv.del_gruppo('pluto')[:3])) if tv.del_gruppo('pluto') else 'arrivano entro qualche minuto'),
    ('TV ucraine', lambda: _diretta(('24 Kanal', '1+1', 'Espreso'))),
    ('TV dal mondo', lambda: _diretta(('Nastojaščee Vremja', 'France 24', 'Al Jazeera English'))),
    ('RaiPlay', _raiplay),
    ('LA7', _la7),
    ('Mediaset Infinity', lambda: _prova('mds', mediaset.flusso, mediaset.Protetto)),
    ('ARTE', lambda: _prova('arte', arte.flusso, ())),
    ('YouTube', _youtube),
    ('Internet Archive', lambda: _prova('ia', archivio_libero.flusso, ())),
    ('Film liberi dai torrent', _liberi),
    ('Pluto TV', _pluto),
    ('InputStream Adaptive', lambda: _versione('inputstream.adaptive')),
    ('App per i film', _app),
    ('Aggiornamenti del programma', _programma),
)


def _riassunto():
    film, stato = catalogo.carica(), elenco.stato()
    conto = {}
    for ident in film:
        conto[catalogo.tipo(ident)] = conto.get(catalogo.tipo(ident), 0) + 1
    creato, visto = stato.get('creato') or 0, stato.get('controllato') or 0
    righe = ['Film in elenco: %s (%s)' % (base.numero(catalogo.quanti(film)), ', '.join('%s %s' % (nome, base.numero(conto[c])) for c, nome in catalogo.FONTI.items() if c in conto)),
             'Canali TV in elenco: %d' % catalogo.canali_tv(),
             'Ultima scansione: ' + (time.strftime('%d/%m alle %H:%M', time.localtime(creato)) if creato else 'uso l\'elenco arrivato con il programma'),
             'Ultimo controllo da qui: ' + (time.strftime('%d/%m alle %H:%M', time.localtime(visto)) if visto else 'non ancora fatto'),
             'Pluto TV letto: ' + (time.strftime('%d/%m alle %H:%M', time.localtime(base.leggi(aggiorna.STATO, {}).get('letto') or 0)) if base.leggi(aggiorna.STATO, {}).get('letto') else 'non ancora'),
             'Film nascosti: %d' % len(base.leggi(catalogo.TOLTI, {}))]
    for problema in stato.get('problemi') or []:
        righe.append('La scansione segnala: %s' % problema)
    return righe


def esegui():
    finestra = xbmcgui.DialogProgress()
    finestra.create(base.NOME, 'Controllo le fonti...')
    righe = ['%s %s' % (base.NOME, base.VERSIONE),
             'Kodi %s, %s' % (xbmc.getInfoLabel('System.BuildVersion').split(' ')[0],
                              next((nome for nome in ('Android', 'Windows', 'OSX', 'Linux')
                                    if xbmc.getCondVisibility('System.Platform.' + nome)), 'altro sistema')), '']
    for posto, (nome, prova) in enumerate(PROVE):
        if finestra.iscanceled():
            righe.append('Controllo interrotto.')
            break
        finestra.update(int(posto * 100 / len(PROVE)), nome)
        try:
            righe.append('[COLOR FF35D9E6]OK[/COLOR]  %s: %s' % (nome, prova()))
        except Exception as e:  # qualunque errore deve finire nel resoconto
            base.registra('Controllo', nome, e)
            righe.append('[COLOR FFF6A21A]NO[/COLOR]  %s: %s' % (nome, e))
    finestra.close()
    righe += [''] + _riassunto()
    xbmcgui.Dialog().textviewer('Controllo funzionamento', '\n'.join(righe))

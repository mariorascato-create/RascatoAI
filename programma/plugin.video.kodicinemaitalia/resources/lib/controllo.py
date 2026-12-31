"""Prova ogni fonte dal dispositivo e scrive un resoconto leggibile."""
import time

import xbmc
import xbmcaddon
import xbmcgui

from resources.lib import aggiorna, base, catalogo, componenti, elenco, esterno, rete, versione
from resources.lib.fonti import archivio_libero, arte, la7, mediaset, piattaforme, pluto, raiplay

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


def _versione(addon_id):
    if not base.presente(addon_id):
        raise componenti.ErroreComponente('non installato')
    return 'versione ' + xbmcaddon.Addon(addon_id).getAddonInfo('version')


def _youtube():
    if base.su_android() and base.scelta('apri_youtube') != 2:
        app = esterno.trova(esterno.YOUTUBE, 'YouTube')
        if not app:
            raise componenti.ErroreComponente('non trovo la app YouTube: installala dal negozio delle app')
        return 'si apre nella sua app'
    return 'dentro Kodi, ' + _versione(componenti.YOUTUBE)


def _pluto():
    categorie = rete.dati(pluto.API + '?includeItems=false&deviceType=web&offset=400&page=1').get('categories') or []
    return '%d sezioni' % len(categorie)


def _app():
    if not base.su_android():
        return 'sul PC si aprono i siti'
    presenti = esterno.installate()
    return ', '.join('%s %s' % (piattaforme.nome(c), 'sì' if esterno.trova(s[1], piattaforme.nome(c), presenti) else 'no') for c, s in piattaforme.SERVIZI.items())


def _programma():
    scheda = versione.pubblicata()[1]
    return ('c\'è la versione %s' if versione.piu_nuova(scheda) else 'hai l\'ultima versione, in linea c\'è la %s') % scheda['versione']


PROVE = (
    ('Elenco dei film', _elenco),
    ('RaiPlay', _raiplay),
    ('LA7', _la7),
    ('Mediaset Infinity', lambda: _prova('mds', mediaset.flusso, mediaset.Protetto)),
    ('ARTE', lambda: _prova('arte', arte.flusso, ())),
    ('YouTube', _youtube),
    ('Internet Archive', lambda: _prova('ia', archivio_libero.flusso, ())),
    ('Pluto TV', _pluto),
    ('InputStream Adaptive', lambda: _versione('inputstream.adaptive')),
    ('App in abbonamento', _app),
    ('Aggiornamenti del programma', _programma),
)


def _riassunto():
    film, stato = catalogo.carica(), elenco.stato()
    conto = {}
    for ident in film:
        conto[catalogo.tipo(ident)] = conto.get(catalogo.tipo(ident), 0) + 1
    creato, visto = stato.get('creato') or 0, stato.get('controllato') or 0
    righe = ['Film in elenco: %s (%s)' % (base.numero(len(film)), ', '.join('%s %s' % (nome, base.numero(conto[c])) for c, nome in catalogo.FONTI.items() if c in conto)),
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

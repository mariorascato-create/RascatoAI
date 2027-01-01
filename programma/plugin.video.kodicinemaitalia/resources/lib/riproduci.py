"""Fa partire il film. Se una fonte non risponde prova le altre che hanno lo stesso film."""
import json
import time
import urllib.parse

import xbmc
import xbmcgui
import xbmcplugin

from resources.lib import base, catalogo, componenti, esterno, rete, voci
from resources.lib.fonti import archivio_libero, arte, la7, mediaset, pluto, rakuten, raiplay, tv, wedotv, youtube

ADATTIVO = 'inputstream.adaptive'
_PAGINE = {'rai': raiplay, 'yt': youtube, 'la7': la7, 'ia': archivio_libero, 'pluto': pluto, 'arte': arte, 'rak': rakuten, 'wedo': wedotv}
RAIPLAY_APP = ('it.rainet.androidtv', 'it.rainet')


class NonDisponibile(Exception):
    """finito: vero se la fonte ha detto che il film non c'è più."""

    def __init__(self, motivo, finito=False):
        super().__init__(motivo)
        self.finito = finito


class Annullato(Exception):
    pass


class Altrove(Exception):
    """Il film si apre fuori da Kodi, nella sua app."""


def _spiega(errore, fonte):
    """Il motivo in parole semplici; quello tecnico resta nel registro."""
    codice = getattr(errore, 'codice', None)
    if codice in (404, 410):
        return fonte + ' non ha più questo film.'
    if codice in (401, 403, 451):
        return fonte + ' non permette la visione da questa connessione. Serve una connessione italiana, senza VPN.'
    if codice == 0:
        return fonte + ' non risponde. Controlla la connessione.'
    return '%s: %s.' % (fonte, errore) if codice is None else fonte + ' ha un problema momentaneo. Riprova più tardi.'


def pagina(ident, scheda=None):
    tipo, codice = ident.split(':', 1)
    return mediaset.pagina(codice, scheda) if tipo == 'mds' else _PAGINE[tipo].pagina(codice)


def apri_fuori(ident, scheda=None):
    """Apre il film nella sua app (Android, Fire TV) o nel sito (PC)."""
    tipo = ident.split(':', 1)[0]
    if tipo == 'mds':
        esterno.apri([pagina(ident, scheda or catalogo.carica(con_tolti=True).get(ident))], mediaset.APP, 'Mediaset Infinity')
    elif tipo == 'yt':
        esterno.apri([pagina(ident)], esterno.YOUTUBE, 'YouTube')
    elif tipo in ('rak', 'wedo', 'pluto'):
        esterno.apri([pagina(ident)], _PAGINE[tipo].APP, catalogo.FONTI[tipo])
    else:
        esterno.apri([pagina(ident)])


def _adattivo():
    """Vero se InputStream Adaptive è pronto. Su Fire Stick e telefono è già dentro Kodi, ma spesso è spento: lo accende."""
    if not base.presente(ADATTIVO) and xbmc.getCondVisibility('System.HasAddon(%s)' % ADATTIVO):
        try:
            componenti.kodi('Addons.SetAddonEnabled', {'addonid': ADATTIVO, 'enabled': True})
            base.registra('Componenti', 'acceso InputStream Adaptive')
        except componenti.ErroreComponente as e:
            base.registra('Componenti', 'InputStream Adaptive resta spento', e)
    return base.presente(ADATTIVO)


def _diretto(scheda, ident, flusso):
    """Prepara un flusso che Kodi riproduce da solo."""
    voce = voci.film(ident, scheda)
    url, agente = flusso['url'], 'User-Agent=' + urllib.parse.quote(rete.AGENTE)
    _prepara(voce, flusso, agente)
    voce.setPath(url + '|' + agente)
    return voce


def _prepara(voce, flusso, agente):
    """Dice a Kodi con che cosa leggere il flusso."""
    if flusso['tipo'] in ('hls', 'dash') and flusso.get('adattivo', True) and _adattivo():
        voce.setProperty('inputstream', ADATTIVO)
        voce.setProperty(ADATTIVO + '.stream_headers', agente)
        if base.versione_kodi() >= 20:
            voce.setProperty(ADATTIVO + '.manifest_headers', agente)
        if base.versione_kodi() < 21:
            voce.setProperty(ADATTIVO + '.manifest_type', 'mpd' if flusso['tipo'] == 'dash' else 'hls')
    elif flusso['tipo'] == 'dash':
        raise NonDisponibile('manca il componente InputStream Adaptive')
    if flusso['tipo'] != 'file':
        voce.setMimeType('application/dash+xml' if flusso['tipo'] == 'dash' else 'application/vnd.apple.mpegurl')
        voce.setContentLookup(False)
    if flusso.get('sottotitoli') and base.opzione('sottotitoli', False):
        voce.setSubtitles(flusso['sottotitoli'])


def _delegato(scheda, ident, addon_id, indirizzo, motivo):
    """Affida il film a un altro componente di Kodi, installandolo se manca."""
    if not base.presente(addon_id) and not componenti.chiedi_e_installa([addon_id], motivo):
        raise Annullato()
    voce = voci.film(ident, scheda)
    voce.setPath(indirizzo)
    return voce


def _da_raiplay(ident, scheda):
    try:
        _, percorso = raiplay.scheda(ident[4:])
        if not percorso:
            raise NonDisponibile('RaiPlay non indica il video di questo film')
        return _diretto(scheda, ident, raiplay.flusso(percorso))
    except raiplay.Protetto as e:
        return _delegato(scheda, ident, componenti.RAI, 'plugin://%s/?%s' % (componenti.RAI, urllib.parse.urlencode(
            {'mode': 'play', 'path_id': e.percorso})), 'Questo film di RaiPlay è protetto.')


def _da_la7(ident, scheda):
    return _delegato(scheda, ident, componenti.LA7, la7.riproduci_con_kodi(ident[4:], scheda.get('t', ''), scheda.get('img', '')),
                     'Questo film è su LA7.')


def _da_mediaset(ident, scheda):
    try:
        return _diretto(scheda, ident, mediaset.flusso(ident[4:]))
    except mediaset.Protetto:
        raise Altrove()


def _da_arte(ident, scheda):
    return _diretto(scheda, ident, arte.flusso(ident[5:]))


def _da_archivio(ident, scheda):
    return _diretto(scheda, ident, archivio_libero.flusso(ident[3:]))


def _da_libero(ident, scheda):
    """Un film con il torrent autorizzato: si apre la copia diretta che la scansione ha ricavato dal torrent."""
    if not scheda.get('u'):
        raise NonDisponibile('manca l\'indirizzo del video')
    voce = _diretto(scheda, ident, {'url': scheda['u'], 'tipo': 'hls' if '.m3u8' in scheda['u'] else 'file'})
    if scheda.get('sub'):
        voce.setSubtitles([scheda['sub']])
    return voce


def _da_youtube(ident, scheda):
    if youtube.esiste(ident[3:]) is False:
        raise NonDisponibile('YouTube non ha più il film', True)
    if in_app(ident):
        raise Altrove()
    componenti.configura_youtube()
    return _delegato(scheda, ident, componenti.YOUTUBE, youtube.riproduci_con_kodi(ident[3:]), 'Questo film è su YouTube.')


def _da_pluto(ident, scheda):
    raise Altrove()


_FONTI = {'rai': _da_raiplay, 'la7': _da_la7, 'mds': _da_mediaset, 'arte': _da_arte, 'ia': _da_archivio, 'yt': _da_youtube, 'pluto': _da_pluto, 'rak': _da_pluto, 'wedo': _da_pluto,
          'lib': _da_libero}


def guarda_canale(maniglia, ident):
    """Risponde a Kodi con la diretta di un canale."""
    canale = tv.trova(ident)
    if not canale:
        _rispondi(maniglia)
        base.avvisa('Questo canale non è più in elenco.')
        return
    base.appunto('avvio', int(time.time()))
    base.appunto('in_visione', '')
    voce = voci.canale(canale)
    try:
        if canale['u'].startswith('la7:'):
            if not base.presente(componenti.LA7) and not componenti.chiedi_e_installa([componenti.LA7], 'Per vedere %s in diretta.' % canale['n']):
                raise Annullato()
            voce.setPath('plugin://%s/?mode=diretta_%s' % (componenti.LA7, canale['u'][4:]))
        else:
            flusso, agente = tv.flusso(canale), 'User-Agent=' + urllib.parse.quote(rete.AGENTE)
            _prepara(voce, flusso, agente)
            if 'skycdn' in flusso['url'] and '?' in flusso['url']:  # il lasciapassare serve anche per i pezzi del flusso
                voce.setProperty(ADATTIVO + '.stream_params', flusso['url'].split('?', 1)[1])
            voce.setPath(flusso['url'] + '|' + agente)
    except Annullato:
        _rispondi(maniglia)
        return
    except raiplay.Protetto as e:
        _rispondi(maniglia)
        if xbmcgui.Dialog().yesno(base.NOME, 'In questo momento la Rai trasmette un programma protetto su %s.[CR][CR]Lo apro fuori da Kodi?' % canale['n'], nolabel='No', yeslabel='Apri'):
            esterno.apri([raiplay.BASE + str(e.percorso).replace('.json', '')], RAIPLAY_APP, 'RaiPlay')
        return
    except (NonDisponibile, rete.ErroreRete, componenti.ErroreComponente, OSError, ValueError, KeyError, RuntimeError, TypeError, AttributeError) as e:
        base.registra('TV', canale['n'], e)
        _rispondi(maniglia)
        codice = getattr(e, 'codice', None)
        motivo = 'Si vede solo da una connessione italiana, senza VPN.' if codice in (401, 403, 451) or 'Italia' in str(e) else \
            'Controlla la connessione, oppure riprova più tardi.' if codice == 0 else 'In questo momento non trasmette. Riprova più tardi.'
        xbmcgui.Dialog().ok(base.NOME, '«%s» non si apre.[CR][CR]%s' % (canale['n'], motivo))
        return
    _rispondi(maniglia, voce)


def in_app(ident):
    """Vero se questo film si apre fuori da Kodi. YouTube: sulla TV e sul telefono nella sua app, sul PC qui dentro."""
    if ident.startswith(('pluto:', 'rak:', 'wedo:')):
        return True
    if not ident.startswith('yt:'):
        return False
    scelta = base.scelta('apri_youtube')
    return scelta == 1 or scelta == 0 and base.su_android()


def _rispondi(maniglia, voce=None):
    if maniglia >= 0:
        xbmcplugin.setResolvedUrl(maniglia, voce is not None, voce or xbmcgui.ListItem())


def guarda(maniglia, ident):
    """Risponde a Kodi con il film da riprodurre."""
    film = json.loads(base.appunto('scelto') or '{}')  # la grafica cinema passa la scheda già pronta
    if ident not in film:
        film = catalogo.carica(con_tolti=True)
    scheda = film.get(ident) or catalogo.preferiti().get(ident) or catalogo.visti().get(ident)
    if not scheda:
        _rispondi(maniglia)
        base.avvisa('Questo film non è più in elenco.')
        return
    base.appunto('scelto', '')
    # Da qui la rete serve tutta al film: gli aggiornamenti si fermano.
    base.appunto('avvio', int(time.time()))
    motivi, tolto = [], False
    copie = [ident] + [i for i in catalogo.altre_copie(film, ident, scheda) if i != ident][:4]
    for candidato in copie:
        dati = film.get(candidato) or scheda
        nome = catalogo.FONTI.get(catalogo.tipo(candidato), 'La fonte')
        try:
            voce = _FONTI[catalogo.tipo(candidato)](candidato, dati)
        except Annullato:
            _rispondi(maniglia)
            return
        except Altrove:
            _rispondi(maniglia)
            if candidato != ident and not xbmcgui.Dialog().yesno(
                    base.NOME, '%s[CR][CR]Lo stesso film è su %s: lo apro lì?' % ('[CR]'.join(motivi[:2]), nome), nolabel='No', yeslabel='Apri'):
                return
            catalogo.segna_visto(ident, scheda)
            apri_fuori(candidato, dati)
            return
        except (NonDisponibile, rete.ErroreRete, componenti.ErroreComponente, OSError, ValueError, KeyError, RuntimeError, TypeError, AttributeError) as e:
            base.registra('Riproduzione', '%s da %s' % (dati.get('t'), nome), e)
            motivi.append(_spiega(e, nome))
            if getattr(e, 'finito', False) or getattr(e, 'codice', 0) in (404, 410):
                catalogo.togli(candidato, 'finito')
                tolto = tolto or candidato == ident
            continue
        catalogo.segna_visto(ident, scheda)
        base.appunto('in_visione', candidato)
        _rispondi(maniglia, voce)
        return
    _rispondi(maniglia)
    messaggio = '«%s» non parte.[CR]%s%s' % (scheda.get('t'), '[CR]'.join(motivi[:3]), '[CR][CR]L\'ho tolto dall\'elenco.' if tolto else '')
    if not tolto and catalogo.tipo(ident) in ('rai', 'la7', 'mds', 'arte'):
        if xbmcgui.Dialog().yesno(base.NOME, messaggio + '[CR][CR]Provo ad aprirlo fuori da Kodi?', nolabel='No', yeslabel='Apri'):
            apri_fuori(ident, scheda)
    else:
        xbmcgui.Dialog().ok(base.NOME, messaggio)

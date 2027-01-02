"""Fa partire il film. Se una fonte non risponde prova le altre che hanno lo stesso film."""
import json
import re
import time
import urllib.parse

import xbmc
import xbmcaddon
import xbmcgui
import xbmcplugin

from resources.lib import base, catalogo, componenti, esterno, rete, voci
from resources.lib.fonti import archivio_libero, arte, la7, mediaset, piattaforme, pluto, rakuten, raiplay, tv, wedotv, youtube

ADATTIVO = 'inputstream.adaptive'
_PAGINE = {'rai': raiplay, 'yt': youtube, 'la7': la7, 'ia': archivio_libero, 'pluto': pluto, 'arte': arte, 'rak': rakuten, 'wedo': wedotv}
RAIPLAY_APP = ('it.rainet.androidtv', 'it.rainet')


class NonDisponibile(Exception):
    """finito: vero se la fonte ha detto che il film non c'è più."""

    def __init__(self, motivo, finito=False):
        super().__init__(motivo)
        self.finito = finito


class Altrove(Exception):
    """Il film si apre fuori da Kodi, nella sua app."""


class Serve(Exception):
    """Manca il componente di Kodi che fa vedere il film."""

    def __init__(self, componente, motivo):
        super().__init__(motivo)
        self.componente, self.motivo = componente, motivo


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
    if tipo == 'mds':
        return mediaset.pagina(codice, scheda)
    if tipo in catalogo.ABBONAMENTI:
        return piattaforme.SERVIZI[catalogo.ABBONAMENTI[tipo]][2]
    return (scheda or {}).get('u') or '' if tipo == 'lib' else _PAGINE[tipo].pagina(codice)


def app(ident):
    """(pacchetti, nome) dell'app che fa vedere questo film fuori da Kodi; vuoti se non ne ha una."""
    tipo = catalogo.tipo(ident)
    if tipo in catalogo.ABBONAMENTI:
        return piattaforme.SERVIZI[catalogo.ABBONAMENTI[tipo]][1], piattaforme.app_di(catalogo.ABBONAMENTI[tipo])
    pacchetti = {'yt': esterno.YOUTUBE, 'mds': mediaset.APP, 'rai': RAIPLAY_APP}.get(tipo) or getattr(_PAGINE.get(tipo), 'APP', ())
    return pacchetti, catalogo.FONTI[tipo] if pacchetti else ''


def _indirizzi(ident, scheda):
    """Gli indirizzi del film per la sua app: prima quello che capisce la app da TV, poi quello del sito."""
    per_tv = getattr(_PAGINE.get(catalogo.tipo(ident)), 'per_tv', None)
    return ([per_tv(ident.split(':', 1)[1])] if per_tv and base.su_android() else []) + [pagina(ident, scheda)]


def manca_app(ident, adesso=True):
    """Vero se questo film si apre in un'app che sul dispositivo non c'è."""
    return in_app(ident) and esterno.manca(app(ident)[0], esterno.installate(adesso))


def apri_fuori(ident, scheda=None, qui=True):
    """Apre il film nella sua app (Android, Fire TV) o nel sito (PC). Vero se si è aperto.

    qui: a chi ha scelto la app YouTube, se manca, si può proporre anche la visione dentro Kodi.
    """
    scheda = scheda or catalogo.carica(con_tolti=True).get(ident) or catalogo.preferiti().get(ident) or catalogo.visti().get(ident) or {}
    if catalogo.tipo(ident) in catalogo.ABBONAMENTI:
        return piattaforme.apri_film(catalogo.ABBONAMENTI[catalogo.tipo(ident)], scheda)
    pacchetti, nome = app(ident)
    esito = esterno.apri(_indirizzi(ident, scheda), pacchetti, nome, qui=qui and catalogo.tipo(ident) == 'yt' and base.scelta('apri_youtube') == 1)
    if esito == esterno.QUI:
        xbmcaddon.Addon(base.ID).setSetting('apri_youtube', '0')
        base.appunto('scelto', json.dumps({ident: scheda}))
        xbmc.executebuiltin('PlayMedia("%s")' % voci.indirizzo(azione='guarda', id=ident))
    return esito == esterno.APERTA


def non_parte(ident, da, guasto):
    """Un film o un canale non è partito: cerca il perché, lo annota e lo dice, con la strada per vederlo lo stesso."""
    perche = esterno.errori_di_kodi(da)
    base.registra('Riproduzione', '%s non è partito dentro Kodi: %s' % (ident, perche or 'Kodi non dice perché'))
    if guasto:     # al posto del «Riproduzione non riuscita» di Kodi, che non dice perché né che cosa fare
        xbmc.executebuiltin('Dialog.Close(okdialog,true)', True)
    if ident.startswith('tv:'):
        canale = tv.trova(ident[3:]) or {}
        motivo = '«%s» in questo momento non parte.' % canale.get('n', 'Il canale')
        if canale.get('u', '').startswith('yt:') and base.appunto('diretta'):
            proponi_app('yt:' + base.appunto('diretta'), motivo)
        else:
            xbmcgui.Dialog().ok(base.NOME, motivo + '[CR][CR]Riprova più tardi, o scegli un altro canale.')
        return
    if ident.startswith('yt:') and esterno.rifiuto_di_youtube(da) == 'paese':
        _bloccato_in_italia(ident)
        return
    motivo = 'Questo film non parte dentro Kodi.'
    if ident.startswith('mds:') and re.search(r'drm|licen[sc]e|widevine|decrypt|protect|encrypt', perche, re.I):
        catalogo.segna_protezioni({ident: 1})
        motivo = 'Mediaset protegge questo film: dentro Kodi non può partire.'
    proponi_app(ident, motivo)


def _bloccato_in_italia(ident):
    """Chi ha caricato il film su YouTube non lo fa vedere qui: si toglie dall'elenco e, se c'è, parte un'altra copia."""
    film = catalogo.carica(ogni_epoca=True)
    scheda = film.get(ident) or catalogo.visti().get(ident) or {}
    catalogo.togli(ident, 'estero')
    copie = [i for i in catalogo.altre_copie(film, ident, scheda) if i != ident and i in film]
    copia = next((i for i in copie if catalogo.dentro_kodi(i) and catalogo.tipo(i) != 'yt'), copie[0] if copie else '')
    if not copia:
        xbmcgui.Dialog().ok(base.NOME, '«%s» su YouTube non si vede in Italia: chi l\'ha caricato lo blocca.[CR][CR]L\'ho tolto dall\'elenco.' % (scheda.get('t') or 'Questo film'))
        return
    base.avvisa('Su YouTube in Italia è bloccato: lo apro da %s.' % catalogo.FONTI[catalogo.tipo(copia)], durata=6000)
    base.appunto('scelto', json.dumps({copia: film[copia]}))
    if in_app(copia):
        guarda(-1, copia)
    else:
        xbmc.executebuiltin('PlayMedia("%s")' % voci.indirizzo(azione='guarda', id=copia))


def proponi_app(ident, motivo):
    """Il film qui dentro non va: propone di aprirlo nella sua app, o di installarla se manca."""
    pacchetti, nome = app(ident)
    if not pacchetti:
        xbmcgui.Dialog().ok(base.NOME, '%s[CR][CR]Riprova più tardi: il motivo è scritto in Impostazioni, Registro errori.' % motivo)
    elif base.su_android() and esterno.manca(pacchetti):
        if xbmcgui.Dialog().yesno(base.NOME, '%s[CR][CR]Si vede nella app %s, gratuita, che qui manca. La installo?' % (motivo, nome), nolabel='No', yeslabel='Installa', autoclose=90000, **base.subito_si()):
            xbmc.executebuiltin('PlayerControl(Stop)')
            esterno.negozio(pacchetti, nome)
    elif xbmcgui.Dialog().yesno(base.NOME, '%s[CR][CR]Lo apro %s?' % (motivo, 'nella app ' + nome if base.su_android() else 'nel sito di ' + nome), nolabel='No', yeslabel='Apri', autoclose=90000, **base.subito_si()):
        xbmc.executebuiltin('PlayerControl(Stop)')
        apri_fuori(ident, qui=False)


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
    """Affida il film a un altro componente di Kodi."""
    if not base.presente(addon_id):
        raise Serve(addon_id, motivo)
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
        flusso = mediaset.flusso(ident[4:])
    except mediaset.Protetto:
        catalogo.segna_protezioni({ident: 1})     # la prossima volta la scheda lo dice subito
        raise Altrove()
    catalogo.segna_protezioni({ident: 0})
    return _diretto(scheda, ident, flusso)


def _da_wedotv(ident, scheda):
    return _diretto(scheda, ident, wedotv.flusso(ident[5:]))


def _da_arte(ident, scheda):
    return _diretto(scheda, ident, arte.flusso(ident[5:]))


def _da_archivio(ident, scheda):
    """Si apre la copia diretta ricavata dal torrent; se l'Archivio l'ha spostata si cerca quella di oggi."""
    url = scheda.get('u') or ''
    try:
        if url:
            rete.scarica(url, attesa=6, tentativi=1, solo_testa=True)
    except rete.ErroreRete:
        url = ''
    return _diretto(scheda, ident, {'url': url, 'tipo': 'file'} if url else archivio_libero.flusso(ident[3:]))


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
    _adattivo()     # senza, i film di YouTube si vedono ma non si sentono
    if base.presente(componenti.YOUTUBE):
        componenti.configura_youtube()
    return _delegato(scheda, ident, componenti.YOUTUBE, youtube.riproduci_con_kodi(ident[3:]), 'I film di YouTube si vedono dentro Kodi.')


def _da_pluto(ident, scheda):
    try:
        return _diretto(scheda, ident, pluto.flusso(ident[6:]))
    except pluto.Protetto:
        raise Altrove()


def _solo_app(ident, scheda):
    raise Altrove()


_FONTI = {'rai': _da_raiplay, 'la7': _da_la7, 'mds': _da_mediaset, 'arte': _da_arte, 'ia': _da_archivio, 'yt': _da_youtube, 'pluto': _da_pluto, 'rak': _solo_app, 'wedo': _da_wedotv,
          'lib': _da_libero, 'nfx': _solo_app, 'prv': _solo_app, 'dsn': _solo_app, 'ifp': _solo_app}


def guarda_canale(maniglia, ident):
    """Risponde a Kodi con la diretta di un canale."""
    canale = tv.trova(ident)
    if not canale:
        _rispondi(maniglia)
        base.avvisa('Questo canale non è più in elenco.')
        return
    base.appunto('avvio', int(time.time()))
    base.appunto('in_visione', '')
    base.appunto('partenza', '')
    voce = voci.canale(canale)
    try:
        if canale['u'].startswith('la7:'):
            if not base.presente(componenti.LA7):
                raise Serve(componenti.LA7, 'Per vedere %s in diretta.' % canale['n'])
            voce.setPath('plugin://%s/?mode=diretta_%s' % (componenti.LA7, canale['u'][4:]))
        elif canale['u'].startswith('yt:'):
            video = tv.flusso(canale)['video']
            base.appunto('diretta', video)
            if base.scelta('apri_youtube') == 1:
                _rispondi(maniglia)
                apri_fuori('yt:' + video, {'t': canale['n']})
                return
            _adattivo()
            if not base.presente(componenti.YOUTUBE):
                raise Serve(componenti.YOUTUBE, '%s trasmette su YouTube.' % canale['n'])
            componenti.configura_youtube()
            voce.setPath(youtube.riproduci_con_kodi(video))
        else:
            flusso, agente = tv.flusso(canale), 'User-Agent=' + urllib.parse.quote(rete.AGENTE)
            _prepara(voce, flusso, agente)
            if 'skycdn' in flusso['url'] and '?' in flusso['url']:  # il lasciapassare serve anche per i pezzi del flusso
                voce.setProperty(ADATTIVO + '.stream_params', flusso['url'].split('?', 1)[1])
            voce.setPath(flusso['url'] + '|' + agente)
    except Serve as e:
        _installa_e_riparti(maniglia, e, azione='canale', id=ident)
        return
    except pluto.Protetto:
        _rispondi(maniglia)
        if xbmcgui.Dialog().yesno(base.NOME, '«%s» in questo momento è protetto: si vede solo nella app Pluto TV, gratuita.[CR][CR]La apro?' % canale['n'], nolabel='No', yeslabel='Apri'):
            esterno.apri(['https://pluto.tv/it/live-tv/' + canale['u'][6:]], pluto.APP, 'Pluto TV')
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
        motivo = 'Chi lo trasmette non lo apre da questa connessione.' if codice in (401, 403, 451) and canale['g'] in tv.ESTERE else \
            'Si vede solo da una connessione italiana, senza VPN.' if codice in (401, 403, 451) or 'Italia' in str(e) else \
            'Controlla la connessione, oppure riprova più tardi.' if codice == 0 else 'In questo momento non trasmette. Riprova più tardi.'
        xbmcgui.Dialog().ok(base.NOME, '«%s» non si apre.[CR][CR]%s' % (canale['n'], motivo))
        return
    base.appunto('in_visione', 'tv:' + ident)
    base.appunto('partenza', time.time())
    _rispondi(maniglia, voce)


def in_app(ident):
    """Vero se questo film si apre fuori da Kodi. YouTube si vede qui dentro, se chi guarda non preferisce la sua app."""
    return catalogo.tipo(ident) in catalogo.FUORI or ident.startswith('yt:') and base.scelta('apri_youtube') == 1 or catalogo.protetto(ident)


def _rispondi(maniglia, voce=None):
    if maniglia >= 0:
        xbmcplugin.setResolvedUrl(maniglia, voce is not None, voce or xbmcgui.ListItem())


def _installa_e_riparti(maniglia, manca, **di_nuovo):
    """Installa il componente che manca e fa ripartire la richiesta. Falso se non si è riusciti a installarlo.

    Prima si risponde a Kodi: se resta in attesa del film mentre installa, si blocca.
    """
    _rispondi(maniglia)
    xbmc.sleep(400)
    esito = componenti.chiedi_e_installa([manca.componente], manca.motivo)
    if esito:
        xbmc.executebuiltin('PlayMedia("%s")' % voci.indirizzo(**di_nuovo))
    return esito is not False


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
    base.appunto('partenza', '')
    # Da qui la rete serve tutta al film: gli aggiornamenti si fermano.
    base.appunto('avvio', int(time.time()))
    motivi, tolto = [], False
    copie = [ident] + [i for i in catalogo.altre_copie(film, ident, scheda) if i != ident][:4]
    for candidato in copie:
        dati = film.get(candidato) or scheda
        nome = catalogo.FONTI.get(catalogo.tipo(candidato), 'La fonte')
        try:
            voce = _FONTI[catalogo.tipo(candidato)](candidato, dati)
        except Serve as e:
            base.appunto('scelto', json.dumps({candidato: dati}))
            if not _installa_e_riparti(maniglia, e, azione='guarda', id=candidato) and e.componente == componenti.YOUTUBE:
                apri_fuori(candidato, dati)
            return
        except Altrove:
            _rispondi(maniglia)
            if candidato != ident and not xbmcgui.Dialog().yesno(
                    base.NOME, '%s[CR][CR]Lo stesso film è su %s: lo apro lì?' % ('[CR]'.join(motivi[:2]), nome), nolabel='No', yeslabel='Apri'):
                return
            if apri_fuori(candidato, dati):
                catalogo.segna_visto(ident, scheda)
            return
        except (NonDisponibile, rete.ErroreRete, componenti.ErroreComponente, OSError, ValueError, KeyError, RuntimeError, TypeError, AttributeError) as e:
            base.registra('Riproduzione', '%s da %s' % (dati.get('t'), nome), e)
            motivi.append(_spiega(e, nome))
            if getattr(e, 'finito', False) or getattr(e, 'codice', 0) in (404, 410):
                catalogo.togli(candidato, 'finito')
                tolto = tolto or candidato == ident
            continue
        if maniglia < 0:  # si cercava un'app, ma la copia buona si vede qui: la fa partire Kodi
            base.appunto('scelto', json.dumps({candidato: dati}))
            xbmc.executebuiltin('PlayMedia("%s")' % voci.indirizzo(azione='guarda', id=candidato))
            return
        catalogo.segna_visto(ident, scheda)
        base.appunto('in_visione', candidato)
        base.appunto('partenza', time.time())     # il servizio controlla che parta davvero
        _rispondi(maniglia, voce)
        return
    _rispondi(maniglia)
    messaggio = '«%s» non parte.[CR]%s%s' % (scheda.get('t'), '[CR]'.join(motivi[:3]), '[CR][CR]L\'ho tolto dall\'elenco.' if tolto else '')
    if not tolto and catalogo.tipo(ident) in ('rai', 'la7', 'mds', 'arte', 'pluto'):
        if xbmcgui.Dialog().yesno(base.NOME, messaggio + '[CR][CR]Provo ad aprirlo fuori da Kodi?', nolabel='No', yeslabel='Apri'):
            apri_fuori(ident, scheda)
    else:
        xbmcgui.Dialog().ok(base.NOME, messaggio)

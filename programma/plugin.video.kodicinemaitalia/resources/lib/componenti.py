"""Rapporti con gli altri componenti di Kodi: installarli, configurarli, leggere le loro cartelle."""
import json
import re
import time

import xbmc
import xbmcaddon
import xbmcgui

from resources.lib import base

YOUTUBE = 'plugin.video.youtube'
LA7 = 'plugin.video.rivedila7'
RAI = 'plugin.video.raitv'
NOMI = {YOUTUBE: 'YouTube', LA7: 'LA7 Play', RAI: 'Rai Play'}
# Data dalla quale il componente YouTube considera già fatta la sua configurazione guidata.
_GUIDA_YOUTUBE = 1767970800
# Fino a questa versione, da agosto 2026, i film in MPEG-DASH partono e poi si bloccano: i server di YouTube rifiutano i dati.
# Succede ancora con le prove della 8 (dicembre 2026). In HLS invece vanno, ma l'audio c'è solo con InputStream Adaptive.
_YOUTUBE_SI_BLOCCA = (8, 99, 99)
_MODO_YOUTUBE = base.percorso('youtube.json')
_AVANZAMENTO = 10101     # la finestra di Kodi con la barra che avanza


class ErroreComponente(Exception):
    pass


def kodi(metodo, parametri):
    """Chiede qualcosa a Kodi stesso (JSON-RPC)."""
    risposta = json.loads(xbmc.executeJSONRPC(json.dumps(
        {'jsonrpc': '2.0', 'id': 1, 'method': metodo, 'params': parametri})))
    if 'error' in risposta:
        raise ErroreComponente('%s: %s' % (metodo, risposta['error'].get('message', 'errore')))
    return risposta.get('result')


def cartella(indirizzo):
    """Le voci di una cartella di un altro componente, come le vedrebbe chi la apre."""
    risultato = kodi('Files.GetDirectory', {'directory': indirizzo, 'media': 'files',
                                            'properties': ['title', 'plot', 'thumbnail']})
    return (risultato or {}).get('files') or []


def _numeri(versione):
    """«7.4.4» e «7.4.4+beta.3» diventano (7, 4, 4), «7.4.4.1» diventa (7, 4, 4, 1)."""
    trovati = re.match(r'(\d+)\.(\d+)\.(\d+)(?:\.(\d+))?', versione)
    return tuple(int(n) for n in trovati.groups() if n) if trovati else (0,)


def _evita_blocco(altro):
    """Spegne MPEG-DASH nelle versioni che si bloccano, una volta per versione; lo riaccende quando ne arriva una sana."""
    versione, fatto = altro.getAddonInfo('version'), base.leggi(_MODO_YOUTUBE, {})
    if fatto.get('versione') == versione:
        return
    guasta = _numeri(versione) <= _YOUTUBE_SI_BLOCCA
    if guasta and altro.getSetting('kodion.mpd.videos') != 'false':
        altro.setSetting('kodion.mpd.videos', 'false')
        base.registra('Componenti', 'YouTube %s: spento MPEG-DASH, che blocca i film' % versione)
        fatto['spento'] = True
    elif not guasta and fatto.get('spento'):
        altro.setSetting('kodion.mpd.videos', 'true')
        base.registra('Componenti', 'YouTube %s: riacceso MPEG-DASH' % versione)
        fatto['spento'] = False
    base.salva(_MODO_YOUTUBE, dict(fatto, versione=versione))


def configura_youtube():
    """Prepara il componente YouTube: niente blocchi e, se nessuno lo ha mai configurato, italiano."""
    try:
        altro = xbmcaddon.Addon(YOUTUBE)
        _evita_blocco(altro)
        if base.presente('inputstream.adaptive') and altro.getSetting('kodion.video.quality.isa') != 'true':
            altro.setSetting('kodion.video.quality.isa', 'true')
        gia_fatto = int(altro.getSetting('kodion.setup_wizard.forced_runs') or 0) >= _GUIDA_YOUTUBE
        if gia_fatto and altro.getSetting('kodion.setup_wizard') != 'true':
            return
        altro.setSetting('youtube.language', 'it')
        altro.setSetting('youtube.region', 'IT')
        altro.setSetting('kodion.setup_wizard', 'false')
        altro.setSetting('kodion.setup_wizard.forced_runs', str(int(time.time())))
        base.registra('Componenti', 'YouTube configurato in italiano')
    except (RuntimeError, ValueError) as e:
        base.registra('Componenti', 'YouTube non configurato', e)


def _nel_catalogo(addon_id):
    """Vero se Kodi sa già dove scaricare il componente."""
    elenco = kodi('Addons.GetAddons', {'installed': False, 'type': 'xbmc.python.pluginsource'}) or {}
    return any(voce.get('addonid') == addon_id for voce in elenco.get('addons') or [])


def _leggi_catalogo(addon_id, attesa=90):
    """Un Kodi appena installato non ha ancora letto il suo catalogo: glielo fa leggere e aspetta."""
    if _nel_catalogo(addon_id):
        return True
    xbmc.executebuiltin('UpdateAddonRepos')
    controllo, finestra = xbmc.Monitor(), xbmcgui.DialogProgress()
    finestra.create(base.NOME, 'Kodi sta leggendo il suo catalogo ufficiale.[CR]Può volerci un minuto.')
    try:
        for secondo in range(attesa):
            if finestra.iscanceled() or controllo.waitForAbort(1):
                return False
            finestra.update(int(secondo * 100 / attesa))
            if _nel_catalogo(addon_id):
                return True
    finally:
        finestra.close()
    return False


def _finestra_chiusa(massimo=20):
    """Aspetta che Kodi abbia chiuso del tutto la finestra di avanzamento.

    Se un film parte mentre la finestra sta ancora sparendo, Kodi aspetta lei invece del film e si blocca per sempre.
    """
    controllo = xbmc.Monitor()
    for _ in range(massimo * 10):
        if xbmcgui.getCurrentWindowDialogId() != _AVANZAMENTO or controllo.waitForAbort(0.1):
            break
    controllo.waitForAbort(0.7)


def installa(addon_id):
    """Installa un componente dal catalogo di Kodi (Kodi chiede conferma). Vero se alla fine c'è."""
    if base.presente(addon_id):
        return True
    if xbmc.getCondVisibility('System.HasAddon(%s)' % addon_id):
        kodi('Addons.SetAddonEnabled', {'addonid': addon_id, 'enabled': True})
    elif _leggi_catalogo(addon_id):
        xbmc.executebuiltin('InstallAddon(%s)' % addon_id, True)
    else:
        base.registra('Componenti', 'non trovato nel catalogo di Kodi: ' + addon_id)
        return False
    controllo = xbmc.Monitor()
    for _ in range(20):
        if base.presente(addon_id):
            base.registra('Componenti', 'installato ' + addon_id)
            if addon_id == YOUTUBE:
                configura_youtube()
            _finestra_chiusa()
            return True
        if controllo.waitForAbort(0.5):
            break
    base.registra('Componenti', 'non installato: ' + addon_id)
    return False


def mancanti():
    """I componenti che servono per vedere i film e non ci sono ancora."""
    return [c for c in ((LA7,) if base.scelta('apri_youtube') == 1 else (YOUTUBE, LA7)) if not base.presente(c)]


def chiedi_e_installa(elenco, motivo):
    """Una sola domanda, poi l'installazione. Vero se alla fine ci sono tutti, None se chi guarda non vuole."""
    nomi = ' e '.join(NOMI[c] for c in elenco)
    uno = len(elenco) == 1
    domanda = '%s[CR]%s %s, gratis e dal catalogo ufficiale di Kodi.[CR]Premi Installa; poi Kodi chiede conferma: rispondi [B]Sì[/B].' % (
        motivo, 'Serve il componente' if uno else 'Servono due componenti:', nomi)
    if not xbmcgui.Dialog().yesno(base.NOME, domanda, nolabel='Non ora', yeslabel='Installa', **base.subito_si()):
        return None
    riusciti = [installa(c) for c in elenco]
    if not all(riusciti):
        falliti = ' e '.join(NOMI[c] for c, ok in zip(elenco, riusciti) if not ok)
        xbmcgui.Dialog().ok(base.NOME, 'Non sono riuscito a installare %s.[CR][CR]Puoi farlo a mano: Add-on, Installa da repository, '
                                       'Kodi Add-on repository, Add-on video.' % falliti)
    return all(riusciti)

"""Pluto TV: l'elenco dei film, i canali in diretta e il flusso che il suo sito manda a chi guarda, con la sua pubblicità."""
import calendar
import re
import time
import urllib.parse
import uuid

from resources.lib import base, generi, rete

APP = ('tv.pluto.android', 'tv.pluto.*')
AVVIO = 'https://boot.pluto.tv/v4/start?'
_DISPOSITIVO = base.percorso('pluto.json')
API = 'https://api.pluto.tv/v3/vod/categories'
PER_PAGINA = 100
CANALI = 'https://api.pluto.tv/v2/channels?'
TV = base.percorso('pluto_tv.json')     # i canali in diretta con i programmi delle prossime ore
ORE = 7
_TEMI = (('bambin|kids|ragazz|cartoon', 'bambini'), ('notizi|news', 'notizie'), ('sport', 'sport'), ('music', 'musica'), ('film|movie|cinema|serie|crime|drama|telenovel', 'film'),
         ('natura|nature|document|scopr|storia|history|viagg|cucin|food|motor', 'cultura'))


class Protetto(Exception):
    """Il film ha una protezione: si vede solo nell'app o nel sito di Pluto TV."""


def pagina(ident):
    return 'https://pluto.tv/it/on-demand/movies/' + ident


def _dispositivo():
    """Il nome casuale con cui questo Kodi si presenta a Pluto TV: sempre lo stesso, come fa un browser."""
    nome = base.leggi(_DISPOSITIVO, {}).get('id')
    if not nome:
        nome = str(uuid.uuid4())
        base.salva(_DISPOSITIVO, {'id': nome})
    return nome


def flusso(codice, che='episode'):
    """Chiede il film come fa il sito di Pluto TV. La pubblicità è dentro il flusso e resta. Alza Protetto se serve la sua app."""
    sessione = rete.dati(AVVIO + urllib.parse.urlencode({
        'appName': 'web', 'appVersion': '9.2.0', 'deviceVersion': '131.0.0', 'deviceModel': 'web', 'deviceMake': 'chrome', 'deviceType': 'web',
        'clientID': _dispositivo(), 'clientModelNumber': '1.0.0', 'serverSideAds': 'false', 'drmCapabilities': ''}))
    try:
        url = '%s/v2/stitch/hls/%s/%s/master.m3u8?%s&jwt=%s&masterJWTPassthrough=true' % (
            sessione['servers']['stitcher'], che, urllib.parse.quote(codice), sessione['stitcherParams'], sessione['sessionToken'])
    except (KeyError, TypeError):
        raise rete.ErroreRete('risposta di Pluto TV non leggibile')
    elenco = rete.testo(url)
    if '#EXTM3U' not in elenco:
        raise rete.ErroreRete('flusso di Pluto TV non leggibile')
    if re.search(r'SAMPLE-AES|streamingkeydelivery|widevine|playready', elenco, re.I):
        raise Protetto('film protetto')
    return {'url': url, 'sottotitoli': [], 'tipo': 'hls'}


def _quando(testo):
    return calendar.timegm(time.strptime(str(testo)[:19], '%Y-%m-%dT%H:%M:%S'))


def _figura(voce, *nomi):
    return next((voce[n]['path'] for n in nomi if (voce.get(n) or {}).get('path')), '')


def aggiorna_canali():
    """Legge i canali in diretta offerti nel Paese da cui ci si collega. Restituisce quanti sono."""
    ora, fuori = time.time(), []
    fino = lambda s: time.strftime('%Y-%m-%dT%H:00:00.000Z', time.gmtime(s))
    for c in rete.dati(CANALI + urllib.parse.urlencode({'start': fino(ora), 'stop': fino(ora + ORE * 3600)}), attesa=40):
        genere = ' '.join(str(c.get('category') or '').split())
        if not c.get('_id') or not c.get('name') or not c.get('isStitched') or c.get('plutoOfficeOnly') or 'test' in genere.lower():
            continue
        programmi = []
        for p in c.get('timelines') or []:
            e = p.get('episode') or {}
            try:
                programmi.append([_quando(p['start']), _quando(p['stop']), str(p.get('title') or '').strip(), str(e.get('description') or '').strip()[:300], _figura(e, 'poster16_9', 'featuredImage', 'thumbnail')])
            except (KeyError, ValueError):
                continue
        canale = {'i': 'p' + c['_id'], 'n': ' '.join(str(c['name']).split()), 'g': 'pluto', 'u': 'pluto:' + c['_id'], 'd': genere, 'f': _figura(c, 'featuredImage', 'thumbnail'), 'p': programmi}
        tema = next((t for modello, t in _TEMI if re.search(modello, genere, re.I)), '')
        if tema:
            canale['t'] = tema
        fuori.append((c.get('number') or 99999, canale))
    if fuori:
        base.salva(TV, {'letto': int(ora), 'canali': [c for _, c in sorted(fuori, key=lambda v: v[0])]})
    return len(fuori)


def _locandina(voce):
    for copertina in voce.get('covers') or []:
        if copertina.get('aspectRatio') == '347:500' and copertina.get('url'):
            return copertina['url'].replace('h=1000', 'h=500').replace('w=694', 'w=347')
    return ((voce.get('featuredImage') or {}).get('path')) or ''


def scheda(voce, categoria=''):
    if voce.get('type') != 'movie' or not voce.get('_id') or not voce.get('name'):
        return None
    clip = voce.get('clip') or {}
    dati = {'t': ' '.join(str(voce['name']).split()), 'f': 'pluto'}
    codici = generi.da_testo('%s | %s' % (voce.get('genre') or '', categoria))
    anno = re.search(r'(19|20)\d\d', str(clip.get('originalReleaseDate') or ''))
    durata = voce.get('originalContentDuration') or voce.get('duration') or 0
    altri = {'g': sorted(set(codici)), 'a': int(anno.group(0)) if anno else 0, 'img': _locandina(voce),
             'tr': str(voce.get('description') or '').strip()[:900], 'd': int(durata) // 1000,
             'r': ', '.join(str(x) for x in clip.get('directors') or [])[:120],
             'c': ', '.join(str(x) for x in (clip.get('actors') or [])[:6])[:240]}
    dati.update((k, v) for k, v in altri.items() if v)
    return dati


def elenco(parallelo, fermo=lambda: False):
    """Tutti i film del catalogo italiano: ({id: scheda}, problemi)."""
    film, problemi = {}, []
    categorie = rete.dati(API + '?includeItems=false&deviceType=web&offset=400&page=1').get('categories') or []

    def leggi(categoria):
        trovati, numero = [], 1
        try:
            while not fermo():
                risposta = rete.dati('%s/%s/items?deviceType=web&offset=%d&page=%d' % (API, categoria['_id'], PER_PAGINA, numero))
                voci = risposta.get('items') or []
                trovati += voci
                if len(voci) < PER_PAGINA or numero * PER_PAGINA >= int(risposta.get('totalItemsCount') or 0):
                    break
                numero += 1
        except (rete.ErroreRete, KeyError, TypeError, ValueError) as e:
            problemi.append(e)
        return categoria.get('name') or '', trovati

    for nome, voci in parallelo(leggi, [c for c in categorie if isinstance(c, dict) and c.get('_id')]):
        for voce in voci:
            dati = scheda(voce, nome)
            if dati:
                gia = film.setdefault(voce['_id'], dati)
                if dati.get('g'):
                    gia['g'] = sorted(set(gia.get('g', []) + dati['g']))
    return film, problemi

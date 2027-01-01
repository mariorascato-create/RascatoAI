"""RaiPlay: elenco dei film, scheda del film, flusso video.

Gli indirizzi sono gli stessi usati dal componente «Rai Play» del catalogo
ufficiale di Kodi. I film protetti da DRM non vengono toccati: si aprono con
il componente ufficiale o nell'app RaiPlay.
"""
import re
import urllib.parse
from html.parser import HTMLParser

from resources.lib import generi, rete

BASE = 'https://www.raiplay.it'
PAGINA_FILM = BASE + '/film/'
INDICE_FILM = BASE + '/tipologia/film/index.json'
_SLUG = re.compile(r'/programmi/([A-Za-z0-9][\w-]*)(?:\.json|\.html|/index\.json|/)?(?:\?.*)?$')


class Protetto(Exception):
    """Il film ha una protezione DRM. percorso: pagina del video."""

    def __init__(self, percorso):
        super().__init__('film protetto da DRM')
        self.percorso = percorso


def per_tv(slug):
    """L'indirizzo che la app per TV apre sulla scheda del film."""
    return 'raiplaytv://androidtv.rainet.it/channelProgram/programmi/%s.json' % slug


def pagina(slug):
    return BASE + '/programmi/' + slug


def _slug(indirizzo):
    m = _SLUG.search(str(indirizzo or ''))
    return m.group(1) if m else ''


def _assoluto(indirizzo):
    indirizzo = str(indirizzo or '')
    if indirizzo.startswith('//'):
        return 'https:' + indirizzo
    if indirizzo.startswith('/raiplay/'):
        indirizzo = indirizzo[len('/raiplay'):]
    return BASE + indirizzo if indirizzo.startswith('/') else indirizzo


def _json(indirizzo):
    """L'indirizzo della versione leggibile dal programma della stessa pagina."""
    indirizzo = _assoluto(indirizzo)
    if indirizzo.endswith('/?json'):
        return indirizzo[:-6] + '/index.json'
    indirizzo = indirizzo.split('?')[0]
    if indirizzo.endswith('.html'):
        indirizzo = indirizzo[:-5]
    return indirizzo if indirizzo.endswith('.json') else indirizzo + '.json'


def _immagine(immagini):
    if not isinstance(immagini, dict):
        return ''
    for chiave in ('portrait', 'portrait43', 'square', 'landscape', 'landscape43'):
        valore = str(immagini.get(chiave) or '')
        if valore:
            valore = valore.replace('[RESOLUTION]', '300x400')
            if valore.startswith('/dl/'):
                valore = '/cropgd/300x400' + valore
            return urllib.parse.quote(_assoluto(valore), safe=':/%?=&')
    return ''


class _Schede(HTMLParser):
    """Legge le schede dei film dalla pagina pubblica «Film»."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.aperta = None
        self.film = {}

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'a':
            self._chiudi()
            slug = _slug(a.get('href'))
            if slug and 'card-item__link' in (a.get('class') or ''):
                self.aperta = {'slug': slug, 't': (a.get('aria-label') or '').strip(), 'img': ''}
        elif tag == 'img' and self.aperta:
            titolo = (a.get('alt') or '').replace(' - RaiPlay', '').strip()
            if titolo:
                self.aperta['t'] = titolo
            if a.get('src'):
                self.aperta['img'] = urllib.parse.quote(_assoluto(a['src']), safe=':/%?=&')

    def handle_endtag(self, tag):
        if tag == 'a':
            self._chiudi()

    def _chiudi(self):
        scheda, self.aperta = self.aperta, None
        if scheda and scheda['t']:
            self.film.setdefault(scheda['slug'], {'t': scheda['t'], 'img': scheda['img']})


def _raccogli(nodo, film):
    """Trova le schede dei film nella risposta, comunque siano annidate."""
    if isinstance(nodo, list):
        for figlio in nodo:
            _raccogli(figlio, film)
    elif isinstance(nodo, dict):
        slug = _slug(nodo.get('path_id') or nodo.get('weblink'))
        titolo = str(nodo.get('name') or nodo.get('titolo') or '').strip()
        if slug and titolo:
            film.setdefault(slug, {'t': titolo, 'img': _immagine(nodo.get('images'))})
        for figlio in nodo.values():
            if isinstance(figlio, (dict, list)):
                _raccogli(figlio, film)


def elenco(parallelo):
    """Tutti i film trovati: {slug: scheda}, più gli eventuali problemi incontrati."""
    film, problemi, sezioni = {}, [], []
    try:
        lettore = _Schede()
        lettore.feed(rete.testo(PAGINA_FILM))
        lettore.close()
        film.update(lettore.film)
    except rete.ErroreRete as e:
        problemi.append(e)
    try:
        indice = rete.dati(INDICE_FILM)
        _raccogli(indice, film)
        for blocco in (indice.get('contents') if isinstance(indice, dict) else None) or []:
            if isinstance(blocco, dict) and 'gener' in str(blocco.get('type', '')).lower():
                for voce in blocco.get('contents') or []:
                    codici = generi.da_testo(str(voce.get('name', '')))
                    if codici and voce.get('path_id') and not _slug(voce['path_id']):
                        sezioni.append((codici, _json(voce['path_id'])))
    except rete.ErroreRete as e:
        problemi.append(e)

    def leggi(sezione):
        trovati = {}
        try:
            _raccogli(rete.dati(sezione[1]), trovati)
        except rete.ErroreRete as e:
            problemi.append(e)
        return sezione[0], trovati

    for codici, trovati in parallelo(leggi, sezioni):
        for slug, voce in trovati.items():
            scheda = film.setdefault(slug, voce)
            scheda['g'] = sorted(set(scheda.get('g', []) + codici))
    return film, problemi


def _nomi_genere(info):
    parole = []
    for chiave, valore in info.items():
        if 'genr' in chiave.lower() or 'gener' in chiave.lower():
            for x in valore if isinstance(valore, list) else [valore]:
                parole.append(str(x.get('nome') or x.get('name') or '') if isinstance(x, dict) else str(x))
    return ' | '.join(parole)


def scheda(slug):
    """Restituisce (dati del film, percorso del video). ErroreRete 404: non c'è più."""
    p = rete.dati(BASE + '/programmi/%s.json' % slug)
    info = p.get('program_info') or {}
    voce = {'tr': str(info.get('description') or p.get('description') or '').strip(),
            'r': str(info.get('direction') or '').strip(), 'c': str(info.get('actors') or '').strip(),
            'g': generi.da_testo(_nomi_genere(info))}
    anno = re.search(r'(19|20)\d\d', str(info.get('year') or ''))
    if anno:
        voce['a'] = int(anno.group(0))
    percorso = p.get('first_item_path') or ''
    if not percorso:
        for blocco in p.get('blocks') or []:
            for gruppo in blocco.get('sets') or []:
                dove = gruppo.get('path_id') or '/programmi/%s/%s.json' % (slug, gruppo.get('id'))
                voci = rete.dati(_json(dove)).get('items') or []
                percorso = next((x['path_id'] for x in voci if x.get('path_id')), '')
                if percorso:
                    break
            if percorso:
                break
    return {k: v for k, v in voce.items() if v}, percorso


def _campo(xml, nome):
    m = re.search(r'<%s\b[^>]*>\s*(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?\s*</%s>' % (nome, nome), xml, re.S)
    return m.group(1).strip() if m else ''


def _contenuto(xml):
    m = re.search(r'<url\b[^>]*type="content"[^>]*>\s*(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?\s*</url>', xml, re.S)
    return m.group(1).strip() if m else ''


def flusso(percorso, diretta=False):
    """Dal percorso del video al flusso da riprodurre: {'url', 'tipo', 'sottotitoli'}.

    Per le dirette la protezione cambia da un programma all'altro: conta solo ciò che risponde il relinker.
    """
    dati = rete.dati(_json(percorso))
    video = dati.get('video') or {}
    diritti = ((dati.get('rights_management') or {}).get('rights') or {})
    if diritti.get('drm') and not diretta:
        raise Protetto(percorso)
    indirizzo = str(video.get('content_url') or '')
    if not indirizzo:
        raise rete.ErroreRete('RaiPlay non indica nessun video')
    indirizzo = _assoluto(indirizzo).replace('http://', 'https://', 1)
    url = indirizzo
    if 'relinker' in indirizzo:
        url, ultimo = '', None
        parti = urllib.parse.urlsplit(indirizzo)
        parametri = [(k, v) for k, v in urllib.parse.parse_qsl(parti.query) if k != 'output']
        for uscita, agente in (('64', 'Rai'), ('56', rete.AGENTE)):
            richiesta = parti._replace(query=urllib.parse.urlencode(parametri + [('output', uscita)])).geturl()
            try:
                xml = rete.testo(richiesta, agente=agente)
            except rete.ErroreRete as e:
                ultimo = e
                continue
            if _campo(xml, 'license_url') not in ('', '{}'):
                raise Protetto(percorso)
            url = _contenuto(xml)
            if url:
                break
        if not url:
            raise ultimo or rete.ErroreRete('RaiPlay non ha fornito il flusso')
    if 'video_no_available' in url:
        raise rete.ErroreRete('RaiPlay blocca la visione fuori dall\'Italia, o con una VPN attiva')
    tipo = 'hls' if 'm3u8' in url else 'dash' if '.mpd' in url or 'format=mpd' in url else 'file'
    sottotitoli = [urllib.parse.quote(_assoluto(s.get('url')), safe=':/%?=&')
                   for s in video.get('subtitlesArray') or [] if isinstance(s, dict) and s.get('url')]
    return {'url': url, 'tipo': tipo, 'sottotitoli': sottotitoli}

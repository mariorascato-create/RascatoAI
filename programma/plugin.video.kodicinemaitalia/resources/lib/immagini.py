"""Le figure di ogni film: carta larga per le file, sfondo per la pagina, locandina in piedi per la scheda."""

_RAI = 'https://www.raiplay.it/cropgd/%s%s'
_YOUTUBE = 'https://i.ytimg.com/vi/%s/%s.jpg'
_TMDB = 'https://image.tmdb.org/t/p/%s%s'
_ABBONAMENTI = ('nfx', 'prv', 'dsn')     # le figure dei film in abbonamento vengono da TMDB


def _rai(percorso, misura):
    """RaiPlay ritaglia le sue immagini nella misura richiesta."""
    return _RAI % (misura, percorso) if percorso.startswith('/') else percorso


def _rakuten(figura, larga):
    """Rakuten TV rimpicciolisce le sue immagini: le misure stanno nel nome del file."""
    nome, punto, tipo = figura.rpartition('.')
    return '%s-width%d-quality80.%s' % (nome, larga, tipo) if punto and tipo in ('jpeg', 'jpg') else figura


def _wedotv(numero, misura):
    """wedotv ritaglia le sue immagini: /480/3/ larga, /350/2/ in piedi."""
    return 'https://cdn-images.watch4.com/%s/%s.jpg' % (misura, numero) if numero.isdigit() else numero


def _tmdb(figura, misura):
    return _TMDB % (misura, figura) if figura else ''


def carta(ident, scheda):
    """L'immagine larga (16:9) che si vede nelle file."""
    tipo, codice = ident.split(':', 1)
    if tipo == 'yt':
        return _YOUTUBE % (codice, 'hqdefault')
    figura = scheda.get('img') or scheda.get('sf') or scheda.get('loc') or ''
    if tipo in _ABBONAMENTI:
        return _tmdb(figura, 'w500')
    if tipo == 'wedo':
        return _wedotv(figura, '480/3')
    if tipo == 'ia':
        return figura.replace('/w1280/', '/w500/')
    return _rai(figura, '480x270') if tipo == 'rai' else _rakuten(figura, 480) if tipo == 'rak' else figura


def sfondo(ident, scheda):
    """L'immagine grande dietro la pagina."""
    tipo, codice = ident.split(':', 1)
    if tipo == 'yt':
        return _YOUTUBE % (codice, 'maxresdefault')
    if tipo in _ABBONAMENTI:
        return _tmdb(scheda.get('img'), 'w1280')
    if tipo == 'pluto':
        return ''  # figure piccole o in piedi: ingrandite starebbero male
    figura = scheda.get('sf') or scheda.get('img') or ''
    if 'archive.org/services/img' in figura:
        return ''
    if tipo == 'wedo':
        return _wedotv(figura, '800/3')
    return _rai(figura, '1280x720') if tipo == 'rai' else _rakuten(figura, 1280) if tipo == 'rak' else figura


def locandina(ident, scheda):
    """La locandina in piedi, se la fonte la offre."""
    tipo = ident.split(':', 1)[0]
    if tipo == 'pluto':
        return scheda.get('img') or ''
    if tipo == 'wedo':
        return _wedotv(scheda.get('img') or '', '350/2')
    if tipo == 'lib':
        return ''  # hanno solo figure larghe
    if tipo in _ABBONAMENTI:
        return _tmdb(scheda.get('loc'), 'w500')
    figura = scheda.get('loc') or ''
    return _rai(figura, '450x600') if tipo == 'rai' else _rakuten(figura, 450) if tipo == 'rak' else figura

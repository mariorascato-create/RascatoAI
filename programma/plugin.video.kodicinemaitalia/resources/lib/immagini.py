"""Le figure di ogni film: carta larga per le file, sfondo per la pagina, locandina in piedi per la scheda."""

_RAI = 'https://www.raiplay.it/cropgd/%s%s'
_YOUTUBE = 'https://i.ytimg.com/vi/%s/%s.jpg'


def _rai(percorso, misura):
    """RaiPlay ritaglia le sue immagini nella misura richiesta."""
    return _RAI % (misura, percorso) if percorso.startswith('/') else percorso


def carta(ident, scheda):
    """L'immagine larga (16:9) che si vede nelle file."""
    tipo, codice = ident.split(':', 1)
    if tipo == 'yt':
        return _YOUTUBE % (codice, 'hqdefault')
    figura = scheda.get('img') or scheda.get('sf') or scheda.get('loc') or ''
    return _rai(figura, '480x270') if tipo == 'rai' else figura


def sfondo(ident, scheda):
    """L'immagine grande dietro la pagina."""
    tipo, codice = ident.split(':', 1)
    if tipo == 'yt':
        return _YOUTUBE % (codice, 'maxresdefault')
    if tipo in ('pluto', 'ia'):
        return ''  # figure piccole o in piedi: ingrandite starebbero male
    figura = scheda.get('sf') or scheda.get('img') or ''
    return _rai(figura, '1280x720') if tipo == 'rai' else figura


def locandina(ident, scheda):
    """La locandina in piedi, se la fonte la offre."""
    tipo = ident.split(':', 1)[0]
    if tipo == 'pluto':
        return scheda.get('img') or ''
    return _rai(scheda.get('loc') or '', '450x600') if tipo == 'rai' else scheda.get('loc') or ''

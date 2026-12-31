"""Internet Archive: film di pubblico dominio scelti a mano (usciti prima del 1931)."""
import urllib.parse

from resources.lib import rete

BASE = 'https://archive.org'
MASSIMO = 2500000000
_ADATTI = ('.mp4', '.m4v', '.mkv', '.avi', '.mpg', '.mpeg', '.ogv')


def pagina(ident):
    return BASE + '/details/' + urllib.parse.quote(ident)


def _numero(valore):
    try:
        return int(float(valore))
    except (TypeError, ValueError):
        return 0


def flusso(ident):
    """Sceglie il file migliore tra quelli che un telefono riproduce senza fatica."""
    risposta = rete.dati('%s/metadata/%s/files' % (BASE, urllib.parse.quote(ident)))
    scelti = []
    for f in risposta.get('result') or []:
        nome = str(f.get('name') or '')
        peso = _numero(f.get('size'))
        if not nome.lower().endswith(_ADATTI) or not 1000000 < peso <= MASSIMO:
            continue
        mp4 = nome.lower().endswith(('.mp4', '.m4v'))
        scelti.append(((min(_numero(f.get('height')), 1080), mp4, -peso), nome))
    if not scelti:
        raise rete.ErroreRete('Internet Archive non ha più il video di questo film', 404)
    nome = max(scelti)[1]
    return {'url': '%s/download/%s/%s' % (BASE, urllib.parse.quote(ident), urllib.parse.quote(nome)),
            'tipo': 'file', 'sottotitoli': []}

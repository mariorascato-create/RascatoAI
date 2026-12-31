"""ARTE: film e documentari gratuiti con i sottotitoli in italiano. Il flusso è libero, senza protezione."""
import urllib.parse

from resources.lib import rete

_CONFIG = 'https://api.arte.tv/api/player/v2/config/it/%s'


def pagina(codice):
    return 'https://www.arte.tv/it/videos/%s/' % codice


def flusso(codice):
    """La versione italiana, o quella con i sottotitoli italiani."""
    dati = rete.dati(_CONFIG % urllib.parse.quote(codice))
    flussi = (((dati.get('data') or {}).get('attributes') or {}).get('streams')) or []

    def voto(voce):
        versioni = voce.get('versions') or [{}]
        return (0 if versioni[0].get('audioLanguage') == 'it' else 1 if versioni[0].get('subtitleLanguage') == 'it' else 2, voce.get('slot') or 99)

    buoni = sorted((v for v in flussi if '.m3u8' in str(v.get('url'))), key=voto)
    if not buoni:
        raise rete.ErroreRete('ARTE non offre più questo film', 404)
    return {'url': buoni[0]['url'], 'tipo': 'hls', 'sottotitoli': []}

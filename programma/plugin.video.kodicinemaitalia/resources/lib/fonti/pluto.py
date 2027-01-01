"""Pluto TV: solo l'elenco dei film. La visione avviene nella sua app o nel suo sito."""
import re

from resources.lib import generi, rete

APP = ('tv.pluto.android',)
API = 'https://api.pluto.tv/v3/vod/categories'
PER_PAGINA = 100


def pagina(ident):
    return 'https://pluto.tv/it/on-demand/movies/' + ident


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

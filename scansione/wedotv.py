"""wedotv: i film gratis, con la pubblicità e senza registrazione, letti dalla mappa e dalle schede pubbliche del suo sito."""
import html
import json
import re

import generi

SITO = 'https://www.wedotv.com/'
_DATI = re.compile(r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', re.S)
_GENERI = {'action': 'azione', 'adventure': 'azione', 'martial arts': 'azione', 'comedy': 'commedia', 'drama': 'drammatico', 'romance': 'romantico', 'thriller': 'thriller', 'crime': 'thriller',
           'mystery': 'thriller', 'horror': 'horror', 'sci-fi': 'fantascienza', 'fantasy': 'fantascienza', 'family': 'famiglia', 'kids': 'famiglia', 'animation': 'famiglia', 'western': 'western',
           'war': 'storico', 'history': 'storico', 'biography': 'storico', 'christmas': 'natale', 'doku': 'documentario', 'documentary': 'documentario'}


def _etichetta(pagina, nome):
    """Il testo accanto a «Genere:», «Lingue audio:», «Anno:» nella pagina del film."""
    m = re.search(r'<strong>\s*%s\s*:?\s*</strong>(.*?)</p>' % nome, pagina, re.S | re.I)
    return html.unescape(' '.join(re.sub(r'<[^>]+>', ' ', m.group(1)).split())) if m else ''


def _secondi(durata):
    m = re.match(r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?$', str(durata or ''))
    return sum(int(v or 0) * n for v, n in zip(m.groups(), (3600, 60, 1))) if m else 0


def scheda(pagina, pulito, anno):
    """La nostra scheda, oppure None se il film non è gratis, non si vede dall'Italia o non parla italiano."""
    film = None
    for blocco in _DATI.findall(pagina):
        try:
            voci = json.loads(blocco)
        except ValueError:
            continue
        film = film or next((v for v in (voci.get('@graph') or [voci]) if isinstance(v, dict) and v.get('@type') == 'Movie'), None)
    if not film or not film.get('name') or 'italian' not in _etichetta(pagina, 'Lingue audio').lower():
        return None
    offerta = film.get('offers') or {}
    zone = [z.get('name') for z in offerta.get('eligibleRegion') or []]
    if float(offerta.get('price') or 0) or zone and 'Italy' not in zone or not str(offerta.get('availability') or 'InStock').endswith('InStock'):
        return None
    figura = next((m.group(1) for m in (re.search(r'/(\d+)\.jpg', f) for f in film.get('image') or []) if m), '')
    nomi = lambda chi: ', '.join(pulito(p.get('name')) for p in film.get(chi) or [] if p.get('name'))
    titolo, trama = pulito(film['name']), pulito(film.get('description'), 700)
    suoi = {_GENERI[g] for g in _etichetta(pagina, 'Genere').lower().split(', ') if g in _GENERI} or set(generi.dal_racconto(titolo, trama))
    s = {'t': titolo, 'a': anno(_etichetta(pagina, 'Anno') or film.get('datePublished')), 'd': _secondi(film.get('duration')), 'g': sorted(suoi),
         'r': ', '.join(nomi('director').split(', ')[:3]), 'c': ', '.join(nomi('actor').split(', ')[:8]), 'tr': trama, 'img': figura, 'loc': figura, 'sf': figura}
    return {k: v for k, v in s.items() if v}


def leggi(testo, insieme, pulito, anno, minimo):
    """{wedo:pagina: scheda} dei film in italiano."""
    mappa = re.search(r'<loc>([^<]*/movies\.xml[^<]*)</loc>', testo(SITO + 'sitemap.xml'))
    pagine = list(dict.fromkeys(re.findall(r'<loc>\s*%sit-it/([^</?#]+)\s*</loc>' % re.escape(SITO), testo(html.unescape(mappa.group(1)) if mappa else SITO + 'sitemap/movies.xml', attesa=60))))

    def uno(pagina):
        try:
            return pagina, scheda(testo('%sit-it/%s' % (SITO, pagina)), pulito, anno)
        except OSError as e:
            return pagina, None if getattr(e, 'code', 0) in (403, 404, 410) else e

    esiti = insieme(uno, pagine, 6)
    guasti = [e for _, e in esiti if isinstance(e, Exception)]
    if len(guasti) > len(pagine) // 10:
        raise RuntimeError('%d pagine su %d non lette (%s)' % (len(guasti), len(pagine), guasti[0]))
    return {'wedo:' + p: s for p, s in esiti if isinstance(s, dict) and (s.get('d') or 0) >= minimo}

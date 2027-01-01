"""Film più nuovi: il catalogo gratuito di Rakuten TV e, da Wikidata, l'anno dei film di cui la fonte non lo dice."""
import json
import os
import re
import time
import urllib.parse

import titoli

RAKUTEN = 'https://gizmo.rakuten.tv/v3/'
_CHI = ('classification_id=36&device_identifier=web&device_stream_audio_quality=2.0&device_stream_hdr_type=NONE&device_stream_video_quality=FHD'
        '&disable_dash_legacy_packages=false&locale=it&market_code=it&user_status=visitor')
_TESTA = {'Accept': 'application/json', 'Origin': 'https://www.rakuten.tv', 'Referer': 'https://www.rakuten.tv/'}
# pezzo del nome della lista → genere nostro
_LISTE = (('action', 'azione'), ('adventure', 'azione'), ('thriller', 'thriller'), ('crime', 'thriller'), ('horror', 'horror'), ('drama', 'drammatico'), ('comedy', 'commedia'),
          ('romance', 'romantico'), ('sci-fi', 'fantascienza'), ('fantasy', 'fantascienza'), ('family', 'famiglia'), ('kids', 'famiglia'), ('animation', 'famiglia'),
          ('grjngo', 'western'), ('western', 'western'), ('christmas', 'natale'), ('natale', 'natale'), ('docs', 'documentario'), ('documentar', 'documentario'), ('war', 'storico'),
          ('histor', 'storico'), ('passion', 'x'))
WIKIPEDIA, WIKIDATA = 'https://it.wikipedia.org/w/api.php?', 'https://www.wikidata.org/w/api.php?'
_CONTATTO = {'User-Agent': 'RascatoTV/4.1 (https://github.com/mariorascato-create/RascatoAI; scansione notturna)', 'Accept-Encoding': 'gzip'}
_FILM = re.compile(r'\b(?:film|lungometraggio|movie|documentario)\b', re.I)
_ANNO = re.compile(r'\b(19\d\d|20[0-3]\d)\b')
TEMPO = 7 * 60          # quanto può durare al massimo ogni notte la ricerca su Wikipedia
RITMO = 0.34            # secondi tra una domanda e l'altra: Wikipedia ne accetta poche al secondo


def rakuten(dati, insieme, pulito, minimo):
    """{rak:codice: scheda} dei film che Rakuten TV offre gratis in Italia."""
    def lista(codice, pagina=1):
        return dati('%slists/%s?%s&page=%d&per_page=100' % (RAKUTEN, codice, _CHI, pagina), testa=_TESTA)['data']

    def intera(codice):
        """Tutte le voci di una lista."""
        try:
            prima = lista(codice)['contents']
        except (OSError, KeyError, ValueError, TypeError):
            return []
        voci, pagine = list(prima.get('data') or []), int(((prima.get('meta') or {}).get('pagination') or {}).get('total_pages') or 1)
        for numero in range(2, min(pagine, 90) + 1):
            try:
                voci += lista(codice, numero)['contents'].get('data') or []
            except (OSError, KeyError, ValueError, TypeError):
                continue
        return voci

    codici = ['free-all-movies']
    for giardino in ('free', 'home'):
        for l in dati('%sgardens/%s?%s' % (RAKUTEN, giardino, _CHI), testa=_TESTA)['data'].get('lists') or []:
            if l.get('content_type') == 'Movie' and str(l.get('id', '')).startswith('free-') and l['id'] not in codici:
                codici.append(l['id'])
    film = {}
    for codice, voci in zip(codici, insieme(intera, codici, 5)):
        generi = [g for pezzo, g in _LISTE if pezzo in codice]
        for v in voci:
            if v.get('type') != 'movies' or not v.get('id') or not v.get('title') or (v.get('duration') or 0) * 60 < minimo:
                continue
            figure = v.get('images') or {}
            s = film.setdefault('rak:' + v['id'], {
                't': pulito(v['title']), 'a': int(v.get('year') or 0), 'd': int(v['duration']) * 60, 'tr': pulito(v.get('short_plot') or v.get('plot'), 600),
                'loc': figure.get('artwork') or '', 'img': figure.get('snapshot') or figure.get('landscape_cover_art') or '', 'g': []})
            for g in generi:
                if g == 'x':
                    s['x'] = 1
                elif g not in s['g']:
                    s['g'].append(g)
            if (v.get('classification') or {}).get('adult'):
                s['x'] = 1
    return {i: {k: v for k, v in s.items() if v} for i, s in film.items()}


# --- anno e notorietà da Wikipedia -----------------------------------------

def _varianti(titolo, anno):
    """Come può chiamarsi la voce di Wikipedia: «Il Momento Più Bello» è «Il momento più bello», «Civil War» è «Civil War (film)»."""
    titolo = re.sub(r'\s*[\(\[][^)\]]*[\)\]]', '', titolo).strip(' .-–')
    forme = [titolo, titolo[:1].upper() + titolo[1:].lower()]
    forme += [re.sub(r'\s+[-–—:]\s+|:\s+', ' - ', f) for f in forme]
    forme = [f for f in dict.fromkeys(forme) if 1 < len(f) < 120 and '|' not in f and '#' not in f]
    return forme + ['%s (film)' % f for f in forme[:2]] + (['%s (film %d)' % (f, anno) for f in forme[:2]] if anno else [])


class Enciclopedia:
    """Le domande a Wikipedia e Wikidata, al ritmo giusto e con un tempo massimo."""

    def __init__(self, dati):
        self.dati, self.scadenza, self.ultima, self.domande = dati, time.time() + TEMPO, 0, 0

    def finito(self):
        return time.time() > self.scadenza

    def chiedi(self, sito, **parametri):
        for giro in range(3):
            if self.finito():
                return {}
            time.sleep(max(0, self.ultima + RITMO * (1 + 4 * giro) - time.time()))
            self.ultima, self.domande = time.time(), self.domande + 1
            try:
                return self.dati(sito + urllib.parse.urlencode(dict(parametri, format='json', formatversion=2)), testa=_CONTATTO, tentativi=1)
            except (OSError, ValueError) as e:
                if getattr(e, 'code', 0) in (400, 403, 404):
                    raise
                time.sleep(3 * (giro + 1))
        return {}

    def pagine(self, nomi):
        """{titolo chiesto: (codice Wikidata, descrizione)} delle voci che esistono."""
        trovate = {}
        for posto in range(0, len(nomi), 50):
            r = self.chiedi(WIKIPEDIA, action='query', prop='description|pageprops', ppprop='wikibase_item', redirects=1, titles='|'.join(nomi[posto:posto + 50])).get('query') or {}
            verso = {v['from']: v['to'] for gruppo in ('normalized', 'redirects') for v in r.get(gruppo) or []}
            voci = {p['title']: ((p.get('pageprops') or {}).get('wikibase_item'), p.get('description') or '') for p in r.get('pages') or [] if not p.get('missing')}
            for nome in nomi[posto:posto + 50]:
                fine = nome
                for _ in range(3):
                    fine = verso.get(fine, fine)
                if (voci.get(fine) or [None])[0]:
                    trovate[nome] = voci[fine]
            if self.finito():
                break
        return trovate

    def schede(self, codici):
        """{codice: (durate in minuti, in quante lingue ne parla Wikipedia)}."""
        fuori = {}
        for posto in range(0, len(codici), 50):
            for codice, e in (self.chiedi(WIKIDATA, action='wbgetentities', ids='|'.join(codici[posto:posto + 50]), props='claims|sitelinks').get('entities') or {}).items():
                valori = [((c.get('mainsnak') or {}).get('datavalue') or {}).get('value') or {} for c in (e.get('claims') or {}).get('P2047') or []]
                minuti = [abs(float(v.get('amount') or 0)) / (60 if str(v.get('unit', '')).endswith('Q11574') else 1) for v in valori]
                fuori[codice] = [round(m) for m in minuti if m > 30], sum(1 for nome in e.get('sitelinks') or {} if nome.endswith('wiki'))
        return fuori


def _regista(descrizione):
    m = re.search(r'(?:diretto da|di|directed by)\s+([A-ZÀ-Ý][^,(]{3,40})$', descrizione)
    return m.group(1).strip() if m else ''


def noti(film, dati, cartella):
    """Mette l'anno ai film che non lo hanno e segna in «k» quanto sono conosciuti.

    Ciò che ha già trovato resta in noti.json: {titolo: [[anno, durate, regista, lingue]]}. Ogni notte cerca solo i titoli nuovi.
    """
    file, memoria = os.path.join(cartella, 'noti.json'), {}
    if os.path.exists(file):
        with open(file, encoding='utf-8') as f:
            memoria = json.load(f)
    gruppi = {}
    for ident, s in film.items():
        if 'anime' not in (s.get('g') or ()) and not ident.startswith(('ia:', 'arte:')):
            gruppi.setdefault(titoli.senza_accenti(s['t']), []).append(ident)
    peso = lambda k: max((1e9 if not i.startswith('yt:') else 0) + (film[i].get('_viste') or film[i].get('w') or 0) for i in gruppi[k])
    nuovi = sorted((k for k in gruppi if k not in memoria), key=peso, reverse=True)
    libro = Enciclopedia(dati)
    # 1. le voci che si chiamano proprio come il film, cinquanta alla volta
    for posto in range(0, len(nuovi), 200):
        pezzo = nuovi[posto:posto + 200]
        forme = {k: list(dict.fromkeys(v for i in gruppi[k][:3] for v in _varianti(film[i]['t'], film[i].get('a')))) for k in pezzo}
        pagine = libro.pagine(list(dict.fromkeys(v for voci in forme.values() for v in voci)))
        if libro.finito():
            break
        codici = {k: {c: d for c, d in (pagine[v] for v in voci if v in pagine) if _FILM.search(d) and _ANNO.search(d)} for k, voci in forme.items()}
        schede = libro.schede(list(dict.fromkeys(c for trovati in codici.values() for c in trovati)))
        for k, trovati in codici.items():
            memoria[k] = [[int(_ANNO.search(d).group(1)), schede.get(c, ([], 0))[0], _regista(d), schede.get(c, ([], 0))[1]] for c, d in trovati.items()]
    diretti = sum(bool(memoria.get(k)) for k in nuovi)
    # 2. per i film senza anno rimasti fuori, la ricerca di Wikidata: una domanda a titolo, finché c'è tempo
    muti = [k for k in sorted(gruppi, key=peso, reverse=True) if memoria.get(k) == [] and not any(film[i].get('a') for i in gruppi[k])]
    cercati = 0
    for k in muti:
        if libro.finito():
            break
        titolo = re.sub(r'\s*[\(\[][^)\]]*[\)\]]', '', film[gruppi[k][0]]['t']).strip()
        trovati = {}
        for v in libro.chiedi(WIKIDATA, action='wbsearchentities', search=titolo, language='it', uselang='it', type='item', limit=10).get('search') or []:
            d, nomi = v.get('description') or '', {titoli.senza_accenti(v.get('label')), titoli.senza_accenti((v.get('match') or {}).get('text'))}
            if titoli.senza_accenti(titolo) in nomi and _FILM.search(d) and _ANNO.search(d):
                trovati[v['id']] = d
        schede = libro.schede(list(trovati)) if trovati else {}
        if libro.finito():
            break
        memoria[k] = [[int(_ANNO.search(d).group(1)), schede.get(c, ([], 0))[0], _regista(d), schede.get(c, ([], 0))[1]] for c, d in trovati.items()] or None
        cercati += 1
    # 3. si usano solo gli abbinamenti sicuri
    messi = 0
    for k, identici in gruppi.items():
        conosciuti = memoria.get(k) or []
        for ident in identici:
            s = film[ident]
            lungo = (s.get('d') or 0) / 60.0
            durata = lambda n: bool(n[1]) and bool(lungo) and min(abs(lungo - m) for m in n[1]) <= 9
            if s.get('a'):
                giusti = [n for n in conosciuti if abs(n[0] - s['a']) <= 1]
            else:
                giusti = [n for n in conosciuti if durata(n)]
                if not giusti and len({n[0] for n in conosciuti}) == 1 and ' ' in k:  # senza durata vale solo un titolo di più parole e senza omonimi
                    giusti = [n for n in conosciuti if not n[1]]
            if giusti and len({n[0] for n in giusti}) == 1:
                messi += not s.get('a')
                s.setdefault('a', giusti[0][0])
                if giusti[0][2] and not s.get('r'):
                    s['r'] = giusti[0][2]
                if max(n[3] for n in giusti):
                    s['k'] = max(n[3] for n in giusti)
    with open(file, 'w', encoding='utf-8') as f:
        json.dump(memoria, f, ensure_ascii=False, separators=(',', ':'), sort_keys=True)
    print('Wikipedia: %d titoli nuovi, %d trovati subito, %d cercati a parte su %d, %d anni messi, %d film conosciuti, %d domande' % (
        len(nuovi), diretti, cercati, len(muti), messi, sum(1 for s in film.values() if s.get('k')), libro.domande), flush=True)

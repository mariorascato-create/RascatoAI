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
WIKIDATA = 'https://www.wikidata.org/w/api.php?'
_FILM = re.compile(r'\b(?:film|lungometraggio|movie|cortometraggio|documentario)\b', re.I)
_ANNO = re.compile(r'\b(19\d\d|20[0-3]\d)\b')
PER_NOTTE = 6000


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


# --- gli anni da Wikidata --------------------------------------------------

def _varianti(titolo):
    """Il titolo intero e i suoi pezzi: «Undisputed - Boyka», «Undisputed», «Waiting in Beijing (Innamorarsi a Pechino)»."""
    fuori = [titolo, re.sub(r'\s*[\(\[][^)\]]*[\)\]]', '', titolo).strip()]
    fuori += re.findall(r'\(([^)]{4,})\)', titolo)
    pezzi = [p.strip() for p in re.split(r'\s+[-–—]\s+|:\s+', fuori[1]) if len(p.strip()) > 7]
    fuori += sorted(pezzi, key=len, reverse=True) if len(pezzi) > 1 else []
    return [v for v in dict.fromkeys(fuori) if len(v) > 2][:4]


def anni(film, dati, insieme, cartella):
    """Aggiunge l'anno ai film che non lo hanno. Ciò che ha già trovato resta in anni.json: ogni notte cerca solo i titoli nuovi."""
    file, memoria = os.path.join(cartella, 'anni.json'), {}
    if os.path.exists(file):
        with open(file, encoding='utf-8') as f:
            memoria = json.load(f)
    senza = {}
    for ident, s in film.items():
        if not s.get('a') and 'anime' not in (s.get('g') or ()) and not ident.startswith(('ia:', 'arte:')):
            senza.setdefault(titoli.senza_accenti(s['t']), []).append(ident)

    def cerca(chiave):
        """[[anno, minuti, regista]] dei film con quel titolo; None se Wikidata non risponde."""
        trovati, muto = {}, True
        for variante in _varianti(film[senza[chiave][0]]['t']):
            semplice = titoli.senza_accenti(variante)
            try:
                voci = dati(WIKIDATA + urllib.parse.urlencode({'action': 'wbsearchentities', 'search': variante, 'language': 'it', 'uselang': 'it', 'type': 'item',
                                                               'limit': 12, 'format': 'json'}), testa=_CONTATTO, tentativi=2).get('search') or []
                muto = False
            except (OSError, ValueError, AttributeError):
                time.sleep(1)
                continue
            for v in voci:
                descrizione = v.get('description') or ''
                nomi = {titoli.senza_accenti(v.get('label')), titoli.senza_accenti((v.get('match') or {}).get('text'))}
                quando = _ANNO.search(descrizione)
                if semplice in nomi and quando and _FILM.search(descrizione):
                    regista = re.search(r'(?:diretto da|di|directed by)\s+([A-ZÀ-Ý][^,(]{3,40})$', descrizione)
                    trovati[v['id']] = [int(quando.group(1)), 0, regista.group(1).strip() if regista else '', len(semplice.split())]
            if trovati:
                break
        return None if muto else trovati

    da_cercare = [k for k in senza if k not in memoria][:PER_NOTTE]
    esiti = dict(zip(da_cercare, insieme(cerca, da_cercare, 6)))
    # Con la durata si distinguono i film omonimi e si scartano quelli sbagliati.
    codici = [c for e in esiti.values() if e for c in e]

    def durate(gruppo):
        try:
            return dati(WIKIDATA + urllib.parse.urlencode({'action': 'wbgetentities', 'ids': '|'.join(gruppo), 'props': 'claims', 'format': 'json'}), testa=_CONTATTO, tentativi=2).get('entities') or {}
        except (OSError, ValueError, AttributeError):
            return {}
    minuti = {}
    for risposta in insieme(durate, [codici[i:i + 50] for i in range(0, len(codici), 50)], 4):
        for codice, e in risposta.items():
            valori = [((c.get('mainsnak') or {}).get('datavalue') or {}).get('value') or {} for c in (e.get('claims') or {}).get('P2047') or []]
            misure = [abs(float(v.get('amount') or 0)) / (60 if str(v.get('unit', '')).endswith('Q11574') else 1) for v in valori]
            if misure:
                minuti[codice] = [round(m) for m in misure if m > 30]
    for chiave, trovati in esiti.items():
        if trovati is not None:
            memoria[chiave] = [[v[0], minuti.get(c) or [], v[2], v[3]] for c, v in trovati.items()]
    messi = 0
    for chiave, identici in senza.items():
        noti = memoria.get(chiave) or []
        for ident in identici:
            lungo = (film[ident].get('d') or 0) / 60.0
            giusti = [n for n in noti if n[1] and lungo and min(abs(lungo - m) for m in n[1]) <= 9]
            if not giusti:  # senza durata vale solo un titolo di più parole e senza omonimi
                giusti = [n for n in noti if not n[1]] if len({n[0] for n in noti}) == 1 and noti[0][3] >= 2 else []
            if giusti and len({n[0] for n in giusti}) == 1:
                film[ident]['a'] = giusti[0][0]
                if giusti[0][2] and not film[ident].get('r'):
                    film[ident]['r'] = giusti[0][2]
                messi += 1
    with open(file, 'w', encoding='utf-8') as f:
        json.dump(memoria, f, ensure_ascii=False, separators=(',', ':'), sort_keys=True)
    print('Anni da Wikidata: %d titoli senza anno, %d cercati stanotte, %d trovati' % (sum(map(len, senza.values())), len(da_cercare), messi), flush=True)


_CONTATTO = {'User-Agent': 'RascatoTV/4.1 (https://github.com/mariorascato-create/RascatoAI)', 'Accept-Encoding': 'gzip'}

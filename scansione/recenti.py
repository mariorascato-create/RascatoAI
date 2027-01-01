"""Film più nuovi: il catalogo gratuito di Rakuten TV e, da Wikipedia, l'anno dei film di cui la fonte non lo dice."""
import json
import os
import re
import time
import urllib.parse

import riconosci
import titoli

RAKUTEN = 'https://gizmo.rakuten.tv/v3/'
_CHI = ('classification_id=36&device_identifier=web&device_stream_audio_quality=2.0&device_stream_hdr_type=NONE&device_stream_video_quality=FHD'
        '&disable_dash_legacy_packages=false&locale=it&market_code=it&user_status=visitor')
_TESTA = {'Accept': 'application/json', 'Origin': 'https://www.rakuten.tv', 'Referer': 'https://www.rakuten.tv/'}
_GENERI = {'action': 'azione', 'adventure': 'azione', 'martial-arts': 'azione', 'thriller': 'thriller', 'crime': 'thriller', 'mystery': 'thriller', 'horror': 'horror', 'drama': 'drammatico',
           'comedy': 'commedia', 'romance': 'romantico', 'sci-fi': 'fantascienza', 'science-fiction': 'fantascienza', 'fantasy': 'fantascienza', 'kids-family': 'famiglia', 'family': 'famiglia',
           'kids': 'famiglia', 'animation': 'famiglia', 'western': 'western', 'christmas': 'natale', 'documentary': 'documentario', 'documentaries': 'documentario', 'war': 'storico',
           'history': 'storico', 'historical': 'storico', 'biography': 'storico', 'biopic': 'storico', 'peplum': 'azione', 'docs-specials': 'documentario', 'classic-movies': 'classici', 'disney': 'famiglia', 'anime': 'famiglia'}
_SENZA_NOSTRO = {'indie', 'italian-cinema', 'musical', 'erotic'}     # etichette senza un genere nostro
WIKIPEDIA, WIKIDATA = 'https://it.wikipedia.org/w/api.php?', 'https://www.wikidata.org/w/api.php?'
_CONTATTO = {'User-Agent': 'RascatoTV/4.2 (https://github.com/mariorascato-create/RascatoAI; scansione notturna)', 'Accept-Encoding': 'gzip'}
_FILM = re.compile(r'\b(?:film|lungometraggio|movie|documentario)\b', re.I)
_ANNO = re.compile(r'\b(19\d\d|20[0-3]\d)\b')
# I generi di Wikidata (proprietà P136) nei nostri.
_GENERI_WIKI = {'Q130232': ('drammatico',), 'Q157443': ('commedia',), 'Q859369': ('commedia', 'drammatico'), 'Q860626': ('commedia', 'romantico'), 'Q1054574': ('romantico',), 'Q188473': ('azione',),
                'Q319221': ('azione',), 'Q2484376': ('thriller',), 'Q959790': ('thriller',), 'Q1200678': ('thriller',), 'Q200092': ('horror',), 'Q471839': ('fantascienza',), 'Q157394': ('fantascienza',),
                'Q1535153': ('fantascienza',), 'Q172980': ('western',), 'Q369747': ('storico',), 'Q645928': ('storico',), 'Q17013749': ('storico',), 'Q202866': ('famiglia',), 'Q1361932': ('famiglia',),
                'Q93204': ('documentario',)}
TEMPO = 7 * 60          # quanto può durare al massimo ogni notte la ricerca su Wikipedia
RITMO = 0.34            # secondi tra una domanda e l'altra: Wikipedia ne accetta poche al secondo


def _scheda_rakuten(v, pulito):
    """La nostra scheda da una voce di Rakuten TV."""
    figure, suoi = v.get('images') or {}, v.get('genres') or []
    voti = (v.get('highlighted_score') or {}).get('amount_of_votes') or 0
    s = {'t': re.sub(r'\s*\((?:19|20)\d\d\)\s*$', '', pulito(v['title'])), 'a': int(v.get('year') or 0), 'd': int(v['duration']) * 60, 'tr': pulito(v.get('plot') or v.get('short_plot'), 600),
         'loc': figure.get('artwork') or '', 'img': figure.get('landscape_cover_art') or figure.get('snapshot') or '', 'sf': figure.get('snapshot') or '',
         'g': sorted({_GENERI[g['id']] for g in suoi if g.get('id') in _GENERI}), 'k': min(70, round(voti ** .5 / 10)),
         'x': 1 if (v.get('classification') or {}).get('adult') or any(g.get('adult') or g.get('erotic') or g.get('id') == 'erotic' for g in suoi) else 0}
    return {k: x for k, x in s.items() if x}


def rakuten(dati, insieme, pulito, minimo):
    """{rak:codice: scheda} dei film che Rakuten TV offre gratis in Italia, con la pubblicità. Noleggi e acquisti restano fuori."""
    def pagina(numero):
        for giro in range(3):
            try:
                return dati('%slists/free-all-movies/contents?%s&page=%d&per_page=50' % (RAKUTEN, _CHI, numero), testa=_TESTA)
            except (OSError, ValueError):
                time.sleep(2 * giro + 1)
        return {}

    def gratis(v):
        modi = {p.get('kind') for p in (v.get('labels') or {}).get('purchase_types') or []}
        return not modi or 'avod' in modi

    prima = pagina(1)
    quante = int(((prima.get('meta') or {}).get('pagination') or {}).get('total_pages') or 1)
    voci = [v for r in [prima] + insieme(pagina, range(2, min(quante, 200) + 1), 5) for v in r.get('data') or []
            if v and v.get('type') == 'movies' and v.get('id') and v.get('title') and (v.get('duration') or 0) * 60 >= minimo and gratis(v)]
    sconosciuti = {g.get('id') for v in voci for g in v.get('genres') or []} - set(_GENERI) - _SENZA_NOSTRO
    if sconosciuti:
        print('Rakuten TV, generi senza traduzione:', ', '.join(sorted(map(str, sconosciuti))), flush=True)
    return {'rak:' + v['id']: _scheda_rakuten(v, pulito) for v in voci}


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
        self.dati, self.scadenza, self.ultima, self.domande, self.mute = dati, time.time() + TEMPO, 0, 0, 0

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
        self.mute += 1  # nessuna risposta: ciò che manca non va creduto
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
        """{codice: (durate in minuti, in quante lingue ne parla Wikipedia, generi)}."""
        fuori = {}
        for posto in range(0, len(codici), 50):
            for codice, e in (self.chiedi(WIKIDATA, action='wbgetentities', ids='|'.join(codici[posto:posto + 50]), props='claims|sitelinks').get('entities') or {}).items():
                valori, generi = [[((c.get('mainsnak') or {}).get('datavalue') or {}).get('value') or {} for c in (e.get('claims') or {}).get(voce) or []] for voce in ('P2047', 'P136')]
                minuti = [abs(float(v.get('amount') or 0)) / (60 if str(v.get('unit', '')).endswith('Q11574') else 1) for v in valori]
                fuori[codice] = ([round(m) for m in minuti if m > 30], sum(1 for nome in e.get('sitelinks') or {} if nome.endswith('wiki')),
                                 sorted({g for v in generi for g in _GENERI_WIKI.get(v.get('id'), ())}))
        return fuori


def _voci(trovati, schede):
    vuota = ([], 0, [])
    return [[int(_ANNO.search(d).group(1)), schede.get(c, vuota)[0], _regista(d), schede.get(c, vuota)[1], schede.get(c, vuota)[2]] for c, d in trovati.items()]


def _regista(descrizione):
    m = re.search(r'(?:diretto da|di|directed by)\s+([A-ZÀ-Ý][^,(]{3,40})$', descrizione)
    return m.group(1).strip() if m else ''


def _stesso(regista, registi):
    """Vero se il cognome del regista è tra quelli indicati dalla fonte."""
    cognome = titoli.senza_accenti(regista).split()[-1:]
    return bool(cognome) and cognome[0] in titoli.senza_accenti(registi).split()


def noti(film, dati, cartella):
    """Mette l'anno e il genere ai film che non li hanno e segna in «k» quanto sono conosciuti.

    Ciò che ha già trovato resta in noti.json: {titolo: [[anno, durate, regista, lingue, generi]]}. Ogni notte cerca solo i titoli nuovi.
    """
    file, memoria = os.path.join(cartella, 'noti.json'), {}
    if os.path.exists(file):
        with open(file, encoding='utf-8') as f:
            memoria = json.load(f)
    gruppi = {}
    for ident, s in film.items():
        if 'anime' not in (s.get('g') or ()) and not ident.startswith(('ia:', 'arte:', 'lib:')):
            gruppi.setdefault(titoli.senza_accenti(s['t']), []).append(ident)
    peso = lambda k: max((1e9 if not i.startswith('yt:') else 0) + (film[i].get('_viste') or film[i].get('w') or 0) for i in gruppi[k])
    senza_genere = lambda k: any(not film[i].get('g') for i in gruppi[k]) and any(len(n) < 5 for n in memoria[k] or ())
    nuovi = sorted((k for k in gruppi if k not in memoria or senza_genere(k)), key=peso, reverse=True)
    libro = Enciclopedia(dati)
    # 1. le voci che si chiamano proprio come il film, cinquanta alla volta
    for posto in range(0, len(nuovi), 200):
        pezzo, mute = nuovi[posto:posto + 200], libro.mute
        forme = {k: list(dict.fromkeys(v for i in gruppi[k][:3] for v in _varianti(film[i]['t'], film[i].get('a')))) for k in pezzo}
        pagine = libro.pagine(list(dict.fromkeys(v for voci in forme.values() for v in voci)))
        if libro.finito():
            break
        codici = {k: {c: d for c, d in (pagine[v] for v in voci if v in pagine) if _FILM.search(d) and _ANNO.search(d)} for k, voci in forme.items()}
        schede = libro.schede(list(dict.fromkeys(c for trovati in codici.values() for c in trovati)))
        if libro.mute > mute:
            continue
        for k, trovati in codici.items():
            memoria[k] = _voci(trovati, schede)
    diretti = sum(bool(memoria.get(k)) for k in nuovi)
    # 2. per i film senza anno rimasti fuori, la ricerca di Wikidata: una domanda a titolo, finché c'è tempo
    muti = [k for k in sorted(gruppi, key=peso, reverse=True) if memoria.get(k) == [] and not any(film[i].get('a') for i in gruppi[k])
            and any(film[i].get('f') not in riconosci.SOLO_CON_ANNO for i in gruppi[k])]
    cercati = 0
    for k in muti:
        if libro.finito():
            break
        titolo, mute = re.sub(r'\s*[\(\[][^)\]]*[\)\]]', '', film[gruppi[k][0]]['t']).strip(), libro.mute
        trovati = {}
        for v in libro.chiedi(WIKIDATA, action='wbsearchentities', search=titolo, language='it', uselang='it', type='item', limit=10).get('search') or []:
            d, nomi = v.get('description') or '', {titoli.senza_accenti(v.get('label')), titoli.senza_accenti((v.get('match') or {}).get('text'))}
            if titoli.senza_accenti(titolo) in nomi and _FILM.search(d) and _ANNO.search(d):
                trovati[v['id']] = d
        schede = libro.schede(list(trovati)) if trovati else {}
        if libro.finito():
            break
        if libro.mute == mute:
            memoria[k] = _voci(trovati, schede) or None
        cercati += 1
    # 3. si usano solo gli abbinamenti sicuri
    messi = 0
    for k, identici in gruppi.items():
        conosciuti = memoria.get(k) or []
        for ident in identici:
            s = film[ident]
            lungo = (s.get('d') or 0) / 60.0
            # Le reti tolgono i titoli di coda e accelerano un poco: i loro titoli però sono sicuri. Su YouTube si è più severi.
            durata = lambda n: bool(n[1]) and bool(lungo) and min(abs(lungo - m) - (9 if ident.startswith('yt:') else .15 * m) for m in n[1]) <= 0
            if s.get('a'):
                giusti = [n for n in conosciuti if abs(n[0] - s['a']) <= 1]
                if ident.startswith('wedo:') and not giusti:  # «Banana Joe (2025)»: è l'anno in cui è stato ripubblicato
                    giusti = [n for n in conosciuti if n[0] < s['a'] and _stesso(n[2], s.get('r'))]
                    if len({n[0] for n in giusti}) == 1:
                        s['a'] = giusti[0][0]
            else:
                giusti = [n for n in conosciuti if durata(n)]
                if ident.startswith('yt:'):  # un film noto appena uscito non è gratis su YouTube: è un altro con lo stesso titolo
                    giusti = [n for n in giusti if n[0] < time.gmtime().tm_year - 3 or n[3] < 5]
                if not giusti and len({n[0] for n in conosciuti}) == 1 and ' ' in k:  # senza durata vale solo un titolo di più parole e senza omonimi
                    giusti = [n for n in conosciuti if not n[1]]
            if giusti and len({n[0] for n in giusti}) == 1:
                messi += not s.get('a')
                s.setdefault('a', giusti[0][0])
                if giusti[0][2] and not s.get('r'):
                    s['r'] = giusti[0][2]
                if not s.get('g') and giusti[0][4:] and giusti[0][4]:
                    s['g'] = list(giusti[0][4])
                if max(n[3] for n in giusti):
                    s['k'] = max(n[3] for n in giusti)
    with open(file, 'w', encoding='utf-8') as f:
        json.dump(memoria, f, ensure_ascii=False, separators=(',', ':'), sort_keys=True)
    print('Wikipedia: %d titoli nuovi, %d trovati subito, %d cercati a parte su %d, %d anni messi, %d film conosciuti, %d domande' % (
        len(nuovi), diretti, cercati, len(muti), messi, sum(1 for s in film.values() if s.get('k')), libro.domande), flush=True)

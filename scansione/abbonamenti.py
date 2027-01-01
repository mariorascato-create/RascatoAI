"""I film delle piattaforme in abbonamento, Netflix, Prime Video e Disney+, per chi le accende nel programma. Si vedono nelle loro app.

Con la chiave gratuita di TMDB (il segreto TMDB_KEY su GitHub) l'elenco è quello di oggi in Italia: la disponibilità la dà JustWatch, tramite TMDB.
Senza chiave ci sono i film prodotti dalle piattaforme, che restano sempre nel loro catalogo, presi da Wikidata.
Da Wikidata arrivano anche i codici per aprire il film giusto nella sua app.
I film di Infinity+ li dice Mediaset stessa, nel suo elenco pubblico, con l'indirizzo della loro scheda.
"""
import hashlib
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

TMDB, WIKIDATA = 'https://api.themoviedb.org/3/', 'https://query.wikidata.org/sparql'
CONTATTO = {'User-Agent': 'RascatoTV/4.8 (https://github.com/mariorascato-create/RascatoAI; scansione notturna)'}
# piattaforma: sigla nell'elenco, come la chiama TMDB, proprietà di Wikidata con il codice del film, chi produce i suoi film
PIATTAFORME = {'netflix': ('nfx', r'^Netflix\b(?!.*Channel)', 'P1874', 'wd:Q907311'),
               'prime': ('prv', r'^Amazon Prime Video\b(?!.*Channel)', 'P8055', 'wd:Q4740856 wd:Q4740868'),
               'disney': ('dsn', r'^Disney Plus\b(?!.*Channel)', 'P7595', '')}
OGNI = 2.5 * 86400          # il catalogo cambia piano: due o tre volte a settimana basta
MINIMO = {'netflix': 300, 'prime': 100, 'disney': 100}
METODO = 3                  # si aumenta quando cambia il modo di leggere: gli elenchi fatti prima si rifanno subito
PAGINE = 500                # venti film a pagina; di più TMDB non ne dà
TIPI = 'VALUES ?cl {wd:Q11424 wd:Q24869 wd:Q202866 wd:Q29168811 wd:Q93204 wd:Q506240 wd:Q24862}'
_GENERI_TMDB = {28: 'azione', 12: 'azione', 16: 'famiglia', 10751: 'famiglia', 35: 'commedia', 80: 'thriller', 53: 'thriller', 9648: 'thriller', 99: 'documentario', 18: 'drammatico',
                14: 'fantascienza', 878: 'fantascienza', 36: 'storico', 10752: 'storico', 27: 'horror', 10749: 'romantico', 37: 'western'}


def _chiedi(url, testa, dati=None, attesa=40):
    """Il JSON di una risposta. Gli errori non riportano l'indirizzo: dentro c'è la chiave."""
    ultimo = ''
    for giro in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=dati, headers=dict(CONTATTO, **testa)), timeout=attesa) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            ultimo = 'risponde %d' % e.code
            if e.code not in (429, 500, 502, 503, 504):
                break
        except (OSError, ValueError) as e:
            ultimo = type(e).__name__
        time.sleep(2 + 3 * giro)
    raise RuntimeError('%s %s' % (urllib.parse.urlsplit(url).netloc, ultimo)) from None


def _tmdb(chiave, percorso, **p):
    testa = {'Accept': 'application/json'}
    if len(chiave) > 60:
        testa['Authorization'] = 'Bearer ' + chiave
    else:
        p['api_key'] = chiave
    return _chiedi(TMDB + percorso + '?' + urllib.parse.urlencode(p), testa, attesa=25)


def _wikidata(domanda):
    righe = _chiedi(WIKIDATA, {'Accept': 'application/sparql-results+json'}, urllib.parse.urlencode({'query': domanda}).encode(), 70)['results']['bindings']
    return [tuple((r.get(k) or {}).get('value', '').replace('http://www.wikidata.org/entity/', '') for k in ('f', 'v')) for r in righe]


def _dal_catalogo(chiave, codice, pulito):
    """I film compresi oggi nell'abbonamento, in Italia, dal più visto."""
    _, nome, proprieta, _ = PIATTAFORME[codice]
    servizi = [str(p['provider_id']) for p in _tmdb(chiave, 'watch/providers/movie', watch_region='IT', language='it-IT').get('results') or [] if re.search(nome, p.get('provider_name') or '')]
    if not servizi:
        raise RuntimeError('TMDB non conosce la piattaforma')
    try:
        codici = dict(_wikidata('SELECT (?tm AS ?f) (?id AS ?v) WHERE { ?x wdt:%s ?id ; wdt:P4947 ?tm }' % proprieta))
    except RuntimeError:
        codici = {}  # senza codici i film si cercano nella loro app con il titolo

    def pagina(numero):
        return _tmdb(chiave, 'discover/movie', language='it-IT', watch_region='IT', with_watch_providers='|'.join(servizi), include_adult='false', sort_by='popularity.desc', page=numero)
    prima = pagina(1)
    with ThreadPoolExecutor(6) as operai:
        altre = list(operai.map(pagina, range(2, min(prima.get('total_pages') or 1, PAGINE) + 1)))
    film = {}
    for v in [v for p in [prima] + altre for v in p.get('results') or []]:
        anno = re.match(r'(19|20)\d\d', v.get('release_date') or '')
        s = {'t': pulito(v.get('title')), 'a': int(anno.group(0)) if anno else 0, 'g': sorted({_GENERI_TMDB[g] for g in v.get('genre_ids') or [] if g in _GENERI_TMDB}),
             'tr': pulito(v.get('overview'), 320), 'img': v.get('backdrop_path') or '', 'loc': v.get('poster_path') or '', 'cod': codici.get(str(v.get('id')), '')}
        if v.get('id') and re.search('[A-Za-z0-9]', s['t']):     # un titolo scritto solo in hindi o in cinese qui non lo cerca nessuno
            film.setdefault(str(v['id']), {k: x for k, x in s.items() if x})
    return film


def _dai_suoi_film(codice, generi, pulito):
    """Senza chiave: i film prodotti dalla piattaforma. Per Disney+, che quasi non distribuisce altro, tutti quelli di cui si conosce il codice."""
    _, _, proprieta, chi = PIATTAFORME[codice]
    # Wikidata segna Netflix come distributore anche di film d'altri: valgono quelli che ha prodotto, trasmesso per prima, o che distribuisce solo lei.
    suoi = ('VALUES ?chi {%s} { ?f wdt:P449|wdt:P272 ?chi } UNION { ?f wdt:P750 ?chi MINUS { ?f wdt:P750 ?altro . FILTER(?altro NOT IN (%s)) } }' % (chi, chi.replace(' ', ', '))
            if chi else '?f wdt:%s ?suo .' % proprieta) + ' ?f wdt:P31 ?cl . ' + TIPI
    film = {f: {} for f, _ in _wikidata('SELECT DISTINCT ?f WHERE { %s }' % suoi)}
    for campo, cosa in (('en', 'rdfs:label ?v FILTER(LANG(?v)="en")'), ('t', 'rdfs:label ?v FILTER(LANG(?v)="it")'), ('a', 'wdt:P577 ?v'), ('g', 'wdt:P136 ?v'),
                        ('r', 'wdt:P57 ?x . ?x rdfs:label ?v FILTER(LANG(?v)="it")'), ('cod', 'wdt:%s ?v' % proprieta)):
        for f, v in _wikidata('SELECT DISTINCT ?f ?v WHERE { %s ?f %s }' % (suoi, cosa)):
            if f in film and v:
                film[f].setdefault(campo, []).append(v)
    fuori = {}
    for f, s in film.items():
        uscita = min((d[:10] for d in s.get('a') or [] if re.match(r'[12]\d{3}-', d)), default='')
        titolo = re.sub(r'\s*\((?:film|serie)\b[^)]*\)$', '', pulito((s.get('t') or s.get('en') or [''])[0]))
        futuro = uscita > time.strftime('%Y-%m-%d') or uscita == time.strftime('%Y-01-01')     # «1° gennaio» vuol dire che si sa solo l'anno
        if not titolo or not uscita or futuro or re.fullmatch(r'Q\d+', titolo) or codice != 'disney' and uscita < '2014':
            continue
        v = {'t': titolo, 'a': int(uscita[:4]), 'g': sorted({g for q in s.get('g') or [] for g in generi.get(q, ())}), 'r': ', '.join(s.get('r') or [])[:80], 'cod': (s.get('cod') or [''])[0]}
        fuori[f] = {k: x for k, x in v.items() if x}
    return dict(sorted(fuori.items(), key=lambda v: (-v[1]['a'], v[1]['t'])))


def _scrivi(cartella, codice, sigla, film, completo, ora, prima):
    """Scrive l'elenco di una piattaforma e ne restituisce la scheda. Se i film sono gli stessi il file resta com'è, così nessuno lo riscarica per nulla."""
    file, film = os.path.join(cartella, 'abbonamento-%s.json' % codice), {'%s:%s' % (sigla, i): s for i, s in film.items()}
    try:
        with open(file, encoding='utf-8') as f:
            uguale = list(json.load(f)['film'].items()) == list(film.items()) and prima.get('film') == len(film)
    except (OSError, ValueError, KeyError):
        uguale = False
    if uguale:
        return dict(prima, creato=ora, completo=completo, metodo=METODO)
    grezzo = json.dumps({'formato': 1, 'creato': ora, 'completo': completo, 'film': film}, ensure_ascii=False, separators=(',', ':')).encode()
    with open(file, 'wb') as f:
        f.write(grezzo)
    print('%s: %d film%s, %d da aprire sulla loro scheda, %d KB' % (codice, len(film), '' if completo else ' prodotti da lei (manca la chiave TMDB)', sum(1 for s in film.values() if s.get('cod') or s.get('web')), len(grezzo) // 1024))
    return {'film': len(film), 'completo': completo, 'metodo': METODO, 'creato': ora, 'byte': len(grezzo), 'sha256': hashlib.sha256(grezzo).hexdigest()}


def raccogli(cartella, prima, generi, pulito, problemi, infinity=None, adesso=None):
    """Scrive un file per piattaforma e restituisce la loro scheda. prima: la scheda pubblicata l'ultima volta; infinity: i film di Infinity+ già letti da Mediaset."""
    chiave, ora, fuori = (os.environ.get('TMDB_KEY') or '').strip(), int(adesso or time.time()), dict(prima or {})
    for codice, (sigla, _, _, _) in PIATTAFORME.items():
        file, vecchia = os.path.join(cartella, 'abbonamento-%s.json' % codice), fuori.get(codice) or {}
        if os.path.exists(file) and vecchia.get('metodo') == METODO and bool(vecchia.get('completo')) >= bool(chiave) and 0 <= ora - (vecchia.get('creato') or 0) < OGNI:
            continue
        try:
            film = _dal_catalogo(chiave, codice, pulito) if chiave else _dai_suoi_film(codice, generi, pulito)
            if len(film) < MINIMO[codice]:
                raise RuntimeError('solo %d film' % len(film))
        except Exception as e:  # restano i film dell'altra volta
            problemi.append('%s: %s' % (codice, e))
            continue
        fuori[codice] = _scrivi(cartella, codice, sigla, film, bool(chiave), ora, vecchia)
    if len(infinity or {}) >= 100:
        ordinati = dict(sorted(infinity.items(), key=lambda v: (-(v[1].get('a') or 0), -(v[1].get('p') or 0), v[1]['t'])))
        fuori['infinityplus'] = _scrivi(cartella, 'infinityplus', 'ifp', ordinati, True, ora, fuori.get('infinityplus') or {})
    return fuori

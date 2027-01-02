"""Prepara scansione/archivio.json: i film lunghi di Internet Archive che sono liberi davvero, anche in Italia.

Si lancia di rado, su GitHub, con la chiave di TMDB nell'ambiente: python3 strumenti/archivio.py scansione/archivio.json
Quello che scrive chi ha caricato un video non basta: tra i «liberi» dell'Archivio ci sono anche film protetti. Un film entra solo
se lo danno di pubblico dominio Wikidata o, per i film americani fino al 1963, il sito Public Domain Torrents, e se passa la regola di libero_in_italia(). Poi si legge il suo torrent, che l'Archivio fa
per ogni opera, e se ne ricava l'indirizzo della copia diretta: la Fire Stick apre quella.
"""
import collections
import datetime
import html
import json
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scansione'))
import abbonamenti  # noqa: E402
import liberi  # noqa: E402
import scansiona  # noqa: E402
import titoli  # noqa: E402

FILM = '?f wdt:P724 ?ia ; wdt:P31/wdt:P279* wd:Q11424 .'
PUBBLICO_DOMINIO, PROTETTO, STATI_UNITI, FILM_MUTO = 'Q19652', 'Q50423863', 'Q30', 'Q226730'
EUROPA = set('Q31 Q142 Q183 Q38 Q172579 Q145 Q174193 Q40 Q28513 Q43287 Q41304 Q7318 Q55 Q29999 Q29 Q34 Q35 Q756617 Q20 Q33 Q36 Q28 Q213 Q33946 Q218 Q219 Q41 Q27 Q45 Q32 Q39 Q211 Q37 Q191 Q224 Q215 Q214'.split())
# copie prese da edizioni in commercio, o ricolorate: il film è libero, quel lavoro forse no
RIFATTE = re.compile(r'rarbg|yify|\byts\b|blu-?\.?-?ray|b[dr]-?rip|web-?dl|criterion|colou?ri[sz]|y-?2-?mate|hdtv|tcm', re.I)
LINGUE = {'Q1860': 'inglese', 'Q188': 'tedesco', 'Q150': 'francese', 'Q7737': 'russo', 'Q652': 'italiano', 'Q5287': 'giapponese', 'Q1321': 'spagnolo', 'Q9027': 'svedese', 'Q9035': 'danese'}
MORTI_ENTRO = datetime.date.today().year - 71     # i diritti d'autore finiscono settant'anni dopo la morte, a fine anno
ADATTI = ('.mp4', '.m4v', '.mkv', '.avi', '.mpg', '.mpeg')
MASSIMO = 3000000000
MINUTI = 40
VELOCE = 4000000             # bit al secondo: di più, dai server dell'Archivio, si ferma a ogni scena


def libero_in_italia(f, registi):
    """I film soltanto americani seguono la durata americana, a meno che il regista sia europeo; gli altri quella italiana: qui passano
    solo i film fino al 1930 con tutti i registi morti da più di settant'anni."""
    americano, anno = f['paese'] == {STATI_UNITI}, min(f['anno']) if f['anno'] else 0
    if PROTETTO in f['stato'] or PUBBLICO_DOMINIO not in f['stato'] and not (f['confermato'] and americano and 0 < anno <= 1963):
        return False
    vivi = [r for r in f['regia'] if not registi[r]['morte'] or min(registi[r]['morte']) > MORTI_ENTRO]
    if americano:
        return not any(registi[r]['patria'] & EUROPA and STATI_UNITI not in registi[r]['patria'] for r in vivi)
    return bool(f['regia']) and not vivi and 0 < anno <= 1930


def _leggi(voci, campo, corpo, numero=False):
    for q, v in abbonamenti._wikidata('SELECT DISTINCT ?f ?v WHERE { %s }' % corpo):
        if q in voci and v:
            voci[q][campo].add(int(float(v)) if numero else v)


def confermati(film):
    """Segna i film che ha anche Public Domain Torrents. I suoi torrent non indicano una copia diretta: qui il sito serve da conferma."""
    pagina = scansiona.testo('https://www.publicdomaintorrents.info/nshowcat.html?category=ALL', attesa=60)
    piano = lambda t: re.sub('^(the|a|an) ', '', titoli.senza_accenti(re.sub(r'^(.*), (The|A|An)$', r'\2 \1', html.unescape(t).strip())))
    suoi, nomi = set(piano(t) for t in re.findall(r'nshowmovie\.html\?movieid=\d+[^>]*>([^<]+)<', pagina)), collections.defaultdict(list)
    for q, f in film.items():
        for n in set(piano(n) for n in f['inglese']):
            nomi[n].append(q)
    for n in suoi:
        if len(nomi.get(n, ())) == 1:     # due film con lo stesso titolo: non si sa di quale parli
            film[nomi[n][0]]['confermato'].add('si')
    print('Public Domain Torrents: %d titoli, %d su Internet Archive' % (len(suoi), sum(len(nomi.get(n, ())) == 1 for n in suoi)), flush=True)


def da_wikidata():
    """(film, registi): tutti i film che Wikidata collega a una copia su Internet Archive."""
    film, registi = collections.defaultdict(lambda: collections.defaultdict(set)), collections.defaultdict(lambda: collections.defaultdict(set))
    for q, v in abbonamenti._wikidata('SELECT DISTINCT ?f ?v WHERE { %s }' % FILM.replace('?ia', '?v')):
        film[q]['copie'].add(v)
    for campo, corpo, numero in (('stato', '?f wdt:P6216 ?v .', 0), ('anno', '?f wdt:P577 ?d . BIND(YEAR(?d) AS ?v)', 1), ('paese', '?f wdt:P495 ?v .', 0), ('lingua', '?f wdt:P364 ?v .', 0),
                                 ('tmdb', '?f wdt:P4947 ?v .', 0), ('minuti', '?f wdt:P2047 ?v .', 1), ('regia', '?f wdt:P57 ?v .', 0), ('tipo', '?f wdt:P31 ?v .', 0),
                                 ('nome', '?f rdfs:label ?v . FILTER(LANG(?v) = "it")', 0), ('inglese', '?f rdfs:label ?v . FILTER(LANG(?v) = "en")', 0), ('licenza', '?f wdt:P275/rdfs:label ?v . FILTER(LANG(?v) = "en")', 0)):
        _leggi(film, campo, FILM + ' ' + corpo, numero)
    for f in film.values():
        for r in f['regia']:
            registi[r]
    for campo, corpo, numero in (('morte', '?f wdt:P570 ?d . BIND(YEAR(?d) AS ?v)', 1), ('patria', '?f wdt:P27 ?v .', 0), ('nome', '?f rdfs:label ?v . FILTER(LANG(?v) = "it")', 0)):
        _leggi(registi, campo, '?x wdt:P724 ?ia ; wdt:P57 ?f . ' + corpo, numero)
    return film, registi


def _secondi(valore):
    secondi = 0.0
    try:
        for pezzo in str(valore or 0).split(':'):
            secondi = secondi * 60 + float(pezzo)
    except ValueError:
        return 0
    return int(secondi)


def _intero(valore):
    return int(valore) if str(valore or '').isdigit() else 0


def _video(scheda, minuti):
    """(valore, nome, byte, secondi) del film intero, nella copia migliore che una Fire Stick regge; None se non c'è."""
    scelti = []
    for f in scheda.get('files') or []:
        nome, peso, dura, alto = str(f.get('name') or ''), _intero(f.get('size')), _secondi(f.get('length')), min(_intero(f.get('height')), 1080)
        if not nome.lower().endswith(ADATTI) or RIFATTE.search(nome) or f.get('private') == 'true' or not 50000000 < peso <= MASSIMO or dura < MINUTI * 60:
            continue
        if minuti and not 0.6 <= dura / 60.0 / minuti <= 1.5:
            continue
        mp4 = nome.lower().endswith(('.mp4', '.m4v'))
        scelti.append(((mp4 and alto >= 360 and peso * 8 <= VELOCE * dura, peso * 8 <= VELOCE * dura, alto, mp4, -peso), nome, peso, dura))
    return max(scelti) if scelti else None


def copia(f):
    """La copia migliore tra quelle dell'Archivio: (identificativo, indirizzo diretto, impronta del torrent, secondi)."""
    trovate = []
    for q in sorted(f['copie']):
        if RIFATTE.search(q):
            continue
        try:
            scheda = scansiona.dati('https://archive.org/metadata/' + q, attesa=40)
        except (OSError, ValueError):
            continue
        video = _video(scheda, max(f['minuti']) if f['minuti'] else 0)
        if video and not scheda.get('is_dark') and str((scheda.get('metadata') or {}).get('access-restricted-item')) != 'true':
            trovate.append((video, q))
    for (_, nome, peso, dura), q in sorted(trovate, reverse=True):
        url, impronta = 'https://archive.org/download/%s/%s' % (q, liberi.urllib.parse.quote(nome)), ''
        try:
            segno, copie, dentro = liberi.contenuto(scansiona.scarica('https://archive.org/download/%s/%s_archive.torrent' % (q, q)))
            if (q + '/' + nome, peso) in dentro and copie:
                url, impronta = liberi._indirizzo(copie[0], q + '/' + nome), segno
        except (OSError, ValueError, KeyError, IndexError):
            pass
        try:
            if liberi._pesa(url, scansiona.AGENTE) == peso:
                return q, url, impronta, dura
        except OSError:
            continue
    return None


def scheda(chiave, f, trovata, registi):
    q, url, impronta, dura = trovata
    try:
        d = abbonamenti._tmdb(chiave, 'movie/' + sorted(f['tmdb'], key=int)[0], language='it-IT', append_to_response='credits') if f['tmdb'] else {}
    except RuntimeError:  # una scheda tolta da TMDB: bastano i dati di Wikidata
        d = {}
    if d.get('adult'):
        return None
    nome = next((n for n in [scansiona.pulito(d.get('title'))] + sorted(f['nome']) + sorted(f['inglese']) if re.search('[A-Za-z]', n)), '')
    vero, gente = scansiona.pulito(d.get('original_title')), d.get('credits') or {}
    anno = min(f['anno']) if f['anno'] else _intero(str(d.get('release_date'))[:4])
    muto = FILM_MUTO in f['tipo'] or 0 < anno < 1928 or anno < 1931 and ('xx' in [x.get('iso_639_1') for x in d.get('spoken_languages') or []] or not f['lingua'])
    generi = list(dict.fromkeys(abbonamenti._GENERI_TMDB[g['id']] for g in d.get('genres') or [] if g['id'] in abbonamenti._GENERI_TMDB))[:3]
    latino = lambda nomi: [n for n in nomi if re.search('[A-Za-z]', n)]
    regia = latino(x['name'] for x in gente.get('crew') or [] if x.get('job') == 'Director') or [n for r in sorted(f['regia']) for n in latino(sorted(registi[r]['nome']))]
    trama = scansiona.pulito(d.get('overview'), 420) or ('Film%s del %d%s.' % (' muto' if muto else '', anno, ' di ' + ' e '.join(regia[:2]) if regia else '') if anno else '')
    if vero and vero != nome and re.search('[A-Za-z]', vero):
        trama = (trama + ' ' if trama else '') + 'Titolo originale: %s.' % vero
    figura = lambda campo, misura: 'https://image.tmdb.org/t/p/%s%s' % (misura, d[campo]) if d.get(campo) else ''
    lingua = 'muto' if muto else next((n for x, n in LINGUE.items() if x in f['lingua']), 'inglese' if f['paese'] == {STATI_UNITI} else '')
    voce = {'t': nome, 'a': anno, 'd': dura, 'g': generi + (['muto'] if muto else []), 'ln': lingua, 'tr': trama, 'u': url, 'bt': impronta, 'img': figura('backdrop_path', 'w1280') or ('' if d.get('poster_path') else 'https://archive.org/services/img/' + q), 'loc': figura('poster_path', 'w500'),
            'r': ', '.join(regia)[:90], 'c': ', '.join(latino(x['name'] for x in (gente.get('cast') or [])[:5])), 'w': d.get('vote_count') or 0}
    return q, {k: v for k, v in voce.items() if v} if nome else None


def principale(destinazione):
    chiave = (os.environ.get('TMDB_KEY') or '').strip()
    film, registi = da_wikidata()
    confermati(film)
    buoni = {q: f for q, f in film.items() if libero_in_italia(f, registi) and not (f['minuti'] and max(f['minuti']) < MINUTI)}
    print('Su Internet Archive: %d film, %d di pubblico dominio, %d liberi anche in Italia e non corti' % (len(film), sum(PUBBLICO_DOMINIO in f['stato'] for f in film.values()), len(buoni)), flush=True)

    def uno(q):
        try:
            trovata = copia(buoni[q])
            return trovata and scheda(chiave, buoni[q], trovata, registi)
        except (RuntimeError, KeyError, ValueError) as e:
            print('   salto %s: %s' % (q, e), flush=True)
            return None

    voci = sorted((v for v in scansiona.insieme(uno, sorted(buoni), 5) if v and v[1]), key=lambda v: (-v[1].get('w', 0), v[0]))
    with open(destinazione, 'w', encoding='utf-8') as f:
        f.write('{\n' + ',\n'.join('%s: %s' % (json.dumps('ia:' + q), json.dumps(s, ensure_ascii=False)) for q, s in voci) + '\n}\n')
    print('Scritti %d film, %d con il torrent letto' % (len(voci), sum('bt' in s for _, s in voci)))
    return film


if __name__ == '__main__':
    principale(sys.argv[1])

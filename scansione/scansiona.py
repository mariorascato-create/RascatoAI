"""La scansione notturna di Rascato TV & Cinema.

Legge le fonti di chi ha i diritti sui film, prepara un solo elenco senza doppioni e lo scrive
nella cartella indicata: la Fire Stick lo scarica già pronto.

Uso: python scansiona.py <cartella dell'elenco>
"""
import collections
import datetime
import gzip
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import abbonamenti
import canali
import generi
import liberi
import mondo
import recenti
import riconosci
import stasera
import titoli
import wedotv

AGENTE = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
FORMATO = 3                 # 3: c'è anche wedotv, che la 4.1.0 non sa aprire
FILE, STATO = 'catalogo.json', 'catalogo-stato.json'     # «film.json» resta com'era per chi ha ancora la 4.0.0
MINIMO = 40 * 60            # sotto i 40 minuti non è un film intero
ORA = int(time.time())
ANNO_ORA = time.gmtime(ORA).tm_year
PRECEDENZA = {'rai': 0, 'la7': 1, 'mds': 2, 'arte': 3, 'ia': 4, 'yt': 5, 'rak': 6, 'wedo': 7, 'lib': 8}
_GENERICI = {'completo', 'cinema classico', 'dramma passione', 'documentario completo', 'film romantico', 'film horror completo', 'film western', 'film noir', 'thriller psicologico completo', 'spaghetti western cult', 'intero', 'film', 'commedia sexy', 'dramma familiare', 'thriller psicologico', 'commedia romantica', 'italian movie',
             'adolescenti', 'occidentale', 'film in italiano', 'guarda ora', 'film per sognare', 'sottotitoli disponibili', 'buon natale'}
# Parole che in un titolo di YouTube fanno solo da etichetta: «Sci Fi», «Drama, Romance», «Film Comico».
_VOCABOLI = set(('film cinema movie sci fi war animation animazione comedia comedy commedia drama dramma romance romantico romcom teen gratis docu documentario documentary comico christmas holiday sport '
                 'history biography music musical musicale kids family famiglia slasher monster action azione adventure avventura horror mystery crime thriller fantasy western streaming ita italiano hd '
                 'completo completa sub muto classico cult remake sequel prequel colorato in bianco e nero serie').split())


# --- rete ------------------------------------------------------------------

def scarica(url, attesa=30, tentativi=3, testa=None):
    intestazioni = dict({'User-Agent': AGENTE, 'Accept-Language': 'it-IT,it;q=0.9', 'Accept-Encoding': 'gzip'}, **(testa or {}))
    for giro in range(tentativi):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=intestazioni), timeout=attesa) as r:
                grezzo = r.read()
                return gzip.decompress(grezzo) if r.headers.get('Content-Encoding') == 'gzip' else grezzo
        except urllib.error.HTTPError as e:
            if e.code < 500 and e.code != 429 or giro == tentativi - 1:
                raise
        except OSError:
            if giro == tentativi - 1:
                raise
        time.sleep(2 * (giro + 1))


def dati(url, **altro):
    return json.loads(scarica(url, **altro).decode('utf-8', 'replace'))


def testo(url, **altro):
    return scarica(url, **altro).decode('utf-8', 'replace')


def insieme(funzione, voci, quanti=10):
    with ThreadPoolExecutor(quanti) as squadra:
        return list(squadra.map(funzione, voci))


# --- attrezzi --------------------------------------------------------------

def pulito(valore, massimo=0):
    valore = ' '.join(re.sub(r'<[^>]+>', ' ', str(valore or '')).replace('\xa0', ' ').split())
    if massimo and len(valore) > massimo:
        valore = valore[:massimo].rsplit(' ', 1)[0].rstrip(' ,;:.') + '…'
    return valore


def anno(valore):
    m = re.search(r'\b(1[89]\d\d|20\d\d)\b', str(valore or ''))
    return int(m.group(1)) if m and 1895 <= int(m.group(1)) <= ANNO_ORA + 1 else 0


def secondi(orario):
    parti = [int(x) for x in re.findall(r'\d+', str(orario or ''))][:3]
    return sum(n * 60 ** i for i, n in enumerate(reversed(parti)))


def chiave(titolo):
    return titoli.senza_accenti(titolo)


def persone(testo_grezzo, quante=8):
    nomi = [pulito(re.split(r'\s+,\s+|\s+\(', x)[0]) for x in re.split(r'[;,]', str(testo_grezzo or '').replace(' , Attore Protagonista', ''))]
    return ', '.join(list(dict.fromkeys(n for n in nomi if n and 'Attore' not in n))[:quante])


def snella(voce):
    return {k: v for k, v in voce.items() if v not in ('', 0, None, [], {})}


# --- RaiPlay ---------------------------------------------------------------

RAI = 'https://www.raiplay.it'


def raiplay():
    """Tutti i film che RaiPlay offre oggi, anche quelli girati per la TV, con le raccolte della sua prima pagina."""
    slug = re.compile(r'/programmi/([A-Za-z0-9][\w-]*)')
    indice = dati(RAI + '/tipologia/film/index.json')
    raccolte, trovati, fiction = [], [], set()
    for blocco in indice.get('contents') or []:
        dentro = list(dict.fromkeys(slug.findall(json.dumps(blocco.get('contents') or []))))
        trovati += dentro
        nome = pulito(blocco.get('name'))
        if blocco.get('type') in ('RaiPlay Slider Block', 'RaiPlay Slider Chart Block') and len(dentro) >= 5 and nome and 'block' not in nome.lower():
            raccolte.append({'nome': nome, 'film': ['rai:' + s for s in dentro]})
    az = dati(RAI + '/dl/RaiTV/RaiPlayMobile/Prod/Config/programmiAZ-elenco.json')
    for voce in (v for lettera in az.values() for v in lettera):
        nome = slug.search(voce.get('PathID') or '')
        if nome and voce.get('tipology') in ('Film', 'Fiction'):
            trovati.append(nome.group(1))
            if voce['tipology'] == 'Fiction':
                fiction.add(nome.group(1))
    try:
        trovati += slug.findall(testo(RAI + '/film/', attesa=60))
    except OSError:
        pass
    trovati = list(dict.fromkeys(trovati))

    def uno(nome):
        try:
            p = dati(RAI + '/programmi/%s.json' % nome)
            if nome in fiction and (p.get('program_info') or {}).get('layout') != 'single' and (p.get('first_item_play_label') or secondi(p.get('first_item_duration')) < 70 * 60):
                return nome, None  # una serie a puntate; un film per la TV con altri contenuti accanto non ha «St 1 Ep 1»
            percorso = p.get('first_item_path') or ''
            if not percorso:
                return nome, None
            v = dati(RAI + percorso.replace('.html', '.json'))
        except urllib.error.HTTPError as e:
            return nome, None if e.code in (403, 404, 410) else e
        except (OSError, ValueError) as e:
            return nome, e
        return nome, scheda_rai(p, v)

    esiti = insieme(uno, trovati)
    guasti = [e for _, e in esiti if isinstance(e, Exception)]
    if len(guasti) > len(trovati) // 10:
        raise RuntimeError('RaiPlay: %d schede su %d non lette (%s)' % (len(guasti), len(trovati), guasti[0]))
    film = {'rai:' + nome: s for nome, s in esiti if isinstance(s, dict)}
    print('RaiPlay: %d titoli tra le fiction, %d sono film interi' % (len(fiction), sum('rai:' + n in film for n in fiction)), flush=True)
    return film, raccolte


def scheda_rai(p, v):
    info = p.get('program_info') or {}
    durata = secondi(p.get('first_item_duration')) or secondi((v.get('video') or {}).get('duration'))
    tipo = ((info.get('typologies') or [{}])[0].get('nome') or 'Film')
    if durata < MINIMO or not (v.get('video') or {}).get('content_url'):
        return None
    nome, quando = pulito(p.get('name') or info.get('name')), anno(info.get('year'))
    tra = re.search(r'\s*\((1[89]\d\d|20\d\d)\)\s*$', nome)
    if tra:
        nome, quando = nome[:tra.start()], quando or int(tra.group(1))
    if re.search(r'\bepisodio\s+\d|\bpuntata\b|\btrailer\b', nome, re.I):
        return None
    etichette = ' | '.join(g.get('nome') or '' for g in (info.get('genres') or []) + (info.get('subgenres') or []))
    img = info.get('images') or {}
    diritti = ((v.get('rights_management') or {}).get('rights') or {})
    return snella({
        't': nome, 'a': quando, 'd': durata, 'g': generi.da_testo(etichette + (' | documentario' if tipo == 'Documentari' else '')),
        'r': persone(info.get('direction'), 3), 'c': persone(info.get('actors')), 'tr': pulito(info.get('description') or p.get('description'), 700),
        'img': img.get('landscape_logo') or img.get('landscape'), 'loc': img.get('portrait_logo') or img.get('portrait43'),
        'sf': img.get('landscape') or (v.get('images') or {}).get('landscape'), 'dr': 1 if diritti.get('drm') else 0,
        'p': giorno(v.get('date_published'))})


def giorno(data):
    m = re.match(r'(\d\d)-(\d\d)-(\d{4})$', str(data or ''))
    return int(datetime.datetime(int(m.group(3)), int(m.group(2)), int(m.group(1)), 12, tzinfo=datetime.timezone.utc).timestamp()) if m else 0


# --- LA7 -------------------------------------------------------------------

LA7 = 'https://www.la7play.it'


def _pagina_la7(percorso):
    """Il testo dei dati che la pagina porta con sé."""
    return ''.join(json.loads('"' + m + '"') for m in re.findall(r'self\.__next_f\.push\(\[1,"((?:[^"\\]|\\.)*)"\]\)', testo(LA7 + percorso)))


def la7():
    elenco, film = _pagina_la7('/film'), {}
    for m in re.finditer(r'\{"__typename":"NodeEventoSingolo"', elenco):
        voce = json.JSONDecoder().raw_decode(elenco, m.start())[0]
        if voce.get('path'):
            film[voce['path']] = voce

    def uno(percorso):
        breve, intera = film[percorso], {}
        try:
            pagina = _pagina_la7(percorso)
            posto = pagina.find('"videoData":')
            intera = json.JSONDecoder().raw_decode(pagina, pagina.index('{', posto))[0] if posto >= 0 else {}
        except (OSError, ValueError):
            pass
        video, breve_video = intera.get('uploadVideo') or {}, breve.get('uploadVideo') or {}
        scena = (video.get('thumbnailDefault') or {}).get('url') or video.get('cf_thumbnail_url') or ''
        messa, quando = (breve.get('dataMessaInOnda') or breve.get('created') or {}).get('timestamp') or 0, anno(intera.get('annodiproduzione'))
        return 'la7:' + percorso.rsplit('/', 1)[-1], snella({
            't': titoli.ordina(pulito(breve.get('title'))), 'a': quando if quando < ANNO_ORA - 1 else 0, 'd': int(video.get('cf_duration') or 0),
            'g': generi.da_testo(' | '.join(g.get('name') or '' for g in intera.get('generela7') or [])),
            'r': persone(intera.get('regia'), 3), 'c': persone(intera.get('cast')),
            'tr': pulito(intera.get('sinossilunga') or intera.get('sinossibreve'), 700),
            'img': scena, 'loc': (breve_video.get('cf_thumbnail_cover') or {}).get('url'), 'sf': scena, 'dr': 1 if intera.get('drm') else 0,
            'p': int(messa), 'fin': int((intera.get('dataFineDiritti') or {}).get('timestamp') or 0)})

    return dict(insieme(uno, film, 5))


# --- Mediaset Infinity -----------------------------------------------------

MEDIASET = 'https://feed.entertainment.tv.theplatform.eu/f/PR1GhC/mediaset-prod-all-programs-v2?'
_P = 'mediasetprogram$'
INFINITY = {}      # i film compresi in Infinity+: li riempie mediaset(), li scrive abbonamenti.py


def mediaset(dizionario):
    """I film che Mediaset Infinity offre gratis; a parte, in INFINITY, quelli compresi in Infinity+. Gli altri titoli servono solo a riconoscere anni e generi."""
    voci, da = [], 1
    while da < 20000:
        pagina = dati(MEDIASET + urllib.parse.urlencode({'byProgramType': 'movie', 'range': '%d-%d' % (da, da + 499)}), attesa=90).get('entries') or []
        voci += pagina
        if len(pagina) < 500:
            break
        da += 500
    film = {}
    for m in voci:
        titolo, durata = titoli.ordina(pulito(m.get('title'))), int(m.get(_P + 'duration') or 0)
        generi_suoi = generi.da_testo(' | '.join(list(m.get(_P + 'genres') or []) + [t.get('title') or '' for t in m.get('tags') or [] if t.get('scheme') in ('primaryGenre', 'category')]))
        attori = [c.get('personName') for c in sorted(m.get('credits') or [], key=lambda c: c.get('order') or 99) if c.get('creditType') == 'actor']
        registi = [c.get('personName') for c in m.get('credits') or [] if c.get('creditType') == 'director']
        base = snella({'t': titolo, 'a': anno(m.get('year')), 'g': generi_suoi, 'r': ', '.join(registi[:3]), 'c': ', '.join(a for a in attori[:8] if a)})
        if titolo and base.get('a'):
            dizionario[chiave(titolo)].append(base)
        media = next((x for x in m.get('media') or [] if (x.get('availableDate') or 0) <= ORA * 1000 < (x.get('expirationDate') or 9e15)), None)
        diritti = m.get(_P + 'channelsRights') or []
        gratis = 'MediasetPlay_AVOD' in diritti
        if not gratis and 'Infinity_SVOD' not in diritti or m.get(_P + 'editorialType') == 'Trailer' or durata < MINIMO or not media:
            continue
        figure = {k: v.get('url') for k, v in (m.get('thumbnails') or {}).items() if isinstance(v, dict)}
        prima = lambda *nomi: next((figure[n] for n in nomi if figure.get(n)), '')
        scheda = snella(dict(base, **{
            'd': durata, 'tr': pulito(m.get('longDescription') or m.get('description'), 700), 'pid': media.get('pid'),
            'img': prima('image_horizontal_cover-704x396', 'image_keyframe_poster-652x367'), 'loc': prima('image_vertical-264x396', 'image_vertical-192x288'),
            'sf': prima('image_keyframe_poster-1280x720', 'img_s_stb_hero_hd-1920x1080'), 'web': m.get(_P + 'videoPageUrl'),
            'p': int((m.get(_P + 'publishInfo_lastPublished') or 0) // 1000), 'fin': int((media.get('expirationDate') or 0) // 1000)}))
        if gratis:
            film['mds:' + m['guid']] = scheda
        else:
            INFINITY[m['guid']] = {k: x for k, x in scheda.items() if k not in ('pid', 'fin')}
    return film


# --- ARTE ------------------------------------------------------------------

ARTE = 'https://api.arte.tv/api/'


def arte():
    """Film e documentari di ARTE con i sottotitoli in italiano, visibili dall'Italia."""
    voci = {}
    for pagina in ('CIN', 'DOR', 'HIS', 'SCI'):
        try:
            zone = dati(ARTE + 'emac/v4/it/web/pages/' + pagina)
        except (OSError, ValueError):
            continue
        for zona in (zone.get('value') or zone).get('zones') or []:
            trovate = list((zona.get('content') or {}).get('data') or [])
            for numero in range(1, 6):
                try:
                    altra = dati(ARTE + 'emac/v4/it/web/zones/%s/content?page=%d&pageSize=100' % (zona['id'], numero), tentativi=1)
                except (OSError, ValueError):
                    break
                altra = altra.get('value') or altra
                trovate += altra.get('data') or []
                if not ((altra.get('pagination') or {}).get('links') or {}).get('next'):
                    break
            for v in trovate:
                if v.get('programId') and (v.get('duration') or 0) >= MINIMO and not (v.get('kind') or {}).get('isCollection'):
                    voci.setdefault(v['programId'], (v, pagina))

    def uno(codice):
        v, pagina = voci[codice]
        try:
            a = dati(ARTE + 'player/v2/config/it/' + codice)['data']['attributes']
        except (OSError, ValueError, KeyError):
            return None
        italiano = any(x.get('subtitleLanguage') == 'it' or x.get('audioLanguage') == 'it' for s in a.get('streams') or [] for x in s.get('versions') or [])
        zona = (a.get('restriction') or {}).get('geoblocking') or {}
        if not italiano or zona.get('code') not in ('ALL', 'EUR', 'EUR_DE_FR', 'SAT') or 'ITA' in (zona.get('exclusion') or []):
            return None
        nome, sotto = pulito(v.get('title')).strip('"'), pulito(v.get('subtitle'))
        quando = anno((re.search(r'\((\d{4})\)', nome) or [None, ''])[1])
        nome = re.sub(r'\s*\(\d{4}\)\s*$', '', nome).strip('" ')
        e_film = pagina == 'CIN' and bool(re.match(r'(?:un film )?di ', sotto, re.I))
        figura = ((v.get('mainImage') or {}).get('url') or '')
        diritti = a.get('rights') or {}
        return 'arte:' + codice, snella({
            't': nome if e_film or not sotto or len(nome + sotto) > 70 else '%s - %s' % (nome, sotto), 'a': quando, 'd': int(v['duration']),
            'g': ['drammatico'] if e_film else ['documentario'], 'r': re.sub(r'^(?:un film )?di ', '', sotto, flags=re.I) if e_film else '',
            'tr': pulito((a.get('metadata') or {}).get('description') or v.get('shortDescription'), 700), 's': 1,
            'img': figura.replace('__SIZE__', '620x350'), 'sf': figura.replace('__SIZE__', '1280x720').replace('?type=TEXT', ''),
            'p': momento(diritti.get('begin')), 'fin': momento(diritti.get('end'))})

    return dict(e for e in insieme(uno, voci, 6) if e)


def momento(data):
    try:
        return int(datetime.datetime.fromisoformat(str(data)).timestamp())
    except ValueError:
        return 0


# --- YouTube ---------------------------------------------------------------

def _raccolta(codice):
    """Tutti i video di una raccolta: identificativo, titolo e durata."""
    comando = [sys.executable, '-m', 'yt_dlp', '--flat-playlist', '-J', '--no-warnings', '--extractor-args', 'youtube:lang=it',
               'https://www.youtube.com/playlist?list=' + codice]
    for _ in range(2):
        try:
            esito = subprocess.run(comando, capture_output=True, text=True, timeout=300)
            voci = json.loads(esito.stdout).get('entries') or []
            if voci:
                return voci
        except (subprocess.TimeoutExpired, ValueError, AttributeError):
            pass
        time.sleep(3)
    return None


def youtube(dizionario, leggi=_raccolta):
    raccolte = [('UULF' + canale, codice, '') for codice, (_, canale, _) in riconosci.CANALI.items()] + list(riconosci.RACCOLTE)
    lette = insieme(lambda r: leggi(r[0]), raccolte, 4)
    mute = [r[1] for r, v in zip(raccolte, lette) if v is None and r[0].startswith('UULF')]
    if len(mute) > 6:
        raise RuntimeError('YouTube: %d canali su %d non letti' % (len(mute), len(riconosci.CANALI)))
    video, grezzi, letti = {}, {}, {}
    for (raccolta, canale, genere), voci in zip(raccolte, lette):
        for posto, v in enumerate(voci or []):
            durata, codice = int(v.get('duration') or 0), v.get('id')
            if durata < 15 * 60 or v.get('live_status') in ('is_upcoming', 'is_live'):
                continue
            letti[codice] = v.get('title') or ''
            s = riconosci.scheda(codice, v.get('title') or '', '', canale, genere, raccolta.startswith('PL'), durata >= 70 * 60)
            if not s or durata < MINIMO + 600 and 'anime' not in (s.get('g') or []):
                continue
            if codice in video:
                video[codice]['g'] = sorted(set(video[codice].get('g') or []) | set(s.get('g') or []))
                continue
            video[codice] = dict(s, d=durata, _posto=posto if raccolta.startswith('UULF') else 9999, _viste=v.get('view_count') or 0)
            grezzi[codice] = v.get('title') or ''
    titolo_vero(video, grezzi, dizionario, letti)
    return {'yt:' + k: snella(v) for k, v in video.items()}, mute


def titolo_vero(video, grezzi, dizionario, letti):
    """Nei titoli come «Una donna in fuga | Speed Kills | HD» sceglie il pezzo che è davvero un titolo.

    È quello che compare in più video diversi, oppure che un'altra fonte conosce come film. letti: i titoli di tutti i
    video dei canali, anche di quelli che non sono film in italiano: servono a riconoscere quali pezzi sono titoli.
    """
    pezzi, voti, primi = {}, collections.defaultdict(set), collections.defaultdict(set)
    attori = {chiave(n) for noti in dizionario.values() for s in noti for n in re.split(r',\s*', '%s, %s' % (s.get('c') or '', s.get('r') or '')) if n} | {'toto'}
    for codice, grezzo in letti.items():
        if 'anime' in (video.get(codice, {}).get('g') or []):
            continue
        suoi = titoli.candidati(riconosci._SIGLE.sub('', grezzo))
        if codice in video:
            pezzi[codice] = list(suoi)
        for pezzo, primo in suoi.items():
            voti[chiave(pezzo)].add(chiave(grezzo))
            if primo:
                primi[chiave(pezzo)].add(chiave(grezzo))

    def forza(pezzo):
        k = chiave(pezzo)
        tanti, davanti, noto = len(voti.get(k, ())), len(primi.get(k, ())), k in dizionario and (len(k) > 9 or ' ' in k)
        if k in _GENERICI or k in attori or not noto and (set(k.split()) <= _VOCABOLI or tanti > 9 and davanti < 0.3 * tanti):
            return -1  # «Dramma familiare», «Antonio Banderas»: un'etichetta usata per tanti film, non un titolo
        return 3 * noto + min(4, tanti - 1)

    for codice, elenco in pezzi.items():
        s = video[codice]
        attuale = forza(s['t'])
        if not any(forza(p) > 0 and p != s['t'] and chiave(s['t']).endswith(' ' + chiave(p)) for p in elenco) and re.search(re.escape(s['t']) + r'\s*[\(\[](?:19|20)\d\d[\)\]]', grezzi[codice], re.I):
            attuale = max(attuale, 0) + 2  # «Giarrettiera Colt (1968)»: accanto all'anno c'è il titolo
        migliore = max(elenco, key=lambda p: (forza(p), -elenco.index(p)), default='')
        if migliore and forza(migliore) > attuale and (attuale <= 0 or forza(migliore) >= attuale + 3) and 2 < len(migliore) < 70:
            s['t'] = migliore
        if ': ' in s['t'] and forza(s['t']) <= (2 if chiave(s['t'].split(': ', 1)[1]) in dizionario else 0):  # «Mitologia e terrore: Ercole al centro della Terra»
            davanti, dietro = (x.strip() for x in s['t'].split(': ', 1))
            if len(chiave(dietro)) > 6 and ' ' in dietro and chiave(davanti) not in dizionario and len(primi.get(chiave(davanti), ())) < 2 and (chiave(dietro) in dizionario or primi.get(chiave(dietro))):
                s['t'] = titoli.ordina(dietro[:1].upper() + dietro[1:])
    noti = attori | {chiave(n) for grezzo in grezzi.values() for n in titoli.nomi(grezzo)}
    for codice in pezzi:
        titolo, chi = titoli.senza_attore(video[codice]['t'], noti)
        if chi:
            video[codice]['t'] = titolo
            video[codice].setdefault('c', chi)


# --- un solo elenco --------------------------------------------------------

def completa(film, dizionario):
    """Aggiunge anno, genere e interpreti quando un'altra fonte conosce lo stesso titolo."""
    for ident, s in film.items():
        if 'anime' in (s.get('g') or []) or ident.startswith(('ia:', 'arte:', 'lib:')):
            continue
        k = chiave(s['t'])
        noti = dizionario.get(k) or []
        if s.get('a'):
            noti = [n for n in noti if abs(n['a'] - s['a']) <= 1]
        elif len({n['a'] // 3 for n in noti}) > 1 or (' ' not in k and len(k) < 8):
            noti = []  # più film con lo stesso titolo: meglio non indovinare
        elif ident.startswith('yt:'):  # un film appena uscito non è su YouTube, a meno che duri proprio lo stesso: «Lo straniero» è quello di Welles, non di Ozon
            noti = [n for n in noti if n['a'] < ANNO_ORA - 3 or n.get('d') and abs(n['d'] - (s.get('d') or 0)) <= 0.06 * n['d']]
        for n in noti:
            for campo in ('a', 'r', 'c'):
                if n.get(campo) and not s.get(campo):
                    s[campo] = n[campo]
            if n.get('g') and (not s.get('g') or ident.startswith('yt:')):
                s['g'] = sorted(set(s.get('g') or []) | set(n['g']))
    for s in film.values():
        if 'natale' not in (s.get('g') or []) and generi.di_natale(s):
            s['g'] = sorted(set(s.get('g') or []) | {'natale'})
        if s.get('a') and s['a'] <= 1965 and 'muto' not in (s.get('g') or []) and 'anime' not in (s.get('g') or []):
            s['g'] = sorted(set(s.get('g') or []) | {'classici'})


def fondi(film):
    """Lo stesso film su più fonti diventa una scheda sola, con le altre copie in «alt»."""
    gruppi = collections.defaultdict(list)
    for ident, s in film.items():
        gruppi[chiave(s['t']) or ident].append(ident)
    fuori = {}
    ordine = lambda i: (PRECEDENZA[i.split(':')[0]], film[i].get('dr', 0), film[i].get('_posto', 0), -film[i].get('_viste', 0))
    for identici in gruppi.values():
        sciolti = sorted(identici, key=ordine)
        while sciolti:
            capo, resto, copie = sciolti[0], [], []
            for altro in sciolti[1:]:
                a, b = film[capo], film[altro]
                scarto = 3 if altro.startswith('wedo:') else 1  # wedotv indica spesso l'anno in cui il film è uscito in Italia
                stesso_anno = not a.get('a') or not b.get('a') or abs(a['a'] - b['a']) <= scarto
                simile = not a.get('d') or not b.get('d') or abs(a['d'] - b['d']) <= 0.12 * max(a['d'], b['d'])
                (copie if stesso_anno and simile and 'anime' not in (a.get('g') or []) else resto).append(altro)
            scheda = dict(film[capo])
            for altro in copie:
                for campo in ('a', 'r', 'c', 'tr', 'k'):
                    if film[altro].get(campo) and not scheda.get(campo):
                        scheda[campo] = film[altro][campo]
                if film[altro].get('g'):
                    scheda['g'] = sorted(set(scheda.get('g') or []) | set(film[altro]['g']))
                if film[altro].get('x'):
                    scheda['x'] = 1
            if copie:
                scheda['alt'] = copie[:4]
            fuori[capo] = scheda
            sciolti = resto
    return fuori


def _piattaforme_di_prima(cartella):
    """Che cosa si sapeva l'altra volta dei film in abbonamento."""
    try:
        with open(os.path.join(cartella, STATO), encoding='utf-8') as f:
            return json.load(f).get('piattaforme') or {}
    except (OSError, ValueError):
        return {}


def scansiona(cartella):
    vecchio = {}
    file = next((f for f in (os.path.join(cartella, n) for n in (FILE, 'film.json')) if os.path.exists(f)), None)
    if file:
        with open(file, encoding='utf-8') as f:
            vecchio = json.load(f)
    prima = vecchio.get('film') or {}
    tutti, problemi, raccolte, dizionario = {}, [], [], collections.defaultdict(list)

    def leggi(nome, sigla, funzione):
        """Una fonte che non risponde non svuota l'elenco: restano i film di ieri."""
        partenza = time.time()
        ieri = {i: s for i, s in prima.items() if i.startswith(sigla + ':')}
        try:
            trovati = funzione()
            if len(trovati) < 0.5 * len(ieri):
                raise RuntimeError('solo %d film, ieri erano %d' % (len(trovati), len(ieri)))
        except Exception as e:  # una fonte guasta non deve fermare le altre
            problemi.append('%s: %s' % (nome, e))
            trovati = ieri
        print('%-18s %5d film  %5.1f s' % (nome, len(trovati), time.time() - partenza), flush=True)
        tutti.update(trovati)

    def con_raccolte():
        film, gruppi = raiplay()
        raccolte.extend(gruppi)
        return film

    def con_canali():
        film, muti = youtube(dizionario)
        if muti:
            problemi.append('YouTube: canali non letti: ' + ', '.join(muti))
            film.update({i: s for i, s in prima.items() if i.startswith('yt:') and s.get('f') in muti and i not in film})
        return film

    leggi('RaiPlay', 'rai', con_raccolte)
    leggi('LA7', 'la7', la7)
    leggi('Mediaset Infinity', 'mds', lambda: mediaset(dizionario))
    leggi('ARTE', 'arte', arte)
    leggi('Internet Archive', 'ia', archivio)
    leggi('Film liberi', 'lib', lambda: liberi.leggi(scarica, insieme, AGENTE))
    leggi('Rakuten TV', 'rak', lambda: recenti.rakuten(dati, insieme, pulito, MINIMO))
    for ident, s in tutti.items():
        if ident.startswith(('rai:', 'rak:')) and s.get('a'):
            dizionario[chiave(s['t'])].append(s)
    leggi('wedotv', 'wedo', lambda: wedotv.leggi(testo, insieme, pulito, anno, MINIMO))
    for ident, s in tutti.items():
        if ident.startswith('wedo:') and chiave(s['t']) not in dizionario:
            dizionario[chiave(s['t'])].append(s)
    leggi('YouTube', 'yt', con_canali)
    completa(tutti, dizionario)
    try:
        recenti.noti(tutti, dati, cartella)
    except Exception as e:  # senza gli anni l'elenco vale lo stesso
        problemi.append('Wikipedia: %s' % e)
    for ident in [i for i, s in tutti.items() if s.get('f') in riconosci.SOLO_CON_ANNO and not s.get('a')]:
        del tutti[ident]
    elenco, stato = componi(tutti, raccolte or vecchio.get('raccolte') or [], problemi, vecchio, dizionario)
    elenco['tv'] = canali.raccogli(testo, vecchio.get('tv') or [], problemi)
    stato['tv'] = len(elenco['tv'])
    try:
        elenco['mondo'] = mondo.raccogli(vecchio.get('mondo') or [], problemi)
    except Exception as e:  # senza le TV dal mondo di oggi valgono quelle di ieri
        problemi.append('TV dal mondo: %s' % e)
        elenco['mondo'] = vecchio.get('mondo') or []
    stato['mondo'] = len(elenco['mondo'])
    try:
        stato['piattaforme'] = abbonamenti.raccogli(cartella, _piattaforme_di_prima(cartella), recenti._GENERI_WIKI, pulito, problemi, INFINITY)
    except Exception as e:  # senza le piattaforme l'elenco vale lo stesso
        problemi.append('Piattaforme: %s' % e)
    try:
        elenco['stasera'] = stasera.raccogli(dati, pulito, anno, chiave, elenco['film'], problemi)
    except Exception as e:  # senza il palinsesto l'elenco vale lo stesso
        problemi.append('Film stasera in TV: %s' % e)
    return elenco, stato


def archivio():
    """Internet Archive: i film di pubblico dominio preparati da strumenti/archivio.py e i muti scelti a mano."""
    film = {}
    for nome in ('archivio.json', 'muti.json'):
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), nome), encoding='utf-8') as f:
            film.update(json.load(f))
    return film


def componi(tutti, raccolte, problemi, vecchio, dizionario):
    completa(tutti, dizionario)
    film = fondi(tutti)
    prima = vecchio.get('film') or {}
    conosciuti = set(prima) | {a for s in prima.values() for a in s.get('alt') or []}
    fonti_di_ieri = {i.split(':')[0] for i in conosciuti}
    nuovi = []
    for ident, s in film.items():
        s.pop('_posto', None)
        if s.get('_viste'):
            s['w'] = s['_viste']
        s.pop('_viste', None)
        vecchia = prima.get(ident) or next((prima[a] for a in s.get('alt') or [] if a in prima), None)
        if vecchia is not None or ident in conosciuti:
            s['n'] = (vecchia or {}).get('n', 0)
        elif ident.split(':')[0] in fonti_di_ieri - {'ia', 'lib'}:  # una fonte appena aggiunta non riempie tutto di «Nuovo»
            s['n'] = ORA
            nuovi.append(ident)
        if not s.get('n'):
            s.pop('n', None)
    dove = {a: i for i, s in film.items() for a in [i] + (s.get('alt') or [])}
    pulite = []
    for r in raccolte:
        dentro = list(dict.fromkeys(dove[i] for i in r['film'] if i in dove))
        if len(dentro) >= 4:
            pulite.append({'nome': r['nome'], 'film': dentro})
    conto = collections.Counter(i.split(':')[0] for i in film)
    usati = {s.get('f') for s in film.values()}
    canali = {codice: dati[0] for codice, dati in riconosci.CANALI.items() if codice in usati}
    elenco = {'formato': FORMATO, 'creato': ORA, 'conto': dict(conto), 'canali': canali, 'raccolte': pulite[:16], 'film': film}
    interi = sum(not {'anime', 'corto'} & set(s.get('g') or ()) for s in film.values())  # episodi dei cartoni e cortometraggi non sono film
    return elenco, {'formato': FORMATO, 'creato': ORA, 'film': interi, 'conto': dict(conto), 'nuovi': len(nuovi),
                    'titoli_nuovi': [film[i]['t'] for i in sorted(nuovi, key=lambda i: -(film[i].get('a') or 0)) if not film[i].get('x') and 'documentario' not in (film[i].get('g') or ())][:12],
                    'problemi': problemi}


def scrivi(cartella, elenco, stato):
    import hashlib
    os.makedirs(cartella, exist_ok=True)
    grezzo = json.dumps(elenco, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    stato.update(byte=len(grezzo), sha256=hashlib.sha256(grezzo).hexdigest())
    with open(os.path.join(cartella, FILE), 'wb') as f:
        f.write(grezzo)
    with open(os.path.join(cartella, STATO), 'w', encoding='utf-8') as f:
        json.dump(stato, f, ensure_ascii=False, indent=1)


if __name__ == '__main__':
    dove = sys.argv[1]
    elenco, stato = scansiona(dove)
    print(json.dumps(stato, ensure_ascii=False))
    if len(elenco['film']) < 800:
        sys.exit('Elenco troppo corto: non lo pubblico.')
    scrivi(dove, elenco, stato)

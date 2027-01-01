"""I film in onda stasera sulle reti gratuite, dai palinsesti di Rai, Mediaset e Sky (TV8 e Cielo). L'orario è quello italiano."""
import datetime
import re
from concurrent.futures import ThreadPoolExecutor
from zoneinfo import ZoneInfo

import canali

ROMA = ZoneInfo('Europe/Rome')
RAI = 'https://www.raiplay.it'
RETI_RAI = {'rai-1': 'rai1', 'rai-2': 'rai2', 'rai-3': 'rai3', 'rai-4': 'rai4', 'rai-5': 'rai5', 'rai-movie': 'raimovie', 'rai-premium': 'raipremium'}
MEDIASET = 'https://api-ott-prod-fe.mediaset.net/PROD/play/feed/allListingFeedEpg/v2.0?byListingTime=%d~%d&byCallSign=%s'
SKY = 'https://apid.sky.it/gtv/v1/events?from=%s&to=%s&pageSize=999&pageNum=0&env=DTH&channels=%d'
RETI_SKY = {8195: 'tv8', 8133: 'cielo'}
MINIMO = 70 * 60            # un film con la pubblicità dura sempre di più


def _serata():
    """Da quando a quando è «stasera»: dalle 19 all'una di notte."""
    oggi = datetime.datetime.now(ROMA).replace(hour=19, minute=0, second=0, microsecond=0)
    return oggi, oggi + datetime.timedelta(hours=6)


def _secondi(orario):
    parti = [int(x) for x in re.findall(r'\d+', str(orario or ''))][:3]
    return sum(n * 60 ** i for i, n in enumerate(reversed(parti)))


def _rai(rete, dati, pulito, anno):
    inizio, fine = _serata()
    fuori = []
    for giorno in (inizio.date(), fine.date()):
        for e in dati('%s/palinsesto/app/%s/%s.json' % (RAI, rete, giorno.strftime('%d-%m-%Y'))).get('events') or []:
            m = re.match(r'(\d\d?):(\d\d)', str(e.get('hour') or ''))
            durata = _secondi(e.get('duration'))
            if not m or durata < MINIMO or e.get('season') or e.get('episode'):
                continue
            da = datetime.datetime(giorno.year, giorno.month, giorno.day, int(m.group(1)), int(m.group(2)), tzinfo=ROMA)
            if not inizio <= da < fine:
                continue
            programma, info = e.get('program') or {}, {}
            if programma.get('path_id'):
                try:
                    info = dati(RAI + programma['path_id']).get('program_info') or {}
                except (OSError, ValueError):
                    pass
            tipo = ((info.get('typologies') or [{}])[0].get('nome') or '')
            if tipo != 'Film' and (tipo or rete != 'rai-movie'):
                continue
            codice = re.search(r'/programmi/([\w-]+)\.json', programma.get('path_id') or '')
            fuori.append({'t': pulito(programma.get('name') or e.get('name')), 'a': anno(info.get('year')), 'tr': pulito(info.get('description') or e.get('description'), 400),
                          'img': (info.get('images') or {}).get('landscape') or e.get('image') or '', 'c': RETI_RAI[rete], 'da': int(da.timestamp()), 'al': int(da.timestamp()) + durata,
                          'k': 'rai:' + codice.group(1) if codice else ''})
    return fuori


def _mediaset(sigla, canale, dati, pulito, anno):
    inizio, fine = (int(x.timestamp()) for x in _serata())
    fuori = []
    for entrata in (dati(MEDIASET % (inizio * 1000, fine * 1000, sigla)).get('response') or {}).get('entries') or []:
        for v in entrata.get('listings') or []:
            p, da, al = v.get('program') or {}, (v.get('startTime') or 0) // 1000, (v.get('endTime') or 0) // 1000
            if 'movie' not in (str(p.get('programType')).lower(), str(p.get('mediasetprogram$editorialType')).lower()) or not inizio <= da < fine:
                continue
            titolo = pulito(v.get('mediasetlisting$epgTitle') or p.get('title'))
            if fuori and fuori[-1]['t'] == titolo:  # il film spezzato dal telegiornale è uno solo
                fuori[-1]['al'] = al
                continue
            figure = [f for f in (p.get('thumbnails') or {}).values() if f.get('url') and 480 <= (f.get('width') or 0) and 1.6 < f['width'] / (f.get('height') or 1) < 1.9]
            lunga = pulito(p.get('mediasetprogram$longDescriptionUI') or p.get('description'), 400)
            fuori.append({'t': titolo, 'a': anno(lunga[:30]), 'tr': pulito(p.get('description') or lunga, 400), 'img': min(figure, key=lambda f: f['width'])['url'] if figure else '',
                          'c': canale, 'da': da, 'al': al})
    return [f for f in fuori if f['al'] - f['da'] >= MINIMO]


def _sky(codice, canale, dati, pulito, anno):
    inizio, fine = _serata()
    utc = lambda x: x.astimezone(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    fuori = []
    for e in dati(SKY % (utc(inizio), utc(fine), codice)).get('events') or []:
        cosa = e.get('content') or {}
        if 'film' not in ((cosa.get('genre') or {}).get('name') or '').lower():
            continue
        da, al = (int(datetime.datetime.fromisoformat(str(e[k]).replace('Z', '+00:00')).timestamp()) for k in ('starttime', 'endtime'))
        if not int(inizio.timestamp()) <= da < int(fine.timestamp()) or al - da < MINIMO:
            continue
        figure = {i.get('key'): (i.get('img') or {}).get('url') for i in cosa.get('imagesMap') or []}
        figura = figure.get('background') or figure.get('cover') or ''
        fuori.append({'t': pulito(cosa.get('contentTitle') or e.get('eventTitle')), 'a': anno(e.get('eventSynopsis')), 'tr': pulito(e.get('eventSynopsis'), 400),
                      'img': 'https://guidatv.sky.it' + figura if figura.startswith('/') else figura, 'c': canale, 'da': da, 'al': al})
    return fuori


def raccogli(dati, pulito, anno, chiave, film, problemi):
    """[film in onda stasera]; k è lo stesso film già in elenco, per chi vuole vederlo dall'inizio."""
    lavori = [('Rai', lambda r=r: _rai(r, dati, pulito, anno)) for r in RETI_RAI]
    for _, nome, gruppo, temi, _, sigla in canali.NAZIONALI:
        if gruppo == 'mediaset' and sigla and temi not in ('bambini', 'notizie', 'cultura'):
            lavori.append(('Mediaset', lambda s=sigla, c=canali.scheda(0, nome, '', '', '')['i']: _mediaset(s, c, dati, pulito, anno)))
    lavori += [('Sky', lambda n=n, c=c: _sky(n, c, dati, pulito, anno)) for n, c in RETI_SKY.items()]
    fuori, guasti = [], []

    def uno(lavoro):
        try:
            return lavoro[1]()
        except Exception as e:  # una rete che non risponde non toglie le altre
            guasti.append('%s %s' % (lavoro[0], e))
            return []
    with ThreadPoolExecutor(6) as operai:
        for trovati in operai.map(uno, lavori):
            fuori += trovati
    gia = {}
    for ident, s in film.items():
        gia.setdefault(chiave(s['t']), []).append((s.get('a') or 0, ident))
    for f in fuori:
        uguali = [i for a, i in gia.get(chiave(f['t']), []) if not a or not f['a'] or abs(a - f['a']) <= 1]
        f['k'] = f['k'] if f.get('k') in film else uguali[0] if uguali else ''
    fuori = [{k: v for k, v in f.items() if v} for f in sorted(fuori, key=lambda f: (f['da'], f['c']))]
    print('Film stasera in TV: %d; %s' % (len(fuori), '; '.join('%s %s %s%s' % (datetime.datetime.fromtimestamp(f['da'], ROMA).strftime('%H:%M'), f['c'], f['t'], ' *' if f.get('k') else '') for f in fuori)))
    if guasti:
        print('  non letti: ' + '; '.join(guasti)[:600])
    if guasti and not fuori:
        problemi.append('Film stasera in TV: palinsesti non letti')
    return fuori

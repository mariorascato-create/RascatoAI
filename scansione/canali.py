"""I canali TV italiani che si vedono gratis, con l'indirizzo di chi li trasmette.

Le reti nazionali sono scritte qui. Le altre arrivano da due elenchi pubblici (Free-TV e iptv-org), tolti i canali a
pagamento e i server che ritrasmettono canali altrui. Ogni notte si prova chi risponde.
"""
import re
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

LISTE = ('https://raw.githubusercontent.com/Free-TV/IPTV/master/playlists/playlist_italy.m3u8', 'https://iptv-org.github.io/iptv/countries/it.m3u')
AGENTE = 'Mozilla/5.0 (Linux; Android 14; Mobile) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36'
MEDIASET = 'https://live02-seg.%s.cdn.mediaset.net/live/ch-%s/%s-clr.isml/index.m3u8'
DISCOVERY = 'https://streaming.aurora.enhanced.live/live/mpc/enl0eG1mLmVncmVzcy5mZDJ2eHI=/out/v1/IT_SIMULCAST/%s/CMAF/index.m3u8'
NOTTI = 3       # dopo tre notti senza risposta un canale locale esce dall'elenco

# numero sul telecomando, nome, gruppo, temi, indirizzo, sigla per sapere che cosa c'è in onda
NAZIONALI = [
    (1, 'Rai 1', 'rai', '', 'rai:rai1', 'Rai 1'), (2, 'Rai 2', 'rai', '', 'rai:rai2', 'Rai 2'), (3, 'Rai 3', 'rai', '', 'rai:rai3', 'Rai 3'),
    (21, 'Rai 4', 'rai', 'film', 'rai:rai4', 'Rai 4'), (23, 'Rai 5', 'rai', 'cultura', 'rai:rai5', 'Rai 5'), (24, 'Rai Movie', 'rai', 'film', 'rai:raimovie', 'Rai Movie'),
    (25, 'Rai Premium', 'rai', 'film', 'rai:raipremium', 'Rai Premium'), (42, 'Rai Gulp', 'rai', 'bambini', 'rai:raigulp', 'Rai Gulp'),
    (43, 'Rai Yoyo', 'rai', 'bambini', 'rai:raiyoyo', 'Rai Yoyo'), (48, 'Rai News 24', 'rai', 'notizie', 'rai:rainews24', 'Rai News 24'),
    (54, 'Rai Storia', 'rai', 'cultura', 'rai:raistoria', 'Rai Storia'), (57, 'Italiana', 'rai', 'cultura', 'rai:italiana', 'Italiana'),
    (58, 'Rai Sport', 'rai', 'sport', 'rai:raisport', 'Rai Sport'), (202, 'Rai Radio 2', 'rai', 'musica', 'rai:rairadio2', 'Rai Radio 2'),
    (210, 'Rai 4K', 'rai', '', 'rai:rai4k', 'Rai 4K'),
    (7, 'La7', 'la7', '', 'la7:la7', ''), (29, 'La7 Cinema', 'la7', 'film', 'la7:la7cinema', ''),
]
NAZIONALI += [(n, nome, 'mediaset', temi, MEDIASET % ('msf', c, c), sigla) for n, nome, temi, c, sigla in (
    (4, 'Rete 4', '', 'r4', 'R4'), (5, 'Canale 5', '', 'c5', 'C5'), (6, 'Italia 1', '', 'i1', 'I1'), (20, '20 Mediaset', 'film', 'lb', 'LB'),
    (22, 'Iris', 'film', 'ki', 'KI'), (27, 'Twentyseven', 'film', 'ts', 'TS'), (30, 'La5', '', 'ka', 'KA'), (34, 'Cine34', 'film', 'b6', 'B6'),
    (35, 'Focus', 'cultura', 'fu', 'FU'), (39, 'Top Crime', 'film', 'lt', 'LT'), (40, 'Boing', 'bambini', 'kb', 'KB'), (46, 'Cartoonito', 'bambini', 'la', 'LA'),
    (49, 'Italia 2', 'film', 'i2', 'I2'), (51, 'TGCOM24', 'notizie', 'kf', 'KF'), (55, 'Mediaset Extra', '', 'kq', 'KQ'))]
NAZIONALI += [(n, nome, 'mediaset', 'musica', MEDIASET % ('msr', c, c), '') for n, nome, c in (
    (66, 'Radio 105 TV', 'ec'), (67, 'R101 TV', 'er'), (68, 'Virgin Radio TV', 'ew'), (0, 'Radio Monte Carlo TV', 'bb'))]
NAZIONALI += [(n, nome, 'discovery', temi, DISCOVERY % c, '') for n, nome, temi, c in (
    (9, 'Nove', '', 'NOVE'), (31, 'Real Time', '', 'REALTIME'), (33, 'Food Network', 'cultura', 'FOODNETWORK'), (37, 'Discovery', 'cultura', 'DISCOVERYCHANNEL'),
    (38, 'Giallo', 'film', 'GIALLO'), (52, 'DMAX', 'cultura', 'DMAX'), (56, 'HGTV', 'cultura', 'HGTV'), (59, 'Discovery Turbo', 'cultura', 'TURBO'))]

# Le altre reti nazionali: nome negli elenchi pubblici → (numero, nome, temi)
ALTRE = {
    'tv8': (8, 'TV8', ''), 'cielo': (26, 'Cielo', 'film'), '2000': (28, 'TV2000', ''), 'qvc': (32, 'QVC', 'acquisti'), 'rtl1025': (36, 'RTL 102.5', 'musica'),
    'super': (47, 'Super!', 'bambini'), 'skytg24': (50, 'Sky TG24', 'notizie'), 'sportitalia': (60, 'Sportitalia', 'sport'), 'sportitaliaplus': (0, 'Sportitalia Plus', 'sport'),
    'sportitaliasolocalcio': (0, 'Sportitalia Solocalcio', 'sport'), 'travel': (61, 'Travel TV', 'cultura'), 'donna': (62, 'Donna TV', ''), 'supertennis': (64, 'SuperTennis', 'sport'),
    'alma': (65, 'Alma TV', 'cultura'), 'deejay': (69, 'Deejay TV', 'musica'), 'radioitalia': (70, 'Radio Italia TV', 'musica'), 'radiokisskiss': (158, 'Radio Kiss Kiss TV', 'musica'),
    'manga': (236, 'MAN-GA', 'bambini'), 'radio24ilsole24ore': (246, 'Radio 24', 'notizie'), 'bejoykids': (247, 'BeJoy Kids', 'bambini'), 'radiofreccia': (258, 'Radiofreccia', 'musica'),
    'rdssocial': (265, 'RDS Social TV', 'musica'), 'radiozeta': (266, 'Radio Zeta', 'musica'), 'radioseriea': (0, 'Radio TV Serie A', 'sport'), 'senato': (89, 'Senato TV', 'notizie'),
    'cameradeideputati': (90, 'Camera dei deputati', 'notizie'), 'classcnbc': (0, 'Class CNBC', 'notizie'), 'radiom2o': (0, 'm2o TV', 'musica'), 'radiocapitaltivu': (0, 'Radio Capital TV', 'musica'),
    'bikechannel': (0, 'Bike Channel', 'sport'), 'acisport': (0, 'ACI Sport TV', 'sport'), 'adnkronos': (0, 'Adnkronos', 'notizie'), 'canaleitalia': (0, 'Canale Italia', ''),
    '7gold': (0, '7 Gold', ''), 'cusanoitalia': (0, 'Cusano Italia TV', ''), 'radionorba': (0, 'Radio Norba TV', 'musica'), 'giornaleradio': (0, 'Giornale Radio TV', 'notizie'),
    'padrepio': (145, 'Padre Pio TV', ''), 'radioradio': (0, 'Radio Radio TV', 'notizie'), 'radioradicale': (0, 'Radio Radicale TV', 'notizie'), 'italianfishing': (0, 'Italian Fishing TV', 'sport'),
    'uninettunouniversity': (0, 'Uninettuno', 'cultura'), 'matchmusic': (0, 'Match Music', 'musica'), '7080': (0, '70-80 TV', 'musica'), 'topcalcio24': (0, 'TopCalcio24', 'sport'),
    'telepace1': (0, 'Telepace', ''), 'byoblu': (262, 'Byoblu', 'notizie'), 'equ': (0, 'EQUtv', 'sport'), 'gamberorosso': (257, 'Gambero Rosso', 'cultura'), 'gamberorossochannel': (257, 'Gambero Rosso', 'cultura'),
    'cgentertainment': (0, 'CG Entertainment', 'film'), 'mrbeananimatedit': (0, 'Mr Bean', 'bambini'), 'fifaitaly': (0, 'FIFA+', 'sport'), 'fifa+italy': (0, 'FIFA+', 'sport'),
    'failarmyitaly': (0, 'FailArmy', ''), 'thepetcollectiveitaly': (0, 'The Pet Collective', ''), 'lovetheplanetit': (0, 'Love the Planet', 'cultura'), 'acisportsd': (0, 'ACI Sport TV', 'sport'),
    'radioitaliatrend': (0, 'Radio Italia Trend', 'musica'), 'telemontecarlo': (0, 'Telemontecarlo', ''), 'romantica': (0, 'Romantica TV', 'musica'),
}
CAMPANIA = {
    'canale21': 'Canale 21', 'canale21extra': 'Canale 21 Extra', 'canale8campania': 'Canale 8', 'canale8': 'Canale 8', 'lira': 'Lira TV Salerno', 'telecoloresalerno': 'Telecolore Salerno', 'stile': 'Stile TV',
    'setcilento': 'Set TV Cilento', 'ottochannel': 'Otto Channel', 'telea': 'Tele A', 'lunanapoli': 'TV Luna', 'partenope': 'Partenope TV', 'primanapoli': 'Prima TV Napoli',
    'quartocanaleflegreo': 'Quarto Canale Flegreo', 'rtnnapoli': 'RTN Napoli', '7benevento': 'TV7 Benevento', 'digital7benevento': 'TV7 Benevento', 'digitaltv7benevento': 'TV7 Benevento', 'campane1': 'TV Campane', 'radionapoliemme': 'Napoli Emme', 'lab': 'Lab TV Benevento', 'teleischia': 'Tele Ischia', 'telelaccoameno': 'Tele Lacco Ameno',
    'teleclubitalia': 'Tele Club Italia', 'teleradioercolano': 'Tele Radio Ercolano', 'telestabiagigli': 'Tele Stabia', 'campiflegrei': 'TV Campi Flegrei', 'videonola': 'Video Nola',
    'telenostra': 'Tele Nostra Avellino', 'radiokisskissnapoli': 'Kiss Kiss Napoli TV', 'kisskissnapoli': 'Kiss Kiss Napoli TV', 'napoliemme': 'Napoli Emme', 'minformo': 'Minformo TV',
}
# Server che ritrasmettono canali altrui senza dire chi sono, indirizzi usa e getta, siti che non sono un flusso.
_MAI_DA = re.compile(r'jmp2\.uk|imamhossain|liveplustv|waterbear|d3k8wzt41aflvx|d15umi5iaezxgx|d1chghleocc9sm|team-tv|cdn-redge|netplus\.ch|ranapkz|streamer-jv9|stucazz|giatvcdn|plenitas|dailymotion\.com|youtube\.com|twitch\.tv|\.wmv|\.mp4|\.php|chunklist', re.I)
_A_PAGAMENTO = re.compile(r'\bsky (?!tg)|\bdazn|eurosport|comedy central|nick ?(?:jr|elodeon)|\bmtv\b|dea ?kids|cartoon network|caccia|milan tv|inter tv|lazio style|horse tv|nautical|boing plus|mediaset italia|'
                          r'rai (?:italia|world|sport 2|3 |1 |2 )|mediaset .*(?:usa|australia|america)|passione ?lotto|webcom|\bshopping\b|juwelo|qvc italia|monoscopio', re.I)


def chiave(nome):
    nome = re.sub(r'\([^)]*\)|\[[^\]]*\]|[ⒼⓈⓎⓉ]|[–-]\s.*$', ' ', nome.lower())
    nome = nome.replace('è', 'e').replace("'", '')
    return re.sub(r'[^a-z0-9]', '', re.sub(r'\b(?:tv|hd|televisione|television)\b', ' ', re.sub(r'([a-z])tv\b', r'\1', nome)))


def leggi(testo):
    """[(nome, indirizzo, gruppo)] da una lista M3U."""
    fuori, nome, gruppo = [], '', ''
    for riga in testo.splitlines():
        riga = riga.strip()
        if riga.startswith('#EXTINF'):
            nome = riga.rsplit(',', 1)[-1].strip()
            gruppo = (re.search(r'group-title="([^"]*)"', riga) or [0, ''])[1]
        elif riga and not riga.startswith('#') and nome:
            fuori.append((nome, riga, gruppo))
            nome = ''
    return fuori


def ammesso(nome, url):
    host = urllib.parse.urlsplit(url).hostname or ''
    return not (_MAI_DA.search(url) or _A_PAGAMENTO.search(nome) or re.match(r'^[\d.]+$', host))


def _leggi(apri, url, quanto):
    with apri(urllib.request.Request(url, headers={'User-Agent': AGENTE, 'Accept': '*/*'}), timeout=12) as x:
        return x.geturl(), x.read(quanto)


def _fino_al_video(url):
    """Segue la diretta come fa un lettore: elenco delle qualità, elenco dei pezzi, primo pezzo di video."""
    apri = urllib.request.build_opener(urllib.request.HTTPCookieProcessor()).open
    dove = url
    for _ in range(3):
        dove, grezzo = _leggi(apri, dove, 600000)
        testo = grezzo.decode('utf-8', 'replace')
        if 'SAMPLE-AES' in testo or '<ContentProtection' in testo:
            return 'protetto'
        if '#EXTM3U' not in testo[:400]:
            return 'non è un flusso'
        voci = [r.strip() for r in testo.splitlines() if r.strip() and not r.startswith('#')]
        if not voci:
            return 'elenco vuoto'
        if '#EXTINF' in testo:
            if '#EXT-X-ENDLIST' in testo:
                return 'non è una diretta'
            pezzo = _leggi(apri, urllib.parse.urljoin(dove, voci[max(0, len(voci) - 2)]), 2000)[1]
            return 'ok' if len(pezzo) > 180 and not pezzo.lstrip().startswith(b'<') else 'nessun video'
        dove = urllib.parse.urljoin(dove, voci[0])
    return 'elenchi senza fine'


def prova(url):
    """«ok» se arriva il video, «estero» se risponde solo dall'Italia, «protetto», oppure il motivo per cui non va."""
    motivo = ''
    for _ in range(2):
        try:
            motivo = _fino_al_video(url)
            if motivo in ('ok', 'protetto', 'non è una diretta'):
                return motivo
        except urllib.error.HTTPError as e:
            if e.code in (401, 403, 451):
                return 'estero'
            motivo = 'HTTP %d' % e.code
        except Exception as e:  # rete, certificati, tempi
            motivo = type(e).__name__
    return motivo


def scheda(numero, nome, gruppo, temi, url, sigla=''):
    voce = {'i': re.sub(r'[^a-z0-9]+', '', nome.lower()), 'n': nome, 'g': gruppo, 'u': url}
    if numero:
        voce['c'] = numero
    if temi:
        voce['t'] = temi
    if sigla:
        voce['o'] = sigla
    return voce


def raccogli(scarica, prima=(), problemi=None):
    """L'elenco dei canali. scarica(indirizzo) → testo; prima: l'elenco di ieri."""
    canali = [scheda(*c) for c in NAZIONALI]
    presi = {chiave(c['n']) for c in canali} | {'20', '27twentyseven', 'tgcom24', 'raiscuola', 'turbo', 'discoverychannel', 'discoveryturbo', 'hgtv', 'la5', 'rairadio2visualradio', 'radiomontecarlo', 'boing', 'la7d'}
    liste = []
    for posto, lista in enumerate(LISTE):
        try:
            liste.append((posto, leggi(scarica(lista))))
        except Exception as e:
            (problemi if problemi is not None else []).append('canali TV, elenco %d: %s' % (posto + 1, e))
    candidati, visti = {}, set()
    for posto, voci in liste:
        for nome, url, gruppo in voci:
            k = chiave(nome)
            dove = re.sub(r'^https?://([^/:]+)(?::\d+)?', r'\1', url.split('?')[0])
            if not k or k in presi or not ammesso(nome, url) or dove in visti:
                continue
            visti.add(dove)
            pulito = ' '.join(re.sub(r'\([^)]*\)|\[[^\]]*\]|[ⒼⓈⓎⓉ]', ' ', nome).split())
            if k in ALTRE:
                numero, vero, temi = ALTRE[k]
                nuova = scheda(numero, vero, 'altre', temi, url)
            elif k in CAMPANIA:
                nuova = scheda(0, CAMPANIA[k], 'campania', '', url)
            else:
                nuova = scheda(0, pulito, 'locali', 'musica' if gruppo == 'Music' or re.search(r'\bradio\b', nome, re.I) else '', url)
            candidati.setdefault(nuova['i'], []).append(nuova)
    vecchi = {c['i']: c for c in prima}
    if not liste:  # senza gli elenchi pubblici restano i canali di ieri
        return canali + [c for c in prima if c['g'] in ('altre', 'campania', 'locali')]
    gruppi = list(candidati.values())
    with ThreadPoolExecutor(24) as operai:
        esiti = list(operai.map(lambda g: [prova(c['u']) for c in g[:3]], gruppi))
    fuori, morti = [], []
    for gruppo, esito in zip(gruppi, esiti):
        buono = next((c for c, e in zip(gruppo, esito) if e == 'ok'), None) or next((c for c, e in zip(gruppo, esito) if e == 'estero'), None)
        if buono is None:
            vecchio = vecchi.get(gruppo[0]['i'])
            if vecchio is None or vecchio.get('m', 0) + 1 >= NOTTI:
                morti.append('%s (%s)' % (gruppo[0]['n'], esito[0]))
                continue
            buono = dict(vecchio, m=vecchio.get('m', 0) + 1)
        fuori.append(buono)
    ordine = {'altre': 0, 'campania': 1, 'locali': 2}
    fuori.sort(key=lambda c: (ordine[c['g']], c.get('c') or 9999, c['n'].lower()))
    mie = [c for c in canali if c['u'].startswith('http')]
    with ThreadPoolExecutor(12) as operai:
        print('Reti scritte qui:', ', '.join('%s %s' % (c['n'], e) for c, e in zip(mie, operai.map(lambda c: prova(c['u']), mie))))
    print('Rispondono solo dall\'Italia:', ', '.join(g[0]['n'] for g, e in zip(gruppi, esiti) if 'estero' in e and 'ok' not in e))
    print('Canali TV: %d nazionali scritti qui, %d da elenchi pubblici, %d non rispondono: %s' % (len(canali), len(fuori), len(morti), '; '.join(morti)[:1500]))
    return canali + fuori


if __name__ == '__main__':
    import json

    def scarica(u):
        with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': AGENTE}), timeout=40) as x:
            return x.read().decode('utf-8', 'replace')
    tutti = raccogli(scarica)
    print('reti scritte qui:', [(c['n'], prova(c['u'])) for c in tutti if c['u'].startswith('http') and c['g'] in ('mediaset', 'discovery')])
    for g in ('altre', 'campania', 'locali'):
        print('\n' + g, sum(c['g'] == g for c in tutti))
        print('; '.join('%s%s%s' % ('%d ' % c['c'] if c.get('c') else '', c['n'], ' [%s]' % c['t'] if c.get('t') else '') for c in tutti if c['g'] == g))
    print('JSON ' + json.dumps(tutti, ensure_ascii=False, separators=(',', ':')))

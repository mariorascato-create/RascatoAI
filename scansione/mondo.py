"""Le TV dal mondo: ucraine in testa, poi quelle in lingua russa e le altre.

Solo chi trasmette gratis, dal suo indirizzo o dal suo canale ufficiale. Ogni notte si prova chi risponde.
Restano fuori:
- i canali che l'Unione Europea vieta di ritrasmettere (Pervyj Kanal, Rossija 1 e 24, NTV, REN TV, TV Centr, Zvezda, RT e gli altri);
- le TV delle zone occupate dell'Ucraina;
- i siti che ritrasmettono canali altrui, e chi apre i canali solo dalla propria pagina con una chiave.
Indirizzi: http… è il flusso di chi trasmette, yt:@nome la diretta del suo canale YouTube, dm:codice quella su Dailymotion.
"""
import http.cookiejar
import json
import re
import unicodedata
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import canali

DW = 'https://dwamdstream%s.akamaized.net/hls/live/%s/dwstream%s/index.m3u8'
F24 = 'https://live.france24.com/hls/live/%s/%s_HI_HLS/master_5000.m3u8'
TRT = 'https://tv-%s.medya.trt.com.tr/master.m3u8'
ERT = 'https://ert-ucdn.broadpeak-aas.com/bpk-tv/%s/default/index.m3u8'
GEORGIA = 'https://tv.cdn.xsg.ge/%s/index.m3u8'

# nome, nome originale e che cosa trasmette, indirizzo, parole che distinguono la diretta giusta quando su YouTube ce n'è più d'una
TABELLA = {
    'ucraina': [
        ('24 Kanal', '24 Канал · notizie', 'https://streamvideol1.luxnet.ua/news24/smil:news24.stream.smil/playlist.m3u8'),
        ('1+1', '1+1 · rete nazionale', 'yt:@1plus1', '1\\+1'),
        ('ICTV', 'ICTV · rete nazionale', 'yt:@ictv', 'ICTV'),
        ('STB', 'СТБ · rete nazionale', 'yt:@Telekanal_STB', 'СТБ'),
        ('Novyj Kanal', 'Новий канал · rete nazionale', 'yt:@novy_channel', 'Нов\\w+ канал'),
        ('Inter', 'Інтер, Подробиці · notizie', 'yt:@podrobnostiua', 'Інтер'),
        ('Suspilne', 'Суспільне · TV pubblica', 'yt:@SuspilneNews'),
        ('TSN', 'ТСН · notizie di 1+1', 'yt:@tsn', 'ТСН'),
        ('Fakty ICTV', 'Факти ICTV · notizie', 'yt:@FaktyICTVchannel', 'Факти'),
        ('5 Kanal', '5 канал · notizie', 'yt:@5channel', '5 канал'),
        ('Espreso', 'Еспресо · notizie', 'yt:@EspresoTv', 'ефір Еспресо'),
        ('Prjamyj', 'Прямий · notizie', 'yt:@pryamiy', 'Прямий'),
        ('My - Ukrajina', 'Ми – Україна · notizie', 'yt:@weukrainetv', 'Ми . Україна'),
        ('Kyjiv24', 'Київ24 · notizie', 'yt:@KYIV24live', 'ефір'),
        ('Apostrof TV', 'Апостроф TV · notizie', 'yt:@ApostropheTV', 'наживо'),
        ('Rada', 'Рада · parlamento', 'yt:@RadaTVchannel', 'Рада'),
        ('STB Serial', 'СТБ. Серіал · serie TV', 'yt:@STBSerial'),
        ('Kvartal 95', 'Студія Квартал 95 · film e serie', 'yt:@svaty95'),
        ('Krajina U', 'Країна У · serie comiche', 'yt:@KrainaU95'),
        ('Slid', 'Слід · serie gialla', 'yt:@Slid_UA'),
        ('Slipa', 'Сліпа · serie TV', 'yt:@Slipa_UA'),
        ('Dnipro TV', 'ДніпроTV · Dnipro', 'yt:@DniproTV', 'ефір'),
        ('IRT', 'ІРТ · TV locale', 'https://stream.irt.ua/memfs/8fac7cbb-3356-4a03-bb77-4439b727ebd2.m3u8'),
        ('OTV', 'ОТВ · TV locale', 'https://stream.otv.ua/memfs/028e5947-073f-4b4e-a47f-70e59ca3ee36.m3u8'),
        ('Peršyj miskyj', 'Перший міський · Odessa', 'https://live.1tv.od.ua/stream1/channel1/playlist.m3u8'),
        ('Simon', 'Simon, Об\'єктив · Charkiv', 'https://hls.simon.ua/live-HD/live/playlist.m3u8'),
        ('TVA', 'ТВА · Černivci', 'https://hls.cdn.ua/tva.ua_live/livestream/playlist.m3u8'),
        ('RAI Ukrajina', 'РАІ · Ucraina occidentale', 'https://stream.rai.ua/rai/stream.m3u8'),
        ('NTK', 'НТК · Kolomyja', 'https://stream.ntktv.ua/s/ntk/ntk.m3u8'),
        ('ZTV', 'Z · comune di Zaporižžja', 'http://stream.ztv.zp.ua/hls/live.m3u8'),
        ('EWTN Ukrajina', 'EWTN · TV cattolica', 'https://cdn3.wowza.com/1/WjduMm1tYnlwNXQx/M01NV3Uz/hls/live/playlist.m3u8'),
        ('Happy Radio TV', 'Happy Radio · musica', 'https://tv.happyradio.fm/live/index.m3u8'),
    ],
    'russo': [
        ('Nastojaščee Vremja', 'Настоящее Время · notizie', 'https://rferl-ingest.akamaized.net/hls/live/2121657/tvmc05/playlist.m3u8'),
        ('Dožd', 'Дождь · notizie', 'https://wl.tvrain.tv/transcode/ngrp:ses_all/playlist.m3u8'),
        ('FREEDOM', 'FREEДОМ · TV ucraina in russo', 'yt:@FREEDOM_TV', 'прямой эфир'),
        ('Euronews in russo', 'Euronews по-русски · notizie', 'dm:xar7xr2'),
        ('DW in russo', 'DW на русском · notizie', 'yt:@dwrussian', '24/7'),
        ('ETV+', 'ETV+ · TV estone in russo', 'https://sb.err.ee/live/etvpluss.m3u8'),
    ],
    'mondo': [
        ('Euronews in italiano', 'Notizie, in italiano', 'dm:xar7up2'),
        ('TeleTicino', 'Svizzera, in italiano', 'https://vstream-cdn.ch/hls/teleticino_720p/index.m3u8'),
        ('BBC News', 'Notizie, in inglese', 'yt:@BBCNews', 'watch bbc'),
        ('CNN Headlines', 'Notizie, in inglese', 'yt:@CNN', '24/7'),
        ('Sky News', 'Notizie, in inglese', 'yt:@SkyNews', 'sky news'),
        ('Al Jazeera English', 'Notizie, in inglese', 'https://live-hls-apps-aje-fa.getaj.net/AJE/index.m3u8'),
        ('DW English', 'Notizie, in inglese', DW % ('102', '2015525', '102')),
        ('France 24 English', 'Notizie, in inglese', F24 % ('2037218', 'F24_EN')),
        ('Euronews English', 'Notizie, in inglese', 'dm:xar7p26'),
        ('CBS News', 'Notizie, in inglese', 'https://dai.google.com/linear/hls/event/Sid4xiTQTkCT1SLu6rjUSQ/master.m3u8'),
        ('ABC News', 'Notizie, in inglese', 'yt:@ABCNews', '24/7'),
        ('NBC News', 'Notizie, in inglese', 'yt:@NBCNews', 'news now'),
        ('Bloomberg TV', 'Economia, in inglese', 'https://bloomberg.com/media-manifest/streams/eu.m3u8'),
        ('NHK World', 'Giappone, in inglese', 'https://masterpl.hls.nhkworld.jp/hls/w/live/smarttv.m3u8'),
        ('Arirang', 'Corea, in inglese', 'https://amdlive-ch01-ctnd-com.akamaized.net/arirang_1ch/smil:arirang_1ch.smil/playlist.m3u8'),
        ('TRT World', 'Turchia, in inglese', TRT % 'trtworld'),
        ('TVP World', 'Polonia, in inglese', 'yt:@tvpworld', 'livestream'),
        ('CNA', 'Asia, in inglese', 'yt:@channelnewsasia', '24/7'),
        ('India Today', 'India, in inglese', 'https://indiatodaylive.akamaized.net/hls/live/2014320/indiatoday/indiatodaylive/playlist.m3u8'),
        ('NDTV', 'India, in inglese', 'https://ndtv24x7elemarchana.akamaized.net/hls/live/2003678/ndtv24x7/master.m3u8'),
        ('NASA', 'La Terra dalla Stazione spaziale', 'yt:@NASA', 'international space station'),
        ('France 24', 'Notizie, in francese', F24 % ('2037179-b', 'F24_FR')),
        ('BFM TV', 'Notizie, in francese', 'https://ncdn-live-bfm.pfd.sfr.net/shls/LIVE$BFM_TV/index.m3u8?end=END&start=LIVE'),
        ('Euronews français', 'Notizie, in francese', 'dm:xar7rqu'),
        ('RTVE 24h', 'Notizie, in spagnolo', 'https://rtvelivestream.rtve.es/rtvesec/24h/24h_main_dvr.m3u8'),
        ('France 24 Español', 'Notizie, in spagnolo', F24 % ('2037220', 'F24_ES')),
        ('DW Español', 'Notizie, in spagnolo', DW % ('104', '2015530', '104')),
        ('Euronews español', 'Notizie, in spagnolo', 'dm:xar7r9y'),
        ('Canal 26', 'Argentina, in spagnolo', 'https://stream-gtlc.telecentro.net.ar/hls/canal26hls/main.m3u8'),
        ('tagesschau24', 'Notizie, in tedesco', 'https://tagesschau.akamaized.net/hls/live/2020115/tagesschau/tagesschau_1/master.m3u8'),
        ('Euronews deutsch', 'Notizie, in tedesco', 'dm:xar7mp6'),
        ('Deluxe Music', 'Musica, dalla Germania', 'https://sdn-global-live-streaming-packager-cache.3qsdn.com/13456/13456_264_live.m3u8'),
        ('RTP África', 'In portoghese', 'https://streaming-live.rtp.pt/liverepeater/smil:rtpafrica.smil/playlist.m3u8'),
        ('TV Brasil', 'Brasile, in portoghese', 'https://tvbrasil-stream.ebc.com.br/index.m3u8'),
        ('Euronews português', 'Notizie, in portoghese', 'dm:xar7x6q'),
        ('TVR Internațional', 'Romania', 'https://tvr-international.lg.mncdn.com/tvrinternational/smil:tvrinternational.smil/playlist.m3u8'),
        ('TVR 1', 'Romania', 'https://tvr-1.lg.mncdn.com/tvr1/smil:tvr1.smil/playlist.m3u8'),
        ('Antena 3 CNN', 'Romania, notizie', 'https://live3vox.antenaplay.ro/a3free/a3free.m3u8'),
        ('Digi24', 'Romania, notizie', 'https://edge-ar.rcs-rds.ro/digi24ar/index.m3u8'),
        ('Realitatea Plus', 'Romania, notizie', 'https://stream.realitatea.net/realitatea/plus_md/ts:playlist.m3u8'),
        ('Moldova 1', 'Moldavia', 'https://v0.trm.md/static/streaming-playlists/hls/9b79338b-1870-4cd7-91d4-0f6ce5cac7ca/master.m3u8'),
        ('Moldova 2', 'Moldavia', 'https://v0.trm.md/static/streaming-playlists/hls/d5fafab0-9c37-4746-9e7a-b2d6c0427015/master.m3u8'),
        ('Vocea Basarabiei', 'Moldavia', 'https://media.voceabasarabiei.md/vocea/bitrate_1080p.m3u8'),
        ('Syri TV', 'Albania', 'https://stream.syritv.al/live/syritv/playlist.m3u8'),
        ('Ora News', 'Albania, notizie', 'https://live1.mediadesk.al/oranews.m3u8'),
        ('CNA Albania', 'Albania, notizie', 'https://live1.mediadesk.al/cnatvlive.m3u8'),
        ('News 24 Albania', 'Albania, notizie', 'https://tv.balkanweb.com/news24/livestream/playlist.m3u8'),
        ('Euronews Polska', 'Polonia, notizie', 'https://cdn-euronews.akamaized.net/live/eds/euronews-pl/26382/index.m3u8'),
        ('Belsat', 'Bielorussia', 'yt:@belsat_news', 'эфір|эфир'),
        ('ERT News', 'Grecia, notizie', ERT % 'ERTNews'),
        ('ERT Cosmos', 'Grecia', ERT % 'ERTCosmos'),
        ('TRT 1', 'Turchia', TRT % 'trt1'),
        ('TRT Haber', 'Turchia, notizie', TRT % 'trthaber'),
        ('TRT Türk', 'Turchia', TRT % 'trtturk'),
        ('TRT Avaz', 'Turchia', TRT % 'trtavaz'),
        ('TRT Müzik', 'Turchia, musica', TRT % 'trtmuzik'),
        ('Al Jazeera', 'Notizie, in arabo', 'https://live-hls-web-aja.getaj.net/AJA/index.m3u8'),
        ('Al Arabiya', 'Notizie, in arabo', 'https://live.alarabiya.net/alarabiapublish/alarabiya.smil/playlist.m3u8'),
        ('Sky News Arabia', 'Notizie, in arabo', 'https://stream.skynewsarabia.com/hls/sna.m3u8'),
        ('France 24 Arabic', 'Notizie, in arabo', F24 % ('2037222', 'F24_AR')),
        ('DW Arabia', 'Notizie, in arabo', DW % ('103', '2015526', '103')),
        ('Medi1 TV', 'Marocco, in arabo', 'https://cdn.live.easybroadcast.io/abr_corp/83_medi1tv-arabic_g90v4ec/playlist.m3u8'),
        ('Medi1 Maghreb', 'Marocco, in arabo e francese', 'https://cdn.live.easybroadcast.io/abr_corp/83_medi1tv-maghreb_jnbspmg/playlist.m3u8'),
        ('Kan 11', 'Israele', 'https://kancdn.medonecdn.net/livehls/oil/kancdn-live/live/kan11/live.livx/playlist.m3u8'),
        ('GPB 1', 'Georgia', GEORGIA % 'gpb-1tv'),
        ('GPB 2', 'Georgia', GEORGIA % 'gpb-2tv'),
        ('Imedi', 'Georgia', GEORGIA % 'imedihd'),
        ('Aaj Tak', 'India, in hindi', 'https://feeds.intoday.in/aajtak/api/master.m3u8'),
    ],
}
NOTIZIE_IN_ITALIANO = ('Euronews in italiano',)     # stanno anche nel gruppo «Notizie»
_CONTINUA = re.compile(r'прям\w+ (?:еф|эф|трансл)|24/7|онлайн|наживо|\blive\b|телемарафон|directo?\b|diretta', re.I)
_COMPUTER = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'


def _leggi(apri, url, **altre):
    with apri(urllib.request.Request(url, headers=dict({'User-Agent': _COMPUTER, 'Accept-Language': 'uk,en'}, **altre)), timeout=20) as x:
        return x.read(6000000).decode('utf-8', 'replace')


def dirette(pagina):
    """[(video, titolo)] di ciò che è in onda adesso, dalla pagina «Dal vivo» di un canale YouTube."""
    m = re.search(r'var ytInitialData = (\{.*?\});</script>', pagina, re.S)
    fuori, resto = [], [json.loads(m.group(1))] if m else []
    while resto:
        x = resto.pop()
        if isinstance(x, dict):
            video = x.get('videoId') if 'thumbnailOverlays' in x else x.get('contentId') if 'contentImage' in x else ''
            if video and re.search(r'BADGE_STYLE_LIVE|"style": ?"LIVE"', json.dumps(x)):
                titolo = ''.join(r.get('text', '') for r in (x.get('title') or {}).get('runs') or []) or \
                    (((x.get('metadata') or {}).get('lockupMetadataViewModel') or {}).get('title') or {}).get('content') or ''
                fuori.append((video, titolo))
                continue
            resto.extend(reversed(list(x.values())))
        elif isinstance(x, list):
            resto.extend(reversed(x))
    return list(dict.fromkeys(fuori))


def scegli(trovate, parole):
    """Fra più dirette dello stesso canale tiene quella continua: lo dice il titolo."""
    def punti(voce):
        return bool(parole and re.search(parole, voce[1], re.I)), len({p.lower() for p in _CONTINUA.findall(voce[1])})
    return max(trovate, key=punti) if trovate else None


def _youtube(voce):
    trovata = scegli(dirette(_leggi(urllib.request.urlopen, 'https://www.youtube.com/%s/streams' % urllib.parse.quote(voce['u'][3:], safe='@/'), Cookie='SOCS=CAI')), voce.get('w', ''))
    if not trovata:
        return 'non è in onda'
    voce['v'] = trovata[0]
    return 'ok'


def _dailymotion(voce):
    """Come il lettore di Dailymotion: i dati del video, poi il flusso con gli stessi biscotti."""
    apri = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())).open
    dati = json.loads(_leggi(apri, 'https://www.dailymotion.com/player/metadata/video/' + voce['u'][3:]))
    url = (((dati.get('qualities') or {}).get('auto') or [{}])[0]).get('url')
    if not url:
        return str((dati.get('error') or {}).get('title') or 'senza flusso')
    return 'ok' if '#EXTM3U' in _leggi(apri, url, Referer='https://geo.dailymotion.com/', Origin='https://geo.dailymotion.com') else 'non è un flusso'


def prova(voce):
    """«ok» se trasmette, altrimenti il motivo. Di un canale YouTube segna anche il video in onda."""
    come = {'yt:': _youtube, 'dm:': _dailymotion}.get(voce['u'][:3])
    if not come:
        return canali.prova(voce['u'])
    motivo = ''
    for _ in range(2):
        try:
            motivo = come(voce)
            if motivo == 'ok':
                break
        except Exception as e:  # rete, pagina cambiata
            motivo = '%s %s' % (type(e).__name__, getattr(e, 'code', ''))
    return motivo


def voci():
    """Tutti i canali della tabella, pronti per l'elenco."""
    fuori = []
    for gruppo, righe in TABELLA.items():
        for nome, che_cosa, url, *parole in righe:
            voce = {'i': 'm' + re.sub(r'[^a-z0-9+]+', '', _semplice(nome)), 'n': nome, 'g': gruppo, 'u': url, 'd': che_cosa}
            if parole:
                voce['w'] = parole[0]
            if nome in NOTIZIE_IN_ITALIANO:
                voce['t'] = 'notizie'
            fuori.append(voce)
    return fuori


def _semplice(nome):
    return ''.join(c for c in unicodedata.normalize('NFD', nome.lower()) if not unicodedata.combining(c))


def raccogli(prima=(), problemi=None):
    """L'elenco delle TV dal mondo che questa notte rispondono. prima: l'elenco di ieri."""
    tutte, vecchie = voci(), {c['i']: c for c in prima}
    with ThreadPoolExecutor(16) as operai:
        esiti = list(operai.map(prova, tutte))
    fuori, muti = [], []
    for voce, esito in zip(tutte, esiti):
        if esito != 'ok':
            vecchia = vecchie.get(voce['i'])
            muti.append('%s (%s)' % (voce['n'], esito))
            if vecchia is None or vecchia.get('m', 0) + 1 >= canali.NOTTI:
                continue
            voce.update({k: vecchia[k] for k in ('v',) if k in vecchia}, m=vecchia.get('m', 0) + 1)
        fuori.append(voce)
    print('TV dal mondo: %d su %d; non rispondono: %s' % (len(fuori), len(tutte), '; '.join(muti)))
    if problemi is not None and len(muti) > len(tutte) // 2:
        problemi.append('TV dal mondo: ne rispondono solo %d su %d' % (len(tutte) - len(muti), len(tutte)))
    return fuori


if __name__ == '__main__':
    trovati = raccogli()
    for g in TABELLA:
        print('\n%s %d' % (g, sum(c['g'] == g for c in trovati)))
        print('; '.join(c['n'] + (' [%s]' % c['v'] if c.get('v') else '') for c in trovati if c['g'] == g))
    print('JSON ' + json.dumps(trovati, ensure_ascii=False, separators=(',', ':')))

"""Riconosce i film interi in italiano tra i video dei canali YouTube di chi ne ha i diritti."""
import html
import re

import generi
import titoli

# codice: (nome, canale senza «UC», genere di tutto il canale)
CANALI = {
    'moviedome': ('Moviedome Italia', '4rMaEpZKmKwQJHtMUi3IaA', ''),
    'filmisnow': ('Cinema FilmIsNow', '65LZ_Z4taPE_keEF25o6Pw', ''),
    'filmemore': ('Film&More', '2DWplnIpAtu9OWgH9-ZVrQ', ''),
    'cinemadame': ('CineMadame', 'G6uomZkstGuNLwGmYMLbJw', ''),
    'moviesaction': ('Movies in Action', 'yzV93S6FKWPNtbxvl2DmJQ', 'azione'),
    'screamtime': ('Screamtime', 'avdo7TCQrJRxYt2QMj2Zaw', 'horror'),
    'filmfamily': ('Film Family', 'ynF-hNj6yCMNa-LqWPzJnA', 'famiglia'),
    'fffserata': ('FFF Seconda Serata', 'bHyTxV_6Xz9FUXkGagH4bw', ''),
    'fffnovecento': ('FFF Nuovo Cinema Novecento', 'fn6p4V7NOtXYiCLTNc2oDA', ''),
    'filmclips': ('Film&Clips in Italiano', 'GoazA0Z4aoBccf3cdrBRfA', ''),
    'topfilm': ('TOP Film in Italiano', 'Eo4qj0qO-yWIn5n7v-3lmw', ''),
    'fcazione': ('Film&Clips Azione', '81Zj2wx5458uUgSK84oahw', 'azione'),
    'azione360': ('Azione360', '9P4LaNbn7uOkiex9tyEyCw', 'azione'),
    'fccommedia': ('Film&Clips Commedia', 'rOEtTBw_nUv_r5x7Uvebag', 'commedia'),
    'amore': ('Amore e Commedia', 'yIit18QmLdVklHdvNn_YHw', 'romantico'),
    'topthriller': ('Top Thriller in Italiano', 'EfesrIevLSToyw0U6v7gQw', 'thriller'),
    'western': ('Film Western in Italiano', 'AfXQ_YeB7krOEl5vYycnkQ', 'western'),
    'catastrofi': ('Film&Catastrofi', '97sHp-2ugOSwBiiP5C8CCA', 'fantascienza'),
    'bizzarro': ('Bizzarro Movies', '4apHWihzevipjsb0mT1y3A', 'horror'),
    'fceroi': ('Film&Clips Eroi e Leggende', 'oXMyv82LqKoKEedzGaZPgQ', 'azione'),
    'fcbn': ('Film&Clips Bianco e Nero', '5zB6Yi0zItVSh-TAK1F2KQ', 'classici'),
    'segreto': ('Cinema Segreto', 'lI02dK6GIjzulYFDKS7vMw', ''),
    'blueswan': ('Blue Swan Entertainment', 'ElISJ4xHN50JzFVL8OPSrA', ''),
    'videa': ('Videa', 'OlX73eAZzsGaexSS0Jk73g', ''),
    'cg': ('CG Entertainment', 'eWzte2dR3JMxhDgv-PWqTw', ''),
    'bigtime': ('Bigtime', 'k-xJGWCgWVr3V4xuCOIuIQ', ''),
    'whiterose': ('Whiterose Pictures', 'TWf4t474Zdr_oTvIb7p08A', ''),
    'fchorror': ('Film&Clips Horror', 'eAvnOVayL-xmQUCnZvIVyw', 'horror'),
    'poliziottesco': ('Cinema Poliziottesco', 'qvAAKgK9kRJwlEIdMCCKwA', 'thriller'),
    'fffmalavita': ('FFF Malavita', 'nlIHy-GFS1wu0lhUrgDikQ', 'thriller'),
    'peplum': ('Western e Peplum', 'rScQ_gQ_aJs-A7ZfadxbLg', ''),
    'grjngo': ('Grjngo', 'ZycS8foaGIQ0cb2Lg61u1g', 'western'),
    'docuvisione': ('DocuVisione', 'xHKHdQ8-s6k4NN_Coy7qBw', 'documentario'),
    'filmeclips': ('Film&Clips', 'NT5YLfnn2cQGIxGw8iOxJQ', ''),
    'kult': ('Kult Movie', 'jY5y1JFEqzq-iJoMF9MqTA', ''),
    'movieon': ('Movie On', 'NaxIVFW4xvY6ZlZDNuML4A', ''),
    'boxoffice': ('Boxoffice Italia', 'zhkZlwOzhFVIDsF7AMFSaA', ''),
    'mondotv': ('I film di Mondo TV', 'KFedDYAVVsMb9iTri9F5BA', 'famiglia'),
    'yamato': ('Yamato Animation', 'H0Zv73o8yMbH5h44FtehVw', 'anime'),
    'winx': ('Winx Club', 'wk4BQN1c2R6rTZe_5d6kiQ', 'anime'),
    'stilton': ('Geronimo Stilton', 'btZJk5f58mkvdGBooT9_YA', 'anime'),
}
# Canali in più lingue: valgono solo i video che dicono di essere in italiano.
MISTI = ('grjngo', 'filmeclips')
# Il canale più grande, migliaia di video: si tengono solo i film di cui si conosce l'anno, così il titolo è sicuro.
SOLO_CON_ANNO = ('filmeclips',)
# Canali che mescolano film doppiati e film in inglese con i sottotitoli: si tengono i primi.
SOLO_DOPPIATI = ('fchorror', 'peplum', 'docuvisione', 'grjngo', 'filmeclips')
# Canali che sembrano di chi ha i diritti: il programma li controlla da solo e li aggiunge soltanto se è vero.
DA_CONTROLLARE = ('f2oVybn_ljvXhg0bgbQLeg', 'vpdTOOXQHIqG5WZtFr-ihQ')
# Raccolte per genere: (raccolta, codice del canale, genere)
RACCOLTE = (
    ('PL5NTLmnUwqJLzfythZZHmIn-Ck7SiWHeQ', 'filmisnow', ''),
    ('PL5NTLmnUwqJL3imc90lokuYO9yCQrbt7m', 'filmisnow', ''),
    ('PL5NTLmnUwqJKTKBor25krkUvEV7AAbYAL', 'filmisnow', 'azione'),
    ('PL5NTLmnUwqJKbMdznHudNI6df9rex9quP', 'filmisnow', 'commedia'),
    ('PL5NTLmnUwqJJ9-bDAhcds1LnXh9kcxupO', 'filmisnow', 'thriller'),
    ('PL5NTLmnUwqJKsnVnPgmWcNKeORE2Rhyrh', 'filmisnow', 'thriller'),
    ('PL5NTLmnUwqJKCzjWsJLN6O0jn5Q_i26bY', 'filmisnow', 'horror'),
    ('PL5NTLmnUwqJKxjajWt79zfl6I01FrOPSY', 'filmisnow', 'drammatico'),
    ('PL5NTLmnUwqJLM-uIzdrWxZxhowXnla36I', 'filmisnow', 'storico'),
    ('PL5NTLmnUwqJLJnyQuTN0z8oNHxOC3ZKGL', 'filmisnow', 'romantico'),
    ('PL5NTLmnUwqJIAQ9z3bjCwYZeN9FEblWr_', 'filmisnow', 'romantico'),
    ('PL5NTLmnUwqJJF-sAJloudvt8KXmKowP0B', 'filmisnow', ''),
    ('PL5NTLmnUwqJJbxfbaH6vxynRwgOGChgnX', 'filmisnow', 'documentario'),
    ('PLK2N3-9iGbk7ahOl4xBC-w_llX1_ivLCl', 'moviedome', 'azione'),
    ('PLK2N3-9iGbk6JyX-_2dAnsnQCAbQ_HwJ7', 'moviedome', 'storico'),
    ('PLK2N3-9iGbk5hJvRGydz-2zYjj2kuMe-b', 'moviedome', 'azione'),
    ('PLiyuelIqqKgJO7gTjSmvA1nCKj8ziqv-u', 'moviesaction', 'azione'),
    ('PL1o_adnXsnH4cOprRCqxDf6YYn2tjgxXi', 'screamtime', 'horror'),
    ('PL1o_adnXsnH4cZ99ktZfKiZlDqdo8N8YA', 'screamtime', 'horror'),
    ('PL1o_adnXsnH4SajKD36TCEahlCdSIrTAg', 'screamtime', 'horror'),
    ('PLLs76oAmx482WMNJW3ax-BnD-HI6TbCsb', 'fffserata', 'thriller'),
    ('PLLs76oAmx481lBCoFmBZmrsZAvxqg1PrP', 'fffserata', 'romantico'),
    ('PLLs76oAmx481Wnhn8YCFlWVw8b8NsxQU_', 'fffserata', 'famiglia'),
    ('PLLs76oAmx482ZREorPc4vz14IMBMBQsHE', 'fffserata', 'commedia'),
    ('PLUPqM8D2s9SIP1F0C4cGlXA7Hf_0a9P0B', 'whiterose', ''),
    ('PLUPqM8D2s9SLK6Xxc-WlI19upArArZvlH', 'whiterose', 'classici'),
    ('PL8e5finKyITGfUPJYpZYX8y_zzJ7C7x3n', 'filmclips', ''),
    ('PL8e5finKyITGWFWxXDRbUjhSNOXt6GVWN', 'filmclips', 'azione'),
    ('PL8e5finKyITH2vwCKrMdI03IpjG5g-7_h', 'filmclips', 'commedia'),
    ('PL8e5finKyITGiBP78sbznHj1htyuYvPa8', 'filmclips', 'commedia'),
    ('PL8e5finKyITGaqw2UotruA02xNtT3bUyT', 'filmclips', 'drammatico'),
    ('PL8e5finKyITG5024DkziQxEU7AwFk5OdK', 'filmclips', 'fantascienza'),
    ('PL8e5finKyITHnGRY_Iq4N3ObiCrZVRVLR', 'filmclips', 'thriller'),
    ('PL8e5finKyITGEVB_xtzR7J-CUh4h8zttM', 'filmclips', 'horror'),
    ('PL8e5finKyITGDjNpNL734c1aN1Hi61DRp', 'filmclips', 'western'),
    ('PL8e5finKyITEfV_04Vv3fYySJ7SZ54Evg', 'filmclips', 'romantico'),
    ('PL8e5finKyITHeGknAePlAQzX6gRUy6zqB', 'filmclips', 'famiglia'),
    ('PL8e5finKyITG1X1FkpnlF6CiIgolchIGD', 'filmclips', 'natale'),
    ('PL8e5finKyITGVdVsIid_tLIygUPneWrV2', 'filmclips', 'documentario'),
    ('PL8e5finKyITEbaikqVS_bQ5cXxZT8xejX', 'filmclips', 'classici'),
    ('PL9XExL04sfVDcwha3ZHhNoHd9X8yNZQPh', 'western', 'western'),
    ('PL8jk9jEnr_71x9Y4BPC2zZr0nPxxWFqJF', 'yamato', 'anime'),
)

# Tutto ciò che non è un film intero.
_NON_FILM = re.compile(
    r'trailer|teaser|\bclips?\b|\bscen[ae]\b|recap|backstage|intervist|#?\bshorts?\b|\bpromo\b|\bspot\b|making of|'
    r'dietro le quinte|curiosit|\bmigliori momenti|momenti pi|compilation|\bcanzon[ei]\b|\bsigla\b|\bopening\b|\bending\b|'
    r'\bcolonna sonora\b|\bpresentazione\b|\bannuncio\b|\blive\b|\bdiretta\b|\bprossimamente\b|\bin arrivo\b|\biscriviti\b|'
    r'\b\d+\s*/\s*\d+\b|\bparte\s+(?:\d|prima|seconda)|\bpart\s+\d|\bprimo tempo\b|\bsecondo tempo\b|\bnovit. del mese|'
    r'\bfilm completi in italiano di qualit|oltre un canale|un universo di film', re.I)
_PUNTATA = re.compile(r'stagione|episodi|puntata|\bs\d+ ?e\d+\b|\bep\.? ?\d|\bseason\b|#\d+\b', re.I)
_EPISODIO = re.compile(r'\bepisodio\b|\bpuntata\b|\bep\.? ?\d|\bs\d+ ?e\d+\b|episodio completo|film\s*complet', re.I)
_FILM = re.compile(
    r'film\s*(?:complet|inter)|full\s*(?:movie|film)|\bfilm\b.*\b(?:complet|italian|gratis|intero)|complet\w* in italian|'
    r'\bfilm\s+(?:western|horror|thriller|d.azione|di natale|di guerra|d.avventura|di avventura|commedia|drammatic)|#film', re.I)
_ALTRA_LINGUA = re.compile(r'\bin english\b|\benglish\b(?! sub)|\bin inglese\b|\bespa[nñ]ol\b|\bdeutsch\b|\bfran[cç]ais\b|\bpel[ií]cula|'
                           r'\bin spagnolo\b|\bin francese\b|\bfilme? complet[oa]? dublad|\bportugu', re.I)
_ITALIANO = re.compile(r'\bital|\bita\b', re.I)
# «ITA - HD - Tesla - con Ethan Hawke»: le sigle in testa non fanno parte del titolo.
_SIGLE = re.compile(r'^\s*(?:(?:SUB\s?ITA|ITA/\w{3}|ENG/ITA|ITA|ENG|FULL HD|HD|SD|4K|UHD)\s*[-–|]\s*)+', re.I)
_IN_ITALIANO = re.compile(r"\bfilm\s+(?:[\w'’]+\s+){0,3}(?:complet[oi]|inter[oi])\b|\bcomplet[oi]\s+in\s+ital|\bin\s+italiano\b|\|\s*(?:film\s+|western\s+)?italiano\b|\bita\b", re.I)
_STRANIERO = re.compile(r'\bfull\s+(?:\w+\s+){0,2}(?:movie|film)\b|\binglese\b|\benglish\b|\bganzer\b|\bcały\b|\bfilme\b|\bpel[ií]cula|\bfilm complet\b|\bcapítulo\b|\baudio\s+(?:eng|originale)', re.I)
# Il genere o la qualità scritti nel titolo: bastano se il video di un distributore dura quanto un film.
_DA_FILM = re.compile(r'\b(?:thriller|horror|western|commedia|dramma(?:tico)?|giallo|azione|fantascienza|poliziesco|poliziottesco|peplum|romantico|avventura|documentario|film)\b.*(?:\b(?:hd|uhd|4k|ita|italiano|complet[oi])\b|$)', re.I)
_SOTTOTITOLI = re.compile(r'\bsub\.?\s*(?:ita|in italiano)\b|sottotitol(?!\w*\s+(?:in\s+)?(?:ingl|franc|tedes|spagn|disponib))', re.I)
_ADULTI = re.compile(r'\berotic|\berotom|\bsesso\b|\bdecameron|\bporno|\blicenzios|\bescort\b|\bprostitut|\bvogliose?\b|\bsexy\b|\bhot\b|v\.?m\.?\s?18|sexploitation|\bnud[aeio]\b|\bsoft ?core\b|\bosé\b', re.I)
_ANNO = re.compile(r'[\(\[]\s*(19\d\d|20[0-4]\d)\s*[\)\]]')
_CODA = re.compile(r'Film\s?&\s?Clips|Azione\s?360|Iscriviti|Buona visione|https?://|#\w|►|▶|➡|COPYRIGHT|©|Selezionato da', re.I)


def _descrizione(testo):
    """Regista, interpreti, anno, genere e trama dal testo che accompagna il film."""
    voce = {}
    testo = re.sub(r'[◾•▪►]', '\n', testo)
    fine = (r'(?=\s*(?:Regia|Diretto da|Sceneggiatura|Soggetto|Stars?|Cast|Interpreti|Con|Genere|Musiche|Anno|Paese|Durata|'
            r'Titolo originale|Trama|Produzione)\s*[:\n]|\s*\(\d{4}\)|\n|TRAMA\b|$)')
    regia = re.search(r'(?:Regia(?:\s+di)?|Diretto da)\s*:\s*(.+?)' + fine, testo, re.I)
    cast = re.search(r'(?:Stars?|Cast|Interpreti|Con)\s*:\s*(.+?)' + fine, testo, re.I)
    genere = re.search(r'Genere\s*:\s*(.+?)' + fine, testo, re.I)
    anno = re.search(r'Anno\s*:\s*(19\d\d|20[0-4]\d)', testo, re.I) or _ANNO.search(testo)
    if regia:
        voce['r'] = ' '.join(regia.group(1).split())[:120]
    if cast:
        voce['c'] = ' '.join(cast.group(1).split())[:240]
    if genere:
        voce['g'] = generi.da_testo(genere.group(1))
    if anno:
        voce['a'] = int(anno.group(1))
    trama = re.search(r'\bTRAMA\b\s*:?\s*(.+)', testo, re.S) or re.search(r'\bTrama\s*:\s*(.+)', testo, re.S)
    resto = trama.group(1) if trama else testo[anno.end():] if anno else ''
    resto = ' '.join(_CODA.split(resto)[0].split())
    if len(resto) > 40:
        voce['tr'] = resto[:900]
    return voce


def scheda(video, titolo, testo='', canale='', genere='', certo=False, lungo=False):
    """La scheda del film, oppure None se il video non è un film intero in italiano. lungo: il video dura quanto un film."""
    if not re.match(r'^[\w-]{11}$', video or '') or not titolo or titolo.lstrip().upper().startswith('SCADUTO'):
        return None
    titolo = _SIGLE.sub('', html.unescape(titolo))
    senza_firma = re.sub(r'film\s?&\s?clips?|filmisnow\s*(?:cinema)?|moviedome(?:\s+it\w*)?', '', titolo, flags=re.I)
    del_canale = CANALI.get(canale, ('', '', ''))[2]
    a_episodi = 'anime' in (genere, del_canale)
    if _NON_FILM.search(senza_firma):
        return None
    if canale in MISTI and (not _IN_ITALIANO.search(titolo) or _STRANIERO.search(titolo)):
        return None
    if canale in SOLO_DOPPIATI and (_SOTTOTITOLI.search(titolo) or re.search(r'italian sub', titolo, re.I) and not re.search(r'film\s+complet[oi]', titolo, re.I)):
        return None
    if _STRANIERO.search(titolo) and not _IN_ITALIANO.search(titolo) and not _ITALIANO.search(titolo):
        return None  # «Full Movie by Film&Clips»: è la versione inglese
    if a_episodi:
        if not _EPISODIO.search(titolo):
            return None
    else:
        if _PUNTATA.search(senza_firma):
            return None
        etichettato = _FILM.search(titolo + ' ' + testo) or (_ANNO.search(titolo) and generi.da_testo(senza_firma))
        if not certo and not etichettato and not (lungo and (canale in MISTI or _DA_FILM.search(senza_firma))):
            return None
    if _ALTRA_LINGUA.search(titolo) and not _ITALIANO.search(titolo):
        return None
    if a_episodi:
        nome, anno = ' '.join(re.sub(r'[\U0001F000-\U0001FFFF\u2600-\u27BF\uFE0F]|[\[\(](?:episodio completo|ita|hd|completo)[\]\)]', ' ', titolo,
                                     flags=re.I).split()).strip(' -–|'), 0
    else:
        nome, anno = titoli.pulisci(titolo)
    if len(nome) < 2:
        return None
    voce = {'t': nome}
    altro = _descrizione(testo) if testo else {}
    codici = generi.da_testo(senza_firma) + altro.pop('g', []) + [g for g in (genere, del_canale) if g]
    if re.search(r'#(?:fantasy|sci-?fi)\b', testo, re.I):
        codici.append('fantascienza')
    for etichetta in re.findall(r'#(action|azione|thriller|horror|comedy|commedia|western|drama|drammatico|romance|crime|war|guerra)\b', testo, re.I)[:3]:
        codici += generi.da_testo(etichetta)
    voce.update(altro)
    if a_episodi:
        codici = ['anime']
    if anno:
        voce['a'] = anno
    if codici:
        voce['g'] = sorted(set(codici))
    if canale:
        voce['f'] = canale
    if _SOTTOTITOLI.search(titolo):
        voce['s'] = 1
    if _ADULTI.search(senza_firma + ' ' + voce.get('tr', '')):
        voce['x'] = 1
    return voce

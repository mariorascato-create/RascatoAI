"""Ripulisce i titoli delle fonti: «THE GREY | Film completo in italiano» diventa «The Grey»."""
import re
import unicodedata

_EMOJI = r'[\U0001F000-\U0001FFFF\u2300-\u23FF\u2600-\u27BF\u2B00-\u2BFF\uFE0F\u200D\u20E3]'
_ANNO = re.compile(r'[\(\[]\s*(19\d\d|20[0-4]\d)\s*[\)\]]')
_ANNO_SOLO = re.compile(r'^(19\d\d|20[0-4]\d)$')
_BARRE = re.compile(r'\s*[|｜]+\s*|(?<=[^\s:,|–—-])\s+I\s+(?=[A-ZÀ-Ý0-9])|\s*◉\s*')
_GENERI = (r'(?:film\s+d[i\'’]\s*)?(?:azione|action|avventur\w*|commedi\w+(?:\s+\w+)?|comedy|drammatic\w*|dramma|drama|thriller(?:\s+\w+)?|'
           r'giall\w+|noir|crime|horror(?:\s+\w+)?|fantascien\w*|fantasy|fantastic\w*|western|guerra|storic\w*|biografic\w*|'
           r'romantic\w*|sentimental\w*|amore|erotic\w*|cult(?:\s+\w+)?|poliziesc\w*|poliziott\w*|animazione|documentari\w*|'
           r'natale|family|famiglia|musicale|peplum|sci-?fi|spionaggio|arti marziali|suspense|mistero|catastrofic\w*)')
# Un pezzo che descrive il video e non è il titolo.
_CONTORNO = re.compile(
    r'\bfilm\b.*\b(?:complet[oi]|intero|gratis|full|hd|4k|italiano)\b|\b(?:complet[oi]|full)\s+(?:film|movie)\b|'
    r'^film\s+(?:con|di|d[\'’]|western|horror|thriller|commedia|azione|action)\b|\bmoviedome\b|film\s?&\s?clips|filmisnow|'
    r'^(?:hd|full hd|4k|uhd|4k uhd|1080p|ita|italiano|in italiano|sub ita|film|restaurato|versione restaurata)$|'
    r'\bmovie\s+(?:in\s+)?ital|^(?:completo|intero|integrale|disaster movie|cult movie|italian movie|spaghetti western|b-?movie|family movie)$', re.I)
_SOLO_GENERE = re.compile(r'^(?:%s)(?:\s*[/,&e+-]\s*(?:%s))*(?:\s+(?:all[\'’]italiana|hd|4k|uhd|4k uhd))*$' % (_GENERI, _GENERI), re.I)
_ORPELLI = re.compile(
    r'\bfilm\s*(?:completo|intero|completi)\b.*$|\bby\s+film\s?&\s?clips.*$|\bfull\s*(?:movie|film)\b.*$|'
    r'\bin\s+(?:hd|4k|italiano|versione restaurata)\b|\b(?:full\s*hd|hd|4k|uhd|1080p|remastered)\b|\bversione\s+restaurata\b|'
    r'[\(\[](?:ita|eng|sub|hd|4k|uhd|full|film|audio|restaur|cult)[^)\]]*[\)\]]', re.I)
_CAST = re.compile(r'\s+(?:con|starring|feat\.?|with)\s+(?:il |la |lo |i |gli )?[A-ZÀ-Ý].*$')
_PREAMBOLO = re.compile(r'^(?:un\s+)?(?:%s|film|capolavoro)\b[^:]{0,40}\bcon\b[^:]{3,60}:\s*' % _GENERI, re.I)
# «Thriller HD: Serenità apparente», «Italian Movie with English Subtitles: Sand in the Eyes»
_ETICHETTA = re.compile(r'^\s*(?:(?:film\s+)?%s(?:\s+(?:hd|4k|complet[oa]|(?:19|20)\d\d|di\s+[A-ZÀ-Ý]\w+\s+[A-ZÀ-Ý]\w+))*|italian movie[^:|]*)\s*:\s*' % _GENERI, re.I)
_MINUSCOLE = set((
    'di a da in con su per tra fra il lo la i gli le un uno una e ed o del dello della dei degli delle al allo alla ai agli '
    'alle dal dallo dalla dai dagli dalle nel nello nella nei negli nelle sul sullo sulla sui sugli sulle che non se ma '
    'the of and an to on at for from by').split())
_ROMANI = re.compile(r'^(?:II|III|IV|VI|VII|VIII|IX|XI|XII|XIII)$')
_PAROLA = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)*|\d+\w*", re.U)


def senza_accenti(testo):
    """Forma semplice per cercare e confrontare: minuscole, senza accenti né segni."""
    testo = unicodedata.normalize('NFKD', str(testo or '')).encode('ascii', 'ignore').decode('ascii').lower()
    return ' '.join(re.sub(r'[^a-z0-9]+', ' ', testo).split())


def _maiuscolo(testo):
    lettere = [c for c in testo if c.isalpha()]
    return bool(lettere) and all(c.isupper() for c in lettere)


def _parola(parola, prima):
    if _ROMANI.match(parola):
        return parola
    pezzi = re.split(r"(['’])", parola.lower())
    if len(pezzi) >= 3 and pezzi[2]:
        # «L'IMPALATORE» → «l'Impalatore», «WE'RE» → «We're»
        corta = len(pezzi[2]) <= 2 or pezzi[0] in ('c', 'm', 's', 't', 'v')
        testa = pezzi[0][:1].upper() + pezzi[0][1:] if prima or corta else pezzi[0]
        coda = pezzi[2] if corta else pezzi[2][:1].upper() + pezzi[2][1:]
        return testa + pezzi[1] + coda + ''.join(pezzi[3:])
    basso = pezzi[0]
    if not prima and basso in _MINUSCOLE:
        return basso
    return basso[:1].upper() + basso[1:]


def ordina(testo):
    """Un titolo tutto maiuscolo diventa leggibile; gli altri restano come sono."""
    testo = ' '.join(str(testo or '').split())
    if not _maiuscolo(testo) or len([c for c in testo if c.isalpha()]) < 4:
        return testo
    fuori, fine, prima = [], 0, True
    for m in _PAROLA.finditer(testo):
        in_mezzo = testo[fine:m.start()]
        if re.search(r'[:.!?…–—-]\s*$|[(«"“]\s*$', in_mezzo) and not re.search(r'\w-$', testo[:m.start()]):
            prima = True
        fuori.append(in_mezzo)
        fuori.append(_parola(m.group(0), prima))
        fine, prima = m.end(), False
    return ''.join(fuori) + testo[fine:]


def _spazzola(pezzo):
    pezzo = re.sub(_EMOJI, ' ', _ORPELLI.sub(' ', pezzo))
    pezzo = re.sub(r'[\(\[]\s*[\)\]]', ' ', pezzo)
    puntini = re.search(r'(\.\.\.|…)\s*$', pezzo)
    pezzo = ' '.join(pezzo.split()).strip(' -–—|:·,;•◾►' + ('' if puntini else '.'))
    return pezzo


def _urlato(pezzo):
    """In «Non chiamarla! DEAD MARY - WEEKEND MALEDETTO» il titolo è la parte tutta maiuscola."""
    migliore = ''
    for m in re.finditer(r"(?<![\w'’])[A-ZÀ-Ý0-9][A-ZÀ-Ý0-9'’&:.,!?-]*(?:\s+(?:[-–—]\s+)?[A-ZÀ-Ý0-9][A-ZÀ-Ý0-9'’&:.,!?-]*)*(?![\w'’])", pezzo):
        testo = m.group(0).strip(' -–—:,.')
        prima = pezzo[:m.start()].rstrip().lower()
        if re.search(r'\b(?:con|di|by|with|starring|regia di|e)$', prima):
            continue
        lettere = sum(c.isalpha() for c in testo)
        if lettere >= 6 and len(testo.split()) >= 2 and lettere > sum(c.isalpha() for c in migliore):
            migliore = testo
    return migliore


def _taglia(pezzo):
    """Toglie dal titolo il cast e le etichette dopo un trattino."""
    voci = re.split(r'\s+([-–—])\s+', pezzo)
    tenuti = [voci[0]]
    for segno, voce in zip(voci[1::2], voci[2::2]):
        if re.match(r'(?:con|film|un film|starring|cast|regia)\b', voce, re.I) or _SOLO_GENERE.match(voce) or _CONTORNO.search(voce):
            break
        if len(voce) > 48 or len(tenuti) > 1:
            break
        tenuti += [segno, voce]
    return _CAST.sub('', ' '.join(tenuti)).strip(' -–—:,') or pezzo


def _pezzi(grezzo):
    """I pezzi del titolo separati dalle barre o dalle faccine, con l'anno e il segno di ciò che è solo contorno."""
    pezzi, anno = [], 0
    grezzo = _ETICHETTA.sub('', re.sub(r'(?<=\w|[\)\]!?.…])\s*%s+\s*(?=[^\s|])' % _EMOJI, ' | ', str(grezzo or '')))
    for numero, pezzo in enumerate(_BARRE.split(grezzo)):
        con_anno = _ANNO.search(pezzo)
        nudo = re.sub(_EMOJI, ' ', pezzo).strip()
        if con_anno:
            anno = anno or int(con_anno.group(1))
        solo = _ANNO_SOLO.match(_spazzola(re.sub(r'\bmoviedome\b.*$', '', nudo, flags=re.I)))
        if solo and numero:
            anno = anno or int(solo.group(1))
            continue
        contorno = bool(_CONTORNO.search(nudo) or _SOLO_GENERE.match(_spazzola(nudo) or nudo))
        utile = pezzo
        if con_anno:
            davanti = _spazzola(pezzo[:con_anno.start()])
            utile = davanti if davanti else pezzo[con_anno.end():]
        utile = _spazzola(_PREAMBOLO.sub('', _spazzola(utile)))
        if contorno and con_anno and utile and not _SOLO_GENERE.match(utile):
            contorno = False
        pezzi.append({'testo': utile, 'anno': bool(con_anno), 'contorno': contorno and not utile or contorno and bool(
            _CONTORNO.search(nudo) and not re.match(r'.{3,}\s[-–—]\s', utile) and numero > 0) or bool(_SOLO_GENERE.match(utile or 'x'))})
    return pezzi, anno


def candidati(grezzo):
    """Tutti i pezzi che potrebbero essere il titolo vero, nell'ordine in cui compaiono."""
    fuori = []
    for p in _pezzi(grezzo)[0]:
        if not p['testo'] or p['contorno']:
            continue
        for testo in (p['testo'], _urlato(p['testo']), re.sub(r'\s*[\(\[][^)\]]*[\)\]]\s*', ' ', p['testo']).strip()):
            testo = ordina(_taglia(testo)) if testo else ''
            if len(testo) > 1 and testo not in fuori:
                fuori.append(testo)
    return fuori


def pulisci(grezzo):
    """Restituisce (titolo, anno o 0)."""
    pezzi, anno = _pezzi(grezzo)
    buoni = [p for p in pezzi if p['testo'] and not p['contorno']]
    if not buoni:
        buoni = [p for p in pezzi if p['testo']]
    if not buoni:
        return ' '.join(str(grezzo or '').split()), anno
    scelto = buoni[0]
    primo_contorno = next((i for i, p in enumerate(pezzi) if p['contorno']), len(pezzi))
    datato = next((p for p in buoni if p['anno']), None)
    if datato is not None and datato is not scelto and not pezzi.index(scelto) < primo_contorno < pezzi.index(datato):
        scelto = datato
    titolo = scelto['testo']
    if not _maiuscolo(titolo) and scelto is not datato:
        urlati = [(p, p['testo'] if _maiuscolo(p['testo']) and sum(c.isalpha() for c in p['testo']) >= 4 else _urlato(p['testo']))
                  for p in buoni]
        urlato = next((u for p, u in urlati if u), '')
        if urlato:
            titolo = urlato
    return ordina(_taglia(titolo)), anno

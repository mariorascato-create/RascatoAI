"""Ripulisce i titoli delle fonti: «THE GREY | Film completo in italiano» diventa «The Grey»."""
import re
import unicodedata

_EMOJI = r'[\U0001F000-\U0001FFFF\u2300-\u23FF\u2600-\u27BF\u2B00-\u2BFF\uFE0F\u200D\u20E3]'
_ANNO = re.compile(r'[\(\[]\s*(19\d\d|20[0-4]\d)\s*[\)\]]')
_ANNO_SOLO = re.compile(r'^(19\d\d|20[0-4]\d)$')
_BARRE = re.compile(r'\s*[|｜]+\s*|(?<=[^\s:,|–—-])\s+I\s+(?=[A-ZÀ-Ý0-9])|\s*◉\s*')
# Dopo queste parole la «I» è un articolo e non una barra: «La bambina con I denti di ghiaccio».
_PRIMA_DI_I = re.compile(r'\b(?:con|e|ed|di|che|per|tra|fra|su|ma|o|a|da|tutti|sono|contro|come|sotto|dove|quando|se|non|chiamavano|adoro|amo|know)$', re.I)
_GENERI = (r'(?:film\s+d[i\'’]\s*)?(?:azione|action|avventur\w*|commedi\w+(?:\s+\w+)?|comedy|drammatic\w*|dramma|drama|thriller(?:\s+\w+)?|'
           r'giall\w+|noir|crime|horror(?:\s+\w+)?|fantascien\w*|fantasy|fantastic\w*|western|guerra|storic\w*|biografic\w*|'
           r'romantic\w*|sentimental\w*|amore|erotic\w*|cult(?:\s+\w+)?|poliziesc\w*|poliziott\w*|animazione|documentari\w*|'
           r'natale|family|famiglia|musicale|peplum|sci-?fi|spionaggio|arti marziali|suspense|mistero|myster\w*|catastrofic\w*)')
# Parole che da sole fanno un'etichetta: «Una Commedia Cult», «Spaghetti Western Completo», «Cult Anni '70».
_SOLO_PAROLE = re.compile(r"^\*?(?:(?:film|movie|un|una|il|la|in|di|d['’]|cult|classic[oi]|grande|super|spaghetti|sottotitol\w+|sub|ita|multi\s?subs?|complet[oiae]|inter[oi]|italian[oiae]|censurat[oi]|slasher|restaurat[oi]|alta definizione|"
                          r"psicologic\w+|sentimentale|all['’]italiana|epic[oa]|indie|asiatic[oa]|anni\s+['’]?(?:19)?\d0|hd|4k|%s)\b[\s,/&+-]*)+$" % _GENERI, re.I)
_GENERE_CON = re.compile(r"^(?:(?:film|un|una|cult|classic[oi]|spaghetti|restaurat[oi]|anni\s+['’]?\d0|hd|4k|%s)\b[\s,/&-]*)+(?:con|diretto da|di)\s+[A-ZÀ-Ý]" % _GENERI, re.I)
# Un pezzo che descrive il video e non è il titolo.
_CONTORNO = re.compile(
    r'\bfilm\b.*\b(?:complet[oi]|intero|gratis|full|hd|4k|italiano)\b|\b(?:complet[oi]|full)\s+(?:film|movie)\b|'
    r'^film\s+(?:con|di|d[\'’]|western|horror|thriller|commedia|azione|action)\b|\bmoviedome\b|film\s?&\s?clips|filmisnow|'
    r'^(?:hd|full hd|4k|uhd|4k uhd|1080p|ita|italiano|in italiano|sub ita|film|restaurato|versione restaurata)$|'
    r'\bmovie\s+(?:in\s+)?ital|^(?:completo|intero|integrale|disaster movie|cult movie|italian movie|spaghetti western|b-?movie|family movie)$', re.I)
_APERTURA = re.compile(r"^(?:full\s+|un\s+)?film\s+(?:d['’]\s*azione|di\s+(?:natale|guerra|fantascienza|avventura)|con|cult|classic\w+|zombie|sul(?:l[ae])?|horror|thriller|western|azione|commedia|"
                       r"drammatic\w+|poliziesc\w+|poliziottesc\w+|romantic\w+|fantasy|mystery|erotic\w+|storic\w+|fantascien\w+|peplum|noir|giallo)\b(?!\s*:)", re.I)
# «Agghiacciante Thriller in italiano | …», «Commedia italiana 2026 completa in HD | …»
_ANNUNCIO = re.compile(r"^(?:[\w'’]+\s+){0,2}(?:thriller|horror|western|commedia|dramma|documentario|giallo)\s+(?:in\s+(?:italiano|u?hd|4k)|complet[oa]|italian[oa]|cult|natalizi[oa]|romantic[oa]|20\d\d)\b(?!\s*:)", re.I)
_SOLO_GENERE = re.compile(r'^(?:%s)(?:\s*[/,&e+-]\s*(?:%s))*(?:\s+(?:all[\'’]italiana|hd|4k|uhd|4k uhd|complet[oiae]))*$' % (_GENERI, _GENERI), re.I)
_ORPELLI = re.compile(
    r'(?:\bil\s+)?\bfilm\s*(?:completo|intero|completi|compelto)\b.*$|(?<=\w\s)(?<!nel\s)(?<!il\s)(?<!un\s)(?<!del\s)(?<!al\s)(?<!primo\s)(?<!come\s)\bfilm\s+(?:' + _GENERI + r')\s*(?:complet[oi].*)?$|\s+complet[oiae]\s*$|\bby\s+film\s?&\s?clips.*$|\bfull\s*(?:movie|film)\b.*$|'
    r'\bfull\s+\w+\s+movie\b.*$|\bin\s+(?:hd|4k|italiano|versione restaurata)\b|\b(?:full\s*hd|hd|4k|uhd|1080p|remastered)\b|\bversione\s+restaurata\b|'
    r'\bsub\.?\s*(?:ita|eng|fra|fr|deutsch|deu|ger|esp|spa|por|rus|pol)\b|[\(\[](?:ita|eng|sub|hd|4k|uhd|full|film|audio|restaur|cult)[^)\]]*[\)\]]', re.I)
# «Il suo piano era quasi perfetto... | Il Vedovo - Film Completo»: il titolo vero è l'ultimo.
_IN_FONDO = re.compile(r"\s*(.{3,40}?)\s*[-–—(]\s*film\s+(?:\w+\s+)?complet(?!.*full movie)", re.I)
_NON_TITOLO = re.compile(r"^(?:con|regia|di|il miglior|il meglio|asian|un film|una? )\b|\b(?:cinema|cast|%s)\b|^\S+ \S+ (?:e|&) \S+ \S+$" % _GENERI, re.I)
_CAST = re.compile(r'\s+(?:di\s+e\s+)?(?:con|starring|feat\.?|with)\s+(?:il |la |lo |i |gli )?[A-ZÀ-Ý].*$')
_PREAMBOLO = re.compile(r'^(?:un\s+)?(?:%s|film|capolavoro)\b[^:]{0,40}\bcon\b[^:]{3,60}:\s*' % _GENERI, re.I)
# «Film Completo di Giovanni Grimaldi: Le inibizioni…», «Film Indie d'Azione: The Runners»
_FILM_DI = re.compile(r'^\s*\*?\s*film\b[^:|]{0,48}:\s+(?=\S{2})', re.I)
# «Thriller HD: Serenità apparente», «Italian Movie with English Subtitles: Sand in the Eyes»
_ETICHETTA = re.compile(r'^\s*(?:(?:film\s+|spaghetti\s+)?%s(?:\s+(?:hd|4k|cult|complet[oa]|(?:19|20)\d\d|di\s+[A-ZÀ-Ý]\w+\s+[A-ZÀ-Ý]\w+))*|italian movie[^:|]*)\s*:\s*' % _GENERI, re.I)
_MINUSCOLE = set((
    'di a da in con su per tra fra il lo la i gli le un uno una e ed o del dello della dei degli delle al allo alla ai agli '
    'alle dal dallo dalla dai dagli dalle nel nello nella nei negli nelle sul sullo sulla sui sugli sulle che non se ma '
    'the of and an to on at for from by').split())
_ROMANI = re.compile(r'^(?:II|III|IV|VI|VII|VIII|IX|XI|XII|XIII)$')
_PAROLA = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)*|\d+\w*", re.U)


def senza_accenti(testo):
    """Forma semplice per cercare e confrontare: minuscole, senza accenti né segni."""
    testo = unicodedata.normalize('NFKD', re.sub('[’‘´`–—]', ' ', str(testo or ''))).encode('ascii', 'ignore').decode('ascii').lower()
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
    if pezzo.count('"') % 2:
        pezzo = pezzo.replace('"', ' ')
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
        if re.match(r'\s+in[:…]?\s', pezzo[m.end():]):  # «MATT DILLON in BLINDATO»: è l'attore
            continue
        if re.match(r'\s+[a-zà-ÿ]', pezzo[m.end():]):  # la frase continua: «D-WAR – I draghi stanno tornando»
            testo = re.sub(r"\s*[-–—:]?\s*\b(?:I|IL|LO|LA|GLI|LE|E|UN|UNA|DI|CON|L['’])$", '', testo).strip(' -–—:,.')
        if _SOLO_PAROLE.match(testo):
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


def _spezza(grezzo):
    """Divide alle barre. « I » vale come barra solo quando non è un articolo."""
    pezzi, da = [], 0
    for m in _BARRE.finditer(grezzo):
        if m.group(0).strip() == 'I' and _PRIMA_DI_I.search(grezzo[:m.start()]):
            continue
        pezzi.append(grezzo[da:m.start()])
        da = m.end()
    return pezzi + [grezzo[da:]]


def _pezzi(grezzo):
    """I pezzi del titolo separati dalle barre o dalle faccine, con l'anno e il segno di ciò che è solo contorno."""
    pezzi, anno = [], 0
    grezzo = re.sub(r'(?<=\w|[\)\]!?.…])\s*%s+\s*(?=[^\s|])' % _EMOJI, ' | ', str(grezzo or ''))
    grezzo = re.sub(r'\bMc(?=[A-Z]{2})', 'MC', _ETICHETTA.sub('', _FILM_DI.sub('', grezzo)))
    for numero, pezzo in enumerate(_spezza(grezzo)):
        con_anno = _ANNO.search(pezzo)
        nudo = re.sub(_EMOJI, ' ', pezzo).strip()
        if con_anno:
            anno = anno or int(con_anno.group(1))
        solo = _ANNO_SOLO.match(_spazzola(re.sub(r'\bmoviedome\b.*$', '', nudo, flags=re.I)))
        if solo and numero:
            anno = anno or int(solo.group(1))
            continue
        if solo and re.search(r'\|\s*[^\W\d_]{2}', grezzo[len(pezzo):]) and not re.match(r'\s*[|｜]\s*film', grezzo[len(pezzo):], re.I):
            anno = anno or int(solo.group(1))  # «1976 | Un maestro, una seconda occasione»
            continue
        if not numero and not con_anno and (_APERTURA.match(nudo) or _ANNUNCIO.match(nudo)) and '|' in grezzo[len(pezzo):].replace('｜', '|'):
            pezzi.append({'testo': _spazzola(nudo), 'anno': False, 'contorno': True, 'annuncio': True})
            continue
        contorno = bool(_CONTORNO.search(nudo) or _SOLO_GENERE.match(_spazzola(nudo) or nudo) or _SOLO_PAROLE.match(nudo) or _GENERE_CON.match(nudo))
        utile = pezzo
        if con_anno:
            davanti = _spazzola(pezzo[:con_anno.start()])
            utile = davanti if davanti else pezzo[con_anno.end():]
        utile = _spazzola(_PREAMBOLO.sub('', _spazzola(utile)))
        if contorno and con_anno and utile and not _SOLO_GENERE.match(utile):
            contorno = False
        fondo = _IN_FONDO.match(pezzo) if numero else None
        vero = _spazzola(fondo.group(1)) if fondo and not _NON_TITOLO.search(fondo.group(1)) else ''
        if vero and not anno and (_maiuscolo(vero) and not _maiuscolo(pezzi[0]['testo'] if pezzi else 'A') or pezzi and not _maiuscolo(pezzi[0]['testo']) and len(pezzi[0]['testo'].split()) >= 4):
            pezzi.append({'testo': vero, 'anno': False, 'contorno': False, 'vero': True})
            continue
        pezzi.append({'testo': utile, 'anno': bool(con_anno), 'contorno': contorno and not utile or contorno and bool(
            _CONTORNO.search(nudo) and not re.match(r'.{3,}\s[-–—]\s', utile) and numero > 0) or bool(
            _SOLO_GENERE.match(utile or 'x') or _SOLO_PAROLE.match(utile or 'x') or _GENERE_CON.match(nudo))})
    return pezzi, anno


def candidati(grezzo):
    """Tutti i pezzi che potrebbero essere il titolo vero, nell'ordine in cui compaiono: {testo: vero se sta nel primo pezzo}."""
    fuori, primo = {}, True
    for p in _pezzi(grezzo)[0]:
        if not p['testo'] or p['contorno']:
            continue
        for testo in (p['testo'], _urlato(p['testo']), re.sub(r'\s*[\(\[][^)\]]*[\)\]]\s*', ' ', p['testo']).strip()):
            testo = ordina(_taglia(testo)) if testo else ''
            if len(testo) > 1 and testo not in fuori:
                fuori[testo] = primo
        primo = False
    return fuori


_NOME = r"[A-ZÀ-Ý][\w.'’-]+(?:\s+[A-ZÀ-Ý][\w.'’-]+){1,3}"
_ATTORE_IN = re.compile(r"^((?!(?:Un|Una|Il|La|Lo|Gli|Le|The) )%s(?:\s*(?:,|e|&|and)\s+%s)*)\s+in\s*([:…]|(?=[\"“]))?\s*(.{3,})$" % (_NOME, _NOME), re.I)
_CON_NOMI = re.compile(r"\b(?:con|with|starring|regia di|e|&|and)\s+([A-ZÀ-Ý][a-zà-ÿ'’.-]+(?:\s+[A-ZÀ-Ý][A-Za-zà-ÿ'’.-]+){1,2})")


def nomi(grezzo):
    """Le persone citate nel titolo di un video: «con Al Pacino e Robert De Niro»."""
    return [' '.join(n.split()) for n in _CON_NOMI.findall(str(grezzo or ''))]


def senza_attore(titolo, noti):
    """«MATT DILLON in BLINDATO» diventa («Blindato», «Matt Dillon»). noti: i nomi conosciuti, in forma semplice."""
    m = _ATTORE_IN.match(titolo)
    if not m:
        return titolo, ''
    chi, segno, resto = m.group(1), m.group(2), m.group(3).strip()
    persone = [x for x in re.split(r'\s*,\s*|\s+(?:e|&|and)\s+', chi) if x]
    if not re.match(r'^[A-ZÀ-Ý]', chi) or not (segno or re.match('["“]', resto) or _maiuscolo(chi) and ' in' in titolo[len(chi):len(chi) + 4] and not _maiuscolo(titolo)
                                                or _maiuscolo(resto.split(' - ')[0].split(' – ')[0]) and len(resto) > 3 or all(senza_accenti(x) in noti for x in persone)):
        return titolo, ''
    if re.match(r'(?:un|una|uno|a|the)\s+(?:dell|thriller|film|horror|western|ruolo|guerra|missione|lotta|incubo|spietat)', resto, re.I):
        if ': ' not in resto:
            return titolo, ''
        resto = resto.split(': ', 1)[1]
    resto = re.sub(r'^["“]([^"”]+)["”]$', r'\1', resto).strip()
    persone = [ordina(x) for x in persone]
    return (ordina(resto) if len(resto) > 2 else titolo), ', '.join(persone)


def pulisci(grezzo):
    """Restituisce (titolo, anno o 0)."""
    pezzi, anno = _pezzi(grezzo)
    buoni = [p for p in pezzi if p['testo'] and not p['contorno']]
    if not buoni:
        buoni = sorted((p for p in pezzi if p['testo']), key=lambda p: bool(p.get('annuncio') or _SOLO_GENERE.match(p['testo']) or _SOLO_PAROLE.match(p['testo'])))
    if not buoni:
        return ' '.join(str(grezzo or '').split()), anno
    scelto = buoni[0]
    primo_contorno = next((i for i, p in enumerate(pezzi) if p['contorno']), len(pezzi))
    vero = next((p['testo'] for p in buoni if p.get('vero')), '')
    if vero:
        return ordina(vero), anno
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

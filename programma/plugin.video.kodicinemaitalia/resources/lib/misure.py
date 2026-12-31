"""Quanto spazio occupa un testo con i caratteri di Kodi: serve a non tagliare le frasi a metà. Tabella scritta da strumenti/misure.py."""

# larghezza in millesimi dell'altezza: caratteri
_GRUPPI = {
    175: '‘’',
    225: "'¸",
    258: 'ijlìíîïĩīĭįıĵĺļľł',
    260: ' ',
    268: ',.:;··ŀ',
    269: '!¡',
    273: 'JĴ',
    281: '`´',
    300: '()',
    322: '-',
    326: 'ſ',
    329: '[]',
    339: 'IÌÍÎÏĨĪĬĮİ',
    344: 'f',
    350: '²³¹',
    357: 'ª',
    359: '“”',
    361: 'tţťŧ',
    372: '/\\',
    376: 'º•',
    380: '{}',
    408: '"',
    413: 'rŕŗř',
    416: '„',
    428: '°',
    434: '?¿',
    444: '_',
    470: 'zźżž',
    479: 'sśŝşš',
    480: 'cçćĉċč',
    500: '¯–',
    508: 'v',
    509: '«»',
    510: 'yýÿŷ',
    513: '§',
    516: 'ĳ',
    519: 'F',
    524: 'LĹĻĽĿŁ',
    529: 'x',
    534: 'kķĸ',
    549: 'SŚŜŞŠ',
    551: '*|¦',
    556: 'ETÈÉÊËĒĔĖĘĚŢŤŦ',
    561: 'aàáâãäåāăą',
    564: 'eèéêëēĕėęě',
    566: 'YÝŶŸ',
    572: '$+0123456789<=>Z^~¢£¤¥¬±×÷ŹŻŽ€',
    580: '¨',
    586: 'X',
    600: 'V',
    605: 'PoÞðòóôõöøōŏő',
    612: 'Ĳ',
    615: 'bdgpqþďĝğġģ',
    617: 'đ',
    618: 'hnuñùúûüĥħńņňŋũūŭůűų',
    619: 'KĶ',
    622: 'RŔŖŘ',
    623: 'µ',
    631: 'ß',
    632: 'CÇĆĈĊČ',
    639: 'AÀÁÂÃÄÅĀĂĄ',
    646: '#',
    650: 'B',
    655: '¶',
    688: 'ŉ',
    728: 'GĜĞĠĢ',
    730: 'DÐĎĐ',
    731: 'UÙÚÛÜŨŪŬŮŰŲ',
    732: '&',
    741: 'HĤĦ',
    745: '¼',
    760: 'NÑŃŅŇŊ',
    771: '½',
    773: '™',
    781: 'OQ¾ÒÓÔÕÖØŌŎŐ',
    786: 'wŵ',
    791: '…',
    831: '%',
    832: '©®',
    864: 'æ',
    881: 'Æ',
    899: '@',
    907: 'M',
    928: 'Œ',
    930: 'WŴ',
    935: 'm',
    946: 'œ',
    1000: '—',
}
_LARGO = {c: n for n, gruppo in _GRUPPI.items() for c in gruppo}


def larghezza(testo, corpo, grassetto=False):
    """La larghezza in punti dello schermo da 1920."""
    punti = sum(_LARGO.get(c, 600) for c in testo) * corpo / 1000.0
    return punti * 1.045 + len(testo) * 0.3 if grassetto else punti


def righe(testo, corpo, spazio, grassetto=False):
    """Le righe in cui Kodi spezzerà il testo."""
    fatte, riga = [], ''
    for parola in testo.split():
        prova = riga + ' ' + parola if riga else parola
        if riga and larghezza(prova, corpo, grassetto) > spazio:
            fatte.append(riga)
            riga = parola
        else:
            riga = prova
    return fatte + [riga] if riga else fatte


def accorcia(testo, corpo, spazio, massimo, grassetto=False):
    """Il testo ridotto al numero di righe voluto, con i puntini se ne manca un pezzo."""
    tutte = righe(testo, corpo, spazio, grassetto)
    if len(tutte) <= massimo:
        return ' '.join(tutte)
    ultima = tutte[massimo - 1].split()
    while len(ultima) > 1 and larghezza(' '.join(ultima) + '…', corpo, grassetto) > spazio:
        ultima.pop()
    return ' '.join(tutte[:massimo - 1] + [' '.join(ultima).rstrip(' ,;:.-–') + '…'])

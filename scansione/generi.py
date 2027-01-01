"""Generi del catalogo e riconoscimento del genere dai testi delle fonti."""
import re
GENERI = (
    ('azione', 'Azione e avventura'),
    ('commedia', 'Commedia'),
    ('drammatico', 'Drammatico'),
    ('fantascienza', 'Fantascienza e fantastico'),
    ('thriller', 'Thriller e giallo'),
    ('horror', 'Horror'),
    ('western', 'Western'),
    ('storico', 'Storico e guerra'),
    ('romantico', 'Romantico'),
    ('famiglia', 'Animazione e famiglia'),
    ('anime', 'Cartoni a episodi'),
    ('natale', 'Natale'),
    ('documentario', 'Documentari'),
    ('classici', 'Grandi classici'),
    ('muto', 'Cinema muto'),
)
NOMI = dict(GENERI)
_SPIE = (
    ('azione', r'azion|\baction\b|avventur|adventure|arti marziali|kung ?fu|spionaggio|cappa (?:e|&) spada|peplum|mitolog|\bpirat'),
    ('commedia', r'commedi|\bcomedy\b|comic[oi]\b|satir|grottesco'),
    ('drammatico', r'\bdramm|\bdrama\b'),
    ('fantascienza', r'fantascien|\bsci-?fi\b|fantasy|fantastic|supereroi|catastrof'),
    ('thriller', r'thriller|gialli?\b|\bnoir\b|polizi|\bcrime\b|\bcriminal|mister[oiy]|poliziott|suspense|\bcrimini\b'),
    ('horror', r'horror|orrore|zombi'),
    ('western', r'western|\bwest\b'),
    ('storico', r'storic|\bguerra\b|biografic|\bepic|\bwar\b|in costume'),
    ('romantico', r'romantic|romance|sentimental|storie d.amore|\bamore\b'),
    ('famiglia', r'animazion|famigli|\bfamily\b|ragazzi|bambin|cartoni|\bfiab'),
    ('natale', r'natal'),
    ('documentario', r'documentar'),
    ('classici', r'bianco e nero'),
    ('muto', r'cinema muto|film muto'),
)
_SPIE = tuple((codice, re.compile(spia, re.I)) for codice, spia in _SPIE)


def da_testo(testo):
    """I generi riconosciuti in un'etichetta come «Commedia | Western»."""
    return [codice for codice, spia in _SPIE if spia.search(testo or '')]


_NATALE = re.compile(r'\bnatal|christmas|\bxmas\b|santa claus|babbo natale|\bvischio\b|\bsilent night\b|\bschiaccianoci\b', re.I)
_FESTE = re.compile(r'natalizi|\bnatale\b|vigilia di natale|\bchristmas\b', re.I)


def di_natale(scheda):
    """Vero per i film di Natale: lo dice il titolo, oppure la trama di una commedia o di un film per famiglie."""
    titolo, trama, suoi = scheda.get('t') or '', scheda.get('tr') or '', set(scheda.get('g') or ())
    if 'documentario' in suoi or re.search(r'\bnatal(?:e|ia|ino) (?:ginzburg|di roma)|natalia', titolo, re.I):
        return False
    if _NATALE.search(titolo):
        return True
    return bool(suoi & {'romantico', 'famiglia', 'commedia'}) and (len(_FESTE.findall(trama)) >= 2 or bool(_FESTE.search(trama[:160])))


def etichetta(codici):
    return ', '.join(NOMI[c] for c in codici if c in NOMI)

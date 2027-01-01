"""I titoli: forma semplice per cercarli e maiuscole leggibili. La pulizia vera la fa la scansione notturna."""
import re
import unicodedata

_MINUSCOLE = set((
    'di a da in con su per tra fra il lo la i gli le un uno una e ed o del dello della dei degli delle al allo alla ai agli '
    'alle dal dallo dalla dai dagli dalle nel nello nella nei negli nelle sul sullo sulla sui sugli sulle che non se ma '
    'the of and an to on at for from by').split())
_ROMANI = re.compile(r'^(?:II|III|IV|VI|VII|VIII|IX|XI|XII|XIII)$')
_PAROLA = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)*|\d+\w*", re.U)


def senza_accenti(testo):
    """Forma semplice per cercare e confrontare: minuscole, senza accenti né segni."""
    testo = str(testo or '')
    if not testo.isascii():
        testo = unicodedata.normalize('NFKD', re.sub('[’‘´–—]', ' ', testo)).encode('ascii', 'ignore').decode('ascii')
    return ' '.join(re.sub(r'[^a-z0-9]+', ' ', testo.lower()).split())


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

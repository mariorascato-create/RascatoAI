"""Misura i caratteri di Kodi (Noto Sans) e scrive la tabella che serve a spezzare le trame senza tagliarle a metà.

Uso: python strumenti/misure.py NotoSans-Regular.ttf
"""
import os
import sys

from PIL import ImageFont

DOVE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'programma', 'plugin.video.kodicinemaitalia', 'resources', 'lib', 'misure.py')
CARATTERI = ''.join(chr(c) for c in range(32, 127)) + ''.join(chr(c) for c in range(0xA1, 0x180) if c != 0xAD) + '–—‘’“”„…·•€™'
TESTO = '''"""Quanto spazio occupa un testo con i caratteri di Kodi: serve a non tagliare le frasi a metà. Tabella scritta da strumenti/misure.py."""

# larghezza in millesimi dell'altezza: caratteri
_GRUPPI = {
%s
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
'''


def scrivi(file):
    f, gruppi = ImageFont.truetype(file, 1000), {}
    for c in CARATTERI:
        gruppi.setdefault(int(round(f.getlength(c))), []).append(c)
    righe = ['    %d: %r,' % (n, ''.join(sorted(g))) for n, g in sorted(gruppi.items())]
    with open(DOVE, 'w', encoding='utf-8') as uscita:
        uscita.write(TESTO % '\n'.join(righe))
    print(len(CARATTERI), 'caratteri,', len(gruppi), 'larghezze,', os.path.getsize(DOVE), 'byte')


if __name__ == '__main__':
    scrivi(sys.argv[1])

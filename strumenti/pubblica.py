"""Prepara il pacchetto e le pagine da mettere in linea.

Uso: python strumenti/pubblica.py <cartella del ramo gh-pages>
"""
import glob
import hashlib
import html
import io
import json
import os
import re
import shutil
import sys
import time
import xml.etree.ElementTree as ET
import zipfile

QUI = os.path.dirname(os.path.abspath(__file__))
ID = 'plugin.video.kodicinemaitalia'
PROGRAMMA = os.path.join(QUI, '..', 'programma', ID)
PAGINA = os.path.join(QUI, 'pagina')
MESI = 'gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre'.split()


def leggi(file):
    with open(file, encoding='utf-8') as f:
        return f.read()


def scrivi(file, testo):
    with open(file, 'w', encoding='utf-8') as f:
        f.write(testo)


def scheda():
    """(versione, novità) scritte in addon.xml."""
    radice = ET.parse(os.path.join(PROGRAMMA, 'addon.xml')).getroot()
    novita = next(n.text for n in radice.iter('news')).split('\n\n')[0].split('\n')
    return radice.get('version'), [r[2:].strip() for r in novita if r.startswith('- ')]


def pacchetto():
    """Lo zip che Kodi installa: sempre uguale a parità di file."""
    nomi = []
    for cartella, cartelle, file in os.walk(PROGRAMMA):
        cartelle[:] = sorted(c for c in cartelle if c != '__pycache__')
        nomi += [os.path.relpath(os.path.join(cartella, f), PROGRAMMA) for f in file if not f.endswith('.pyc')]
    memoria = io.BytesIO()
    with zipfile.ZipFile(memoria, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for nome in sorted(nomi):
            voce = zipfile.ZipInfo('%s/%s' % (ID, nome.replace(os.sep, '/')), (2027, 1, 1, 0, 0, 0))
            voce.compress_type, voce.external_attr = zipfile.ZIP_DEFLATED, 0o644 << 16
            with open(os.path.join(PROGRAMMA, nome), 'rb') as f:
                z.writestr(voce, f.read())
    return memoria.getvalue()


def pubblica(dove):
    versione, novita = scheda()
    grezzo = pacchetto()
    nome = 'versioni/Kodi-Cinema-Italia-%s.zip' % versione
    os.makedirs(os.path.join(dove, 'versioni'), exist_ok=True)
    for file in (nome, 'Kodi-Cinema-Italia.zip'):
        with open(os.path.join(dove, file), 'wb') as f:
            f.write(grezzo)
    scrivi(os.path.join(dove, 'versione.json'), json.dumps(
        {'id': ID, 'versione': versione, 'file': nome, 'sha256': hashlib.sha256(grezzo).hexdigest(), 'byte': len(grezzo), 'kodi': 19, 'novita': novita},
        ensure_ascii=False, indent=2) + '\n')
    stato = json.loads(leggi(os.path.join(dove, 'elenco', 'catalogo-stato.json')))
    quando = time.localtime(stato['creato'])
    peso = ('%.1f MB' % (len(grezzo) / 1048576)).replace('.', ',')
    pagina = leggi(os.path.join(PAGINA, 'index.html'))
    for segno, valore in (('versione', versione), ('peso', peso), ('film', '{:,}'.format(stato['film']).replace(',', '.')), ('tv', str(stato['tv'] + stato.get('mondo', 0))),
                          ('quando', '%d %s %d' % (quando.tm_mday, MESI[quando.tm_mon - 1], quando.tm_year)),
                          ('novita', '\n'.join('<li>%s</li>' % html.escape(n, quote=False) for n in novita))):
        pagina = pagina.replace('{%s}' % segno, valore)
    scrivi(os.path.join(dove, 'index.html'), pagina)
    numeri = lambda f: tuple(int(n) for n in re.findall(r'\d+', os.path.basename(f)))
    zip_vecchi = [f for f in glob.glob(os.path.join(dove, 'versioni', '*.zip')) + glob.glob(os.path.join(dove, 'Kodi-Cinema-Italia-*.zip'))]
    righe = ['<li><a href="%s">%s</a>%s</li>' % ('../' * (os.path.dirname(f) == dove.rstrip('/')) + os.path.basename(f), '.'.join(map(str, numeri(f))),
                                                ' (quella attuale)' if '.'.join(map(str, numeri(f))) == versione else '') for f in sorted(zip_vecchi, key=numeri, reverse=True)]
    scrivi(os.path.join(dove, 'versioni', 'index.html'), leggi(os.path.join(PAGINA, 'versioni.html')).replace('{righe}', '\n'.join(righe)))
    for file in ('montserrat.woff2', 'montserrat-licenza.txt', 'schermata.jpg'):
        shutil.copy(os.path.join(PAGINA, file), os.path.join(dove, file))
    shutil.copy(os.path.join(PROGRAMMA, 'icon.png'), os.path.join(dove, 'icona.png'))
    print('%s: %s, %d file, %s' % (versione, peso, len(zipfile.ZipFile(io.BytesIO(grezzo)).namelist()), hashlib.sha256(grezzo).hexdigest()))


if __name__ == '__main__':
    pubblica(sys.argv[1])

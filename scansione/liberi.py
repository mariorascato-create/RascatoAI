"""I film liberi: opere che gli autori lasciano diffondere (Creative Commons), scelte a mano in liberi.json.

Ognuna ha un torrent ufficiale. Il lavoro sui torrent si fa qui, su GitHub: si legge il torrent, si controlla che contenga
proprio quel film e si ricava l'indirizzo della copia diretta che il torrent stesso indica. La Fire Stick apre quella,
come un video qualunque: non le serve un motore torrent e non condivide nulla.
"""
import hashlib
import json
import os
import re
import urllib.parse
import urllib.request

QUI = os.path.dirname(os.path.abspath(__file__))


def _leggi(b, i=0):
    """Il formato dei torrent (bencode): restituisce il valore e dove finisce."""
    c = b[i:i + 1]
    if c == b'i':
        fine = b.index(b'e', i)
        return int(b[i + 1:fine]), fine + 1
    if c in (b'l', b'd'):
        voci, i = [], i + 1
        while b[i:i + 1] != b'e':
            v, i = _leggi(b, i)
            voci.append(v)
        return (dict(zip(voci[::2], voci[1::2])) if c == b'd' else voci), i + 1
    due = b.index(b':', i)
    lungo = int(b[i:due])
    return b[due + 1:due + 1 + lungo], due + 1 + lungo


def contenuto(grezzo):
    """(impronta, copie dirette, [(percorso, byte)]) di un torrent."""
    tutto = _leggi(grezzo)[0]
    dentro = tutto[b'info']
    posto = grezzo.index(b'4:info') + 6
    impronta = hashlib.sha1(grezzo[posto:_leggi(grezzo, posto)[1]]).hexdigest()
    copie = tutto.get(b'url-list') or []
    copie = [re.sub(r'^http://(?=archive\.org/)', 'https://', c.decode()) for c in (copie if isinstance(copie, list) else [copie])]
    copie = [c for c in copie if c.startswith('https://')]
    nome = dentro[b'name'].decode('utf-8', 'replace')
    if b'files' in dentro:
        return impronta, copie, [(nome + '/' + '/'.join(p.decode('utf-8', 'replace') for p in f[b'path']), f[b'length']) for f in dentro[b'files']]
    return impronta, copie, [(nome, dentro[b'length'])]


def _indirizzo(copia, percorso):
    """La copia diretta di un file: la cartella indicata dal torrent più il percorso, oppure il file stesso."""
    return copia + urllib.parse.quote(percorso) if copia.endswith('/') else copia


def _pesa(url, agente):
    """Quanti byte ha il file: basta chiederne uno."""
    r = urllib.request.Request(url, headers={'User-Agent': agente, 'Range': 'bytes=0-0'})
    with urllib.request.urlopen(r, timeout=40) as risposta:
        m = re.search(r'/(\d+)$', risposta.headers.get('Content-Range') or '')
        return int(m.group(1)) if m else int(risposta.headers.get('Content-Length') or 0)


def leggi(scarica, insieme, agente):
    """{lib:nome: scheda}. Un'opera entra solo se il torrent ufficiale e la copia diretta dicono la stessa cosa."""
    with open(os.path.join(QUI, 'liberi.json'), encoding='utf-8') as f:
        opere = json.load(f)
    guasti = []

    def una(nome):
        o = opere[nome]
        try:
            impronta, copie, file = contenuto(scarica(o['torrent']))
            copie = ([o['copia']] if o.get('copia') else []) + copie  # il sito ufficiale può averla spostata dopo aver fatto il torrent
            trova = lambda quale: next((v for v in file if v[0].endswith(quale)), None)
            video = trova(o['video'])
            if not video or not copie:
                raise ValueError('il torrent non contiene %s o non indica una copia diretta' % o['video'])
            for copia in copie:
                url = _indirizzo(copia, video[0])
                try:
                    peso = _pesa(url, agente)
                except OSError:
                    continue
                if peso == video[1]:
                    break
            else:
                raise ValueError('la copia diretta non corrisponde al torrent')
            if o.get('flusso') and b'#EXTM3U' not in scarica(o['flusso']):
                raise ValueError('il flusso ufficiale non risponde')
        except (OSError, ValueError, KeyError) as e:
            guasti.append('%s: %s' % (o['t'], e))
            return None
        scheda = {k: o[k] for k in ('t', 'a', 'd', 'r', 'g', 's', 'tr', 'li') if o.get(k)}
        scheda.update(u=o.get('flusso') or url, bt=impronta, img=_indirizzo(copia, trova(o['foto'])[0]) if o.get('foto') and trova(o['foto']) else o.get('img', ''))
        if str(o.get('sub')).startswith('https://'):
            scheda['sub'] = o['sub']
        elif o.get('sub') and trova(o['sub']):
            scheda['sub'] = _indirizzo(copia, trova(o['sub'])[0])
        return 'lib:' + nome, scheda

    film = dict(v for v in insieme(una, opere, 4) if v)
    print('Film liberi: %d torrent ufficiali letti su %d%s' % (len(film), len(opere), '. Non vanno: ' + '; '.join(guasti) if guasti else ''), flush=True)
    return film

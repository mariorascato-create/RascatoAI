# sonda provvisoria: film liberi (Creative Commons e pubblico dominio) su Internet Archive e sui siti degli autori
import json, re, urllib.parse
import scansiona as s
A = 'https://archive.org/'
def prova(f):
    try: f()
    except Exception as e: print('!!', f.__name__, type(e).__name__, str(e)[:200], flush=True)
def cerca(q, righe=50, ordine='downloads desc'):
    u = A + 'advancedsearch.php?' + urllib.parse.urlencode([('q', q), ('rows', righe), ('page', 1), ('output', 'json'), ('sort[]', ordine)] + [('fl[]', c) for c in ('identifier', 'title', 'creator', 'year', 'licenseurl', 'downloads', 'runtime', 'language')])
    return s.dati(u, attesa=60)['response']
def breve(d): return '%s | %s | %s | %s | %s | %s | %s | %s' % (d.get('identifier'), str(d.get('title'))[:70], str(d.get('creator'))[:50], d.get('year'), re.sub(r'https?://creativecommons.org/', '', str(d.get('licenseurl'))), d.get('runtime'), d.get('language'), d.get('downloads'))
def italiani():
    for q in ('mediatype:movies AND licenseurl:*creativecommons* AND (language:ita OR language:Italian OR language:italiano)', 'mediatype:movies AND licenseurl:*creativecommons* AND subject:(film OR lungometraggio OR documentario) AND (language:ita OR language:Italian OR language:italiano)'):
        r = cerca(q, 400); print('\n== italiani CC', r['numFound'])
        for d in r['docs']:
            m = re.findall(r'\d+', str(d.get('runtime') or '')); minuti = 0
            if len(m) >= 3: minuti = int(m[0]) * 60 + int(m[1])
            elif len(m) == 2: minuti = int(m[0])
            if minuti >= 50 or not m and (d.get('downloads') or 0) > 3000: print('  ', breve(d))
NOTI = ['Sita Sings the Blues', 'Star Wreck In the Pirkinning', 'The Tunnel 2011 Distracted Media', 'Nasty Old People', 'Valkaama', 'RiP A Remix Manifesto', "The Internet's Own Boy", 'Steal This Film', 'The Yes Men Fix the World', 'Good Copy Bad Copy', 'The Boy Who Never Slept', 'Patent Absurdity',
        'Zenith VODO', 'Snowblind 2010 open', 'Revolution OS', 'Big Buck Bunny', 'Sintel', 'Tears of Steel', 'Cosmos Laundromat', 'Elephants Dream', 'Caminandes', 'Spring Blender', 'Sprite Fright', 'Morevna', 'Iron Sky', 'TPB AFK', 'Kumare', 'Interstella open', 'Hyperland', 'Capulcu Voices from Gezi',
        'InTransit 2012', 'La guerra dell acqua documentario', 'Home Yann Arthus-Bertrand', 'L5 Part 1', 'Pioneer One', 'Patient Zero', 'Route 66 ein amerikanischer albtraum', 'Cactuses', 'A Swarm of Angels', 'Stallman', 'Us Now', 'Teach']
def noti():
    for n in NOTI:
        try: r = cerca('mediatype:movies AND title:(%s)' % re.sub(r'[^\w ]', ' ', n), 5)
        except Exception as e: print(n, e); continue
        print('\n#', n, r['numFound'])
        for d in r['docs'][:4]: print('  ', breve(d))
for f in (italiani, noti): prova(f)

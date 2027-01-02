import base64, gzip, json, re, sys
sys.path[:0] = ['strumenti', 'scansione']
import abbonamenti as ab, archivio, scansiona as s, liberi
film = archivio.principale('archivio.json')
b = base64.b64encode(gzip.compress(open('archivio.json', 'rb').read(), 9)).decode()
for i in range(0, len(b), 4000): print('DATI ' + b[i:i + 4000])
print('\n## LICENZE DI BLENDER')
for t in ('Sprite Fright', 'Elephants Dream', 'Charge', 'Agent 327: Operation Barbershop', 'Glass Half', 'The Daily Dweebs', 'Singularity'):
    try: print('  ', t, ab._wikidata('SELECT DISTINCT ?f ?v WHERE { ?f rdfs:label "%s"@en ; wdt:P275/rdfs:label ?v . FILTER(LANG(?v) = "en") }' % t))
    except Exception as e: print(t, str(e)[:80])
print('\n## COPIE')
for q in 'sprite-fright sprite-fright-2021 ElephantsDream agent327operationbarbershop charge-blender-open-movie-1608p GlassHalf1080p StarWreckInThePirkining The.Yes.Men.Fix.The.World.P2P.Edition.2010.Xvid Good_Copy_Bad_Copy-film PaywallTheBusinessOfScholarshipFinalMovieMastered Overwinter orangumovie Zombie_Attack_Festival_Cut Sita_Sings_the_Blues Sita1080pFLAC sedermasochism ada-zangemann-a-tale-of-software-skateboards-and-raspberry-ice-cream BBS.The.Documentary'.split():
    try:
        m = s.dati('https://archive.org/metadata/' + q, attesa=40); k = m.get('metadata') or {}
        try: im, copie, dentro = liberi.contenuto(s.scarica('https://archive.org/download/%s/%s_archive.torrent' % (q, q))); tor = (im[:8], copie[:1], len(dentro))
        except Exception as e: tor = 'torrent ' + str(e)[:60]
        print('\n', q, '|', k.get('title'), '|', k.get('creator'), '|', k.get('licenseurl'), '|', tor)
        for f in m.get('files') or []:
            if re.search(r'\.(mp4|m4v|mkv|webm|avi|mov|ogv|srt|vtt)$', str(f.get('name')), re.I): print('     ', f.get('name'), int(f.get('size') or 0) // 1000000, 'MB', f.get('length'), f.get('height'))
    except Exception as e: print(q, 'ERRORE', str(e)[:100])

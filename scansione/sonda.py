# sonda provvisoria: che cosa contengono i film liberi scelti (video, sottotitoli, torrent ufficiale)
import json, re, urllib.parse, urllib.request
import scansiona as s
A = 'https://archive.org/'
SCELTI = ['Sita_Sings_the_Blues', 'NastyOldPeople', 'nasty-old-people', 'valkaama', 'RipRemixManifesto', 'rip_a_remix_manifesto', 'TpbAfkThePirateBayAwayFromKeyboard', 'tpb-afk-1080p', 'tpb-afk', 'The.Yes.Men.Fix.The.World.P2P.Edition.2010.Xvid', 'the-yes-men-fix-the-world',
          'VODO269StealThisFilm2.5', 'StealThisMovieII', 'Good_Copy_Bad_Copy-film', 'Patent_Absurdity', 'Sintel', 'Tears-of-Steel', 'BigBuckBunny_124', 'CosmosLaundromatFirstCycle', 'ElephantsDream', 'spring_blenderopenmovie', 'sprite-fright', 'CaminandesLlamigos', 'un-altro-mondo-thomas-torelli-2014', '11-9-misteri-da-vendere', 'Star_Wreck_In_the_Pirkinning_VOScastellano']
def prova(f, *a):
    try: f(*a)
    except Exception as e: print('!!', f.__name__, a[:1], type(e).__name__, str(e)[:200], flush=True)
def dentro(i):
    d = s.dati(A + 'metadata/' + i, attesa=60); m = d.get('metadata') or {}; ff = d.get('files') or []
    print('\n##', i, '|', m.get('title'), '|', m.get('creator'), '|', m.get('year') or m.get('date'), '|', m.get('licenseurl'), '|', m.get('language'), '|', m.get('runtime'), '| caricato da', m.get('uploader'))
    print('   video:', [(f['name'][-70:], f.get('format'), '%d MB' % (int(f.get('size') or 0) // 1048576), f.get('length'), f.get('height')) for f in ff if re.search(r'\.(mp4|mkv|avi|ogv|webm|m4v)$', f['name'], re.I)][:9])
    print('   sottotitoli:', [f['name'][-60:] for f in ff if re.search(r'\.(srt|vtt|sub|ass)$', f['name'], re.I)][:60]); print('   torrent:', [f['name'] for f in ff if f['name'].endswith('.torrent')])
def altri():
    for q in ('title:(internet own boy) AND mediatype:movies', 'creator:(Blender) AND mediatype:movies AND year:[2017 TO 2027]', 'title:(star wreck) AND mediatype:movies', 'title:(sita sings) AND title:(subtitles OR italian)', 'mediatype:movies AND creator:(VODO)', 'collection:(vodo) AND mediatype:movies'):
        u = A + 'advancedsearch.php?' + urllib.parse.urlencode([('q', q), ('rows', 14), ('output', 'json'), ('sort[]', 'downloads desc')] + [('fl[]', c) for c in ('identifier', 'title', 'creator', 'year', 'licenseurl', 'runtime', 'downloads')]); r = s.dati(u, attesa=60)['response']
        print('\n@@', q, r['numFound']); [print('  ', json.dumps(d, ensure_ascii=False)[:260]) for d in r['docs']]
def blender():
    for u in ('https://download.blender.org/durian/subs/', 'https://download.blender.org/durian/movies/', 'https://download.blender.org/mango/', 'https://download.blender.org/demo/movies/', 'https://download.blender.org/demo/movies/ToS/', 'https://download.blender.org/demo/movies/ToS/subtitles/', 'https://download.blender.org/demo/movies/BBB/', 'https://webtorrent.io/free-torrents', 'https://studio.blender.org/films/', 'https://www.sitasingstheblues.com/subtitles.html'):
        try: t = s.testo(u, attesa=30); print('\n%%', u, len(t), re.findall(r'href="([^"?]+)"', t)[:60])
        except Exception as e: print('\n%%', u, str(e)[:80])
for i in SCELTI: prova(dentro, i)
for f in (altri, blender): prova(f)

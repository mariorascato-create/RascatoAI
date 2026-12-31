"""Il passaggio dalle versioni 3: conserva le scelte di chi guarda, toglie gli archivi che non servono più."""
import os
import shutil

from resources.lib import base, catalogo

_VECCHI = ('cinema320.json', 'verifica326.json', 'esito-film.json', 'catalogotv.json', 'catalogo.json', 'stato.json')
PREFERITI_TV = base.percorso('preferiti-tv.json')   # li ritroverà la parte TV


def _peso(file):
    try:
        return os.path.getsize(file)
    except OSError:
        return 0


def esegui():
    spazio = 0
    for nome in _VECCHI:
        file = base.percorso(nome)
        if os.path.exists(file):
            spazio += _peso(file)
            os.unlink(file)
    tv = base.percorso('tv')
    if os.path.isdir(tv):
        scelti = os.path.join(tv, 'preferiti.json')
        if os.path.exists(scelti) and not os.path.exists(PREFERITI_TV):
            os.replace(scelti, PREFERITI_TV)
        spazio += sum(_peso(os.path.join(c, f)) for c, _, ff in os.walk(tv) for f in ff)
        shutil.rmtree(tv, ignore_errors=True)
    for cartella in ('alexa', 'android', 'tvlib', 'tvmedia'):  # restano vuote dopo l'aggiornamento
        shutil.rmtree(os.path.join(base.RADICE, 'resources', cartella), ignore_errors=True)
    # Le versioni 3 segnavano come finiti anche film che c'erano: restano solo quelli nascosti a mano.
    tolti = base.leggi(catalogo.TOLTI, {})
    a_mano = {i: v for i, v in tolti.items() if (v or {}).get('perche') == 'mano'}
    if len(a_mano) != len(tolti):
        base.salva(catalogo.TOLTI, a_mano)
    base.registra('Versione', 'ora hai la %s: liberati %d KB, %d preferiti conservati' % (base.VERSIONE, spazio // 1024, len(catalogo.preferiti())))

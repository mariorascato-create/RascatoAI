"""L'elenco dei film preparato ogni notte su GitHub: si scarica già pronto, solo quando è cambiato."""
import hashlib
import json
import os
import time

from resources.lib import base, rete

SITI = ('https://mariorascato-create.github.io/RascatoAI/elenco/',
        'https://raw.githubusercontent.com/mariorascato-create/RascatoAI/gh-pages/elenco/')
FORMATO = 3
MINIMO = 500               # un elenco più corto è di sicuro sbagliato
FILE = base.percorso('elenco.json')
STATO = base.percorso('elenco-stato.json')
OGNI = 3 * 3600
DOPO_ERRORE = 20 * 60
VECCHIO = 4 * 86400        # dopo quattro giorni senza novità la Fire Stick legge RaiPlay e LA7 da sola


class ErroreElenco(Exception):
    pass


def stato():
    return base.leggi(STATO, {})


def da_controllare():
    passato = time.time() - (stato().get('prossimo') or 0)
    return passato >= 0 or passato < -2 * OGNI


def fermo():
    """Vero se la scansione notturna non pubblica più nulla da giorni."""
    creato = stato().get('creato') or 0
    return bool(creato) and time.time() - creato > VECCHIO


def _pubblicato():
    ultimo = None
    for sito in SITI:
        try:
            scheda = rete.dati(sito + 'catalogo-stato.json')
            if scheda.get('formato') != FORMATO or not scheda.get('sha256'):
                raise ErroreElenco('scheda dell\'elenco non valida')
            return sito, scheda
        except (rete.ErroreRete, ErroreElenco, AttributeError) as e:
            ultimo = e
    raise ErroreElenco('elenco non raggiunto: %s' % ultimo)


def aggiorna():
    """Scarica l'elenco se è cambiato. Restituisce i titoli nuovi, oppure None se non c'era nulla da fare."""
    prima, ora = stato(), int(time.time())
    try:
        sito, scheda = _pubblicato()
        if scheda['sha256'] == prima.get('sha256') and os.path.exists(FILE):
            base.salva(STATO, dict(prima, prossimo=ora + OGNI, controllato=ora))
            return None
        grezzo = None
        for posto in (sito,) + tuple(s for s in SITI if s != sito):
            try:
                pezzo = rete.scarica(posto + 'catalogo.json', attesa=40)[0]
            except rete.ErroreRete:
                continue
            if hashlib.sha256(pezzo).hexdigest() == scheda['sha256']:
                grezzo = pezzo
                break
        if grezzo is None:
            raise ErroreElenco('il file scaricato non corrisponde a quello pubblicato')
        dentro = json.loads(grezzo.decode('utf-8'))
        if dentro.get('formato') != FORMATO or len(dentro.get('film') or {}) < MINIMO:
            raise ErroreElenco('elenco troppo corto o di un altro formato')
        os.makedirs(os.path.dirname(FILE), exist_ok=True)
        with open(FILE + '.nuovo', 'wb') as f:
            f.write(grezzo)
        os.replace(FILE + '.nuovo', FILE)
    except (ErroreElenco, ValueError, OSError) as e:
        base.registra('Elenco', 'aggiornamento rimandato', e)
        base.salva(STATO, dict(prima, prossimo=ora + DOPO_ERRORE, errore=str(e)))
        raise ErroreElenco(str(e))
    base.salva(STATO, {'prossimo': ora + OGNI, 'controllato': ora, 'creato': scheda.get('creato'), 'sha256': scheda['sha256'],
                       'film': scheda.get('film'), 'conto': scheda.get('conto'), 'problemi': scheda.get('problemi')})
    base.registra('Elenco', 'scaricato: %s film, %s nuovi' % (scheda.get('film'), scheda.get('nuovi')))
    return scheda.get('titoli_nuovi') or [] if prima.get('sha256') else []

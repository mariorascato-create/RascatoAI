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
PIATTAFORME = ('netflix', 'prime', 'disney', 'infinityplus')        # in abbonamento: un file per ognuna
ABBONAMENTI = base.percorso('abbonamenti.json')     # che cosa se ne è scaricato, con i primi film di ognuna per la prima pagina
OGNI = 3 * 3600
DOPO_ERRORE = 20 * 60
VECCHIO = 4 * 86400        # dopo quattro giorni senza novità la Fire Stick legge RaiPlay e LA7 da sola


class ErroreElenco(Exception):
    pass


def stato():
    return base.leggi(STATO, {})


def appena_aggiornato():
    """Vero finché non si è controllato l'elenco con questa versione del programma: dopo un aggiornamento si guarda subito."""
    return stato().get('versione') != base.VERSIONE


def da_controllare():
    passato = time.time() - (stato().get('prossimo') or 0)
    return passato >= 0 or passato < -2 * OGNI or appena_aggiornato()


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


def _scarica(nome, sha256):
    """Il file pubblicato con quel nome, solo se è intero."""
    for sito in SITI:
        try:
            pezzo = rete.scarica(sito + nome, attesa=40)[0]
        except rete.ErroreRete:
            continue
        if hashlib.sha256(pezzo).hexdigest() == sha256:
            return pezzo
    raise ErroreElenco('%s: il file scaricato non corrisponde a quello pubblicato' % nome)


def file_piattaforma(codice):
    return base.percorso('abbonamento-%s.json' % codice)


def piattaforme_da_scaricare():
    """Le piattaforme accese di cui qui non ci sono ancora i film."""
    return [c for c in PIATTAFORME if base.opzione('piattaforma_' + c) and not os.path.exists(file_piattaforma(c))]


def _piattaforme(scheda):
    """Scarica i film delle piattaforme accese, se sono cambiati. Vero se è arrivato qualcosa."""
    note, arrivati = base.leggi(ABBONAMENTI, {}), False
    for codice, dati in (scheda.get('piattaforme') or {}).items():
        if codice not in PIATTAFORME or not base.opzione('piattaforma_' + codice) or \
                (note.get(codice) or {}).get('sha256') == dati.get('sha256') and os.path.exists(file_piattaforma(codice)):
            continue
        try:
            grezzo = _scarica('abbonamento-%s.json' % codice, dati.get('sha256'))
            film = json.loads(grezzo.decode('utf-8')).get('film') or {}
            with open(file_piattaforma(codice) + '.nuovo', 'wb') as f:
                f.write(grezzo)
            os.replace(file_piattaforma(codice) + '.nuovo', file_piattaforma(codice))
        except (ErroreElenco, ValueError, OSError, AttributeError) as e:
            base.registra('Elenco', 'film di %s non scaricati' % codice, e)
            continue
        note[codice] = {'sha256': dati['sha256'], 'film': len(film), 'completo': bool(dati.get('completo')), 
                        'primi': ([[i, s] for i, s in film.items() if s.get('img')] or [[i, s] for i, s in film.items()])[:14]}
        base.registra('Elenco', '%s: %d film' % (codice, len(film)))
        arrivati = True
    if arrivati:
        base.salva(ABBONAMENTI, note)
    return arrivati


def aggiorna_piattaforme():
    """Subito, senza aspettare il prossimo giro: serve quando se ne accende una."""
    try:
        return _piattaforme(_pubblicato()[1])
    except (ErroreElenco, AttributeError, TypeError) as e:
        base.registra('Elenco', 'piattaforme non scaricate', e)
        return False


def aggiorna():
    """Scarica l'elenco se è cambiato. Restituisce i titoli nuovi, oppure None se non c'era nulla da fare."""
    prima, ora = stato(), int(time.time())
    try:
        sito, scheda = _pubblicato()
        _piattaforme(scheda)
        if scheda['sha256'] == prima.get('sha256') and os.path.exists(FILE):
            base.salva(STATO, dict(prima, prossimo=ora + OGNI, controllato=ora, versione=base.VERSIONE))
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
        base.salva(STATO, dict(prima, prossimo=ora + DOPO_ERRORE, errore=str(e), versione=base.VERSIONE))
        raise ErroreElenco(str(e))
    base.salva(STATO, {'prossimo': ora + OGNI, 'controllato': ora, 'versione': base.VERSIONE, 'creato': scheda.get('creato'), 'sha256': scheda['sha256'],
                       'film': scheda.get('film'), 'conto': scheda.get('conto'), 'problemi': scheda.get('problemi')})
    base.registra('Elenco', 'scaricato: %s film, %s nuovi' % (scheda.get('film'), scheda.get('nuovi')))
    return scheda.get('titoli_nuovi') or [] if prima.get('sha256') else []

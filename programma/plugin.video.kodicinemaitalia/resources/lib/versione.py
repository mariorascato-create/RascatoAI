"""Aggiornamento del programma: cerca una versione nuova, la verifica e la mette al posto della vecchia."""
import hashlib
import io
import os
import re
import time
import xml.etree.ElementTree as ET
import zipfile

import xbmc
import xbmcaddon

from resources.lib import base, rete

# Lo stesso spazio pubblico raggiunto in due modi: se il primo non risponde si usa il secondo.
SITI = ('https://mariorascato-create.github.io/RascatoAI/',
        'https://raw.githubusercontent.com/mariorascato-create/RascatoAI/gh-pages/')
OGNI = 12 * 3600
APPENA_APERTO = 600        # quando si apre il programma si ricontrolla subito, ma non più spesso di così
DOPO_ERRORE = 3600
_ULTIMO = base.percorso('versione.json')
_PROVVISORIO = '.nuovo'


class ErroreAggiornamento(Exception):
    pass


def numeri(versione):
    """«2.10.1» diventa (2, 10, 1), così 2.10 viene dopo 2.9."""
    return tuple(int(n) for n in re.findall(r'\d+', str(versione))[:4])


def pubblicata():
    """La versione più nuova messa in linea: (sito, scheda). La scheda ha versione, file, sha256 e novita."""
    ultimo, trovate = None, []
    for sito in SITI:
        try:
            scheda = rete.dati(sito + 'versione.json')
            if scheda.get('id') != base.ID or not re.fullmatch(r'[0-9a-f]{64}', scheda.get('sha256') or '') \
                    or not re.fullmatch(r'[\w./-]+\.zip', scheda.get('file') or '') or not numeri(scheda.get('versione')):
                raise ErroreAggiornamento('scheda della versione non valida')
            trovate.append((numeri(scheda['versione']), sito, scheda))
        except (rete.ErroreRete, ErroreAggiornamento, AttributeError) as e:
            ultimo = e
    if trovate:
        return max(trovate, key=lambda v: v[0])[1:]
    raise ErroreAggiornamento('sito degli aggiornamenti non raggiunto: %s' % ultimo)


def piu_nuova(scheda):
    return numeri(scheda['versione']) > numeri(base.VERSIONE) and base.versione_kodi() >= int(scheda.get('kodi') or 19)


def _apri(grezzo, scheda):
    """Controlla il pacchetto prima di toccare qualunque cosa. Restituisce {nome: contenuto}."""
    if hashlib.sha256(grezzo).hexdigest() != scheda['sha256']:
        raise ErroreAggiornamento('il pacchetto scaricato non corrisponde a quello pubblicato')
    try:
        archivio, cartella, file = zipfile.ZipFile(io.BytesIO(grezzo)), base.ID + '/', {}
        for voce in archivio.infolist():
            nome = voce.filename
            if nome.endswith('/'):
                continue
            if not nome.startswith(cartella) or '..' in nome.split('/') or '\\' in nome or ':' in nome:
                raise ErroreAggiornamento('nome non ammesso nel pacchetto: ' + nome)
            file[nome[len(cartella):]] = archivio.read(voce)
        radice = ET.fromstring(file['addon.xml'])
    except (zipfile.BadZipFile, ET.ParseError, KeyError) as e:
        raise ErroreAggiornamento('pacchetto illeggibile: %s' % e)
    if radice.get('id') != base.ID or radice.get('version') != scheda['versione']:
        raise ErroreAggiornamento('il pacchetto contiene un altro programma o un\'altra versione')
    return file


def _togli(percorso):
    try:
        os.unlink(percorso)
    except OSError:
        pass


def _sostituisci(file):
    """Prima scrive tutto accanto ai file vecchi, poi li scambia: addon.xml per ultimo, così un'interruzione si ripara da sola."""
    if os.path.basename(os.path.normpath(base.RADICE)) != base.ID:
        raise ErroreAggiornamento('cartella del programma inattesa')
    nomi = sorted(file, key=lambda n: (n == 'addon.xml', n))
    dove = {n: os.path.join(base.RADICE, *n.split('/')) for n in nomi}
    try:
        for nome in nomi:
            os.makedirs(os.path.dirname(dove[nome]), exist_ok=True)
            with open(dove[nome] + _PROVVISORIO, 'wb') as f:
                f.write(file[nome])
    except OSError as e:
        for nome in nomi:
            _togli(dove[nome] + _PROVVISORIO)
        raise ErroreAggiornamento('non riesco a scrivere: %s' % e)
    for nome in nomi:
        os.replace(dove[nome] + _PROVVISORIO, dove[nome])
    buoni = set(dove.values())
    for cartella, _, trovati in os.walk(base.RADICE):
        for nome in trovati:
            percorso = os.path.join(cartella, nome)
            if percorso not in buoni and os.path.basename(cartella) != '__pycache__':
                _togli(percorso)


def installa(sito, scheda, occupato=None):
    """Scarica, verifica e installa. Alla fine Kodi conosce già la versione nuova.

    occupato(): se nel frattempo è stato scelto un film non si tocca nulla e si riprova più tardi. Falso se non ha installato."""
    try:
        grezzo = rete.scarica(sito + scheda['file'], attesa=30)[0]
    except rete.ErroreRete as e:
        raise ErroreAggiornamento(str(e))
    file = _apri(grezzo, scheda)
    if occupato and occupato():
        return False
    _sostituisci(file)
    xbmc.executebuiltin('UpdateLocalAddons', True)
    controllo = xbmc.Monitor()
    for _ in range(40):
        if xbmcaddon.Addon(base.ID).getAddonInfo('version') == scheda['versione'] or controllo.waitForAbort(0.25):
            break
    base.registra('Versione', 'programma aggiornato dalla %s alla %s' % (base.VERSIONE, scheda['versione']))
    return True


def da_controllare(appena_aperto=False):
    """Vero se è il momento di cercare una versione nuova: appena si apre il programma, oppure ogni mezza giornata."""
    if not base.opzione('aggiorna_programma') or xbmc.getInfoLabel('Container.PluginName') == base.ID:
        return False
    ultimo, ora = base.leggi(_ULTIMO, {}), time.time()
    if appena_aperto:
        return not 0 <= ora - (ultimo.get('fatto') or 0) < APPENA_APERTO
    passato = ora - (ultimo.get('prossimo') or 0)
    return passato >= 0 or passato < -2 * OGNI


def da_solo(occupato=None):
    """Il controllo automatico. Vero se il programma è cambiato e il servizio deve ripartire."""
    ora = int(time.time())
    try:
        sito, scheda = pubblicata()
        nuova = piu_nuova(scheda)
        if nuova and not installa(sito, scheda, occupato):
            return False
    except ErroreAggiornamento as e:
        base.registra('Versione', 'aggiornamento rimandato', e)
        base.salva(_ULTIMO, {'fatto': ora, 'prossimo': ora + DOPO_ERRORE})
        return False
    base.salva(_ULTIMO, {'fatto': ora, 'prossimo': ora + OGNI})
    if nuova:
        base.avvisa('; '.join(scheda.get('novita') or []) or 'Non devi fare nulla.', 'Programma aggiornato alla %s' % scheda['versione'])
    return nuova

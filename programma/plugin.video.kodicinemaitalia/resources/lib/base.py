"""Percorsi, impostazioni, archivio locale e registro degli errori."""
import json
import os
import tempfile
import threading
import time

import xbmc
import xbmcaddon
import xbmcgui
import xbmcvfs

ID = 'plugin.video.kodicinemaitalia'
ADDON = xbmcaddon.Addon(ID)
NOME = 'Rascato TV & Cinema'
VERSIONE = ADDON.getAddonInfo('version')
RADICE = xbmcvfs.translatePath(ADDON.getAddonInfo('path'))
PROFILO = xbmcvfs.translatePath(ADDON.getAddonInfo('profile'))
MEDIA = os.path.join(RADICE, 'resources', 'media')
ICONA = os.path.join(RADICE, 'icon.png')
SFONDO = os.path.join(RADICE, 'fanart.jpg')
REGISTRO = 'registro.txt'
_blocco = threading.Lock()


def versione_kodi():
    try:
        return int(xbmc.getInfoLabel('System.BuildVersion').split('.')[0])
    except ValueError:
        return 21


def su_android():
    return xbmc.getCondVisibility('System.Platform.Android')


def presente(addon_id):
    """Vero se il componente è installato e attivo."""
    return bool(xbmc.getCondVisibility('System.HasAddon(%s)' % addon_id)
                and xbmc.getCondVisibility('System.AddonIsEnabled(%s)' % addon_id))


def appunto(nome, valore=None):
    """Bigliettino tra il menu e il motore di ricerca: sparisce quando Kodi si chiude."""
    finestra, nome = xbmcgui.Window(10000), 'kci.' + nome
    if valore is None:
        return finestra.getProperty(nome)
    if valore == '':
        finestra.clearProperty(nome)
    else:
        finestra.setProperty(nome, str(valore))
    return valore


def subito_si():
    """Nelle domande mette il fuoco sul sì, dove Kodi lo permette."""
    return {'defaultbutton': xbmcgui.DLG_YESNO_YES_BTN} if versione_kodi() >= 20 else {}


def avvisa(testo, titolo=NOME, immagine='', durata=8000):
    """Avviso che compare in un angolo e sparisce da solo."""
    xbmcgui.Dialog().notification(titolo, testo, immagine or ICONA, durata, False)


def numero(n):
    """1832 diventa «1.832»."""
    return '{:,}'.format(n).replace(',', '.')


# --- impostazioni ---------------------------------------------------------

def opzione(nome, predefinita=True):
    valore = xbmcaddon.Addon(ID).getSetting(nome)
    return predefinita if valore == '' else valore == 'true'


def scelta(nome, predefinita=0):
    try:
        return int(xbmcaddon.Addon(ID).getSetting(nome))
    except ValueError:
        return predefinita


# --- archivio locale ------------------------------------------------------

def percorso(nome):
    return os.path.join(PROFILO, nome)


def leggi(file, predefinito):
    try:
        with open(file, encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        return predefinito
    except (OSError, ValueError) as e:
        registra('Archivio', 'file illeggibile: ' + os.path.basename(file), e)
        return predefinito


def salva(file, dati):
    """Scrive in un file temporaneo e poi sostituisce: mai un archivio a metà."""
    cartella = os.path.dirname(file)
    os.makedirs(cartella, exist_ok=True)
    fd, provvisorio = tempfile.mkstemp(prefix='.kci-', dir=cartella)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            json.dump(dati, f, ensure_ascii=False, separators=(',', ':'))
        os.replace(provvisorio, file)
    finally:
        if os.path.exists(provvisorio):
            os.unlink(provvisorio)


# --- registro -------------------------------------------------------------

def registra(voce, testo, errore=None):
    """Annota l'errore effettivo nel registro dell'add-on e in quello di Kodi."""
    riga = '%s | %s | %s' % (time.strftime('%d/%m/%Y %H:%M:%S'), voce, testo)
    if errore is not None:
        riga += ' | %s: %s' % (type(errore).__name__, errore)
    riga = ' '.join(riga.split())
    xbmc.log('[%s] %s' % (NOME, riga), xbmc.LOGWARNING if errore is not None else xbmc.LOGINFO)
    file = percorso(REGISTRO)
    with _blocco:
        try:
            os.makedirs(PROFILO, exist_ok=True)
            if os.path.exists(file) and os.path.getsize(file) > 80000:
                with open(file, encoding='utf-8', errors='replace') as f:
                    ultime = f.readlines()[-250:]
                with open(file, 'w', encoding='utf-8') as f:
                    f.writelines(ultime)
            with open(file, 'a', encoding='utf-8') as f:
                f.write(riga + '\n')
        except OSError as e:
            xbmc.log('[%s] registro non scrivibile: %s' % (NOME, e), xbmc.LOGERROR)


def testo_registro():
    try:
        with open(percorso(REGISTRO), encoding='utf-8', errors='replace') as f:
            return ''.join(reversed(f.readlines()[-120:]))
    except OSError:
        return ''

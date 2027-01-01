"""Costruisce le voci che si vedono in Kodi: film, cartelle, comandi."""
import os
import urllib.parse

import xbmc
import xbmcgui

from resources.lib import base, catalogo, generi, immagini

_KODI = base.versione_kodi()


def indirizzo(**parametri):
    return 'plugin://%s/?%s' % (base.ID, urllib.parse.urlencode(parametri))


def icona(nome):
    file = os.path.join(base.MEDIA, nome + '.png')
    return file if os.path.isfile(file) else base.ICONA


def durata(secondi):
    minuti = int(round((secondi or 0) / 60.0))
    return '' if not minuti else '%d min' % minuti if minuti < 60 else '%d h %02d min' % (minuti // 60, minuti % 60)


def informazioni(voce, titolo, trama='', scheda=None):
    """Titolo, trama, anno e interpreti nel modo voluto da ogni versione di Kodi."""
    scheda = scheda or {}
    registi = [x.strip() for x in (scheda.get('r') or '').split(',') if x.strip()]
    interpreti = [x.strip() for x in (scheda.get('c') or '').split(',') if x.strip()]
    nomi_generi = [generi.NOMI[g] for g in scheda.get('g') or [] if g in generi.NOMI]
    if _KODI >= 20:
        etichetta = voce.getVideoInfoTag()
        etichetta.setTitle(titolo)
        etichetta.setPlot(trama)
        if scheda:
            etichetta.setMediaType('video')
        if scheda.get('a'):
            etichetta.setYear(int(scheda['a']))
        if scheda.get('d'):
            etichetta.setDuration(int(scheda['d']))
        if nomi_generi:
            etichetta.setGenres(nomi_generi)
        if registi:
            etichetta.setDirectors(registi)
        if interpreti:
            etichetta.setCast([xbmc.Actor(nome) for nome in interpreti])
    else:
        dati = {'title': titolo, 'plot': trama}
        if scheda:
            dati['mediatype'] = 'video'
        for chiave, valore in (('year', scheda.get('a')), ('duration', scheda.get('d')), ('genre', nomi_generi),
                               ('director', registi), ('cast', interpreti)):
            if valore:
                dati[chiave] = valore
        voce.setInfo('video', dati)


def testo_film(ident, scheda):
    """La riga con fonte, anno, durata e generi, poi la trama e chi lo ha fatto."""
    riga = [catalogo.nome_fonte(ident, scheda)]
    if scheda.get('a'):
        riga.append(str(scheda['a']))
    if scheda.get('d'):
        riga.append(durata(scheda['d']))
    if scheda.get('g'):
        riga.append(generi.etichetta(scheda['g']))
    if scheda.get('s'):
        riga.append('con sottotitoli in italiano')
    parti = ['[B]%s[/B]' % ' · '.join(riga)]
    if scheda.get('tr'):
        parti.append(scheda['tr'])
    if scheda.get('r'):
        parti.append('Regia: ' + scheda['r'])
    if scheda.get('c'):
        parti.append('Con: ' + scheda['c'])
    if ident.startswith('pluto:'):
        parti.append('Gratis, con la pubblicità di Pluto TV.')
    if ident.startswith('rak:'):
        parti.append('Gratis, con la pubblicità: si apre nella app o nel sito di %s.' % catalogo.FONTI['rak'])
    if scheda.get('li'):
        parti.append('Opera libera, licenza %s, dal torrent ufficiale.' % scheda['li'])
    return '[CR]'.join(parti)


def film(ident, scheda, segna_fonte=False, in_elenco=False):
    """La voce di un film. Negli elenchi il titolo porta anche anno, fonte e «Nuovo»."""
    nome = scheda.get('t') or 'Senza titolo'
    etichetta = '%s (%s)' % (nome, scheda['a']) if scheda.get('a') else nome
    if catalogo.nuovo(scheda):
        etichetta = '[COLOR FFF6A21A]Nuovo[/COLOR]  ' + etichetta
    if segna_fonte or not catalogo.dentro_kodi(ident):
        etichetta += '  [COLOR FF9FB2BE]%s[/COLOR]' % catalogo.FONTI.get(catalogo.tipo(ident), '')
    voce = xbmcgui.ListItem(etichetta, offscreen=True)
    larga, piedi = immagini.carta(ident, scheda) or base.ICONA, immagini.locandina(ident, scheda)
    voce.setArt({'thumb': larga, 'icon': larga, 'poster': piedi or larga, 'fanart': immagini.sfondo(ident, scheda) or base.SFONDO})
    informazioni(voce, etichetta if in_elenco else nome, testo_film(ident, scheda), scheda)
    return voce


def canale(c):
    """La voce di un canale TV in diretta."""
    from resources.lib.fonti import tv
    programma = tv.adesso(c)
    voce = xbmcgui.ListItem(c['n'], offscreen=True)
    figura = programma.get('img') or c.get('f') or os.path.join(base.RADICE, 'resources', 'skins', 'Default', 'media', 'tv_%s.jpg' % c['g'])
    voce.setArt({'thumb': figura, 'icon': figura, 'poster': figura, 'fanart': programma.get('img') or base.SFONDO})
    informazioni(voce, c['n'], '[B]%s[/B][CR]%s' % (programma['t'], programma.get('d', '')) if programma.get('t') else c.get('d') or 'In diretta')
    return voce


def riga(ident, scheda, preferito=False, segna_fonte=False):
    """(indirizzo, voce, cartella) di un film, con il menu che si apre tenendo premuto."""
    from resources.lib import riproduci
    voce = film(ident, scheda, segna_fonte, True)
    voce.setProperty('IsPlayable', 'false' if riproduci.in_app(ident) else 'true')     # quelli che si aprono in un'app non li riproduce Kodi
    voce.addContextMenuItems([
        ('Togli dai preferiti' if preferito else 'Aggiungi ai preferiti', 'RunPlugin(%s)' % indirizzo(azione='scorda' if preferito else 'preferito', id=ident)),
        ('Apri fuori da Kodi', 'RunPlugin(%s)' % indirizzo(azione='apri', id=ident)),
        ('Togli dall\'elenco', 'RunPlugin(%s)' % indirizzo(azione='togli', id=ident))])
    return indirizzo(azione='guarda', id=ident), voce, False


def voce_menu(titolo, immagine, trama='', cartella=True, **parametri):
    """(indirizzo, voce, cartella) di una voce che apre una pagina o esegue un comando."""
    voce = xbmcgui.ListItem(titolo, offscreen=True)
    figura = icona(immagine)
    voce.setArt({'thumb': figura, 'icon': figura, 'poster': figura, 'fanart': base.SFONDO})
    informazioni(voce, titolo, trama)
    voce.setProperty('IsPlayable', 'false')
    return indirizzo(**parametri), voce, cartella

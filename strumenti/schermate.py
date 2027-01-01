"""Scrive le schermate del programma (i file XML che Kodi disegna)."""
import os

QUI = os.path.dirname(os.path.abspath(__file__))
DOVE = os.path.join(QUI, '..', 'programma', 'plugin.video.kodicinemaitalia', 'resources', 'skins', 'Default', '1080i')
FILE = 25          # quante file può mostrare la pagina iniziale: la prima è la TV. Lo stesso numero sta in schermo.py
PASSO = 352        # distanza tra una fila e l'altra
CIANO, AMBRA, BIANCO, GRIGIO, NOTTE = 'FF35D9E6', 'FFF6A21A', 'FFF3F7FA', 'FF9FB2BE', 'FF050B12'


def immagine(x, y, w, h, trama, altro='', aspetto='stretch'):
    return ('<control type="image"><left>%d</left><top>%d</top><width>%d</width><height>%d</height>%s<aspectratio>%s</aspectratio>%s</control>'
            % (x, y, w, h, altro, aspetto, trama if trama.startswith('<') else '<texture>%s</texture>' % trama))


def scritta(x, y, w, h, testo, font='font13', colore=BIANCO, altro='', allinea='left', righe=False, vert='center'):
    return ('<control type="label"><left>%d</left><top>%d</top><width>%d</width><height>%d</height><font>%s</font><textcolor>%s</textcolor>'
            '<shadowcolor>00000000</shadowcolor><align>%s</align><aligny>%s</aligny>%s%s<label>%s</label></control>'
            % (x, y, w, h, font, colore, allinea, vert, '<wrapmultiline>true</wrapmultiline>' if righe else '', altro, testo))


def testata(x, largo, base):
    """Fonte, titolo e dati del film. Il titolo poggia sulla riga dei dati anche quando occupa due righe."""
    una, due = '<visible>String.IsEmpty(Window.Property(due))</visible>', '<visible>!String.IsEmpty(Window.Property(due))</visible>'
    return (scritta(x, base - 116, largo, 34, '$INFO[Window.Property(fonte)]', 'font25_title', CIANO, una)
            + scritta(x, base - 186, largo, 34, '$INFO[Window.Property(fonte)]', 'font25_title', CIANO, due)
            + scritta(x - 2, base - 81, largo + 60, 72, '$INFO[Window.Property(titolo)]', 'font52_title', BIANCO, una)
            + scritta(x - 2, base - 151, largo, 144, '$INFO[Window.Property(titolo)]', 'font52_title', BIANCO, due, righe=True)
            + scritta(x, base, 1200, 40, '$INFO[Window.Property(dati)]', 'font27', AMBRA))


def contatori():
    """Quanti film e quanti canali TV ci sono: due targhe in alto a destra, prima dell'ora. Quella vuota non compare."""
    fuori = ''
    for chiave, simbolo, colore, largo in (('conto_film', 'i_film.png', AMBRA, 226), ('conto_tv', 'i_tv.png', CIANO, 238)):
        x = 1690 - largo
        fuori += '<control type="group"><visible>!String.IsEmpty(Window.Property(%s))</visible>' % chiave
        if chiave == 'conto_film':  # con i canali TV accanto, il contatore dei film si sposta a sinistra
            fuori += '<animation effect="slide" start="0,0" end="-254,0" time="0" condition="!String.IsEmpty(Window.Property(conto_tv))">Conditional</animation>'
        fuori += (immagine(x, 54, largo, 50, '<texture border="21">pillola_scura.png</texture>')
                  + immagine(x + 16, 63, 32, 32, '<texture colordiffuse="%s">%s</texture>' % (colore, simbolo))
                  + scritta(x + 58, 54, largo - 66, 50, '$INFO[Window.Property(%s)]' % chiave, 'font25_title', BIANCO) + '</control>')
    return fuori


def trama(x, y, largo, righe):
    """La trama arriva già accorciata al numero di righe giusto."""
    return ('<control type="textbox"><left>%d</left><top>%d</top><width>%d</width><height>%d</height><font>font12</font><textcolor>FFD5DFE5</textcolor>'
            '<shadowcolor>00000000</shadowcolor><label>$INFO[Window.Property(trama)]</label></control>' % (x, y, largo, righe * 34 + 2))


def scheda(w, h, nome, larga, alta, fuoco):
    """Una scheda di film: immagine con gli angoli tondi, targhe, titolo sotto."""
    m, sopra = (larga - w) // 2, 22
    zoom = ('<animation effect="zoom" start="100" end="106" center="%d,%d" time="170" tween="sine" easing="out">Focus</animation>'
            '<animation effect="zoom" start="106" end="100" center="%d,%d" time="140" tween="sine" easing="out">Unfocus</animation>'
            % (m + w // 2, sopra + h // 2, m + w // 2, sopra + h // 2)) if fuoco else ''
    corpo = '<control type="group">' + zoom
    if fuoco:
        corpo += immagine(m - 26, sopra - 26, w + 52, h + 52, nome + '_fuoco.png', '<visible>Control.HasFocus($PARAM[lista])</visible>')
    corpo += immagine(m, sopra, w, h, nome + '_vuota.png')
    corpo += immagine(m, sopra, w, h, '<texture background="true" diffuse="%s_forma.png">$INFO[ListItem.Art(thumb)]</texture>' % nome, '<fadetime>180</fadetime>', 'scale')
    corpo += ('<control type="group"><visible>!String.IsEmpty(ListItem.Property(nuovo))</visible>'
              + immagine(m + 10, sopra + 10, 84, 30, '<texture border="7">targa_nuovo.png</texture>')
              + scritta(m + 10, sopra + 10, 84, 30, 'NUOVO', 'font_flag', NOTTE, allinea='center') + '</control>')
    corpo += ('<control type="group"><visible>!String.IsEmpty(ListItem.Property(dove))</visible>'
              + immagine(m + w - 138, sopra + h - 40, 128, 30, '<texture border="7">targa.png</texture>')
              + scritta(m + w - 138, sopra + h - 40, 128, 30, '$INFO[ListItem.Property(dove)]', 'font_flag', BIANCO, allinea='center') + '</control>')
    corpo += '</control>'
    sotto = (m + 2, sopra + h + 14, w - 4, 36, '$INFO[ListItem.Label]')
    if fuoco:
        corpo += scritta(*sotto, font='font10', colore=BIANCO, altro='<scroll>true</scroll><visible>Control.HasFocus($PARAM[lista])</visible>')
        corpo += scritta(*sotto, font='font10', colore=GRIGIO, altro='<visible>!Control.HasFocus($PARAM[lista])</visible>')
    else:
        corpo += scritta(*sotto, font='font10', colore=GRIGIO)
    # I canali TV: velo, numero del telecomando e nome sopra l'immagine di ciò che va in onda.
    corpo += ('<control type="group"><visible>!String.IsEmpty(ListItem.Property(canale))</visible>' + immagine(m, sopra, w, h, nome + '_velo.png')
              + scritta(m + w - 130, sopra + 6, 114, 56, '$INFO[ListItem.Property(numero)]', 'font45_title', 'D9FFFFFF', allinea='right')
              + scritta(m + 18, sopra + h - 60, w - 30, 50, '$INFO[ListItem.Property(canale)]', 'font32_title' if w > 360 else 'font30_title', BIANCO) + '</control>')
    # Le tessere dei generi portano il nome dentro.
    corpo += scritta(m + 18, sopra + h - 58, w - 36, 46, '$INFO[ListItem.Property(genere)]', 'font30_title', BIANCO)
    corpo += scritta(m + 18, sopra + h - 98, w - 36, 88, '$INFO[ListItem.Property(genere2)]', 'font30_title', BIANCO, righe=True)
    # L'ultima scheda di una fila apre la pagina intera.
    corpo += ('<control type="group"><visible>!String.IsEmpty(ListItem.Property(tutti))</visible>'
              + scritta(m, sopra, w, h, '$INFO[ListItem.Property(tutti)]', 'font32_title', BIANCO, allinea='center', righe=True) + '</control>')
    return corpo


def carta(lista, w=400, h=225, nome='carta', larga=426, alta=310):
    dentro = lambda f: scheda(w, h, nome, larga, alta, f).replace('$PARAM[lista]', str(lista))
    return ('<itemlayout width="%d" height="%d">%s</itemlayout><focusedlayout width="%d" height="%d">%s</focusedlayout>'
            % (larga, alta, dentro(False), larga, alta, dentro(True)))


def fianco(sotto, destra):
    """La colonna dei comandi a sinistra: chiusa mostra i simboli, con il fuoco si apre."""
    voce = lambda f: ('<control type="group">'
                      + (immagine(26, 8, 72, 72, 'voce_fuoco.png', '<visible>Control.HasFocus(50)</visible>') if f else '')
                      + (immagine(6, 24, 6, 40, 'tacca.png', '<visible>!Control.HasFocus(50) + !String.IsEmpty(ListItem.Property(qui))</visible>') if f else
                         immagine(6, 24, 6, 40, 'tacca.png', '<visible>!String.IsEmpty(ListItem.Property(qui))</visible>'))
                      + (immagine(26, 8, 72, 72, '<texture colordiffuse="%s">$INFO[ListItem.Art(icon)]</texture>' % NOTTE, '<visible>Control.HasFocus(50)</visible>')
                         + immagine(26, 8, 72, 72, '<texture colordiffuse="CCFFFFFF">$INFO[ListItem.Art(icon)]</texture>', '<visible>!Control.HasFocus(50)</visible>') if f else
                         immagine(26, 8, 72, 72, '<texture colordiffuse="CCFFFFFF">$INFO[ListItem.Art(icon)]</texture>'))
                      + scritta(118, 8, 270, 72, '$INFO[ListItem.Label]', 'font30_title' if f else 'font13', BIANCO if f else 'FFC9D6DC', '<visible>Control.HasFocus(50)</visible>')
                      + '</control>')
    return ('<control type="group">'
            + '<control type="group"><visible>Control.HasFocus(50)</visible><animation effect="fade" start="0" end="100" time="180">Visible</animation>'
              '<animation effect="fade" start="100" end="0" time="160">Hidden</animation>'
            + immagine(0, 0, 1920, 1080, '<texture colordiffuse="8A050B12">bianco.png</texture>') + immagine(0, 0, 840, 1080, 'fianco.png') + '</control>'
            + '<control type="list" id="50"><left>0</left><top>228</top><width>420</width><height>630</height><onright>%s</onright><onback>%s</onback>'
              '<orientation>vertical</orientation><scrolltime>120</scrolltime><itemlayout width="420" height="90">%s</itemlayout>'
              '<focusedlayout width="420" height="90">%s</focusedlayout></control></control>' % (destra, sotto, voce(False), voce(True)))


def pagina(corpo, primo, extra=''):
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<window>\n<defaultcontrol always="false">%s</defaultcontrol>\n<backgroundcolor>%s</backgroundcolor>\n%s'
            '<coordinates><left>0</left><top>0</top></coordinates>\n<controls>\n%s\n</controls>\n</window>\n') % (primo, NOTTE, extra, corpo)


def scrivi(nome, testo):
    os.makedirs(DOVE, exist_ok=True)
    with open(os.path.join(DOVE, nome), 'w', encoding='utf-8') as f:
        f.write(testo)


ATTESA = ('<control type="group"><visible>!String.IsEmpty(Window.Property(attesa))</visible><animation effect="fade" start="100" end="0" time="250">Hidden</animation>'
          + immagine(900, 480, 120, 120, 'attesa.png', '<animation effect="rotate" start="0" end="-360" center="960,540" time="1100" loop="true" condition="true">Conditional</animation>')
          + scritta(560, 630, 800, 50, '$INFO[Window.Property(attesa)]', 'font13', GRIGIO, allinea='center') + '</control>')


def casa():
    riga = lambda k: 'String.IsEqual(Window.Property(riga),%d)' % k
    c = immagine(0, 0, 1920, 1080, 'fondo.jpg')
    c += immagine(576, 0, 1344, 756, '<texture background="true" diffuse="sfondo_forma.png">$INFO[Window.Property(sfondo)]</texture>', '<fadetime>420</fadetime>')
    # Di che film si parla.
    c += '<control type="group"><visible>String.IsEmpty(Window.Property(attesa))</visible><animation effect="fade" start="0" end="100" time="300">Visible</animation>'
    c += testata(134, 860, 340)
    c += trama(134, 390, 800, 4)
    c += scritta(134, 534, 900, 34, '$INFO[Window.Property(cast)]', 'font10', GRIGIO)
    c += '</control>'
    c += immagine(134, 62, 577, 33, 'marchio.png', '', 'keep')
    c += scritta(1560, 56, 310, 46, '$INFO[System.Time]', 'font32', 'B3FFFFFF', allinea='right')
    c += contatori()
    # Le file dei film: scorrono in verticale una alla volta.
    c += '<control type="group"><top>592</top><visible>String.IsEmpty(Window.Property(attesa))</visible>'
    for k in range(1, FILE):
        c += ('<animation effect="slide" start="0,0" end="0,%d" time="280" tween="cubic" easing="inout" condition="%s">Conditional</animation>' % (-PASSO * k, riga(k)))
    for k in range(FILE):
        lista = 1000 + k
        vede = riga(k) + (' | ' + riga(k - 1) if k else '')
        c += ('<control type="group"><top>%d</top><visible allowhiddenfocus="true">%s</visible><animation effect="fade" start="0" end="100" time="220">Visible</animation>'
              '<animation effect="fade" start="100" end="0" time="160">Hidden</animation>' % (PASSO * k, vede))
        c += scritta(134, 0, 1500, 44, '$INFO[Window.Property(fila%d)]' % k, 'font30_title', BIANCO, '<visible>%s</visible>' % riga(k))
        c += scritta(134, 0, 1500, 44, '$INFO[Window.Property(fila%d)]' % k, 'font30_title', '80FFFFFF', '<visible>!%s</visible>' % riga(k))
        c += ('<control type="list" id="%d"><left>121</left><top>38</top><width>1799</width><height>312</height><onfocus>SetProperty(riga,%d)</onfocus>'
              '<onleft>50</onleft><onright>noop</onright>%s%s<orientation>horizontal</orientation><scrolltime tween="cubic" easing="out">260</scrolltime><preloaditems>2</preloaditems>%s</control>'
              % (lista, k, '<onup>%d</onup>' % (lista - 1) if k else '<onup>noop</onup>',
                 '<ondown condition="!String.IsEmpty(Window.Property(fila%d))">%d</ondown><ondown>noop</ondown>' % (k + 1, lista + 1) if k < FILE - 1 else '<ondown>noop</ondown>', carta(lista)))
        c += '</control>'
    c += '</control>' + ATTESA + fianco('noop', '9000')
    # Punto d'appoggio: dal fianco si torna all'ultima fila guardata.
    c += '<control type="button" id="9000"><left>-20</left><top>-20</top><width>5</width><height>5</height><texturefocus/><texturenofocus/><label/></control>'
    scrivi('rascato-casa.xml', pagina(c, '1000'))


def griglia():
    c = immagine(0, 0, 1920, 1080, 'fondo.jpg')
    c += immagine(0, 0, 1920, 1080, '<texture background="true" diffuse="sfondo_forma_pieno.png" colordiffuse="59FFFFFF">$INFO[Window.Property(sfondo)]</texture>', '<fadetime>420</fadetime>')
    c += scritta(134, 48, 1200, 70, '$INFO[Window.Property(pagina)]', 'font45_title', BIANCO)
    c += scritta(1300, 56, 570, 46, '$INFO[Window.Property(quanti)]', 'font27', GRIGIO, allinea='right')
    pillola = lambda f: ('<control type="group">'
                         + immagine(0, 6, 190, 44, '<texture border="21">%s</texture>' % ('pillola_fuoco.png' if f else 'pillola.png'), '<visible>%s</visible>' % ('Control.HasFocus(60)' if f else 'String.IsEmpty(ListItem.Property(scelta))'))
                         + immagine(0, 6, 190, 44, '<texture border="21">pillola_scelta.png</texture>', '<visible>%s!String.IsEmpty(ListItem.Property(scelta))</visible>' % ('!Control.HasFocus(60) + ' if f else ''))
                         + (immagine(0, 6, 190, 44, '<texture border="21">pillola.png</texture>', '<visible>!Control.HasFocus(60) + String.IsEmpty(ListItem.Property(scelta))</visible>') if f else '')
                         + (scritta(8, 6, 174, 44, '$INFO[ListItem.Label]', 'font25_title', NOTTE, '<visible>Control.HasFocus(60)</visible>', 'center')
                            + scritta(8, 6, 174, 44, '$INFO[ListItem.Label]', 'font12', BIANCO, '<visible>!Control.HasFocus(60)</visible>', 'center') if f else
                            scritta(8, 6, 174, 44, '$INFO[ListItem.Label]', 'font12', BIANCO, '', 'center')) + '</control>')
    c += ('<control type="list" id="60"><left>134</left><top>132</top><width>1740</width><height>60</height><onup>noop</onup><ondown>500</ondown><onleft>50</onleft><onright>noop</onright>'
          '<orientation>horizontal</orientation><scrolltime>160</scrolltime><itemlayout width="206" height="60">%s</itemlayout><focusedlayout width="206" height="60">%s</focusedlayout></control>'
          % (pillola(False), pillola(True)))
    c += ('<control type="panel" id="500"><left>119</left><top>206</top><width>1762</width><height>874</height><onup>60</onup><ondown>noop</ondown><onleft>50</onleft><onright>noop</onright>'
          '<pagecontrol>61</pagecontrol><orientation>vertical</orientation><scrolltime tween="cubic" easing="out">240</scrolltime><preloaditems>1</preloaditems>%s</control>'
          % carta(500, 320, 180, 'mini', 350, 262))
    c += ('<control type="scrollbar" id="61"><left>1896</left><top>230</top><width>8</width><height>820</height><texturesliderbackground border="4">barra.png</texturesliderbackground>'
          '<texturesliderbar border="4">barra_fuoco.png</texturesliderbar><texturesliderbarfocus border="4">barra_fuoco.png</texturesliderbarfocus><orientation>vertical</orientation><showonepage>false</showonepage></control>')
    c += ('<control type="group"><visible>!String.IsEmpty(Window.Property(vuoto))</visible>'
          + immagine(888, 420, 144, 144, '<texture colordiffuse="5935D9E6">i_cerca.png</texture>')
          + scritta(460, 590, 1000, 120, '$INFO[Window.Property(vuoto)]', 'font32', GRIGIO, allinea='center', righe=True) + '</control>')
    c += ATTESA + fianco('noop', '500')
    scrivi('rascato-griglia.xml', pagina(c, '500'))


def film():
    c = immagine(0, 0, 1920, 1080, 'fondo.jpg')
    c += immagine(0, 0, 1920, 1080, '<texture background="true" diffuse="sfondo_forma_pieno.png" colordiffuse="B3FFFFFF">$INFO[Window.Property(sfondo)]</texture>', '<fadetime>420</fadetime>')
    # Locandina in piedi se c'è, altrimenti l'immagine larga.
    c += ('<control type="group"><visible>!String.IsEmpty(Window.Property(locandina))</visible>' + immagine(134, 150, 360, 480, 'locandina_vuota.png')
          + immagine(134, 150, 360, 480, '<texture background="true" diffuse="locandina_forma.png">$INFO[Window.Property(locandina)]</texture>', '<fadetime>250</fadetime>', 'scale') + '</control>')
    c += ('<control type="group"><visible>String.IsEmpty(Window.Property(locandina))</visible>' + immagine(134, 270, 400, 225, 'carta_vuota.png')
          + immagine(134, 270, 400, 225, '<texture background="true" diffuse="carta_forma.png">$INFO[Window.Property(figura)]</texture>', '<fadetime>250</fadetime>', 'scale') + '</control>')
    x = 580
    c += testata(x, 1200, 322)
    c += trama(x, 374, 1000, 5)
    c += scritta(x, 556, 1000, 34, '$INFO[Window.Property(regia)]', 'font10', GRIGIO)
    c += scritta(x, 592, 1000, 34, '$INFO[Window.Property(cast)]', 'font10', GRIGIO)
    c += ('<control type="grouplist" id="300"><left>%d</left><top>656</top><width>1330</width><height>76</height><itemgap>18</itemgap><orientation>horizontal</orientation>'
          '<onup>noop</onup><ondown>400</ondown><onleft>noop</onleft><onright>noop</onright>' % x)
    for ident, larga, testo, acceso, visibile in ((301, 330, '$INFO[Window.Property(guarda)]', 'tasto_ambra.png', ''),
                                                  (302, 370, '$INFO[Window.Property(preferito)]', 'tasto_ciano.png', ''),
                                                  (305, 170, 'Trama', 'tasto_ciano.png', '<visible>!String.IsEmpty(Window.Property(lunga))</visible>'),
                                                  (303, 330, '$INFO[Window.Property(copia)]', 'tasto_ciano.png', '<visible>!String.IsEmpty(Window.Property(copia))</visible>'),
                                                  (304, 200, 'Nascondi', 'tasto_ciano.png', '')):
        c += ('<control type="button" id="%d"><width>%d</width><height>72</height><font>font30_title</font><textcolor>%s</textcolor><focusedcolor>%s</focusedcolor><shadowcolor>00000000</shadowcolor>'
              '<align>center</align><aligny>center</aligny><texturefocus border="18">%s</texturefocus><texturenofocus border="18">tasto_vetro.png</texturenofocus>%s<label>%s</label></control>'
              % (ident, larga, BIANCO, NOTTE, acceso, visibile, testo))
    c += '</control>'
    c += scritta(x, 738, 1200, 36, '$INFO[Window.Property(nota)]', 'font10', GRIGIO)
    c += '<control type="group"><visible>!String.IsEmpty(Window.Property(simili))</visible>'
    c += scritta(134, 790, 1200, 44, 'Film simili', 'font30_title', BIANCO)
    c += ('<control type="list" id="400"><left>121</left><top>822</top><width>1800</width><height>262</height><onup>300</onup><ondown>noop</ondown><onleft>noop</onleft><onright>noop</onright>'
          '<orientation>horizontal</orientation><scrolltime tween="cubic" easing="out">240</scrolltime>%s</control></control>' % carta(400, 320, 180, 'mini', 346, 262))
    scrivi('rascato-film.xml', pagina(c, '301'))


if __name__ == '__main__':
    casa()
    griglia()
    film()
    print({n: os.path.getsize(os.path.join(DOVE, n)) // 1024 for n in sorted(os.listdir(DOVE))}, 'KB')

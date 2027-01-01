"""Disegna la grafica di Rascato TV & Cinema: blu notte, turchese e ambra, i colori del logo. Niente rosa."""
import glob
import math
import os
import random
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

QUI = os.path.dirname(os.path.abspath(__file__))
PROGRAMMA = os.path.join(QUI, '..', 'programma', 'plugin.video.kodicinemaitalia')
SCHERMO = os.path.join(PROGRAMMA, 'resources', 'skins', 'Default', 'media')
ELENCO = os.path.join(PROGRAMMA, 'resources', 'media')
CARATTERE = '/usr/share/fonts/truetype/google-fonts/ofl/montserrat/Montserrat[wght].ttf'
NOTTE, PETROLIO, LAMINA = (5, 11, 18), (11, 32, 45), (20, 54, 70)
CIANO, AMBRA, BIANCO = (53, 217, 230), (246, 162, 26), (243, 247, 250)


def carattere(misura, peso=800):
    f = ImageFont.truetype(CARATTERE, misura)
    f.set_variation_by_axes([peso])
    return f


def alone(misura, centro, raggio, colore, forza):
    """Una luce sfumata, disegnata in piccolo e ingrandita."""
    w, h = misura[0] // 8, misura[1] // 8
    luce = Image.new('L', (w, h), 0)
    px, cx, cy, r = luce.load(), centro[0] / 8, centro[1] / 8, raggio / 8
    for y in range(h):
        for x in range(w):
            d = math.hypot(x - cx, (y - cy) * 1.25) / r
            if d < 1:
                px[x, y] = int(255 * forza * (1 - d) ** 2)
    return Image.merge('RGBA', [Image.new('L', misura, c) for c in colore] + [luce.resize(misura, Image.BICUBIC).filter(ImageFilter.GaussianBlur(8))])


def grana(im, forza=3):
    """Un velo di rumore: evita le strisce nelle sfumature scure sul televisore."""
    random.seed(7)
    rumore = Image.effect_noise(im.size, forza * 2).convert('L')
    rgb = im.convert('RGB')
    piu = Image.merge('RGB', [rumore.point(lambda v: max(0, v - 128))] * 3)
    meno = Image.merge('RGB', [rumore.point(lambda v: max(0, 128 - v))] * 3)
    return ImageChops.subtract(ImageChops.add(rgb, piu), meno)


def tondo(misura, raggio, riempi, bordo=None, spessore=0, scala=4):
    w, h = misura
    m = Image.new('L', (w * scala, h * scala), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w * scala - 1, h * scala - 1), raggio * scala, fill=255)
    m = m.resize(misura, Image.LANCZOS)
    im = Image.new('RGBA', misura, riempi[:3] + (0,))
    im.putalpha(m.point(lambda v: v * (riempi[3] if len(riempi) > 3 else 255) // 255))
    if bordo:
        dentro = Image.new('L', (w * scala, h * scala), 0)
        s = spessore * scala
        ImageDraw.Draw(dentro).rounded_rectangle((s, s, w * scala - 1 - s, h * scala - 1 - s), max(1, (raggio - spessore)) * scala, fill=255)
        anello = ImageChops.subtract(m, dentro.resize(misura, Image.LANCZOS))
        strato = Image.new('RGBA', misura, bordo[:3] + (0,))
        strato.putalpha(anello.point(lambda v: v * (bordo[3] if len(bordo) > 3 else 255) // 255))
        im = Image.alpha_composite(im, strato)
    return im


def salva(im, nome, cartella=SCHERMO):
    os.makedirs(cartella, exist_ok=True)
    im.save(os.path.join(cartella, nome), optimize=True)


def sfumatura(misura, su, giu):
    colonna = Image.new('RGB', (1, misura[1]))
    for y in range(misura[1]):
        t = y / max(1, misura[1] - 1)
        colonna.putpixel((0, y), tuple(round(a + (b - a) * t) for a, b in zip(su, giu)))
    return colonna.resize(misura)


# --- fondi e veli ----------------------------------------------------------

def fondi():
    piano = Image.new('RGBA', (1920, 1080), NOTTE + (255,))
    for a in (alone((1920, 1080), (120, 1080), 1100, (16, 92, 110), .55), alone((1920, 1080), (1900, 980), 900, (92, 58, 12), .42)):
        piano = Image.alpha_composite(piano, a)
    grana(piano, 2).save(os.path.join(SCHERMO, 'fondo.jpg'), quality=84)
    # Lo sfondo dell'elenco classico: lo stesso buio, con un fascio di luce da proiettore.
    raggio = Image.new('L', (480, 270), 0)
    px = raggio.load()
    for y in range(270):
        for x in range(480):
            dx, dy = 474 - x, y - 19
            lontano = math.hypot(dx, dy)
            if dx <= 0:
                continue
            fuori = abs(math.degrees(math.atan2(dy, dx)) - 24) / 15
            if fuori < 1:
                px[x, y] = int(120 * (1 - fuori) ** 1.4 * max(0, 1 - lontano / 560) ** 1.1)
    raggio = raggio.resize((1920, 1080), Image.BICUBIC).filter(ImageFilter.GaussianBlur(14))
    luce = Image.new('RGBA', (1920, 1080), (40, 150, 170, 0))
    luce.putalpha(raggio)
    schermo = Image.alpha_composite(piano, luce)
    schermo = Image.alpha_composite(schermo, alone((1920, 1080), (1895, 75), 260, AMBRA, .75))
    grana(schermo, 2).save(os.path.join(PROGRAMMA, 'fanart.jpg'), quality=82)


def forma(w, h, sinistra, basso, nome, destra=0, alto=0, forza=1.0):
    """La sagoma che fa svanire i bordi dell'immagine del film dentro la pagina."""
    p = 4
    m = Image.new('L', (w // p, h // p), 0)
    px = m.load()
    liscio = lambda t: t * t * (3 - 2 * t)
    for y in range(h // p):
        for x in range(w // p):
            X, Y = x * p / w, y * p / h
            a = liscio(max(0, 1 - X / sinistra)) if sinistra else 0
            b = liscio(max(0, (Y - (1 - basso)) / basso)) if basso else 0
            c = liscio(max(0, (X - (1 - destra)) / destra)) if destra else 0
            d = .5 * liscio(max(0, 1 - Y / alto)) if alto else 0
            px[x, y] = int(255 * forza * (1 - a) * (1 - b) * (1 - c) * (1 - d))
    im = Image.new('RGBA', (w, h), (255, 255, 255, 0))
    im.putalpha(m.resize((w, h), Image.BICUBIC))
    salva(im, nome)


# --- schede dei film -------------------------------------------------------

def schede():
    for nome, w, h, r in (('carta', 400, 225, 14), ('mini', 320, 180, 12), ('locandina', 360, 480, 18)):
        salva(tondo((w, h), r, (255, 255, 255, 255)), nome + '_forma.png')
        vuota = sfumatura((w, h), LAMINA, PETROLIO).convert('RGBA')
        vuota = Image.alpha_composite(vuota, alone((w, h), (w // 2, h // 2), int(h * .9), (30, 110, 128), .5))
        glifo = Image.open(os.path.join(QUI, 'glifi', 'film.png')).convert('RGBA')
        lato = int(h * .26)
        glifo.thumbnail((lato, lato), Image.LANCZOS)
        glifo.putalpha(glifo.getchannel('A').point(lambda v: v * 60 // 255))
        vuota.alpha_composite(glifo, ((w - glifo.width) // 2, (h - glifo.height) // 2))
        vuota.putalpha(tondo((w, h), r, (255, 255, 255, 255)).getchannel('A'))
        salva(vuota, nome + '_vuota.png')
        if nome != 'locandina':  # il velo scuro che rende leggibile il nome del canale sopra l'immagine
            velo = Image.new('L', (1, h))
            for y in range(h):
                t = max(0, (y / h - .38) / .62)
                velo.putpixel((0, y), int(232 * t * t * (3 - 2 * t)) + int(70 * max(0, 1 - y / (h * .4))))
            angolo = Image.new('L', (w, h))  # più scuro nell'angolo del numero, anche su un'immagine chiara
            px = angolo.load()
            for y in range(h):
                for x in range(w):
                    lontano = (((w - x) / (w * .42)) ** 2 + (y / (h * .5)) ** 2) ** .5
                    if lontano < 1:
                        t = 1 - lontano
                        px[x, y] = int(200 * t * t * (3 - 2 * t))
            buio = Image.new('RGBA', (w, h), (3, 8, 14, 0))
            buio.putalpha(ImageChops.multiply(ImageChops.lighter(velo.resize((w, h)), angolo), tondo((w, h), r, (255, 255, 255, 255)).getchannel('A')))
            salva(buio, nome + '_velo.png')
        if nome == 'locandina':
            continue  # non prende mai il fuoco
        # Cornice accesa: turchese in alto a sinistra, ambra in basso a destra, con un alone attorno.
        m, s = 26, 4
        W, H = w + 2 * m, h + 2 * m
        colori = Image.new('RGB', (W, H))
        px = colori.load()
        for y in range(H):
            for x in range(W):
                t = min(1, max(0, (x / W + y / H) / 2 * 1.5 - .25))
                px[x, y] = tuple(round(a + (b - a) * t) for a, b in zip(CIANO, AMBRA))
        pieno = Image.new('L', (W, H), 0)
        pieno.paste(tondo((w + 2 * s, h + 2 * s), r + s, (255, 255, 255, 255)).getchannel('A'), (m - s, m - s))
        buco = Image.new('L', (W, H), 0)
        buco.paste(tondo((w, h), r, (255, 255, 255, 255)).getchannel('A'), (m, m))
        anello = ImageChops.subtract(pieno, buco)
        bagliore = ImageChops.subtract(pieno.filter(ImageFilter.GaussianBlur(11)).point(lambda v: int(v * .62)), buco)
        cornice = colori.convert('RGBA')
        cornice.putalpha(ImageChops.lighter(anello, bagliore))
        salva(cornice, nome + '_fuoco.png')


def tasti():
    salva(tondo((96, 64), 18, AMBRA + (255,)), 'tasto_ambra.png')
    salva(tondo((96, 64), 18, (255, 255, 255, 26), (255, 255, 255, 46), 2), 'tasto_vetro.png')
    salva(tondo((96, 64), 18, CIANO + (255,)), 'tasto_ciano.png')
    salva(tondo((80, 44), 21, (255, 255, 255, 22), (255, 255, 255, 40), 2), 'pillola.png')
    salva(tondo((80, 44), 21, (5, 11, 18, 168), (255, 255, 255, 46), 2), 'pillola_scura.png')
    salva(tondo((80, 44), 21, CIANO + (255,)), 'pillola_fuoco.png')
    salva(tondo((80, 44), 21, (53, 217, 230, 46), CIANO + (255,), 2), 'pillola_scelta.png')
    salva(tondo((48, 30), 7, (5, 11, 18, 214)), 'targa.png')
    salva(tondo((48, 30), 7, AMBRA + (255,)), 'targa_nuovo.png')
    salva(tondo((72, 72), 20, (53, 217, 230, 255)), 'voce_fuoco.png')
    salva(tondo((6, 40), 3, AMBRA + (255,)), 'tacca.png')
    banda = Image.new('L', (560, 4), 0)
    for x in range(560):
        t = max(0, (x - 330) / 230)
        banda.paste(int(250 * (1 - t * t * (3 - 2 * t))), (x, 0, x + 1, 4))
    fianco = Image.new('RGBA', (560, 4), (5, 14, 22, 0))
    fianco.putalpha(banda)
    salva(fianco, 'fianco.png')
    salva(Image.new('RGBA', (8, 8), (255, 255, 255, 255)), 'bianco.png')
    # Barra di scorrimento e cerchio di attesa.
    salva(tondo((8, 60), 4, (255, 255, 255, 40)), 'barra.png')
    salva(tondo((8, 60), 4, CIANO + (255,)), 'barra_fuoco.png')
    giro = Image.new('RGBA', (480, 480), (0, 0, 0, 0))
    d = ImageDraw.Draw(giro)
    for i in range(270):
        t = i / 270
        d.arc((40, 40, 440, 440), i, i + 2, fill=tuple(round(a + (b - a) * t) for a, b in zip(PETROLIO, CIANO)) + (int(255 * t),), width=44)
    salva(giro.resize((120, 120), Image.LANCZOS), 'attesa.png')


# --- simboli ---------------------------------------------------------------

def _tela():
    im = Image.new('RGBA', (960, 960), (255, 255, 255, 0))
    return im, ImageDraw.Draw(im)


def simboli():
    """I simboli che mancano, disegnati a mano."""
    b, fuori = (255, 255, 255, 255), {}
    im, d = _tela()
    d.polygon([(480, 90), (900, 480), (790, 480), (790, 860), (580, 860), (580, 600), (380, 600), (380, 860), (170, 860), (170, 480), (60, 480)], fill=b)
    fuori['casa'] = im
    im, d = _tela()  # generi: quattro tessere
    for x, y in ((120, 120), (520, 120), (120, 520), (520, 520)):
        d.rounded_rectangle((x, y, x + 320, y + 320), 60, fill=b)
    fuori['generi'] = im
    im, d = _tela()  # televisore
    d.rounded_rectangle((70, 150, 890, 700), 80, fill=b)
    d.rounded_rectangle((150, 230, 810, 620), 30, fill=(255, 255, 255, 0))
    d.rounded_rectangle((270, 770, 690, 850), 40, fill=b)
    fuori['tv'] = im
    im, d = _tela()  # commedia: il cartoccio dei popcorn
    for x, y, r in ((300, 300, 105), (440, 230, 120), (590, 240, 115), (690, 320, 95), (370, 330, 100), (540, 330, 110)):
        d.ellipse((x - r, y - r, x + r, y + r), fill=b)
    d.polygon([(200, 420), (760, 420), (680, 880), (280, 880)], fill=b)
    for x0, x1 in ((330, 365), (595, 560)):
        d.polygon([(x0, 440), (x0 + 60 if x0 < 480 else x0 - 60, 440), (x1 + 45 if x0 < 480 else x1 - 45, 860), (x1, 860)], fill=(255, 255, 255, 0))
    fuori['commedia'] = im
    im, d = _tela()  # drammatico: il sipario
    d.rounded_rectangle((90, 110, 870, 210), 20, fill=b)
    for s in (1, -1):
        X = lambda x: 480 + s * x
        d.polygon([(X(390), 230), (X(60), 230), (X(80), 420), (X(170), 580), (X(290), 660), (X(250), 860), (X(390), 860)], fill=b)
    fuori['drammatico'] = im
    im, d = _tela()  # horror: il pipistrello
    d.polygon([(480, 330), (520, 240), (560, 340), (640, 420), (900, 260), (930, 560), (800, 520), (740, 640), (640, 590), (560, 720), (480, 820),
               (400, 720), (320, 590), (220, 640), (160, 520), (30, 560), (60, 260), (320, 420), (400, 340), (440, 240)], fill=b)
    fuori['horror'] = im
    im, d = _tela()  # western: il cactus
    d.rounded_rectangle((400, 110, 560, 860), 80, fill=b)
    d.rounded_rectangle((160, 330, 280, 600), 60, fill=b)
    d.rounded_rectangle((160, 500, 470, 620), 60, fill=b)
    d.rounded_rectangle((680, 230, 800, 520), 60, fill=b)
    d.rounded_rectangle((490, 420, 800, 540), 60, fill=b)
    d.rounded_rectangle((250, 830, 710, 880), 25, fill=b)
    fuori['western'] = im
    for nome, im in fuori.items():
        im = im.resize((240, 240), Image.LANCZOS)
        im = im.crop(im.getbbox())
        im.save(os.path.join(QUI, 'glifi', nome + '.png'))


def icone():
    glifi = {os.path.basename(p)[:-4]: Image.open(p).convert('RGBA') for p in glob.glob(os.path.join(QUI, 'glifi', '*.png'))}

    def centrato(glifo, lato, tela, colore=BIANCO):
        g = glifo.copy()
        k = min(lato / g.width, lato / g.height)
        g = g.resize((max(1, round(g.width * k)), max(1, round(g.height * k))), Image.LANCZOS)
        pieno = Image.new('RGBA', g.size, colore + (0,))
        pieno.putalpha(g.getchannel('A'))
        tela.alpha_composite(pieno, ((tela.width - g.width) // 2, (tela.height - g.height) // 2))
        return tela

    for nome in ('cerca', 'casa', 'generi', 'preferiti', 'visti', 'impostazioni', 'film', 'tv'):
        salva(centrato(glifi[nome], 60, Image.new('RGBA', (72, 72), (255, 255, 255, 0)), (255, 255, 255)), 'i_%s.png' % nome)
    usati = ['film', 'tv', 'cerca', 'novita', 'visti', 'preferiti', 'portali', 'tutti', 'impostazioni', 'avanti', 'info', 'app_si', 'app_no'] + [n for n in TESSERE if n != 'tutti']
    for vecchia in glob.glob(os.path.join(ELENCO, '*.png')):
        if os.path.basename(vecchia)[:-4] not in usati:
            os.unlink(vecchia)
    for nome in usati:
        glifo = glifi[nome]
        tela = sfumatura((256, 256), (24, 66, 84), (9, 26, 38)).convert('RGBA')
        tela = Image.alpha_composite(tela, alone((256, 256), (200, 230), 210, (150, 92, 10), .5))
        tela = Image.alpha_composite(tela, alone((256, 256), (40, 20), 200, (36, 150, 170), .55))
        centrato(glifo, 118, tela)
        tela.putalpha(tondo((256, 256), 30, (255, 255, 255, 255)).getchannel('A'))
        tela = Image.alpha_composite(tela, tondo((256, 256), 30, (0, 0, 0, 0), CIANO + (90,), 3))
        salva(tela, nome + '.png', ELENCO)


# --- le tessere dei generi --------------------------------------------------

TESSERE = {  # genere: (colore in alto a sinistra, colore in basso a destra)
    'azione': ((214, 104, 22), (74, 24, 8)), 'commedia': ((226, 158, 30), (92, 50, 6)), 'drammatico': ((46, 92, 138), (10, 24, 46)),
    'fantascienza': ((28, 150, 176), (6, 34, 58)), 'thriller': ((58, 84, 104), (12, 20, 30)), 'horror': ((122, 26, 8), (24, 7, 4)),
    'western': ((190, 116, 50), (62, 30, 10)), 'storico': ((126, 116, 58), (36, 32, 12)), 'romantico': ((168, 60, 14), (50, 14, 6)),
    'famiglia': ((58, 148, 84), (8, 46, 34)), 'anime': ((38, 122, 190), (12, 26, 74)), 'natale': ((24, 116, 78), (8, 36, 26)),
    'documentario': ((34, 132, 132), (6, 40, 44)), 'classici': ((120, 124, 128), (28, 30, 34)), 'muto': ((104, 92, 72), (26, 22, 16)),
    'tutti': ((40, 176, 190), (112, 66, 10)),
}


def tessere():
    """Una tessera per genere: colore pieno, luce da un angolo e il simbolo grande che esce dal bordo."""
    w, h = 640, 360
    for nome, (su, giu) in TESSERE.items():
        im = Image.new('RGB', (w // 4, h // 4))
        px = im.load()
        for y in range(h // 4):
            for x in range(w // 4):
                t = min(1, max(0, (x / (w / 4) * .62 + y / (h / 4) * .38)))
                t = t * t * (3 - 2 * t)
                px[x, y] = tuple(round(a + (b - a) * t) for a, b in zip(su, giu))
        im = im.resize((w, h), Image.BICUBIC).convert('RGBA')
        luce = (255, 186, 96) if su[0] > su[2] else (255, 255, 255)  # sui colori caldi il bianco darebbe rosa
        im = Image.alpha_composite(im, alone((w, h), (70, 0), 420, luce, .22))
        glifo = Image.open(os.path.join(QUI, 'glifi', nome + '.png')).convert('RGBA')
        k = 300 / max(glifo.size)
        glifo = glifo.resize((round(glifo.width * k), round(glifo.height * k)), Image.LANCZOS).rotate(-9, Image.BICUBIC, expand=True)
        ombra = Image.new('RGBA', im.size, (0, 0, 0, 0))
        nero = Image.new('RGBA', glifo.size, (0, 0, 0, 0))
        nero.putalpha(glifo.getchannel('A').point(lambda v: v * 70 // 255))
        dove = (w - glifo.width + 22, (h - glifo.height) // 2 - 14)
        ombra.alpha_composite(nero, (dove[0] - 6, dove[1] + 12))
        im = Image.alpha_composite(im, ombra.filter(ImageFilter.GaussianBlur(12)))
        chiaro = Image.new('RGBA', glifo.size, (255, 255, 255, 0))
        chiaro.putalpha(glifo.getchannel('A').point(lambda v: v * 74 // 255))
        im.alpha_composite(chiaro, dove)
        # In basso a sinistra va il nome: un velo scuro lo rende leggibile.
        im = Image.alpha_composite(im, alone((w, h), (90, h + 40), 470, (0, 0, 0), .62))
        grana(im, 2).save(os.path.join(SCHERMO, 'genere_%s.jpg' % nome), quality=88)


CANALI = {  # gruppo: (colore in alto a sinistra, colore in basso a destra)
    'rai': ((38, 92, 190), (8, 18, 62)), 'mediaset': ((206, 118, 20), (64, 26, 8)), 'discovery': ((22, 142, 118), (6, 40, 46)), 'la7': ((104, 120, 138), (20, 26, 36)),
    'altre': ((28, 146, 168), (6, 32, 52)), 'campania': ((26, 128, 196), (116, 74, 12)), 'locali': ((112, 120, 62), (26, 30, 16)),
    'ucraina': ((18, 82, 190), (150, 112, 10)), 'russo': ((104, 110, 148), (26, 26, 50)), 'mondo': ((44, 132, 92), (10, 36, 44)), 'pluto': ((182, 148, 22), (36, 28, 10)),
    'netflix': ((150, 20, 26), (18, 8, 10)), 'prime': ((16, 110, 190), (6, 22, 44)), 'disney': ((34, 62, 168), (8, 12, 48)), 'infinityplus': ((176, 132, 44), (52, 34, 10)),
}


def canali():
    """Lo sfondo delle tessere TV, uno per gruppo: Kodi ci scrive sopra numero e nome."""
    w, h = 480, 270
    for nome, (su, giu) in CANALI.items():
        im = Image.new('RGB', (w // 4, h // 4))
        px = im.load()
        for y in range(h // 4):
            for x in range(w // 4):
                t = min(1, max(0, x / (w / 4) * .55 + y / (h / 4) * .45))
                t = t * t * (3 - 2 * t)
                px[x, y] = tuple(round(a + (b - a) * t) for a, b in zip(su, giu))
        im = im.resize((w, h), Image.BICUBIC).convert('RGBA')
        luce = (255, 186, 96) if su[0] > su[2] else (255, 255, 255)
        im = Image.alpha_composite(im, alone((w, h), (40, 0), 330, luce, .2))
        grana(im, 2).save(os.path.join(SCHERMO, 'tv_%s.jpg' % nome), quality=88)


def marchio():
    """«RASCATO TV & CINEMA» su una riga sola, con gli stessi colori del logo."""
    s, h = 3, 46
    f = carattere(h * s, 800)
    parti = (('RASCATO', BIANCO), ('TV & CINEMA', CIANO))
    larghi = [f.getbbox(t)[2] for t, _ in parti]
    im = Image.new('RGBA', (sum(larghi) + 22 * s, int(h * 1.35) * s), (255, 255, 255, 0))
    d, x = ImageDraw.Draw(im), 0
    for (t, c), w in zip(parti, larghi):
        d.text((x, 0), t, font=f, fill=c + (255,))
        x += w + 22 * s
    im = im.crop(im.getbbox())
    im = im.resize((im.width // s, im.height // s), Image.LANCZOS)
    salva(im, 'marchio.png')
    print('marchio', im.size)


if __name__ == '__main__':
    os.makedirs(SCHERMO, exist_ok=True)
    os.makedirs(ELENCO, exist_ok=True)
    simboli()
    fondi()
    forma(1344, 756, .62, .5, 'sfondo_forma.png', alto=.28)
    forma(1920, 1080, 1.22, .62, 'sfondo_forma_pieno.png', alto=.2, forza=.86)
    schede()
    tasti()
    icone()
    tessere()
    canali()
    marchio()
    peso = sum(os.path.getsize(p) for p in glob.glob(SCHERMO + '/*')) // 1024
    print('grafica dello schermo: %d KB' % peso, file=sys.stderr)

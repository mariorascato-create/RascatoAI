"""Il catalogo unico: l'elenco preparato di notte, i film trovati qui, preferiti, visti, ricerca e file della prima pagina."""
import itertools
import os
import random
import re
import time

from resources.lib import base, elenco, generi, titoli

INIZIALE = os.path.join(base.RADICE, 'resources', 'dati', 'film.json')
TROVATI = base.percorso('catalogo.json')    # lo scrive solo il servizio: Pluto TV e, se GitHub si ferma, RaiPlay e LA7
TOLTI = base.percorso('tolti.json')
PREFERITI = base.percorso('preferiti.json')
VISTI = base.percorso('visti.json')
PROTETTI = base.percorso('protetti.json')  # che cosa ha risposto Mediaset a questo dispositivo
VISTI_MASSIMI = 60
NUOVO_PER = 7 * 86400

FONTI = {'rai': 'RaiPlay', 'la7': 'LA7', 'mds': 'Mediaset Infinity', 'arte': 'ARTE', 'yt': 'YouTube', 'ia': 'Internet Archive', 'pluto': 'Pluto TV', 'rak': 'Rakuten TV', 'wedo': 'wedotv',
         'lib': 'Film liberi', 'nfx': 'Netflix', 'prv': 'Prime Video', 'dsn': 'Disney+', 'ifp': 'Infinity+'}
# A parità di film si parte dalla fonte più affidabile.
_PRECEDENZA = {codice: posto for posto, codice in enumerate(FONTI)}
ABBONAMENTI = {'nfx': 'netflix', 'prv': 'prime', 'dsn': 'disney', 'ifp': 'infinityplus'}     # fonte: la sua piattaforma, che si accende e si spegne in Impostazioni
FUORI = ('rak',) + tuple(ABBONAMENTI)     # si aprono nella loro app; YouTube solo se chi guarda lo chiede, Mediaset se il film è protetto
MINORI = ('yt', 'pluto', 'rak', 'wedo')     # negli elenchi vengono dopo i film delle reti
_SPEGNIBILI = {'pluto': 'pluto', 'rak': 'rakuten', 'wedo': 'wedotv', 'mds': 'piattaforma_infinity'}     # fonte: la sua opzione
_SPEGNIBILI.update((sigla, 'piattaforma_' + codice) for sigla, codice in ABBONAMENTI.items())
_dati = {}


def tipo(ident):
    return ident.split(':', 1)[0]


class Raccolta(dict):
    """I film del programma. In «fuori» stanno quelli in abbonamento: si trovano se li si chiede, ma non entrano negli elenchi dei film gratuiti."""
    def __init__(self, *voci):
        super().__init__(*voci)
        self.fuori = {}

    def __missing__(self, ident):
        return self.fuori[ident]

    def __contains__(self, ident):
        return super().__contains__(ident) or ident in self.fuori

    def get(self, ident, altrimenti=None):
        return super().get(ident) or self.fuori.get(ident, altrimenti)

    def pop(self, ident, altrimenti=None):
        self.fuori.pop(ident, None)
        return super().pop(ident, altrimenti)

    def aggiungi(self, voci):
        for ident, scheda in voci:
            if ident not in self:
                (self.fuori if tipo(ident) in ABBONAMENTI else self)[ident] = scheda


def _tutte(film):
    """Anche i film in abbonamento, se questa pagina li ha presi."""
    return itertools.chain(film.items(), getattr(film, 'fuori', {}).items())


def spenta(ident):
    """Vero se chi guarda ha spento la fonte di questo film."""
    opzione = _SPEGNIBILI.get(tipo(ident))
    return bool(opzione) and not base.opzione(opzione)


def nome_fonte(ident, scheda):
    nome = FONTI.get(tipo(ident), 'Altra fonte')
    canale = canali().get(scheda.get('f') or '') if tipo(ident) == 'yt' else ''
    return '%s · %s' % (nome, canale) if canale else nome


# --- lettura --------------------------------------------------------------

def _base():
    """L'elenco più fresco tra quello scaricato e quello dentro il programma."""
    if 'elenco' not in _dati:
        interno, scaricato = None, None
        if os.path.exists(elenco.FILE):
            scaricato = base.leggi(elenco.FILE, None)
        if not isinstance(scaricato, dict) or not scaricato.get('film') or scaricato.get('formato') != elenco.FORMATO:  # o è quello della versione prima
            interno = base.leggi(INIZIALE, {})
        elif (scaricato.get('creato') or 0) < _creato_interno():
            interno = base.leggi(INIZIALE, {})
        _dati['elenco'] = interno or scaricato or {}
    return _dati['elenco']


def _creato_interno():
    """La data dell'elenco dentro il programma, senza leggerlo tutto."""
    try:
        with open(INIZIALE, encoding='utf-8') as f:
            m = re.search(r'"creato":(\d+)', f.read(200))
        return int(m.group(1)) if m else 0
    except OSError:
        return 0


def canali():
    return _base().get('canali') or {}


def canali_tv():
    """Quanti canali TV ci sono in elenco."""
    from resources.lib.fonti import tv
    return len(tv.canali())


def quanti(film):
    """Quanti film sono davvero: gli episodi dei cartoni e i cortometraggi non contano."""
    return sum(not {'anime', 'corto'} & set(s.get('g') or ()) for s in film.values())


def dimentica():
    """Fa rileggere l'elenco: serve dopo uno scaricamento."""
    _dati.clear()


def dal_anno():
    """L'anno da cui chi guarda vuole vedere i film; 0 se li vuole tutti."""
    return (0, 1980, 1990, 2000, 2010, 2020)[min(max(base.scelta('film_dal'), 0), 5)]


def carica(con_tolti=False, ogni_epoca=False):
    """{identificativo: scheda} di tutti i film da mostrare. ogni_epoca: anche quelli più vecchi di quanto chiesto nelle opzioni."""
    film = {i: s for i, s in (_base().get('film') or {}).items() if tipo(i) in FONTI}  # le fonti che questa versione non conosce restano fuori
    trovati = base.leggi(TROVATI, {})
    for ident, scheda in (trovati.get('film') or {}).items():
        if ident not in film and tipo(ident) in FONTI:
            film[ident] = scheda
    if con_tolti:
        return film
    tolti, adesso = base.leggi(TOLTI, {}), time.time()
    spente, niente_erotici = {c for c, nome in _SPEGNIBILI.items() if not base.opzione(nome)}, base.opzione('nascondi_adulti')
    dal = 0 if ogni_epoca else dal_anno()
    return Raccolta((i, s) for i, s in film.items() if i not in tolti and not (s.get('fin') and s['fin'] < adesso) and tipo(i) not in spente and not (niente_erotici and s.get('x'))
                    and (not dal or (s.get('a') or 0) >= dal or 'anime' in (s.get('g') or ())))


def _della_piattaforma(codice):
    """I film di una piattaforma, dal più visto. Si rilegge solo se il file è cambiato."""
    file = elenco.file_piattaforma(codice)
    quando = os.path.getmtime(file) if os.path.exists(file) else 0
    if _dati.get(codice, (None,))[0] != quando:
        _dati[codice] = (quando, base.leggi(file, {}).get('film') or {} if quando else {})
    return _dati[codice][1]


def abbonamenti():
    """I film delle piattaforme accese in Impostazioni: si vedono nelle loro app, con l'abbonamento di chi guarda."""
    film, tolti = {}, base.leggi(TOLTI, {})
    for codice in ABBONAMENTI.values():
        if base.opzione('piattaforma_' + codice):
            film.update((i, s) for i, s in _della_piattaforma(codice).items() if i not in tolti)
    return film


def quanti_in_abbonamento():
    """Quanti film hanno le piattaforme in abbonamento accese."""
    note = base.leggi(elenco.ABBONAMENTI, {})
    return sum((note.get(c) or {}).get('film') or 0 for c in ABBONAMENTI.values() if base.opzione('piattaforma_' + c))


def file_abbonamenti(film):
    """([(fonte accesa, quanti film ha)], i film più visti di ognuna, alternati) per la prima pagina."""
    note, tolti = base.leggi(elenco.ABBONAMENTI, {}), base.leggi(TOLTI, {})
    accese = [(s, (note.get(c) or {}).get('film') or 0) for s, c in ABBONAMENTI.items() if base.opzione('piattaforma_' + c)]
    primi = [[v for v in (note.get(ABBONAMENTI[s]) or {}).get('primi') or [] if v[0] not in tolti] for s, _ in accese]
    if base.opzione('piattaforma_infinity'):
        accese.append(('mds', sum(1 for i in film if tipo(i) == 'mds')))
    return accese, [tuple(v) for gruppo in itertools.zip_longest(*primi) for v in gruppo if v]


# --- elenchi --------------------------------------------------------------

def _stesso_anno(uno, altro):
    a, b = uno.get('a') or 0, altro.get('a') or 0
    return not a or not b or abs(a - b) <= 1


def senza_doppioni(voci):
    """Lo stesso film su più fonti compare una volta sola, dalla fonte migliore."""
    posti, fuori = {}, []
    for ident, scheda in voci:
        chiave = titoli.senza_accenti(scheda.get('t'))
        for posto in posti.get(chiave, ()):
            if _stesso_anno(fuori[posto][1], scheda) and 'anime' not in (scheda.get('g') or ()):
                if _PRECEDENZA.get(tipo(ident), 50) < _PRECEDENZA.get(tipo(fuori[posto][0]), 50):
                    fuori[posto] = (ident, scheda)
                break
        else:
            posti.setdefault(chiave, []).append(len(fuori))
            fuori.append((ident, scheda))
    return fuori


def altre_copie(film, ident, scheda):
    """Le altre copie dello stesso film, dalla fonte migliore."""
    chiave = titoli.senza_accenti(scheda.get('t'))
    altri = [i for i in scheda.get('alt') or []]
    altri += [i for i, s in _tutte(film) if i != ident and i not in altri and titoli.senza_accenti(s.get('t')) == chiave and s.get('a') and s.get('a') == scheda.get('a')]
    return sorted(altri, key=lambda i: _PRECEDENZA.get(tipo(i), 50))


def _naturale(testo):
    return [(0, int(x), '') if x.isdigit() else (1, 0, x) for x in re.split(r'(\d+)', titoli.senza_accenti(testo)) if x]


def per_titolo(voci):
    return sorted(voci, key=lambda v: _naturale(v[1].get('t')))


def dentro_kodi(ident):
    """Vero se il film si vede qui, senza altre app."""
    if 'youtube_fuori' not in _dati:  # si legge una volta sola: questa domanda si fa per migliaia di film
        _dati['youtube_fuori'] = base.scelta('apri_youtube') == 1
    return tipo(ident) not in FUORI and not (tipo(ident) == 'yt' and _dati['youtube_fuori']) and not protetto(ident)


def protezioni():
    """{film di Mediaset: 1 se è protetto e si vede solo nella sua app, 0 se si vede qui}. Si rilegge solo se è cambiato."""
    try:
        quando = os.stat(PROTETTI).st_mtime_ns
    except OSError:
        return {}
    if _dati.get('protezioni', (0, 0))[0] != quando:
        _dati['protezioni'] = (quando, base.leggi(PROTETTI, {}))
    return _dati['protezioni'][1]


def segna_protezioni(nuove):
    vecchie = protezioni()
    if any(vecchie.get(i) != v for i, v in nuove.items()):
        base.salva(PROTETTI, dict(vecchie, **nuove))


def protetto(ident):
    """Vero se si sa già che questo film di Mediaset si vede solo nella sua app."""
    return ident.startswith('mds:') and protezioni().get(ident) == 1


def principale(ident):
    """Vero per i film delle reti e dei portali, che negli elenchi stanno davanti."""
    return tipo(ident) not in MINORI


def eta(scheda):
    """0: dal 2020; 1: dal 2010; 2: dal 2000; 3: anno non indicato; 4: più vecchio."""
    anno = scheda.get('a') or 0
    return 0 if anno >= 2020 else 1 if anno >= 2010 else 2 if anno >= 2000 else 4 if anno else 3


# Un film della TV vale come uno più nuovo di due anni; i canali di YouTube hanno soprattutto film minori.
_PESO = {'rai': 2, 'la7': 2, 'mds': 2, 'yt': -2, 'wedo': -1}
_ALTROVE = {'documentario', 'anime', 'natale', 'corto'}     # hanno la loro sezione
_D_EPOCA = ('western', 'classici', 'muto')


def ordina(voci):
    """Dal film più nuovo al più vecchio, con davanti quelli delle reti televisive e i più conosciuti; in fondo quelli senza anno."""
    def posto(v):
        ident, s = v
        anno = s.get('a') or 0
        return (-(anno + _PESO.get(tipo(ident), 0) + min(3, (s.get('k') or 0) / 12.0)) if anno else 0, -(s.get('w') or 0), s.get('t') or '')
    return sorted(voci, key=posto)


def _d_epoca(voci):
    """Western e classici: prima quelli che si vedono qui dentro, poi i più visti su YouTube."""
    return sorted(voci, key=lambda v: (not principale(v[0]), -(v[1].get('a') or 0) if principale(v[0]) else -(v[1].get('w') or 0), v[1].get('t') or ''))


def _di_natale():
    """Vero dall'ultima settimana di novembre all'Epifania: solo allora i film di Natale stanno davanti."""
    oggi = time.localtime()
    return oggi.tm_mon == 12 or oggi.tm_mon == 11 and oggi.tm_mday > 23 or oggi.tm_mon == 1 and oggi.tm_mday < 7


def recenti(film, anni=7):
    """I film degli ultimi anni. Documentari, cartoni a episodi e film di Natale hanno la loro sezione."""
    da = time.localtime().tm_year - anni
    return senza_doppioni(ordina([(i, s) for i, s in film.items() if (s.get('a') or 0) >= da and not _ALTROVE & set(s.get('g') or ())]))


def ultime(film):
    """Le ultime uscite che si vedono gratis: i film di quest'anno e dei tre prima."""
    return recenti(film, 3)


def del_genere(film, codice=''):
    """I film di un genere. Codice vuoto: tutti, tranne i cartoni a episodi."""
    if codice == 'anime':
        return per_titolo([(i, s) for i, s in film.items() if 'anime' in (s.get('g') or ())])
    voci = [(i, s) for i, s in film.items() if not {'anime', 'corto'} & set(s.get('g') or ()) and (not codice or codice in (s.get('g') or ()))]
    return senza_doppioni(_d_epoca(voci) if codice in _D_EPOCA else ordina(voci))


def della_fonte(film, codice):
    return ordina([(i, s) for i, s in film.items() if tipo(i) == codice])


def raccolte(film):
    """Le raccolte che RaiPlay propone oggi: [(nome, [film])]."""
    fuori = []
    for r in _base().get('raccolte') or []:
        voci = [(i, film[i]) for i in r.get('film') or [] if i in film]
        if len(voci) >= 4:
            fuori.append((r.get('nome') or 'Raccolta', voci))
    return fuori


def nuovo(scheda):
    """Vero per qualche giorno dopo che la scansione ha scoperto il film."""
    return bool(scheda.get('n')) and 0 <= time.time() - scheda['n'] < NUOVO_PER


def novita(film, quanti=120):
    """Gli ultimi aggiunti dalle fonti: prima quelli scoperti dalla scansione. I film vecchi restano nelle loro sezioni."""
    da = time.localtime().tm_year - 12
    buono = lambda v: not {'anime', 'documentario', 'corto'} & set(v[1].get('g') or ()) and ((v[1].get('a') or 0) >= da or not v[1].get('a') and principale(v[0]))
    scoperti = sorted((v for v in film.items() if nuovo(v[1]) and buono(v)), key=lambda v: (not principale(v[0]), -v[1]['n'], -(v[1].get('a') or 0)))
    arrivi = lambda codice: sorted((v for v in film.items() if tipo(v[0]) == codice and v[1].get('p') and buono(v)), key=lambda v: -v[1]['p'])
    gruppi = [[v for nome, voci in raccolte(film) if nome.lower().startswith('novit') for v in voci if buono(v)], arrivi('mds')[:40], arrivi('la7')]
    insieme = scoperti[:60]
    for posto in range(max([len(g) for g in gruppi] or [0])):
        for gruppo in gruppi:
            insieme += gruppo[posto:posto + 1]
    return senza_doppioni(insieme)[:quanti]


# --- la prima pagina ------------------------------------------------------

_NON_IN_CASA = re.compile(r'^novit|lingua originale|fuori orario|^top 10|pi. visti', re.I)


def _assaggio(film, codice, quanti=28):
    """Una scelta di film recenti del genere, diversa ogni giorno e ordinata dal più nuovo."""
    voci = [v for v in del_genere(film, codice) if codice == 'natale' or 'natale' not in (v[1].get('g') or ())]
    if codice in _D_EPOCA:
        return voci[:quanti]
    dado = random.Random('%s %s' % (codice, time.strftime('%Y%m%d')))
    nuovi = [v for v in voci if eta(v[1]) <= 1]
    qui, altrove = [v for v in nuovi if principale(v[0])], [v for v in nuovi if not principale(v[0])][:120]
    scelti = dado.sample(qui, min(len(qui), quanti * 2 // 3))
    scelti += dado.sample(altrove, min(len(altrove), quanti - len(scelti)))
    if len(scelti) < quanti:
        presi = {i for i, _ in scelti}
        scelti += [v for v in voci if v[0] not in presi][:quanti - len(scelti)]
    return ordina(scelti)


def file_casa(film, massimo=24, d_epoca=False):
    """Le file di film della prima pagina: [(titolo, film da mostrare, chiave della pagina intera, quanti sono in tutto)].

    Western, classici e muto stanno in «Generi»: qui compaiono solo con d_epoca, per l'elenco normale di Kodi.
    """
    uscite, nuovi = ultime(film), recenti(film)
    gia = {i for i, _ in uscite}
    file = [('Ultime uscite gratis', uscite[:40], 'ultime', len(uscite)), ('Film recenti', [v for v in nuovi if v[0] not in gia][:40], 'recenti', len(nuovi))]
    visti_qui = ultimi_visti(film)
    if visti_qui:
        file.append(('Visti di recente', visti_qui[:20], 'visti', len(visti_qui)))
    scelti = i_preferiti()
    if scelti:
        file.append(('I miei preferiti', scelti[:20], 'preferiti', len(scelti)))
    arrivati = novita(film, 40)
    file.append(('Appena aggiunti', arrivati, 'novita', 0))
    gruppi = raccolte(film)
    for posto, (nome, voci) in enumerate(gruppi):
        if re.search(r'pi. visti', nome, re.I):
            file.append(('I più visti su RaiPlay', voci, 'raccolta:%d' % posto, len(voci)))
            break

    def fonte(codice, nome, quanti=30):
        voci = [v for v in della_fonte(film, codice) if codice == 'lib' or not {'documentario', 'anime'} & set(v[1].get('g') or ())]
        if codice in MINORI:  # di questi solo i recenti: gli altri sono nelle loro pagine
            noto = lambda v: (v[1].get('k') or 0) >= 20
            voci = [v for v in voci if (eta(v[1]) <= 1 or codice == 'wedo' and noto(v)) and 'natale' not in (v[1].get('g') or ())]
            if codice == 'wedo':  # ha tanti film per la TV: davanti quelli che tutti conoscono
                voci.sort(key=lambda v: not noto(v))
        if len(voci) >= 5:
            file.append((nome, voci[:quanti], 'fonte:' + codice, len(voci)))

    def genere(codice):
        voci = _assaggio(film, codice)
        if len(voci) >= 5:
            file.append((generi.NOMI[codice], voci, 'genere:' + codice, len(del_genere(film, codice))))
    fonte('mds', 'Gratis su Mediaset Infinity')
    genere('commedia')
    genere('azione')
    fonte('rak', 'Gratis su Rakuten TV')
    genere('thriller')
    if _di_natale():
        genere('natale')
    for posto, (nome, voci) in enumerate(gruppi):
        if not _NON_IN_CASA.search(nome) and (_di_natale() or not re.search('natal', nome, re.I)):
            file.append((nome, voci, 'raccolta:%d' % posto, len(voci)))
            break
    for codice in ('drammatico', 'famiglia'):
        genere(codice)
    fonte('wedo', 'Gratis su wedotv')
    fonte('yt', 'Recenti su YouTube')
    for codice in ('romantico', 'horror', 'fantascienza', 'storico'):
        genere(codice)
    fonte('la7', 'Cinema su LA7')
    for codice in ('documentario',) + (_D_EPOCA if d_epoca else ()):
        genere(codice)
    fonte('lib', 'Film liberi, dai torrent autorizzati')
    return [f for f in file if f[1]][:massimo]


def pagina(film, chiave):
    """(titolo, film) della pagina intera richiesta."""
    nome, _, valore = chiave.partition(':')
    if nome == 'genere':
        return generi.NOMI.get(valore, 'Tutti i film'), del_genere(film, valore)
    if nome == 'fonte' and valore in ABBONAMENTI:     # nell'ordine della piattaforma: dal più visto
        dal = dal_anno()
        return FONTI[valore], [(i, s) for i, s in film.fuori.items() if tipo(i) == valore and (not dal or (s.get('a') or 0) >= dal)]
    if nome == 'fonte':
        return FONTI.get(valore, 'Fonte'), della_fonte(film, valore)
    if nome == 'raccolta':
        gruppi = raccolte(film)
        return gruppi[int(valore)] if valore.isdigit() and int(valore) < len(gruppi) else ('Raccolta', [])
    if nome == 'preferiti':
        return 'I miei preferiti', i_preferiti()
    if nome == 'visti':
        return 'Visti di recente', ultimi_visti(film)
    if nome == 'cerca':
        return 'Ricerca: ' + valore, cerca(film, valore)
    if nome == 'novita':
        return 'Appena aggiunti', novita(film)
    if nome == 'ultime':
        return 'Ultime uscite gratis', ultime(film)
    if nome == 'recenti':
        return 'Film recenti', recenti(film)
    return 'Tutti i film', del_genere(film)


def simili(film, ident, scheda, quanti=16):
    """Film dello stesso genere e, se si può, degli stessi anni o con gli stessi interpreti."""
    suoi, anno = set(scheda.get('g') or ()) - {'classici', 'natale'}, scheda.get('a') or 0
    facce = set(x.strip().lower() for x in ('%s,%s' % (scheda.get('c') or '', scheda.get('r') or '')).split(',') if len(x.strip()) > 5)
    voti = []
    for i, s in film.items():
        if i == ident or i in (scheda.get('alt') or ()) or 'anime' in (s.get('g') or ()) != ('anime' in suoi):
            continue
        comuni = len(suoi & set(s.get('g') or ()))
        volti = len(facce & set(x.strip().lower() for x in ('%s,%s' % (s.get('c') or '', s.get('r') or '')).split(','))) if facce else 0
        if not comuni and not volti:
            continue
        vicini = 1.5 if anno and s.get('a') and abs(s['a'] - anno) <= 8 else 0
        voti.append((volti * 4 + comuni + vicini + (1.2 if principale(i) else 0) + random.random(), i, s))
    voti.sort(key=lambda v: -v[0])
    return senza_doppioni([(i, s) for _, i, s in voti[:quanti * 2]])[:quanti]


# --- anni e lettere -------------------------------------------------------

def periodo(scheda):
    """Il decennio del film come testo: «1980», «prima» del 1950, oppure «senza» anno."""
    anno = scheda.get('a') or 0
    return 'senza' if not anno else 'prima' if anno < 1950 else str(anno // 10 * 10)


def nome_periodo(codice):
    return {'senza': 'Senza anno', 'prima': 'Prima del 1950'}.get(codice) or ('Dal %s' % codice if int(codice) >= time.localtime().tm_year // 10 * 10 else 'Anni %s' % (codice if codice > '1990' else codice[2:]))


def periodi(voci):
    """[(periodo, quanti film)], dal più recente; in fondo quelli senza anno."""
    conto = {}
    for _, s in voci:
        conto[periodo(s)] = conto.get(periodo(s), 0) + 1
    ordine = {'prima': -1, 'senza': -2}
    return sorted(conto.items(), key=lambda v: -ordine.get(v[0], int(v[0]) if v[0].isdigit() else 0))


# --- ricerca --------------------------------------------------------------

_ANNI = re.compile(r"\banni\s*['’]?\s*(?:19|20)?([0-9])0\b|\b(19|20)([0-9])0\s*[-/]\s*(?:19|20)?[0-9]9\b", re.I)


def _richiesta(testo):
    """Da «western anni 60 leone» alle parole [western, leone] e al decennio 1960."""
    decennio = 0
    m = _ANNI.search(testo)
    if m:
        cifra = int(m.group(1) or m.group(3))
        secolo = m.group(2) or re.search(r'anni\s*[\'’]?\s*(19|20)\d0', testo, re.I)
        secolo = secolo if isinstance(secolo, str) else secolo.group(1) if secolo else ('20' if cifra <= 2 else '19')
        decennio = int('%s%d0' % (secolo, cifra))
        testo = testo[:m.start()] + ' ' + testo[m.end():]
    parole = titoli.senza_accenti(testo).split()
    return [p for p in parole if p not in ('film', 'di', 'con', 'del', 'della', 'e', 'un', 'una')] or parole, decennio


_ACCENTI = {'a': 'à', 'e': 'èé', 'i': 'ì', 'o': 'ò', 'u': 'ù'}


def _forme(parola):
    """La parola com'è e con l'accento in fondo: «citta» trova «città» senza riscrivere migliaia di trame a ogni ricerca."""
    return [parola] + [parola[:-1] + x for x in _ACCENTI.get(parola[-1], '')]


def cerca(film, testo):
    """Titolo, interpreti, regista, trama, genere e anni: tutte le parole devono esserci."""
    parole, decennio = _richiesta(testo)
    if not parole and not decennio:
        return []
    intero, trovati = titoli.senza_accenti(testo), []
    tipi = dict((p, set(generi.da_testo(p))) for p in parole)
    forme = dict((p, _forme(p)) for p in parole)
    inizi = dict((p, re.compile(r'\b(?:%s)' % '|'.join(re.escape(x) for x in ff))) for p, ff in forme.items())
    for ident, s in _tutte(film):
        if decennio and not decennio <= (s.get('a') or 0) <= decennio + 9:
            continue
        titolo, suoi = titoli.senza_accenti(s.get('t')), set(s.get('g') or ())
        if all(p in titolo for p in parole):
            voto = 0 if titolo == intero else 1 if titolo.startswith(intero) else 2
        else:
            persone = titoli.senza_accenti('%s %s %s' % (s.get('c') or '', s.get('r') or '', s.get('a') or '')) if s.get('c') or s.get('r') else str(s.get('a') or '')
            if all(p in titolo or p in persone or tipi[p] & suoi for p in parole):
                voto = 3
            else:
                tutto = '%s %s %s' % (titolo, persone, (s.get('tr') or '').lower())
                if not all(tipi[p] & suoi or any(x in tutto for x in forme[p]) and inizi[p].search(tutto) for p in parole):
                    continue
                voto = 4
        trovati.append((voto, eta(s), not principale(ident), -(s.get('a') or 0), titolo, ident, s))
    trovati.sort(key=lambda v: v[:6])
    return senza_doppioni([(v[5], v[6]) for v in trovati])


# --- scelte personali -----------------------------------------------------

def _aggiorna(file, cambia):
    dati = base.leggi(file, {})
    cambia(dati)
    base.salva(file, dati)


def togli(ident, perche):
    """perche: «mano» (scelta di chi guarda) oppure «finito» (il film non è più disponibile)."""
    _aggiorna(TOLTI, lambda d: d.__setitem__(ident, {'quando': int(time.time()), 'perche': perche}))


def riammetti():
    """Con un elenco nuovo i film dati per finiti tornano: se la scansione li ha ritrovati, c'erano."""
    tolti, creato = base.leggi(TOLTI, {}), _base().get('creato') or 0
    tornati = [i for i, v in tolti.items() if (v or {}).get('perche') == 'finito' and v.get('quando', 0) < creato]
    if tornati:
        _aggiorna(TOLTI, lambda d: [d.pop(i, None) for i in tornati])


def rimetti_tutti():
    base.salva(TOLTI, {})


def preferiti():
    return {i: s for i, s in base.leggi(PREFERITI, {}).items() if tipo(i) in FONTI}


def i_preferiti():
    return sorted(((i, s) for i, s in preferiti().items() if not spenta(i)), key=lambda v: -v[1].get('quando', 0))


def segna_preferito(ident, scheda):
    _aggiorna(PREFERITI, lambda d: d.__setitem__(ident, dict(scheda, quando=int(time.time()))))


def scorda_preferito(ident):
    _aggiorna(PREFERITI, lambda d: d.pop(ident, None))


def visti():
    return {i: s for i, s in base.leggi(VISTI, {}).items() if tipo(i) in FONTI}


def ultimi_visti(film):
    return [(i, film.get(i) or s) for i, s in sorted(visti().items(), key=lambda v: -v[1].get('quando', 0)) if not spenta(i)]


def segna_visto(ident, scheda):
    def cambia(d):
        d[ident] = dict(scheda, quando=int(time.time()))
        for vecchio in sorted(d, key=lambda i: -d[i].get('quando', 0))[VISTI_MASSIMI:]:
            d.pop(vecchio)
    _aggiorna(VISTI, cambia)


def svuota_visti():
    base.salva(VISTI, {})

"""Scrive settings.xml e i due file delle scritte: così numeri e testi restano sempre d'accordo.

Uso: python strumenti/impostazioni.py
"""
import os

ADDON = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'programma', 'plugin.video.kodicinemaitalia')

# (italiano, inglese)
CATEGORIE = [
    ('film', ('Film', 'Films'), [
        ('cinema', True, ('Grafica cinema', 'Cinema look'), ('Locandine, file di film e scheda completa. Se la spegni resta l\'elenco normale di Kodi.', 'Posters, rows of films and full details. Switch it off for the normal Kodi lists.')),
        ('aspetto', [('Locandine', 'Pictures'), ('Elenco con la trama', 'List with plot'), ('Lascia decidere a Kodi', 'Let Kodi decide')], ('Aspetto dell\'elenco normale', 'Look of the normal lists'), ('Vale solo con la grafica cinema spenta.', 'Only used when the cinema look is off.')),
        ('film_dal', [('Di ogni anno', 'From any year'), ('Dal 1980', 'From 1980'), ('Dal 1990', 'From 1990'), ('Dal 2000', 'From 2000'), ('Dal 2010', 'From 2010'), ('Dal 2020', 'From 2020')], ('Mostra i film', 'Show films'), ('Toglie dagli elenchi i film più vecchi e quelli senza anno. La ricerca li trova sempre tutti.', 'Leaves older films and those with no year out of the lists. Search always finds them all.')),
        ('pluto', True, ('Mostra Pluto TV', 'Show Pluto TV'), ('I suoi film si vedono dentro Kodi, gratis, con la pubblicità di Pluto TV.', 'Its films play inside Kodi, free, with Pluto TV adverts.')),
        ('rakuten', True, ('Mostra Rakuten TV', 'Show Rakuten TV'), ('Film gratis con la pubblicità: si aprono nella app o nel sito di Rakuten TV.', 'Free films with adverts: they open in the Rakuten TV app or website.')),
        ('wedotv', True, ('Mostra wedotv', 'Show wedotv'), ('I suoi film si vedono dentro Kodi, gratis e senza registrazione.', 'Its films play inside Kodi, free and with no sign-up.')),
        ('nascondi_adulti', True, ('Nascondi i film erotici', 'Hide erotic films'), ('Tiene i titoli erotici fuori dagli elenchi e dalla ricerca.', 'Leaves erotic titles out of lists and search.')),
    ]),
    ('visione', ('Visione', 'Playback'), [
        ('apri_youtube', [('Dentro Kodi', 'Inside Kodi'), ('Nella app YouTube', 'In the YouTube app')], ('I film di YouTube si aprono', 'YouTube films open'), ('Dentro Kodi serve il componente gratuito YouTube: il programma lo installa al primo film.', 'Inside Kodi it needs the free YouTube add-on: the program installs it with the first film.')),
        ('sottotitoli', False, ('Sottotitoli di RaiPlay', 'RaiPlay subtitles'), ('Compaiono se il film li ha.', 'Shown when the film has them.')),
    ]),
    ('aggiornamenti', ('Aggiornamenti', 'Updates'), [
        ('avvisi', True, ('Avvisami quando arrivano film nuovi', 'Tell me when new films arrive'), ('Un breve messaggio in un angolo con i titoli trovati.', 'A short message in the corner with the titles found.')),
        ('aggiorna_programma', True, ('Aggiorna il programma da solo', 'Update the program by itself'), ('Controlla due volte al giorno se c\'è una versione nuova e la installa.', 'Looks for a new version twice a day and installs it.')),
    ]),
    ('piattaforme', ('Piattaforme', 'Platforms'), [
        ('piattaforma_netflix', False, ('Netflix', 'Netflix'), ('Accesa: i suoi film compaiono nella ricerca e nella prima pagina, e si aprono nella sua app. Spegnila se l\'abbonamento scade.', 'On: its films appear in the search and on the first page, and open in its app. Switch it off when the subscription ends.')),
        ('piattaforma_prime', False, ('Prime Video', 'Prime Video'), ('Accesa: i suoi film compaiono nella ricerca e nella prima pagina, e si aprono nella sua app. Spegnila se l\'abbonamento scade.', 'On: its films appear in the search and on the first page, and open in its app. Switch it off when the subscription ends.')),
        ('piattaforma_disney', False, ('Disney+', 'Disney+'), ('Accesa: i suoi film compaiono nella ricerca e nella prima pagina, e si aprono nella sua app. Spegnila se l\'abbonamento scade.', 'On: its films appear in the search and on the first page, and open in its app. Switch it off when the subscription ends.')),
        ('piattaforma_infinityplus', False, ('Infinity+ (in abbonamento)', 'Infinity+ (subscription)'), ('Accesa: i suoi film compaiono nella ricerca e nella prima pagina, e si aprono nella app Mediaset Infinity. Spegnila se l\'abbonamento scade: i film gratuiti restano.', 'On: its films appear in the search and on the first page, and open in the Mediaset Infinity app. Switch it off when the subscription ends: the free films stay.')),
        ('piattaforma_infinity', True, ('Mediaset Infinity (gratis)', 'Mediaset Infinity (free)'), ('Gratis, con il tuo account. Spegnila per non vedere i suoi film.', 'Free with your account. Switch it off to hide its films.')),
    ]),
]
TESTA = '''# Kodi Media Center language file
# Addon Name: Rascato TV & Cinema
# Addon id: plugin.video.kodicinemaitalia
msgid ""
msgstr ""
"MIME-Version: 1.0\\n"
"Content-Type: text/plain; charset=UTF-8\\n"
"Content-Transfer-Encoding: 8bit\\n"
"Language: %s\\n"
"Plural-Forms: nplurals=2; plural=(n != 1);\\n"
'''


def scrivi():
    testi, numeri = [], {}

    def numero(testo):
        if testo not in numeri:
            numeri[testo] = 30001 + len(testi)
            testi.append(testo)
        return numeri[testo]

    xml = ['<?xml version="1.0" encoding="utf-8" standalone="yes"?>', '<settings version="1">', '    <section id="plugin.video.kodicinemaitalia">']
    for codice, nome, voci in CATEGORIE:
        xml += ['        <category id="%s" label="%d">' % (codice, numero(nome)), '            <group id="1">']
        for ident, valore, etichetta, aiuto in voci:
            scelte = isinstance(valore, list)
            xml += ['                <setting id="%s" type="%s" label="%d" help="%d">' % (ident, 'integer' if scelte else 'boolean', numero(etichetta), numero(aiuto)),
                    '                    <level>0</level>', '                    <default>%s</default>' % (0 if scelte else str(valore).lower())]
            if scelte:
                xml += ['                    <constraints>', '                        <options>']
                xml += ['                            <option label="%d">%d</option>' % (numero(s), i) for i, s in enumerate(valore)]
                xml += ['                        </options>', '                    </constraints>', '                    <control type="spinner" format="string"/>']
            else:
                xml.append('                    <control type="toggle"/>')
            xml.append('                </setting>')
        xml += ['            </group>', '        </category>']
    xml += ['    </section>', '</settings>', '']
    with open(os.path.join(ADDON, 'resources', 'settings.xml'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(xml))
    for lingua, sigla, posto in (('resource.language.it_it', 'it_IT', 0), ('resource.language.en_gb', 'en_GB', None)):
        righe = [TESTA % sigla]
        for i, testo in enumerate(testi):
            righe.append('msgctxt "#%d"\nmsgid "%s"\nmsgstr "%s"\n' % (30001 + i, testo[1].replace('"', '\\"'), testo[0].replace('"', '\\"') if posto == 0 else ''))
        file = os.path.join(ADDON, 'resources', 'language', lingua, 'strings.po')
        os.makedirs(os.path.dirname(file), exist_ok=True)
        with open(file, 'w', encoding='utf-8') as f:
            f.write('\n'.join(righe))
    print('%d impostazioni, %d scritte' % (sum(len(v) for _, _, v in CATEGORIE), len(testi)))


if __name__ == '__main__':
    scrivi()

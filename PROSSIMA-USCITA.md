# Per una prossima uscita: i film liberi

Lavoro messo da parte il 2 gennaio 2027. In linea c'è la versione 4.8.2: niente di questo ramo è pubblicato.

## Che cosa si può usare

| Sito | Che cosa offre | Come usarlo |
|---|---|---|
| Internet Archive, https://archive.org | film di pubblico dominio, con un torrent per ogni opera | sì, solo quelli verificati: vedi sotto |
| Public Domain Torrents, https://www.publicdomaintorrents.info | classici di pubblico dominio, solo torrent | i suoi titoli vanno cercati su Internet Archive, che ha la copia diretta |
| Blender, https://studio.blender.org/films/ | cortometraggi animati | 11 ci sono già. Mancano Singularity (2026), Charge (2022), Sprite Fright (2021), The Daily Dweebs (2017), Agent 327 (2017), Glass Half (2015), Elephants Dream (2006): controllare licenza e torrent |

Nessun film da usare in: Prelinger Archives (filmati industriali, scolastici e pubblicità), Academic Torrents (dati e corsi), eTree (concerti), LibriVox (audiolibri), LinuxTracker, Ubuntu, Debian, Fedora, Linux Mint e Arch Linux (software), Wikimedia dumps e Kiwix (Wikipedia). L'elenco https://github.com/torrust/awesome-legal-torrent-sources indica per i film soltanto i tre siti della tabella. qBittorrent, Transmission, Deluge e WebTorrent sono programmi per il computer: qui non servono, i torrent li legge GitHub.

## I numeri di Internet Archive

- 30.637 video nella sezione Feature Films, 194 segnati in italiano.
- 7.006 film che Wikidata collega a una copia, 1.965 di pubblico dominio, 942 liberi anche in Italia e non segnati come corti. Resta da controllare quanti hanno un video intero di almeno 40 minuti.
- Sono quasi tutti di prima del 1960, muti o in inglese.

La licenza scritta da chi carica un video non basta: tra quelli segnati come liberi ci sono film protetti (Gomorra, Il Gattopardo, Ecce bombo). Quelli non entrano.

## Che cosa c'è in questo ramo

- `strumenti/archivio.py`: sceglie i film, legge i torrent, ricava la copia diretta, prende da TMDB titolo, trama e immagini in italiano e scrive `scansione/archivio.json`.
- `strumenti/sonda_film_liberi.py`: la prova che lo lancia e cerca anche le opere Creative Commons, i film di Blender e Public Domain Torrents.
- Le modifiche al programma e alla scansione per mostrare questi film nella ricerca e in «Generi e portali», con la lingua indicata.

## Come riprendere

1. Lanciare su GitHub, con la chiave TMDB nell'ambiente, `python3 strumenti/archivio.py scansione/archivio.json`. Il 2 gennaio è stato fermato a metà, quindi il file non c'è ancora: senza, la scansione di questo ramo perde Internet Archive.
2. Controllare a campione i film scelti e provarli in Kodi.
3. Aggiornare versione, novità e guida, poi pubblicare con `strumenti/pubblica.py`.

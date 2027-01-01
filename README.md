# RascatoAI

Qui si scarica **Rascato TV & Cinema**, un programma per Kodi con la TV italiana in diretta, le TV ucraine e quelle dal resto del mondo e, in un solo elenco, i film completi, gratuiti e in italiano offerti da chi ne ha i diritti. Chi ha un abbonamento a Netflix, Prime Video, Disney+ o Infinity+ può aggiungere anche quei film: si aprono nelle loro app.

- Pagina con le istruzioni per Fire Stick, telefono e PC: https://mariorascato-create.github.io/RascatoAI/
- `programma/`: il componente per Kodi.
- `scansione/`: legge ogni notte RaiPlay, LA7, Mediaset Infinity, Rakuten TV, wedotv, ARTE, Internet Archive e i canali ufficiali su YouTube, legge i torrent ufficiali dei film liberi (`liberi.json`), cerca su Wikipedia gli anni e i generi mancanti, prova i canali TV italiani e dal mondo (`mondo.py`) e pubblica l'elenco. La fa partire GitHub da sola (`.github/workflows/scansione.yml`).
- `strumenti/`: disegna la grafica, scrive le schermate e prepara il pacchetto da pubblicare.

Per pubblicare una versione nuova: cambia numero e novità in `programma/plugin.video.kodicinemaitalia/addon.xml`, poi `python strumenti/pubblica.py <cartella del ramo gh-pages>`.

Programma indipendente e gratuito, non legato alle emittenti e ai canali che cita. I dati dei film in abbonamento vengono da Wikidata e da TMDB, la disponibilità da JustWatch. Usa l'API di TMDB ma non è approvato né certificato da TMDB. Licenza MIT.

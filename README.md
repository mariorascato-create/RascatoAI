# Rascato TV & Cinema 3.0.11
Indice verticale su Estuary. Nuova icona. Menu semplificato: otto voci principali. Addon unico per Kodi 19+, Fire TV Stick e PC. Il download stabile è Kodi-Cinema-Italia.zip e l’aggiornamento usa versione.json. Il codice Python è contenuto interamente nello ZIP installabile; i test sono disponibili in questo ramo.
- Catalogo TMDB / JustWatch: tutte le piattaforme note in Italia (scansione fino a tre pagine per provider, navigazione paginata), titolo, anno, genere, data recente, lingua originale e produzione italiana, tipo di offerta.
- Catalogo TV, M3U personali, cinema gratuito, anime, preferiti, scansioni.
- Qualità dichiarata da Internet Archive per file con licenza Creative Commons dichiarata; opere Blender con download HD/4K e pagina torrent autorizzata. TMDB non garantisce qualità, doppiaggio o abbonamento. Nessuna integrazione di tracker non autorizzati.
- Identificativo originale Kodi Cinema Italia conservato. L’installazione TV e Film Liberi precedente resta intatta; preferiti TV importati localmente se presenti.
- Test: 22 unit test con API e Kodi simulati, compilazione Python, XML e archivio ZIP. Non testato su dispositivo Fire TV né tramite chiave reale.



## Visione controllata
La voce Guarda film mostra solo fonti RaiPlay/Internet Archive con un campione video o segmento HLS valido al momento del controllo dal dispositivo. Non garantisce l'intera riproduzione; YouTube, LA7 e servizi con DRM sono separati. Test simulati: 30.


## Ricerca vocale
Usa il riconoscimento nativo di Kodi Android sulla tastiera quando disponibile. Su Fire OS il microfono dipende dal servizio di riconoscimento del sistema; non viene installato alcun servizio di ascolto. Su altri dispositivi è possibile usare la tastiera o la dettatura via telecomando-app. 37 test simulati.

## TMDB preconfigurato
La chiave fornita dal proprietario è inclusa, con autorizzazione alla pubblicazione. Se nelle impostazioni è già presente una chiave, viene conservata. 39 test simulati; nessuna verifica dal vivo della validità della chiave.

## Video controllati in più fonti
Conservati i portali, feed e raccolte dei due addon. Internet Archive esteso: licenza dichiarata e campione audiovisivo verificati prima del risultato, con alternative e ricontrollo alla riproduzione. RaiPlay non protetto: verifica alla riproduzione. YouTube/LA7: controllo della presenza nel servizio, non del flusso; Pluto e altre app esterne separate. Aggiunto un file del produttore Blender da controllare quando aperto. 46 test simulati. Non testato su Fire Stick reale o con le reti dei portali.

## Ricerca dal telefono su Fire TV
Alternativa al servizio vocale nativo mancante: ricevitore HTTP locale attivo solo durante il dialogo di ricerca, al massimo due minuti, con codice temporaneo di sei cifre. Nessuna API pubblica o accesso al microfono Alexa. La dettatura avviene sulla tastiera del telefono. 53 test inclusi richieste HTTP locali reali; non collaudato su Fire Stick fisica.

## Alexa e piattaforme personali
61 test software superati, tra cui simulazione del percorso autorizzato Alexa -> ponte -> ricerca globale. L’integrazione Alexa è un prototipo, da attivare con skill privata e AWS; non è stata distribuita su AWS, né testata sul telecomando. Guida e codice in resources/alexa. Apertura delle app ufficiali Prime Video, Netflix, Infinity con account del cliente: non vengono salvate password né aggirati DRM.

## Correzione 3.0.10
Catalogo offerte distinto dalla riproduzione video; avvio app native Fire TV e ricerca del titolo nell’app. 64 test software superati, non collaudato su Fire TV fisica.

## Versione 3.0.11
Cinema con sole sorgenti video controllate; TMDB per identificazione e ricerca di attori. App abbonamenti separate. Ricerca automatica di video recenti con licenza dichiarata su Internet Archive ogni 15 minuti e aggiornamento RaiPlay ogni 30 minuti durante l’uso inattivo di Kodi. 67 test software superati. Non verificato sul dispositivo reale o alla visione integrale. Non effettua una scansione indiscriminata del Web.

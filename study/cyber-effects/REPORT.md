# I.K.E. Cyber Effects
## Studio grafico, tecnico e prestazionale · 4 dicembre 2026

**Prima scelta per una futura valutazione nel browser:** CE-F Vault, CE-K Tab Restore e CE-J Energy Switch. Sono leggibili, circoscritti e legati a cambiamenti di stato. CE-C Scanner e CE-A Purge hanno alto valore informativo, ma richiedono un contratto di esito più preciso. CE-H Network è la proposta più riconoscibile e quella con il rischio prestazionale più alto.

La [galleria](index.html) contiene 14 animazioni riproducibili, un fotogramma, simulazioni di posizionamento e il selettore Breeze Light/Dark. Scanner e Bookmark Circuit hanno due varianti ciascuno. I pannelli simulano l'interfaccia e gli esiti con elementi HTML, usando gli asset ufficiali del browser. La galleria funziona in locale e non esegue le operazioni simulate. Per esportare una copia HTML con gli asset incorporati usare `python study/cyber-effects/pack.py IKE-Cyber-Effects.html` dalla radice del repository. [Tavola Breeze Dark](breeze-dark.png) · [Tavola Breeze Light](breeze-light.png)

### Base esaminata

Il fetch del 4 dicembre ha risolto `main` a [de5afdd3](https://github.com/NullSector-2077/IKE-Browser/commit/de5afdd3da61501f510c7e2499311fd3b98a204e). Il ramo locale `experimental/cyber-effects-study` conserva la base `2c3c05ce6c32f0d61bc015a8813b02b8bfcf4a89`. Ho verificato il delta con Git: dieci commit e tredici file di automazione, documentazione e test, nessuna differenza in `ike/`, `CHANGELOG.md` o negli audit. La revisione esaminata del browser corrisponde quindi a `main` al momento del fetch. La versione documentata è **1.1.42**. Tutti i file tracciati dello studio vivono sotto `study/cyber-effects/`. [Confronto GitHub](https://github.com/NullSector-2077/IKE-Browser/compare/2c3c05ce6c32f0d61bc015a8813b02b8bfcf4a89...de5afdd3da61501f510c7e2499311fd3b98a204e)

### Inventario verificato nel codice

| Area | Effetti e comportamento attuali | Rilevanza |
|---|---|---|
| [effects.py](../../ike/effects.py) | Dissolvenze di popup e viste, hover con `Glide`, progressione della linea di caricamento, icona di caricamento a passi. `on` legge impostazione generale, movimento ridotto e risparmio. `duration` applica Plasma 0,1×–4× con Instant disattivante. `paced` limita le chiamate intermedie a 30 FPS e passa il passo finale. | Il limite di repaint è distinto dalla frequenza di risveglio di Qt e va verificato contando i paint effettivi. |
| [polish.py](../../ike/polish.py) | Fade, morph sol/luna, flip dello scudo, icona volante, freccia swipe, immagini scorrevoli, piega dei gruppi, glissato della barra attiva, tooltip/toast/link preview, focus/hover, indicatori schede e badge. Contatore scudo a rullo e luce sui binari, barre animate, rimbalzo della stella, pulsazione Traduci, tinta privata. Anello al blocco e contatore flottante `+N` disabilitati. | `PARTS` è il precedente di granularità, una mappa statica nel modulo. Per i futuri CE servono preferenze persistenti indipendenti. |
| [window.py](../../ike/window.py) e [tabs.py](../../ike/tabs.py) | Apertura/chiusura e hover delle schede, linea attiva e trascinamento, elenco verticale e close glow, favicon/loading/audio/unseen, stella + toast, download volante + freccia + pop finale, cambio protezione e transizioni della barra. | CE-I, K e L devono avere zone e trigger distinti o sostituire l'effetto già presente. |
| [interference.py](../../ike/interference.py) | Due impulsi lungo lo scudo e stati di attenzione/gravità/pericolo. Conferma verde quando appropriata, stop/sospensione quando la UI diventa invisibile. | CE-C si colloca nella riga diagnostica. I segnali dello scudo conservano la precedenza. |
| [pagefade.py](../../ike/pagefade.py) e [tabpreview.py](../../ike/tabpreview.py) | `PageFade` può catturare la vista precedente, coprirla durante la transizione e rimuovere l'overlay. L'anteprima riusa il pixmap finché valido, ritaglia e scala la cattura. | Nessun nuovo grab nei CE, soprattutto su riattivazione e risoluzioni alte. |
| [motion.py](../../ike/motion.py) | Tooltip con ghost, hint temporanei dei tasti modificatori, visibilità controllata. | I disegni di conferma non prendono focus e non rimpiazzano i suggerimenti da tastiera. |
| [uistyle.py](../../ike/uistyle.py) | Palette e contrasto adattivi, menu e focus Breeze, interruttori ottagonali con scorrimento. Gli interruttori nei menu e quelli invisibili saltano la transizione. | CE-J riusa la pista di `paint_switch`. L'identità dei due endpoint richiede confronto pixel. |
| [screenshot.py](../../ike/screenshot.py) | Capture a quattro angoli per 220 ms dopo la cattura, distinta dalla cornice statica di selezione. La cattura di pagina intera usa le sue acquisizioni a segmenti. | CE-M esclude l'acquisizione di immagini, che ha già conferma propria. |
| [newtab.html](../../ike/resources/newtab.html) | Apparizione di tile/greeting, menu ricerca, personalizzazione sfondo. logo circuiti, bordo e pad, flussi interni, wordmark e K ruotante. Modalità full/circuits/off. Step reale 60 ms, riposo a scelta, annullamento animazioni a fine impulso e quando nascosta. In modalità calma dorme dopo sei impulsi e riparte a interazione. | Network one-shot deve essere esclusivo rispetto alla prima sequenza del logo, specialmente con sfondo personalizzato. |
| [kontrol.html](../../ike/resources/kontrol.html) e [shields.py](../../ike/shields.py) | Barre a traccia con pad ottagonale, `scaleX` 450 ms, direzione RTL e riduzione del movimento. Dati locali e palette ricavati da Qt. | CE-N sostituisce la ricomposizione delle barre in un confronto diretto. |

Il [logo SVG](../../ike/resources/ike.svg), il [wordmark](../../ike/resources/wordmark.svg), le icone raster ottimizzate per taglia e [Orbitron](../../ike/resources/fonts/orbitron.ttf) sono asset distinti. Lo [sfondo ufficiale](../../ike/resources/newtab-background.webp) è WebP statico 3840×2160, 1.769.598 byte. Le tinte di riferimento sono il ciano del K `#65c2ef`, l'accento di Plasma in palette, il viola privato `#8e44ad` al 15% sul chrome e i rosa `#ff4fa8` / `#ffc4e2` per il comando privato. Nella galleria il ciano ha un corrispondente più scuro in Light e il titolo impiega Orbitron. In Qt la leggibilità va derivata da `QPalette` e `uistyle.readable` anche con temi personali, alto contrasto e accento scelto dall'utente.

### Evoluzione storica e precedenti

Ho consultato il [CHANGELOG da 1.0.0 a 1.1.42](../../CHANGELOG.md). Di seguito le tappe che incidono sullo studio.

| Versioni | Evoluzione |
|---|---|
| 1.0.0–1.1.2 | Base Qt/KDE, identità I.K.E. e pagina iniziale, indicazioni di caricamento e host in hover. Dalla 1.0.3 le pagine esterne non possono caricare gli indirizzi interni del logo e della nuova scheda. |
| 1.1.3–1.1.8 | Fade per barre, anteprime e controlli, prime pulsazioni di protezione, download, hover Breeze e Settings. La pillola URL perde il ruolo di default a favore del campo di sistema. |
| 1.1.9–1.1.17 | Pop della stella, fade dello scudo, punto per scheda caricata in secondo piano, revisione dell'hover della toolbar e dei menu. |
| 1.1.18–1.1.23 | Politiche di risparmio e sospensione, pannello verticale scorrevole, scheda di anteprima ridisegnata con statistiche CPU/RAM. La cattura viene differita o riutilizzata. Introduzione di hover, entrata e chiusura delle schede orizzontali. |
| 1.1.24–1.1.26 | Prima tinta ciano del K, linea attiva Breeze in movimento, schede in trascinamento, gruppi, toast, barra Trova scorrevole e hint da tastiera. |
| 1.1.27–1.1.30 | Identità ottagonale, icone piccole dedicate, inserimento dello scudo nella nuova grammatica, Orbitron nei numeri, volo del download e freccia swipe. Interventi sulle schermate bianche e sullo sfondo. |
| 1.1.31–1.1.33 | Impulsi nei circuiti del logo, `ike:kontrol` con barre a pista, morph e flip, passaggio di pagina e Interference. Lo scudo smette di muoversi a ogni blocco. |
| 1.1.34 | Interruttori ottagonali, logo con bordo, piste interne e wordmark, menu full/circuits/off e modalità calma. Attenuazione della pulsazione al blocco, rullo e binari del contatore. Riduzione dei passi di rendering del logo. Limite per sfondi animati personali su memoria condivisa bassa. |
| 1.1.35–1.1.36 | Riparazione della maschera del wordmark, cancellazione delle animazioni CSS dopo ogni impulso, dismissione delle animazioni Qt di icona/scheda/download. riposo del logo in modalità calma. Razionalizzazione delle catture, dei font mask e di aggiornamenti costosi. |
| 1.1.37–1.1.40 | Rifiniture Breeze, K e maschera corretti. ritiro del controllo ripetuto legato alla soppressione del flash e aggiornamenti a nuova scheda, temi motori e prestazioni del Dark Engine e dei livelli intensivi. |
| 1.1.41–1.1.42 | Capture, switch slide, barra Settings, velocità Plasma e limite overlay, poi pulsazione di Traduci e modelli Fast/Quality. |

**PR #377.** Chiusa senza merge diretto. Il commit `2e00b103` compare nell'ascendenza locale tramite `a7eb0e2f` / #374, e i cambiamenti sono in codice e CHANGELOG come 1.1.41. Vale riutilizzare i contratti di Capture (l'OSD dipende dall'azione, nessun secondo grab), `MarkGlide`, `effects.duration` e `effects.paced`. [PR #377](https://github.com/NullSector-2077/IKE-Browser/pull/377)

**PR #283.** Aperta e non incorporata a questa verifica. Ho letto e decodificato tutti e tre i WebP dal commit `7164318f`. I tre asset durano 5.240 ms e hanno il loop infinito impostato nel file. La galleria usa il logo e il wordmark statici ufficiali di main. [PR #283](https://github.com/NullSector-2077/IKE-Browser/pull/283), [misure raw](bench-pr283.json)

| Asset #283 | Dimensioni | Fotogrammi | Byte | CPU mediana decodifica |
|---|---:|---:|---:|---:|
| `logo-circuiti.webp` | 384 × 384 | 45 | 326.414 | 19,144 ms |
| `logo-full.webp` | 384 × 384 | 49 | 1.908.298 | 53,305 ms |
| `scritta-full.webp` | 900 × 79 | 16 | 180.236 | 5,216 ms |

La misura è una decodifica Pillow per sequenza, mediana di 12 passaggi. Tenere tutti i fotogrammi RGBA di un asset varrebbe rispettivamente 25,31, 27,56 e 4,34 MiB di soli pixel. È un limite superiore per un buffer di fotogrammi, non l'heap effettivo del player né un confronto contro i risvegli del logo corrente. Un futuro confronto deve riprodurre le stesse dimensioni visive, durata, pausa, pagina nascosta e compositing.

**Dati degli audit precedenti.** In 1.1.35 il logo visibile poteva costare circa 41–46% di un core e 480–490 wake-up/s su llvmpipe, con ~37 MB di layer, contro ~0,1% a riposo con luce disabilitata. La correzione Qt ha rimosso accumuli, tra cui 342 animazioni/5 MB nella prova di 150 schede. Il rapporto 1.1.37 documenta catture da 0,93 s per 20 grab (~46 ms ciascuna) in una prova senza GPU. Lo sfondo animato entra nello studio 1.1.34 con problemi a 64 MB di `/dev/shm`. Questi numeri storici descrivono configurazioni specifiche. [Audit 1.1.35](../../docs/review/performance-audit-1.1.35/studio-ike-performance-audit.md), [verifiche 1.1.36](../../docs/review/performance-audit-1.1.35/open-points-1.1.36.md), [benchmark 1.1.37](../../docs/review/speed-1.1.37/REPORT.md), [studio evolutivo](../../docs/review/evolution-1.1.37/REPORT.md)

## Le quattordici proposte

| ID | Disegno, collocazione e durata | Condizione reale e conflitti | Tecnologia / costo di integrazione e manutenzione |
|---|---|---|---|
| [CE-A](index.html#CE-A) Purge | Archivio che si frantuma in piccoli terminali nel pannello pulizia, 720 ms. La conferma parziale produce meno frammenti e lascia visibile l’archivio. Fallimento ed esito indeterminato lasciano l’archivio integro. | `app.clear_data` invia richieste Qt, rinvia alcuni dati al riavvio e può ignorare errori sui permessi. `window.clean_site` conta alcune richieste avviate, e un timeout o una scheda chiusa può produrre zeri. Serve esito verificabile per voce, con «richiesta inviata», «al riavvio» e «esito indeterminato». Nessuna ripetizione del toast o attesa aggiunta. | QPainter con massimo 24 geometrie e QVariant, locale al riepilogo. SVG adatto al disegno sorgente, raster moltiplica stati/palette. Alta / media. |
| [CE-B](index.html#CE-B) Core | Chip con piste a coppie, 950 ms, vicino allo stato degli aggiornamenti. | Solo verifica realmente avviata. Associare l'esito al canale e all'operazione (`check_app_update`, `_app_update_done`, `_lists_updated`), compresi esito parziale, assenza di canale e connessione fallita. Testo immediato quando disponibile, chip statico se ancora in corso. Il motore di sistema segue il gestore pacchetti. Nessun popup dai controlli automatici. | Piste QPainter predefinite, riuso animazioni Qt. SVG alternativo. raster richiede padding e asset per scala. Media / media. |
| [CE-C](index.html#CE-C) Scanner | Radar o scansione lineare da confrontare, 850 ms nella barra Ripara. | Consuma solo segnali già prodotti da `incompat.Diagnosis` e ancorati a documento/host. Mostra causa probabile, nessuna causa identificata, diagnosi in corso o indisponibile. Percorso MaximumWorkers riservato allo scudo. nessuna verifica inventata o variazione automatica delle protezioni. I risultati precedono l'animazione. | QPainter/track Qt nella riga. SVG adatto al radar, senza layer esteso. no raster tassonomico. Alta / media. |
| [CE-D](index.html#CE-D) Ghost | Tre segmenti ottagonali viola che chiudono il portale, 600 ms nella testata privata. | Dopo lo `show` di una nuova finestra privata realmente visibile, senza bloccare focus o click. Una sola volta per finestra, esclusi popup e finestre invisibili. Mantiene l'indicatore privato statico. | QPainter con path condivisi e palette `private_mix`, SVG per il contorno, nessun overlay a schermo intero. Bassa / bassa. |
| [CE-E](index.html#CE-E) Decode | Glifi sintetici che si ricompongono in una sigla di lingua, 500 ms, nel pannello Traduci. | Primo risultato valido nella vista corrente, da `_translation_reply`, una volta per sessione del documento. «Primi blocchi» non equivale a pagina completata. Limita la riproduzione al pannello aperto. Il contenuto, l'URL, il testo di origine e la traduzione restano fuori dal renderer decorativo. | QPainter con glifi precomposti e catalogo di sigle, SVG utile per prove. Evitare asset per ogni lingua e qualsiasi script grafico nelle pagine. Media / media. |
| [CE-F](index.html#CE-F) Vault | Lucchetto a segmenti con archetto articolato, 420 ms. | Solo dopo transizione `vault.unlocked` verificata. apertura del pannello immediata. `lock_vault` chiude il dialogo, quindi il feedback manuale di lock può vivere su un controllo rimasto visibile. Blocco da idle o schermo bloccato rimane silenzioso. Errori di autenticazione gestiti dalla UI esistente. | QPainter e transform dell'archetto. necessarie due direzioni ma una sola geometria. Bassa / bassa. |
| [CE-G](index.html#CE-G) Matrix | Quadrati laterali fuori dalla zona di rispetto, 380 ms. QR statico subito disponibile. | Nel codice esaminato la compatibilità con i QR riguarda siti esterni, senza un generatore QR nativo individuato. Il campione è un QR reale per `https://example.org/`. La futura funzionalità nativa e il suo generatore richiedono un incarico separato. Nessun filtro sul codice, scala intera per modulo e quiet zone bianca di almeno 4 moduli. | QPainter o SVG per la cornice, QR su una superficie indipendente. Asset raster condivisibile solo per ornamento. Alta con la nuova funzione / bassa per la cornice. |
| [CE-H](index.html#CE-H) Network | Impulsi lungo cinque archi della mappa ufficiale per 1.250 ms, a circa 18 FPS. | `ike:newtab`, una sequenza per istanza visibile, cancellata se passa in secondo piano. Sfondo invariato dopo la sequenza, nessun accesso di rete, dicitura «Mappa decorativa». Escluso quando si usa uno sfondo personale e da arbitrare con il logo. | SVG statico con pochi segmenti in overlay interno limitato, candidato Qt per confronto. No asset a tutto schermo animato. Alta / media. |
| [CE-I](index.html#CE-I) Data Transfer | Impulso di 300 ms solo sul tratto già riempito nella riga Download. | Prima transizione a trasferimento attivo o ripresa esplicita, fuori dalla callback percentuale. Vista download aperta, possibile soppressione se coincide con il volo. Il volo e il pop finale restano indipendenti. Nessuna percentuale inventata per i trasferimenti indeterminati. | Extend `ProgressDelegate`/QPainter, clip sul segmento, tempo condiviso tra righe attive. Bassa / bassa. |
| [CE-J](index.html#CE-J) Energy Switch | Impulso di 180 ms, in sincrono con la corsa iniziale della manopola da 120 ms. | Solo transizione a ON su switch visibile, taglio dentro la pista, tasto Space e RTL, nessun cambiamento di misura o aspetto statico, nessun rendering extra dopo i 180 ms. | `uistyle.paint_switch` con fase ricavata da un'unica animazione. Confronto pixel agli estremi. Bassa / bassa. |
| [CE-K](index.html#CE-K) Tab Restore | Una traccia si accende sul bordo di una scheda, 250 ms. | Solo dopo selezione e riscontro della transizione a `LifecycleState.Active` da Frozen/Discarded. Il flag `sleeping` nel `set_current` è azzerato prima della chiamata che può fallire. Evitare doppio segnale con indicatore di caricamento e `MarkGlide`. nessuna acquisizione o risveglio anticipato. | Disegno nei delegati orizzontale/verticale con repaint del solo rettangolo della scheda. Media / bassa. |
| [CE-L](index.html#CE-L) Bookmark Circuit | 1: piccolo circuito converge sulla stella. 2: ricostruzione del pop attuale, come riferimento. Un'azione 300 ms per il circuito. | Solo dopo aggiunta realmente persistita. La stella dà feedback neluno spazio minimo e resta il riferimento per immediatezza. Il circuito è più identificabile vicino alla stella e ha più rischi di sovrapporsi a campo URL/toast. Mai entrambi sullo stesso evento. | QPainter o `QIconEngine` riusando `pop_in`. SVG mantiene spigoli a diversi DPR. Bassa / bassa. |
| [CE-M](index.html#CE-M) Digital Seal | Segmenti si innestano attorno a tre piste, 400 ms nel gestore preferiti. | Prima operazione: esportazione preferiti dopo `Path.write_text` riuscita in `dialogs._export`. Eventualmente import completato, sostituendo un feedback ridondante. Escludere catture, download, password, verifiche e diagnosi. forma neutra priva di claim di sicurezza. | QPainter con due gruppi, SVG sorgente. Bassa / bassa. |
| [CE-N](index.html#CE-N) Kontrol HUD | Pad terminali in sequenza per 500 ms, lasciando subito leggibili conteggi e lunghezze. | Al primo render visibile della pagina interna. Confrontare direttamente con l'ingresso attuale da 450 ms, evitando di eseguire le due sequenze insieme. Nessun replay a scroll o refresh dati. Usare lato terminale logico RTL. | SVG/CSS su massimo 3–5 pad o pseudo-elementi, cancellazione alla disattivazione. Evitare raster di numeri o interi grafici. Media / bassa. |

### Altre idee

- **CE-O Workspace Coupler · 220 ms.** Due connettori si innestano ai margini dell'etichetta quando si completa un cambio di workspace. Riusare il tint dei workspace e la banda ridotta del marcatore. Il feedback aiuta quando gruppi diversi hanno schede simili. Una sola traccia se è già visibile il glissato. Difficoltà media, costo di manutenzione basso.
- **CE-P Split Link · 220 ms.** Due piste complementari si chiudono ai capi del divisore dopo l'apertura reale della seconda vista. Il disegno nel divisore distingue lo split da una navigazione normale. Niente snapshot o overlay sulla pagina. Difficoltà media, manutenzione bassa.
- **CE-Q Find Lock · 180 ms.** Due terminali si allineano a lato del contatore Trova sul passaggio da zero a un esito valido. Il feedback segue l'evento reale di ricerca e si accoda a nessun carattere digitato. Riuso di `find_pill`. prevale l'indicazione di nessun risultato se il conteggio torna a zero. Difficoltà bassa, manutenzione bassa.
- **CE-R Circuit Rest · revisione del logo esistente.** Fondere trail e pad in un singolo path parametrico a clip stretto, con una sola scia e senza duplicare il wordmark. Profilare accanto alla variante attuale e misurare se un'apertura one-shot soddisfa l'identità quando CE-H è scelto. Difficoltà e manutenzione medie.

### Classificazione editoriale

Valori 1–5, con 5 migliore. Prestazioni è **stima comparativa** del rischio a regime, combinata con i microbenchmark. P1 è la prima fase consigliata, P2 confronto progettuale, P3 dipendenza semantica o prova ad alto rischio.

| ID | Estetica | Utilità | Originalità | Prestazioni stimate | Priorità |
|---|---:|---:|---:|---:|---|
| CE-A | 5 | 5 | 4 | 4 | P3 |
| CE-B | 4 | 4 | 4 | 4 | P2 |
| CE-C | 5 | 5 | 4 | 4 | P3 |
| CE-D | 5 | 2 | 4 | 4 | P2 |
| CE-E | 4 | 3 | 4 | 4 | P2 |
| CE-F | 4 | 5 | 3 | 5 | P1 |
| CE-G | 4 | 2 | 3 | 5 | P3 |
| CE-H | 5 | 2 | 5 | 2 | P3 |
| CE-I | 3 | 3 | 3 | 5 | P2 |
| CE-J | 4 | 3 | 4 | 5 | P1 |
| CE-K | 4 | 5 | 4 | 5 | P1 |
| CE-L | 4 | 3 | 4 | 5 | P2 |
| CE-M | 4 | 3 | 4 | 5 | P2 |
| CE-N | 4 | 2 | 3 | 4 | P2 |
| CE-O | 4 | 4 | 4 | 5 | P2 |
| CE-P | 4 | 3 | 4 | 5 | P2 |
| CE-Q | 3 | 3 | 4 | 5 | P2 |
| CE-R | 4 | 3 | 3 | 3 | P3 |

## Tecnologie e misure

| Tecnologia | Qualità e fluidità | Risorse, compatibilità e manutenzione |
|---|---|---|
| QPainter vettoriale | Spigoli nitidi a DPR frazionario, palette dinamica, clip esatta. | Molto adatto agli effetti nativi circoscritti. Calcolare prima i path invarianti ed evitare allocazioni o operazioni di testo per frame. Il campione CE-I dimostra che il codice diretto Python/Qt non è automaticamente il più veloce della prova. |
| QVariantAnimation / QPropertyAnimation | Tempo, easing, integrazione con durata Plasma. QVariantAnimation guida il disegno. QPropertyAnimation è adatta a una proprietà già esistente. | Sono meccanismi di temporizzazione utilizzabili con più renderer. Il cap di repaint non garantisce da solo un cap dei risvegli. Confrontare con scheduling finito a 18/24/30 Hz quando il costo dei tick è significativo. |
| SVG statico con parti mosse | Ottimo allineamento e scalabilità. Adatto a terminali, percorsi e coordinate di mappa. | QtSvg e Chromium hanno semantiche di SVG parzialmente diverse. Conservare un set ristretto di primitive. Preferire template statico parsato una sola volta, aggiornando i pochi elementi interessati. |
| Fotogrammi precalcolati PNG | Alpha pieno e costo di presentazione basso a scala nativa. Serve una variante adeguata al DPR. | Serve scegliere tra decodifica in avvio e buffer persistente. I risultati mostrano consumi decodificati elevati, specie in H. Un asset cambia per ogni revisione di palette, tempo o stato. |
| Sprite sheet PNG | Un solo asset, alpha pieno e ritagli ripetibili. | L'atlante ha celle inutilizzate e una grande superficie decodificata. A DPR 2, l'atlante di H è persino più lento dei fotogrammi diretti e della prova vettoriale in questa configurazione. |
| WebP animato | Buona resa lossless e alpha con la possibilità di comprimere in modo efficiente. | Il plugin WebP di Qt installato risulta in `QMovie.supportedFormats`. Verificare anche la distribuzione target e riproduzione, stop e cleanup nel widget. La misura Pillow include decodifica e ricostruzione delle immagini, non GPU e presentazione. |
| APNG | Alpha pieno e contorni puliti. | Adatto alla distribuzione di anteprime web. In questo Qt `png` è tra i formati immagine, ma non tra i formati animati pubblicati da QMovie. Il campione H ha costo di decodifica e peso superiori a WebP. |
| GIF | Accesso ampio, buona per una bozza a pochi colori. | Palette indicizzata e trasparenza binaria, quantizzazione del tempo e dei colori. Il peso di H è competitivo ma i contorni non sono visivamente equivalenti. Evitare per la UI di produzione. |
| Infrastruttura I.K.E. | Leggibilità, palette, timing e precedenze coerenti con il browser. | Usare `effects.on/duration/paced`, le discipline di `CaptureMark` e disegno dentro il delegato. Per pagine interne, stesso gating di Qt e cancellazione esplicita sul lato pagina. Nessuna nuova dipendenza di runtime. |

### Raster Qt offscreen

Misura reale su Linux 6.18.64 x86-64, host AMD EPYC 9V74, tre CPU logiche visibili, in PyQt6/Qt 6.12.0 con backing store `QImage` premoltiplicato. Per ogni configurazione sono state eseguite 35 sequenze consecutive senza pacing. Le colonne sono millisecondi di CPU di processo per intera sequenza (mediana), a DPR 1. I fotogrammi SVG erano già parsati. PNG e sprite erano già decodificati. Le prove ridisegnano il rettangolo del campione, omettendo il costo dei widget, del motore web e del compositing. Il CSV riporta anche massimo CPU per frame, asset, dimensione in pixel, RAM, PSS e pagine di memoria condivise riportate da Linux. Queste ultime includono librerie e mapping del processo e non equivalgono alla memoria condivisa usata da WebEngine. Il valore 0 nella colonna buffer bitmap dei vettori indica assenza di una sequenza prerasterizzata aggiuntiva.

| ID | SVG Qt | PNG | Sprite |
|---|---:|---:|---:|
| A | 0,702 | 0,160 | 0,192 |
| B | 3,628 | 0,194 | 0,224 |
| C | 1,995 | 0,201 | 0,235 |
| D | 3,194 | 0,127 | 0,149 |
| E | 1,667 | 0,102 | 0,122 |
| F | 0,607 | 0,090 | 0,103 |
| G | 0,166 | 0,083 | 0,095 |
| H | 2,620 | 0,939 | 1,970 |
| I | 0,059 | 0,063 | 0,071 |
| J | 0,074 | 0,045 | 0,051 |
| K | 0,110 | 0,058 | 0,067 |
| L | 0,218 | 0,065 | 0,072 |
| M | 0,448 | 0,085 | 0,095 |
| N | 0,271 | 0,102 | 0,118 |

La prova QPainter diretta di CE-I è **0,113 ms** a DPR 1. Comprende la preparazione ad ogni frame della penna e dei colori e include l'overhead delle chiamate Python. I 10 fotogrammi PNG di I occupano 1.536.000 byte in RAM. Per CE-H a DPR 2, la mediana SVG/PNG/sprite vale **6,863 / 4,504 / 10,679 ms**. I buffer di PNG e sprite richiedono rispettivamente **88.473.600 / 92.160.000 byte**. [CSV raster](bench-raster.csv)

### Asset animati

Misura reale a DPR 1 con Pillow di sistema, 12 decodifiche sequenziali per asset. Valori qui in byte e ms CPU mediani, con alpha completo per WebP lossless e APNG. Le sequenze conservano la stessa sorgente geometrica. Il numero di immagini effettivamente codificate può ridursi se il codec unisce fotogrammi uguali. Tutti i 14 risultati sono nel CSV.

| ID | WebP byte / ms | APNG byte / ms | GIF byte / ms |
|---|---:|---:|---:|
| D | 46.616 / 1,893 | 108.019 / 3,446 | 30.020 / 3,112 |
| H | 96.686 / 9,338 | 281.157 / 31,872 | 61.208 / 23,589 |
| I | 1.294 / 0,510 | 1.814 / 0,589 | 1.311 / 0,778 |

CE-H mostra perché confrontare solo i byte su disco è fuorviante. La GIF è la più piccola delle tre e sul campione impiega quasi tre volte il CPU del WebP in decodifica, oltre a perdere l'alpha graduale. [CSV codec](bench-codecs.csv)

### Network a 1080p e 4K

Misura reale in Qt offscreen con 24 frame schedulati a 55 ms. In «1/9» si disegna la stessa geometria in una regione pari a un nono, caricando comunque un target grande quanto lo schermo. «Intera» è la sensibilità al ridisegno a schermo intero. I context switch volontari provengono da `getrusage` e sono riportati come tali. Il picco RSS è il massimo cumulativo di quel processo, influenzato dall'ordine delle prove, non un picco isolato per singola configurazione.

| Target e superficie | Pixel per frame | CPU totale | CPU media di un core | Picco CPU/frame | FPS effettivi |
|---|---:|---:|---:|---:|---:|
| 1080p · 1/9 | 230.400 | 19,408 ms | 1,53% | 1,622 ms | 18,18 |
| 1080p · intera | 2.073.600 | 29,958 ms | 2,36% | 1,454 ms | 18,16 |
| 4K · 1/9 | 921.600 | 27,289 ms | 2,16% | 1,358 ms | 18,17 |
| 4K · intera | 8.294.400 | 81,058 ms | 6,39% | 4,998 ms | 18,17 |

23 context switch volontari per sequenza, circa 18/s. Il picco RSS cumulativo è arrivato a 108.152 KiB. CPU in attesa, su 1,25 s: 0,682 ms prima e 0,179 ms dopo, con un context switch volontario per ciascuna attesa. Sono finestre troppo brevi per dichiarare equivalenza a riposo del browser. Un solo buffer ARGB 4K vale **31,64 MiB** teorici, senza contare copie o memoria del compositore. [Dati 4K e idle](bench-network.json)

### Network in Qt WebEngine, con rendering software

Ho caricato la galleria in un `QWebEngineView` isolato con profilo temporaneo e richieste esterne interdette. Qt ha usato il fallback software. Il benchmark allarga la mappa a 1.427 × 803 e 2.886 × 1.624 pixel, con DPR 1, usando lo stesso SVG della galleria. Dopo il warm-up alterna tre finestre attive e tre statiche da circa 1,6 s. Il campionamento a 100 ms include cinque processi. Una prima prova 4K vedeva solo il processo host, quindi è stata ripetuta a parte con la stessa copertura della prova 1080p.

| Prova | CPU mediana / finestra | CPU media mediana / core | Picco CPU / 100 ms | PSS, mediana dei picchi | PSS condivisa shmem, mediana dei picchi | Scritture SVG/s | Ritardo massimo timer Qt |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1080p · attivo | 640 ms | 40,0% | 68,4% | 305,3 MiB | 78,8 MiB | 17,64 | 2,38 ms |
| 1080p · statico | 70 ms | 4,4% | 20,0% | 301,9 MiB | 72,8 MiB | 0,00 | 0,99 ms |
| 4K · attivo | 1.870 ms | 116,8% | 156,0% | 422,5 MiB | 98,4 MiB | 17,48 | 11,45 ms |
| 4K · statico | 80 ms | 5,0% | 20,1% | 422,6 MiB | 98,4 MiB | 0,00 | 1,63 ms |

I campioni CPU includono la lettura di `/proc`, eseguita anche nella baseline. Le scritture SVG provengono da un osservatore DOM e misurano il ritmo del prototipo. Il ritardo della sonda del loop Qt è un indicatore di congestione, privo delle componenti di input e presentazione. Il PSS condiviso qui è `Pss_Shmem` dell'albero misurato e include la baseline del motore. I risultati indicano che l'aggiornamento dell'intero SVG della galleria su una grande superficie è troppo costoso come candidato all'integrazione. La proposta di produzione richiede percorsi persistenti e aggiornamenti confinati a poche regioni. [Dati 1080p](bench-webengine-1080.json), [dati 4K](bench-webengine-4k.json)

### Copertura, limiti e riproduzione

- Chromium headless ha verificato riproduzione e fotogramma dei 14 effetti, due varianti, tema chiaro, riduzione movimento, caricamento della risorsa QR, layout a 390 e 3.840 px, annullamento quando la scheda della galleria esce dall’area visibile e 150 riavvii rapidi. La versione HTML autonoma non richiede altri file. Il PNG campione è stato decodificato con zbar, che ha restituito `https://example.org/`. La prova usa un server temporaneo di loopback e dati fittizi. A 3.840 px si è verificato il layout, e in Qt offscreen si è misurato un target raster reale 4K.
- Hardware grafico dedicato assente (`/dev/dri` non esposto). GPU, VRAM, wake-up effettivi dal trace del kernel, latch di KWin, latenza input-to-present e comportamento dentro il browser ufficiale restano da misurare. WebEngine è stato verificato separatamente in software. I massimi CPU/frame e i context switch non sostituiscono questi strumenti.
- I confronti RSS/PSS prima e dopo 35 ripetizioni sono un controllo esplorativo su processi già caldi. Servono ancora prove lunghe con finestre/tab create e distrutte, `QObject.destroyed`, ID degli overlay, PSS e segmenti IPC, distinguendo leak da heap trattenuto. Le misure di memoria dei benchmark non attestano le soglie di produzione.
- Per riprodurre da radice repo con Qt già installato: `QT_QPA_PLATFORM=offscreen .venv/bin/python study/cyber-effects/bench.py`, poi la stessa invocazione con `bench-network.py`. Per `bench-codecs.py` usare `QT_QPA_PLATFORM=offscreen /usr/bin/python3 study/cyber-effects/bench-codecs.py` con Pillow di sistema. I tre comandi rigenerano i CSV/JSON. Per la prova WebEngine usare lo stesso ambiente Qt con `bench-webengine.py --width 1920 --height 1080 --output /tmp/ike-webengine-1080.json` e poi con 3840 × 2160 in un nuovo processo. Verificare che il numero di processi leggibili sia coerente fra prove. Per il controllo galleria lanciare `node study/cyber-effects/verify.cjs` con Playwright già disponibile in `NODE_PATH` e Chromium installato. Le dipendenze di misura non entrano nel browser.
- La suite ufficiale non è stata modificata né eseguita.

## Architettura e fasi dopo autorizzazione

1. **Contratto di presentazione.** Un solo effetto breve per superficie, alimentato da un evento emesso dopo la transizione reale. Payload minimo con esito enum e riferimenti alla superficie. Nessun contenuto di siti, dati di login o URL nei disegni. Preferenze individuali oltre a `ui_effects`, `effects.duration` e al risparmio. Se arriva un risultato, mostrare subito testo e controlli. La decorazione si può accorciare o annullare.
2. **Primi candidati Qt indipendenti.** Valutare CE-F, CE-J e CE-K separatamente con ritaglio al controllo, colori da palette e conservazione di focus/navigazione. Scegliere QVariant o una fase della transizione già presente. Guardie su visibilità effettiva, minimizzazione, cambio tab/workspace/configurazione. Cleanup sullo stesso percorso per fine, annullamento, sostituzione e distruzione. Nessun oggetto con callback attiva a riposo. Repaint limitato all'unione del rettangolo vecchio e nuovo o alla pista del controllo.
3. **Esiti verificati.** Servono prima le prove dei segnali per CE-A, B, C ed E. Granularità asincrona e casi sconosciuti espliciti. Far passare in parallelo i percorsi Kontrol/Maximum e la precedenza di Interference. Per CE-G serve una decisione sulla funzionalità QR. Valutare I, L e M come piccoli esperimenti separati, con esclusione reciproca dalle conferme già esistenti.
4. **Pagine interne.** Per CE-N, confrontare terminali con barre attuali e offrire un percorso unico. Per CE-H, mantenere la risorsa WebP statica e usare una regione trasparente limitata, testando lato Qt vs SVG con asset identico. Passare viewport, visibilità effettiva e durata alla sola pagina `ike:` con i meccanismi esistenti. Annullare immediatamente su `pagehide`, riduzione movimento, tab nascosta, finestra minimizzata o cambio sfondo. Arbitrare il primo impulso con il logo e rimuovere layer/listener/scheduling finiti al completamento.
5. **Verifica e decisione per ID.** Confronto A/B con effetti esistenti e con candidato disattivato, a Breeze Light/Dark, Wayland/X11, RTL, 100/125/150/200%, 1080p/4K, Instant, profilo energetico e accelerazione hardware/software. Rastrellare area e numero dei paint, tempo per frame da CPU, p50/p95 input-to-present, GPU, PSS/IPC condivisa e wake-up effettivi. Prove a riposo di più minuti prima/dopo e sessioni da almeno 150 ripetizioni con creazione/distruzione dell'owner. Stesso profilo/operazione per controllo e candidato, repliche alternate e dispersione riportata. Accettare solo differenze a riposo entro il rumore, zero frame quando nascosta/minimizzata, massimo 30 FPS effettivi sopra pagina e nessuna latenza artificiale o modifica alle protezioni. I benchmark qui sono una base per decidere quali ID portare a questo passo.

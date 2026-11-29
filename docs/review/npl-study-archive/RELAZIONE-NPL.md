# I.K.E. Native Privacy Layer (NPL): studio di fattibilità

Data: 28-29 novembre 2026. Base: **I.K.E. 1.1.33** (PR #249, ramo `claude/upbeat-archimedes-7qpavp`, commit `54c0ee1`), compilata con `makepkg` dal PKGBUILD e installata con pacman in un ambiente Arch Linux.

Solo studio: nessun commit, nessun ramo remoto, nessuna PR, nessun workflow avviato, nessuna modifica ad AUTOMAT. I prototipi e i risultati grezzi sono accanto a questo file:
- `prototipi/`;
- `risultati/`;
- la revisione indipendente: `REVIEW-FABLE.md`; le sue prove sono in `../review-fable/`.

Legenda:
- **[DIMOSTRATO]** = misurato in questo studio, e dove indicato rifatto dal revisore;
- **[SORGENTE]** = letto nel codice ma non misurato;
- **[IPOTESI]** = non verificato.

Questa è la **versione rivista dopo la revisione indipendente di Fable 5.2** (impegno alto). Tre conclusioni della prima bozza erano troppo ottimiste e le ho corrette (§24).

---

## 0. In breve, per il proprietario

- **L'NPL come immaginato non si può fare per intero con il Qt WebEngine ufficiale.**
  - Le "manopole" native del motore valgono per tutto il browser: non si possono regolare sito per sito.
  - Non sanno dare valori casuali diversi per sito.
  - Non arrivano ai valori più delicati: pixel di canvas e WebGL, audio, nome della scheda grafica.
  - Questi restano compito dell'EPL, cioè lo script di I.K.E. nelle pagine.
- **Una parte piccola funziona davvero, ed è utile.**
  - **Numero di core.** Il motore stesso può dichiarare 8 core in **tutti** i contesti: pagina, iframe, ogni worker, anche i service e shared worker che l'EPL non raggiunge. Lo fa senza togliere potenza e senza codice JavaScript. È dimostrato e rifatto dal revisore.
  - **Lingua.** La stessa in tutti i contesti si può ottenere, ma è uno scambio e non un guadagno puro. Ha due trappole da risolvere prima (§16).
- **I font e la versione del browser: NO.** L'idea della prima bozza ("lo stesso elenco di font dappertutto con fontconfig", "mostrare la versione completa vera") ridurrebbe la protezione.
- **Shared worker a Maximum.** Oggi sono rifiutati. Ho trovato un modo per farli partire dalla copia protetta di I.K.E. e tenerli condivisi fra le schede del sito, e il motore lo permette (dimostrato).
  - Il prototipo però ha **punti deboli seri**, trovati dal revisore: un sito può leggere il nome segreto e manometterlo, alcuni messaggi si perdono, con le schede in primo piano può creare due istanze.
  - Si possono correggere, ma **non basta ancora per cambiare Maximum**: serve un secondo passo di studio dentro il vero EPL.
  - Il secondo passo vale la pena: la prova sui 44 siti mostra che **Telegram Web non funziona a Maximum proprio perché i suoi shared worker vengono rifiutati** (§12-bis).
- **Compatibilità**: la leva dei core non cambia l'esito di nessuno dei 44 siti, né a Kontrol né a Maximum.
- **Service worker dei siti: restano non proteggibili** entro i tuoi vincoli. Il revisore ha cercato altre strade e non ne ha trovate.
- **Velocità**: Speedometer 3.1 dà lo stesso punteggio (circa 13,4) per motore senza modifiche, Off, Balanced, Kontrol e Maximum, dentro il rumore della misura. Le leve native non aggiungono processi.
- **Raccomandazione: procedere parzialmente, in piccolo** (§23):
  - sì alla leva dei core, con alcune tue decisioni;
  - lingua solo dopo aver risolto le trappole;
  - il condivisore come secondo studio;
  - no a font e versione;
  - no ai service worker a Maximum.

---

## 1. Valutazione complessiva della fattibilità

| Parte dell'idea NPL | Esito | Prova |
|---|---|---|
| Normalizzare valori prima dei contesti | **Fattibile per pochi valori, e solo uguali per tutti i siti**: core, lingua, fuso, quota, versione del kernel | [DIMOSTRATO] §9.2 |
| Randomizzazione coerente per sito fatta dal motore | **Non fattibile**: nessuna leva nativa accetta un valore per sito; il rumore integrato in Chromium non si attiva in Qt | [DIMOSTRATO] y6, [SORGENTE] |
| Proteggere canvas, WebGL e audio in modo nativo | **Non fattibile** senza modificare Chromium; Brave lo fa modificando Blink | [SORGENTE] |
| Nome della scheda grafica in modo nativo | Solo con un trucco dei driver Mesa: **scartato** (§7) | [DIMOSTRATO] y7 |
| Font uguali ovunque con fontconfig | **Non ottenibile senza perdere protezione** (§7) | revisione W1 |
| Proteggere i worker irraggiungibili con sole leve native | **Solo in parte**: core, lingua, fuso e quota sì; pixel, scheda grafica e font no | [DIMOSTRATO] |
| Shared worker da file a Maximum con protezione equivalente | **Condivisione: dimostrata. Protezione equivalente: non ancora** (prototipo vulnerabile) | [DIMOSTRATO] §8.3, revisione §4 |
| Service worker del sito a Maximum con protezione equivalente | **Non fattibile** entro i vincoli | §7, confermato dal revisore |
| Consumo aggiuntivo quasi nullo per lo strato nativo | Sì | §13 |

La regola che resta valida:

> **Costanti uguali per tutti → motore (NPL). Rumore diverso per sito → EPL.**

Ma le costanti utili sono poche: **l'NPL non è un nuovo componente, è un piccolo insieme di impostazioni**.

---

## 2. Analisi dell'architettura attuale (1.1.33)

Fonti: lettura del codice della 1.1.33 (`risultati/epl-inventory.md`) e misure con la sonda (§8.1).

**Come funziona l'EPL oggi**
- **Lo script.** Un solo script (`ike/resources/fingerprint.js`, circa 4.350 righe, 241 KB) entra in ogni documento e frame all'apertura, nel mondo della pagina (`shields.py:1658-1760`).
- **Il seme.** Il seme del rumore è `sha256(chiave_di_sessione | sito_principale)`. La chiave è casuale, a 128 bit, una per profilo e per sessione.
- **Worker creati dal testo della pagina.** Ricevono un preludio di circa 58 KB.
- **Worker dedicati da file.** A Kontrol e Maximum partono da una copia protetta.
- **Shared e service worker da file.**
  - Kontrol li lascia girare e lo dice nello scudo;
  - Maximum li rifiuta;
  - Balanced li lascia girare con i valori reali.
- **La vera garanzia di Maximum** (osservazione del revisore). È il **controllo delle richieste** in `shields.py`: blocca ogni richiesta che il motore classifica come worker, shared worker o service worker. Per questo una pagina non può avviare direttamente il file del sito.
- **Già nativo oggi** (`ike/app.py:1709-1792`):
  - `--lang`;
  - `StaticStorageQuota` e `ReduceUserAgentDataLinuxPlatformVersion`;
  - partizione delle connessioni, QUIC;
  - Attribution e Topics spenti;
  - l'elenco dei font consentiti tramite fontconfig, ai livelli globali Kontrol e Maximum;
  - `TZ` (facoltativo).

**Misure sulla 1.1.33** [DIMOSTRATO]
- Arch, sandbox attiva nei renderer: `Seccomp:2`, `NoNewPrivs:1`. Il revisore l'ha verificato sui renderer di I.K.E. in funzione; nei file `out-ike-*.json` il campo "sandbox" è vuoto per un difetto del mio script di lettura.
- Due caricamenti per livello (Balanced uno solo).

| Livello | Pagina e iframe | Worker dedicati (file, blob, annidati) | Worker module e data | Shared e service worker da file |
|---|---|---|---|---|
| Off, Compatibility | valori reali | reali | reali | reali |
| Balanced | protetti | **file e annidati reali**, blob protetti | module reale; data protetto con un seme suo | **reali** |
| Kontrol | protetti | protetti, coerenti con la pagina | **protetti ma con un seme diverso a ogni caricamento** | **reali**: scheda grafica vera, 13 font invece di 4, versione `140.0.7339.264` invece di `140.0.0.0` |
| Maximum | protetti | protetti | come Kontrol | **rifiutati** |

**Incoerenze della 1.1.33** [DIMOSTRATO, rifatte dal revisore]
1. **Lingua.** Shared e service worker dicono `["en-US"]` mentre la pagina dice `["en-US","en"]`, a ogni livello.
2. **GPC.** `navigator.globalPrivacyControl` c'è nella pagina e manca in tutti i worker (da Compatibility in su).
3. **Font a Kontrol.** 4 nella pagina, 13 negli shared e service worker; per `local()`, nessuno contro DejaVu e Liberation.
4. **Worker module e data a Kontrol e Maximum.** Il rumore del canvas cambia a ogni caricamento. Per i data è voluto; per i module è un limite già scritto (SECURITY.md, V-3).
5. **Versione completa a Kontrol.** `140.0.0.0` nella pagina, `140.0.7339.264` negli shared e service worker. A Maximum quei contesti non partono, quindi l'incoerenza non c'è.

**Non coperto dall'EPL né dallo studio iniziale** (trovato dal revisore): `PressureObserver` esiste in pagina, worker dedicati e shared. `--disable-blink-features=ComputePressure` lo toglie in tutti i contesti. Va deciso (§22).

---

## 3. Risultati della ricerca nel sorgente di Brave

Studiato: `brave/brave-core` al commit `1922673406d2a0a1dfe2c854e17a1b2345876e03` (28/11/2026, 1.102.48, Chromium 159). Dettagli in `risultati/brave.md`. Prova pratica: Brave 1.100.59 (Chromium 158) con la stessa sonda (`risultati/out-brave.json`).

**Come funziona**
- Ogni sito ha un gettone casuale da 128 bit, combinato con uno nuovo a ogni avvio; le finestre private sono separate.
- Il gettone viene letto **dentro Blink, in C++**: ogni worker è coperto senza iniettare nulla.
  - i dedicati usano il gettone del sito principale;
  - shared e service worker quello della propria origine.
- **Tutte** le tecniche di Brave sono modifiche a Chromium o Blink. Con il Qt WebEngine ufficiale si possono solo reimplementare le idee.

**Cosa fa il livello normale (l'unico che gli utenti hanno)**
- **Livello rigido nascosto.** Il livello "rigido" è nascosto dietro un flag spento, con note per rimuoverlo.
- **Canvas.** Circa 512 bit cambiati, scelti con un HMAC dei pixel; il costo resta fisso anche su canvas grandi.
- **WebGL.** In Balanced nome reale e `readPixels` senza rumore (confermato: pixel identici al motore senza modifiche).
- **Audio.** Fattore 0,999-1,0.
- **Core.** Fra 4 e il valore reale.
- **Memoria.** Fra 4 e il valore reale.
  - La prova ha dato 16 GB: per Chromium 158 è un valore normale, perché lo stesso Chromium 158 lo dichiara (lo ha misurato il revisore).
  - Il limite a 8 vale solo per Chromium 140, il motore di I.K.E.
  - Correggo la prima bozza, che lo chiamava "innaturale".
- **Schermo.** Arrotondato a una misura standard.
- **Lingua.** Una sola lingua.
- **Font.** Su Arch **nessun filtro**.
- **Worklet.** Nessuna protezione per AudioWorklet e PaintWorklet. Qui la 1.1.33 fa di più, con il guadagno sugli ingressi.

**Cosa prendere da Brave**
- Valori uguali per lo stesso sito in tutti i contesti.
- Rumore stabile nella sessione.
- Eccezioni per superficie e non per sito intero (la sua lista remota ha 19 regole, 7 sul canvas).
- Costo fisso del rumore.

**Cosa non prendere:** gli oggetti finti che falliscono i controlli di tipo (versione iOS di Brave).

**Licenza.** MPL-2.0, che vale file per file. Reimplementare da una descrizione non richiede la MPL.

---

## 4. Risultati della ricerca in Qt WebEngine e Chromium

**Versioni** [DIMOSTRATO]:
- `qt6-webengine 6.140.0-2` (Chromium 140.0.7339.264, correzioni di sicurezza fino a 157.0.8103.50);
- `qt6-base 6.12.1`, `python-pyqt6-webengine 6.140.1`, `mesa 26.3.1`, `fontconfig 2.18.4`, `icu 78.3`, Python 3.14.10.

**Sorgenti letti:** qtwebengine `v6.140.0`, qtwebengine-chromium `140-based` (`853695a`). Dettagli in `risultati/chromium-qt.md`.

Le funzioni Blink valgono per tutto il processo, quindi anche per worker e worklet. Un nome sbagliato viene **ignorato in silenzio**: ogni leva va provata.

| Leva | Effetto misurato | Contesti | Stato |
|---|---|---|---|
| `--enable-blink-features=ReduceHardwareConcurrency` | `hardwareConcurrency` = 8 | **tutti**, shared e service compresi | [DIMOSTRATO] y1, y2, rifatto dal revisore |
| `--enable-blink-features=ReduceScreenSize` | schermo = area della pagina, anche nelle media query CSS | pagina e frame | [DIMOSTRATO] y3, non raccomandato (§6) |
| `StaticStorageQuota`, `ReduceUserAgentDataLinuxPlatformVersion` | quota = uso + 10 GiB; nessuna versione del kernel | tutti | [DIMOSTRATO] (già in I.K.E.) |
| `--lang` + una sola lingua nel profilo + intestazione completata dall'intercettore | lingua uguale ovunque | tutti | [DIMOSTRATO] z3. Il revisore l'ha rifatto con `it-IT`: anche `Intl` coincide, e l'intestazione arriva corretta su 16 tipi di richiesta (preflight CORS, WebSocket, beacon, `fetch` dentro shared e service worker) |
| `TZ` | fuso orario | tutti, AudioWorklet compreso | [DIMOSTRATO] |
| `FONTCONFIG_FILE` | elenco dei font del motore | tutti | [DIMOSTRATO] |
| `setHttpUserAgent` | stringa UA | tutti | [DIMOSTRATO] |
| `QWebEngineClientHints` | versione completa e altri valori | pagina e dedicati, **non** shared e service; cambia l'ordine dei marchi | [DIMOSTRATO] |
| `--disable-blink-features=ComputePressure` | toglie `PressureObserver` | tutti | [DIMOSTRATO dal revisore] |
| `ReadingFromCanvasEnabled=false` | blocca il canvas 2D con un errore; non tocca WebGL né shared e service | parziale | [DIMOSTRATO], scartato |
| `CanvasNoise`, `CanvasInterventions` | **nessun effetto** in Qt | - | [DIMOSTRATO] |
| `--disable-features=FontSrcLocalMatching` | **peggiora**: `local()` trova più font | - | [DIMOSTRATO] |
| `--user-agent=...` | Client Hints **vuoti** | - | [DIMOSTRATO], scartato |
| `--disable-accelerated-2d-canvas` | cambia il canvas | - | **vietato** (toglie l'accelerazione) |
| Variabili Mesa `force_gl_renderer` / `force_gl_vendor` | nome della GPU sostituito ovunque | tutti | [DIMOSTRATO], scartato |
| `taskset` | core dichiarati = core assegnati | tutti | **vietato** (toglie potenza) |
| `--force-effective-connection-type`, `--disable-blink-features=UserAgentClientHint` | nessun effetto in Qt | - | [DIMOSTRATO dal revisore] |
| `--font-render-hinting=none`, `--disable-lcd-text`, `--force-color-profile=srgb` | nessun cambiamento qui (senza hardware vero la prova non è conclusiva) | - | revisore |
| `deviceMemory` | nessuna leva (Chromium 140 lo limita a 8) | - | [SORGENTE] |
| WebGPU | in I.K.E. spento dal suo stesso parametro (`WebGPUService`); qui nessun adattatore | - | [DIMOSTRATO] senza GPU |

**Classificazione**
- **API ufficiali e stabili**: UA, Accept-Language, `QWebEngineClientHints`, intercettore, permessi, fontconfig, `TZ`, `--lang`.
- **Funzioni interne configurabili, da sorvegliare** (non "stabili", possono cambiare): `ReduceHardwareConcurrency`, `ReduceScreenSize`, `ComputePressure`, `StaticStorageQuota`, `ReduceUserAgentDataLinuxPlatformVersion`.
  - Il sorgente di `ReduceHardwareConcurrency` ha una nota per rendere il numero variabile in futuro (`TODO(435582603)`).
- **Morte in Qt**: `CanvasNoise`, `CanvasInterventions`, FingerprintingProtectionFilter.
- **Troppo fragili**: variabili Mesa, `gpu-testing-*`, `--user-agent`.

**Causa dei vuoti di Qt** (trovata dalla ricerca, confermata dal revisore)
- Qt non implementa `UpdateRendererPreferencesForWorker`: è per questo che shared e service worker non ricevono le lingue del profilo.
- `GetUserAgentMetadata()` restituisce un valore fisso del motore: è per questo che non ricevono i Client Hints del profilo.
- Sono due piccole omissioni di Qt, non di Chromium.

---

## 5. Architetture alternative individuate

| # | Architettura | Esito |
|---|---|---|
| A | NPL come nell'ipotesi (normalizzazione + randomizzazione nativa) | Solo una piccola parte della normalizzazione esiste |
| B | **Poche impostazioni native (core, poi forse lingua) + EPL com'è** | **Raccomandata** |
| C | Un profilo Qt per ogni sito | Scartata: i parametri restano globali, si rompono gli accessi tra siti, shared e service non seguono il profilo |
| D | Un secondo processo I.K.E. per Maximum | Scartata: un processo permanente in più, memoria doppia |
| E | Canale DevTools (Worker Guard) | Esclusa dalla tua decisione |
| F | Proxy che riscrive il codice dei worker | Esclusa: serve intercettare l'HTTPS |
| G | Reindirizzare lo script dei service worker | Impossibile: il motore rifiuta i service worker reindirizzati o da blob; Qt non ha un modo per riscrivere le risposte (in questa versione non esiste neppure la classe per farlo) |
| H | **Condivisore degli shared worker** (copia protetta condivisa) | Condivisione dimostrata; protezione equivalente non ancora; **secondo passo di studio** |
| I | **Segnalare a Qt le due omissioni** (`UpdateRendererPreferencesForWorker`, `GetUserAgentMetadata` fisso) | Strada ammessa e gratuita, proposta dal revisore. Se Qt le correggesse, lingua e Client Hints diventerebbero coerenti anche in shared e service senza trucchi |
| J | Un "sostituto" di service worker a Maximum: `register()` riesce ma il codice del sito gira in un worker normale protetto, senza intercettare le richieste | Considerata (dal revisore). Ha un'enorme superficie da emulare. Ha senso solo se la campagna mostra siti che si rompono **solo** perché `register()` fallisce |

---

## 6. Tecniche realmente utilizzabili

| Superficie | Proposta | Note |
|---|---|---|
| Numero di core | **NPL**: `ReduceHardwareConcurrency`; l'EPL legge il valore e mette il suo getter solo come ripiego | Decisioni tue: a quali livelli (vedi §22) |
| Lingue | **NPL, solo ai livelli globali Kontrol e Maximum**, e solo dopo aver risolto le due trappole del §16 | A Maximum oggi l'incoerenza non c'è (shared e service non partono) |
| Fuso, quota, versione del kernel | NPL (com'è oggi) | - |
| Versione completa | **EPL com'è oggi** (ridotta) | La prima bozza proponeva quella vera: ritirato |
| Font | **EPL com'è oggi** (filtro JavaScript + elenco fontconfig) | Limite noto da scrivere: nei service worker a Kontrol i font visibili sono "consentiti ∩ installati" |
| GPC nei worker dedicati | EPL (correzione: `defineProperty` su `WorkerNavigator`) | In shared e service non si può |
| `PressureObserver` | Da decidere: EPL o `--disable-blink-features=ComputePressure` | Chrome 140 lo ha, quindi toglierlo crea una differenza |
| Canvas, WebGL, audio, VideoFrame, WebCodecs | EPL | Nessuna alternativa nativa |
| Schermo | EPL (com'è oggi) | `ReduceScreenSize` funziona, ma dà la misura della finestra, che il codice di I.K.E. considera peggiore di una misura comune |
| Shared worker da file | Secondo passo di studio (condivisore) | Maximum resta "rifiutato" finché non sarà provato |
| Service worker da file | Nessuno | Rifiutati a Maximum |

---

## 7. Tecniche scartate e motivazioni

- **Rumore nativo di Chromium**: non funziona in Qt [DIMOSTRATO]; servono parti di Chrome che Qt non crea [SORGENTE].
- **Nome della GPU con Mesa**: vale solo per i driver Mesa e altera le correzioni del motore per i driver difettosi. Rischio per stabilità, sicurezza e accelerazione; è un'intercettazione fragile del driver.
- **Affinità della CPU, `--disable-accelerated-2d-canvas`**: vietati (tolgono potenza o accelerazione).
- **`--user-agent`**: Client Hints vuoti.
- **`FontSrcLocalMatching`**: peggiora.
- **`ReadingFromCanvasEnabled=false`**: blocca invece di proteggere.
- **`QWebEngineClientHints` per la versione completa**: non raggiunge shared e service e cambia l'ordine dei marchi.
- **Font uguali ovunque con fontconfig** (prima bozza, ritirata): fontconfig non sa *nascondere un font al rilevamento lasciandolo per il disegno*, mentre le maschere JavaScript sì. Restano due sole possibilità, entrambe sbagliate:
  - tagliare l'elenco ai 4 nomi mostrati: si perdono emoji e caratteri cinesi, giapponesi e coreani, e cambia l'interfaccia di I.K.E.;
  - togliere le maschere: le pagine vedrebbero 12-13 font, diversi da utente a utente. È una riduzione della protezione.
- **Versione completa vera** (prima bozza, ritirata): a Maximum non c'è incoerenza da sanare, quindi mostrarla toglierebbe solo una protezione da te decisa il 20/11.
- **Service worker protetti**: nessuna strada ammessa.
  - Qt non riscrive le risposte e non ha la classe per farlo.
  - I service worker non possono essere blob né reindirizzati.
  - `QWebEngineScript` non entra nei worker.
  - Le estensioni di Qt non hanno `chrome.scripting` né `chrome.debugger`.
  - Un modulo Rust o C++ avrebbe gli stessi accessi di JavaScript.
- **Rust o C++**: nessun vantaggio dimostrabile. Le leve sono parametri già scritti in Python.

---

## 8. Prototipi realizzati

Tutto in `prototipi/`. Niente è nel repository.

**8.1 Sonda multi-contesto** (`collect.js`, `probe.html`, `frame.html`, `dw.js`, `nw.js`, `shw.js`, `sv.js`, `mw.mjs`, `aw.js`, `pw.js`, `server.py`)

Legge gli stessi valori in 12 posti: pagina, iframe di un altro sito, dedicato da file, annidato, blob, data, module, shared, service, AudioWorklet, PaintWorklet.

Esecutori:
- `run.py`: motore senza modifiche;
- `ike_run.py`: I.K.E. installato;
- `probe-brave.js`: Brave.

Difetto noto: la lettura dello stato della sandbox salta i renderer; va corretta prima di usarla in CI.

**8.2 "1.1.33 + NPL"** (`fingerprint-npl-prototype.diff`): `ReduceHardwareConcurrency` attivo e i due getter dei core tolti. Il tentativo di aggiungere GPC nei worker con `getter()` non ha effetto: serve `defineProperty`.

**8.3 Condivisore degli shared worker** (`hub*.html`, `hubtabs.py`, `hubproto.js`, `hubprototest.py`)
- Copia blob protetta dello shared worker, resa trovabile dagli altri documenti del sito (canale con nome segreto + Web Locks), così il motore collega tutte le schede alla stessa istanza.
- **Limite del prototipo**: il suo "preludio" è una sola riga di prova; il vero preludio di I.K.E. non è mai stato eseguito dentro uno shared worker condiviso.

---

## 9. Risultati sperimentali

**Ambiente**
- Container Arch Linux aggiornato al 28/11/2026, utente senza privilegi, sandbox attiva.
- Xvfb 1920×1080, Mesa llvmpipe: **nessuna scheda grafica vera**, quindi tutti i risultati legati alla GPU (impronte del canvas, y5, y7) valgono solo per questo ambiente.
- `--ignore-gpu-blocklist` solo per avere WebGL; 4 vCPU.

**9.1 Motore senza modifiche** [DIMOSTRATO]: i 12 contesti danno valori identici.

**9.2 Leve native** [DIMOSTRATO]: tabella del §4 (`exp2.out`, `exp3.out`, `out-x*`, `out-y*`, `out-z*`).

**9.3 Font, con 5 famiglie in più installate** [DIMOSTRATO, rifatto]
- **Off**: 17 font ovunque.
- **Kontrol**: pagina 4, shared e service 13. Roboto, Inter, Fira e Ubuntu nascosti ovunque; Cantarell visibile nei worker.

**9.4 "1.1.33 + NPL"** [DIMOSTRATO, rifatto a Kontrol]
- 8 core in tutti i contesti a Kontrol, shared e service compresi, senza getter.
- A Maximum shared e service non partono.

**9.5 Condivisore**

| Prova | Risultato |
|---|---|
| Seconda scheda con lo stesso indirizzo blob | stessa istanza [DIMOSTRATO, rifatto] |
| Creatore chiuso, poi una nuova scheda | stessa istanza [DIMOSTRATO, rifatto] |
| Tutti chiusi | errore → istanza nuova [DIMOSTRATO, rifatto] |
| 4 schede insieme (pagine nascoste) | una sola istanza [DIMOSTRATO, rifatto] |
| **Schede visibili, una impegnata per 600 ms** | **due istanze** (il motore normale: una) [revisore] |
| **Un sito legge il nome segreto con `navigator.locks.query()` e risponde lui** | **la seconda scheda riceve il file del sito non protetto** [revisore] |
| **Un sito sostituisce `Promise.prototype.then`** | **ottiene il costruttore originale e quindi un worker non protetto**; il controllo delle richieste di Maximum non lo ferma, perché il file arriva come "script" [revisore] |
| `ReadableStream` trasferito | **perso** (nel motore normale arriva) [revisore] |
| Script mancante | **nessun evento di errore** (nel motore normale sì) [revisore] |
| Politica di sicurezza dello script (`connect-src 'none'`) | **ignorata**: il worker eredita quella del documento. Vale **già oggi per i worker dedicati da file della 1.1.33** e non è scritto in SECURITY.md [revisore] |
| Politica che consente i blob ma non l'import | **nessun worker e nessun errore** [revisore] |
| Iframe di terze parti, altri profili | **separati** per sito principale: nessuna fuga [revisore] |

**9.6 Brave 1.100.59** [DIMOSTRATO] (`out-brave.json`; sulla macchina ospite, come root e senza sandbox: conta solo per coerenza e comportamento del rumore)
- Contesti tutti coerenti.
- Canvas stabile nella sessione.
- WebGL reale.
- Memoria 8 o 16 secondo la sessione (normale per Chromium 158).
- Schermo 1440×900, una lingua, GPC in tutti i worker.

---

## 10. Matrice delle superfici

Legenda: ✓ protetto o coerente · ✗ reale o incoerente · — non esiste · N = nativo · E = EPL.

| Superficie | 1.1.33 pagina e dedicati | 1.1.33 shared/service (Kontrol) | Proposta pagina e dedicati | Proposta shared/service (Kontrol) |
|---|---|---|---|---|
| Core | ✓ E (4/8 per sito) | ✗ reale | ✓ N (8) | ✓ N (8) |
| Memoria | ✓ E (8) | Chromium 140 la limita già a 8 | invariato | invariato |
| Lingue | ✓ E | ✗ diversa | ✓ N (se decisa) | ✓ N (se decisa) |
| Fuso | ✓ N (se scelto) | ✓ N | ✓ N | ✓ N |
| Font | ✓ E (4) | ✗ consentiti ∩ installati | invariato | ✗ (limite noto) |
| UA | ✓ | ✓ | ✓ | ✓ |
| Versione completa | ✓ E (ridotta) | ✗ vera | invariato | ✗ (limite noto, si risolve solo con la correzione di Qt) |
| Kernel, quota | ✓ N | ✓ N | ✓ N | ✓ N |
| Rete | ✓ E | ✗ valori di base del motore (rtt 0, downlink circa 10 con piccolo rumore di Chromium) | ✓ E | ✗ |
| Canvas, WebGL | ✓ E | ✗ | ✓ E | ✗ |
| Audio, AudioWorklet | ✓ E | — | ✓ E | — |
| Schermo JS | ✓ E | — | ✓ E | — |
| Schermo nei fogli di stile | ✗ reale | — | invariato | — |
| GPC | pagina ✓, worker ✗ | ✗ | ✓ anche nei dedicati | ✗ |
| `PressureObserver` | ✗ non trattato | ✗ | da decidere | da decidere |

A **Maximum** la colonna shared/service non esiste: quei contesti non partono.

---

## 11. Matrice della protezione dei worker

| Contesto | 1.1.33 Kontrol | 1.1.33 Maximum | Proposta Kontrol | Proposta Maximum |
|---|---|---|---|---|
| Dedicato inline, blob, annidato | protetto | protetto | invariato | invariato |
| Data | protetto, seme proprio | idem | invariato | invariato |
| Dedicato da file | protetto (copia) | protetto | invariato | invariato |
| Dedicato da file con CSP che rifiuta i blob | **non protetto** | rifiutato | non protetto, ma 8 core | rifiutato |
| Module da file | seme diverso a ogni caricamento | idem | da correggere nell'EPL [IPOTESI] | idem |
| Shared da file | **non protetto** | **rifiutato** | non protetto, ma 8 core (condivisore: secondo studio) | **rifiutato** (finché il condivisore non sarà provato) |
| Service worker | **non protetto** | **rifiutato** | non protetto, ma 8 core | **rifiutato** |
| AudioWorklet | guadagno sugli ingressi | idem | invariato | invariato |
| PaintWorklet | nessuna superficie leggibile | idem | invariato | invariato |

Verifiche richieste dal brief:
- **Siti, profili, private.** La separazione per sito principale di shared worker, lock e canali l'ha provata il revisore. Le leve native sono uguali per tutti, quindi non collegano siti.
- **Cambio di livello.** Le leve native cambiano solo al riavvio, come oggi `--lang` e fontconfig.
- **Worker già attivi, schede sospese.** Invariati rispetto alla 1.1.33.
- **CSP e Trusted Types.** Restano i punti delicati del condivisore (§9.5).

---

## 12. Compatibilità con i siti

- **Metodo**: lo strumento della campagna del 28/11 (`tests/compat/`, 44 siti, Dark Engine attivo, filtri reali), **con la sandbox attiva**. Diversamente dall'originale, ho tolto `--no-sandbox` dal suo esecutore.
- **Confronto**: 1.1.33 contro 1.1.33 + `ReduceHardwareConcurrency`, a Kontrol e Maximum. Risultati nel §12-bis.
- **Non provati sui siti**:
  - lingua unica: serve una modifica a `shields.py`;
  - condivisore: non integrato.
- **Limiti comuni a ogni browser**: traffico da data center, nessun account, nessun pagamento.

### 12-bis. Risultati della prova di compatibilità [DIMOSTRATO]

- 44 siti per ogni configurazione, Dark Engine attivo, filtri reali, sandbox attiva, utente senza privilegi.
- Tabella completa: `risultati/compat-matrix.md`; dati per sito: `../npl/compat-out/`.

| Configurazione | ok | parziale | non funziona | blocco del data center |
|---|---|---|---|---|
| Kontrol 1.1.33 | 30 | 3 | 10 | 1 |
| Kontrol 1.1.33 + leva dei core | 30 | 3 | 10 | 1 |
| Maximum 1.1.33 | 27 | 5 | 11 | 1 |
| Maximum 1.1.33 + leva dei core | 27 | 5 | 11 | 1 |

- **La leva nativa dei core non cambia l'esito di nessun sito**, né a Kontrol né a Maximum: verdetti identici sito per sito.
- **I 10 siti che non funzionano** a entrambi i livelli sono:
  - Discord, YouTube, Vimeo (pagina e player), Dailymotion player, RaiPlay diretta, Bitmovin, eBay, Outlook, Claude;
  - sono gli stessi con e senza la leva;
  - dipendono da questo ambiente: data center, nessuna GPU, video software, accesso negato ai sistemi automatici. La campagna del 28/11 li aveva già classificati così; non li ho rianalizzati.
- **Fra Kontrol e Maximum cambiano solo tre siti**: WhatsApp (ok → parziale), Telegram Web K (ok → non funziona), Telegram Web A (ok → parziale).
  - È l'effetto atteso della regola della 1.1.33: Maximum rifiuta i worker del sito che non si possono proteggere.
  - Il registro delle richieste bloccate a Maximum mostra la causa:
    - **Telegram Web K**: rifiutati due **shared worker** (`index.worker-…js`, `crypto.worker-…js`);
    - **Telegram Web A**: rifiutato lo **shared worker** `sharedState.worker-…js`;
    - **WhatsApp**: nessun worker nel registro; la causa del "parziale" non è stata indagata.
  - Questo risponde in parte alla domanda del §22, passo 5: almeno un servizio molto usato si rompe a Maximum **solo** per i suoi shared worker. È proprio il caso che il condivisore vuole risolvere, quindi il secondo studio ha un valore concreto.

---

## 13. Consumo di risorse

**Speedometer 3.1** [DIMOSTRATO, ricalcolato dal revisore]: copia locale, 5 giri alternati (`perf1.tsv`).

| Configurazione | Media ± deviazione |
|---|---|
| Motore senza modifiche | 13,46 ± 0,68 |
| I.K.E. Off | 13,72 ± 0,42 |
| Balanced | 13,40 ± 0,52 |
| Kontrol | 13,38 ± 0,63 |
| Maximum | 13,46 ± 0,74 |

Le differenze stanno dentro il rumore. Con 5 giri si possono escludere solo differenze sopra l'8% circa.

**Strato nativo:** zero processi in più, nessun codice per pagina (si tolgono due getter).

**Condivisore:** circa 75 ms al primo messaggio con le schede visibili, circa 0,9 s con le schede nascoste. Con il nuovo schema consigliato (§22) i tempi andranno rimisurati.

**Non misurato** (senza hardware vero):
- Basemark;
- GPU, scorrimento, video;
- molte schede;
- PSS dettagliata.

---

## 14. Miglioramenti prestazionali

**Nessuno misurabile.** Il solo risparmio certo (due getter in meno) è trascurabile. L'idea di togliere le maschere dei font è ritirata (§7). L'NPL rende I.K.E. **più coerente**, non più veloce.

---

## 15. Nuovi rischi di sicurezza

- **Leva dei core**: nessun privilegio nuovo, sandbox intatta.
- **Condivisore**, nella forma del prototipo, **non è sicuro**: fuga del nome segreto, avvelenamento, costruttore originale ottenibile (§9.5). Ogni strada verso il costruttore originale diventa uno shared worker non protetto a Maximum. Va riprogettato (§22) prima di qualsiasi uso.
- **Politica di sicurezza dello script** ignorata dalla copia protetta: vale già oggi per i worker dedicati da file. Va deciso e scritto in SECURITY.md (§22).

---

## 16. Possibili regressioni

- **Core fissi a 8**:
  - niente più variazione 4/8 per sito;
  - un PC con 4 core (l'Ivy Bridge) ne dichiara 8 e un sito può avviare troppi thread;
  - un PC con 16 core ne dichiara 8 e i siti ne usano meno.
  - Il parametro è globale, quindi vale anche per i siti a Off e per Google, PayPal e Stripe, che I.K.E. lascia intatti. Questo tocca la regola "le pagine non devono vedere I.K.E. fuori dalle protezioni scelte" e, sui PC con più di 8 core, la regola "non ridurre la potenza reale". **Decisione tua** (§22).
- **Lingua unica, le trappole trovate dal revisore**:
  1. A Balanced e Off taglierebbe la tua lista "Lingue per i siti" alla prima voce: va limitata a Kontrol e Maximum.
  2. Le richieste che I.K.E. lascia intatte di proposito (servizi Google sensibili, PayPal e Stripe) uscirebbero con la sola `it-IT`, perché l'intercettore si ferma prima di toccarle. Sono proprio i siti più sensibili a un browser insolito.
  3. La pagina direbbe `["it-IT"]` con l'intestazione `it-IT,it;q=0.9`: una coppia che non è né Chrome né Brave. È uno scambio, non un guadagno puro.
- **"Nothing gets worse"**: leggerà i cambiamenti voluti come peggioramenti. Le basi sono tier B e vanno registrate di nuovo a mano.

---

## 17. Impatto sulla manutenzione

- **Leva dei core**: una voce in `ike/app.py` (tier B) e una lettura con ripiego nell'EPL.
- **Lingua**: più lavoro (profilo, intercettore, eccezioni per i siti lasciati intatti).
- **Condivisore**: centinaia di righe difensive, non un centinaio come scritto nella prima bozza. Si stima confrontandolo con l'involucro esistente dei worker.
- **Rischio principale**: le funzioni Blink non stabili possono cambiare. Il motore ignora in silenzio un nome che non conosce, quindi servono verifica e ripiego (§18).

---

## 18. Integrazione con AUTOMAT (rivista)

Riassunto di AUTOMAT: `risultati/automat-notes.md`.

**Chi può toccare cosa**
- Tutto tranne `fingerprint.js` è tier B: parametri in `ike/app.py`, test, file di regole in `ike/resources/`, `engine-features.py`, basi di "Nothing gets worse", `inventory.py`.
- **Nessuna IA lo introdurrà o lo riparerà.** È lavoro di Claude o di una persona, da mettere in conto.

**Ripiego basato sul numero reale**
- Python conosce il numero reale di core e lo passa all'EPL.
  - Se il valore nativo coincide con quello reale (e il reale non è 8), la leva è sparita: l'EPL rimette il suo getter e lo scudo lo dice.
  - Se il valore nativo è diverso dal reale, la leva funziona: si usa il valore nativo, qualunque numero scelga una versione futura di Chromium.
- I test controllano "uguale in tutti i contesti, e diverso dal reale quando il test fissa i core a un altro numero" (nel test si può usare `taskset`, nel prodotto no), non il numero 8 scritto.

**Colori dei test**
- "Leva sparita, ripiego attivo" = **passa con un avviso** nella lista della firma, non un test rosso.
- Rosso solo se i contesti della pagina non concordano.
- Altrimenti, dopo un aggiornamento di Arch, AUTOMAT si bloccherebbe su un guasto di tier B che nessuna IA può riparare.

**Test negativo:** va fatto su un contesto senza ripiego (shared o service worker a Kontrol), altrimenti il ripiego lo fa passare anche senza la leva.

**`engine-features.py`:** oggi cerca solo `BASE_FEATURE(...)`. Va esteso a `runtime_enabled_features.json5`, dove stanno queste funzioni Blink, e ai nomi Blink già usati (`PRIVACY_OFF_BLINK`, oggi non controllati).

**Verifica assoluta:** si estende `tests/test_fp_coverage.py` con il valore atteso per ogni contesto. Gira anche nelle prove Arch settimanali e in quelle di `[testing]`, dove "Nothing gets worse" non vede i cambiamenti del motore.

**Condivisore:** è codice che "si collega all'esterno" (worker, lock, canali). `fix-guard.py` rifiuta proprio questo tipo di modifiche dalle IA, quindi in pratica andrà mantenuto a mano.

**Costo su GitHub Actions:** circa 30 s per livello dentro i job esistenti. Nessun workflow nuovo.

**Esercitazione "flag-gone"** (già proposta in `docs/automat/SCENARIOS.md`): toglie la leva e verifica che il ripiego intervenga.

---

## 19. Sostenibilità a lungo termine

- **Leva dei core**: sostenibile con verifica e ripiego.
- **Lingua**: sostenibile solo dopo aver sistemato le trappole.
- **Condivisore**: usa API standard e stabili. La parte difficile è la difesa contro la pagina, che va mantenuta a mano.

**Condizioni per riaprire lo studio:**
- Qt offre un modo per riscrivere le risposte (QTBUG-61071);
- Qt corregge le due omissioni sui worker (da segnalare, §22);
- Chromium rende disponibile in Qt il suo rumore del canvas.

---

## 20. Confronto finale

| | Brave (normale) | I.K.E. 1.1.33 (Maximum) | Proposta (Maximum) |
|---|---|---|---|
| Contesti coperti | tutti (modifiche a Blink) | pagina, frame, dedicati, blob; shared e service rifiutati | uguale; shared protetti solo dopo il secondo studio |
| Coerenza fra contesti | completa | completa nei contesti che partono | uguale, con meno getter (core nativi) |
| Canvas | rumore | rumore (anche VideoFrame ed encoder) | invariato |
| WebGL | reale | identità fissa + rumore | invariato |
| AudioWorklet | nessuna protezione | guadagno | invariato |
| Font su Arch | nessun filtro | filtro | invariato |
| Rilevabilità del codice | nulla (C++) | getter JavaScript | un getter in meno |
| Velocità (qui) | non misurata | = motore senza modifiche | = (atteso) |

A **Kontrol** la proposta migliora la coerenza dei core (e, se decisa, della lingua) anche negli shared e service worker che girano non protetti.

---

## 21. Codice sorgente dei prototipi

In `prototipi/`, 24 file:
- `collect.js`, `run.py`, `ike_run.py`, `show.py`;
- `hubproto.js`, `hubprototest.py`;
- `fingerprint-npl-prototype.diff`;
- `probe-brave.js`.

Le prove d'attacco del revisore sono in `../review-fable/`.

---

## 22. Piano di un'eventuale implementazione (rivisto)

**Decisioni tue prima di iniziare**
1. **Core a 8 dal motore.**
   - (a) Sempre, anche a Off e sui siti lasciati intatti.
   - (b) Solo quando il livello globale è Balanced o superiore. Con un riavvio al cambio, come già per i font.
   - Il mio consiglio: (b).
   - Inoltre: va bene perdere la variazione 4/8 per sito?
2. **Lingua.** Coerenza ovunque, solo a Kontrol e Maximum, con l'intestazione completata anche per i siti lasciati intatti: questo modifica una regola del 1.1.14. **Oppure** lasciare com'è, con il limite noto "service e shared worker a Kontrol dicono solo la prima lingua". Il mio consiglio: lasciare com'è, finché Qt non corregge l'omissione.
3. **Politica di sicurezza degli script dei worker.** La copia protetta fa girare il worker con la politica del documento invece che con quella dello script. Accade già oggi per i dedicati da file. Accettarlo e scriverlo in SECURITY.md, **oppure** far leggere prima la politica dello script e rifiutare quando ne ha una sua.
4. **`PressureObserver`**: toglierlo (`ComputePressure`), proteggerlo nell'EPL o lasciarlo.

**Passi**
1. **Leva dei core**, con il ripiego basato sul numero reale. Più GPC nei worker dedicati e la correzione della lettura della sandbox nella sonda.
2. **Verifica assoluta e AUTOMAT**: `test_fp_coverage.py` esteso, test negativo sugli shared e service worker a Kontrol, `engine-features.py` esteso al file json5, "leva sparita" = avviso, esercitazione "flag-gone", basi di "Nothing gets worse" registrate di nuovo.
3. **Segnalare a Qt le due omissioni** (lingue e Client Hints dei worker). È un'azione pubblica: la faccio solo con il tuo permesso.
4. **Secondo passo di studio sul condivisore**, dentro il vero EPL:
   - registro su Web Lock condivisi e autenticati (HMAC), senza canale e senza attese;
   - risposta del preludio sulla porta invece dei timer;
   - costruttore originale protetto come nell'involucro esistente, copia revocata subito;
   - errori ripetuti come quelli del motore;
   - tutte le prove d'attacco del revisore come test permanenti;
   - module, Trusted Types, frame di terze parti, finestre private, schede visibili, nascoste e impegnate.
   - Solo se tutto passa: proposta di consentire a Maximum gli shared worker protetti.
5. **Sul tuo PC, prima di qualsiasi firma**: GPU vera (NVIDIA proprietaria e Mesa) e una sessione reale con un sito che usa uno shared worker. Più la domanda: "quali siti si rompono a Maximum *solo* per shared o service worker?". Se sono pochi, il condivisore potrebbe costare più di quanto vale.

---

## 23. Raccomandazione motivata

**Procedere parzialmente, in piccolo.**

- **Sì**: la leva nativa dei core (`ReduceHardwareConcurrency`), con il ripiego e la tua decisione 1. È l'unico guadagno nativo solido: coerenza in tutti i contesti, zero costi, nessun rischio nuovo, nessun sito cambiato su 44.
- **Forse**: la lingua coerente, solo a Kontrol e Maximum e solo dopo aver sistemato le trappole. Altrimenti è meglio aspettare la correzione di Qt.
- **Secondo studio**: il condivisore degli shared worker. È l'unica strada trovata per consentire a Maximum worker oggi bloccati senza canali privilegiati, e servirebbe subito a Telegram Web. Il prototipo però non è ancora sicuro. **Maximum resta com'è finché non sarà provato.**
- **No**: font uniformati con fontconfig, versione completa vera, nome della GPU con Mesa, qualsiasi soluzione per i service worker a Maximum.
- **No**: l'NPL come grande componente nativo che sostituisce l'EPL. Le parti importanti (canvas, WebGL, audio, rumore per sito) restano possibili solo con l'EPL. Un componente nuovo renderebbe I.K.E. più complesso, non migliore.

---

## 24. Revisione indipendente (Fable 5.2, impegno alto)

Testo completo: `REVIEW-FABLE.md`. Il revisore ha rifatto le prove principali nell'ambiente Arch, come utente senza privilegi e con la sandbox attiva.

- **Confermato**: le misure sono oneste e si ripetono, nessun risultato inventato o contraddetto. In particolare:
  - core a 8 ovunque;
  - lingua coerente (anche con `it-IT` e su 16 tipi di richiesta);
  - incoerenze della 1.1.33;
  - condivisione delle istanze;
  - separazione per sito;
  - sandbox attiva;
  - scarti tecnici;
  - "service worker impossibili".
- **Corretto in questa versione**:
  - font uniformi (non ottenibile);
  - "protezione equivalente" del condivisore (non dimostrata, prototipo vulnerabile);
  - versione completa vera (riduce la protezione);
  - "16 GB innaturali" di Brave (normale per Chromium 158);
  - lingua sotto-specificata (due trappole);
  - tempi del condivisore misurati con schede nascoste;
  - piano AUTOMAT ottimista;
  - lacune nelle prove (lettura della sandbox, un solo caricamento a Balanced).
- **Aggiunto**:
  - il controllo delle richieste come vera garanzia di Maximum;
  - le segnalazioni a Qt;
  - il sostituto di service worker come opzione da valutare;
  - `PressureObserver`;
  - la politica di sicurezza degli script dei worker;
  - le basi di "Nothing gets worse";
  - i PC vecchi e quelli con molti core.
- **Verdetto del revisore**:
  - leva nativa: avanti, ridotta;
  - condivisore: promettente, secondo passo di studio;
  - service worker a Maximum: no;
  - nessun meccanismo vietato usato.

---

## Fonti principali

- **I.K.E. 1.1.33** (`54c0ee1`):
  - `ike/resources/fingerprint.js` (961-972 core, 1072-1101 lingue e schermi, 1930-1940 preludio dei worker, 2474, 3095-3112, 3244-3298);
  - `ike/app.py` 1575-1792;
  - `ike/fontallow.py`, `ike/shields.py`, `ike/config.py` (`_engine_language`);
  - `docs/review/worker-guard-study.md`, `engine-privacy-study.md`, `web-compat-2026-11.md`;
  - `tests/test_fp_coverage.py`.
- **Chromium 140** (qtwebengine-chromium `140-based` `853695a`):
  - `runtime_enabled_features.json5` (ReduceHardwareConcurrency 3945, ReduceScreenSize 3952, CanvasInterventions 849, FontSrcLocalMatching 2445);
  - `navigator_concurrent_hardware.cc`;
  - `base/system/sys_info_posix.cc`;
  - `components/embedder_support/user_agent_utils.cc` 669-711;
  - `fonts/skia/font_cache_skia.cc` 276;
  - `approximated_device_memory.cc`.
- **Qt WebEngine** `v6.140.0`: `src/core/content_browser_client_qt.cpp:1072`, `src/core/client_hints.cpp:161`.
- **Brave**: brave-core `1922673406d2a0a1dfe2c854e17a1b2345876e03`; binario 1.100.59 (repository apt ufficiale di Brave).
- **Speedometer**: WebKit/Speedometer `release/3.1`.

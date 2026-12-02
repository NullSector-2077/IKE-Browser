# I.K.E. Translation Engine — studio di fattibilità e progetto tecnico

*powered by CTranslate2*

Data dello studio: 2026-12-02. Versione di I.K.E. analizzata: 1.1.38 (ramo `main`).
Versione di CTranslate2 di riferimento: 4.9.1 (2026-11-22).
Stato: **solo studio**. Nessun codice del browser modificato, nessun workflow avviato, nessuna PR.

> Nota sulla lingua: questo documento è in italiano perché è scritto per il proprietario
> e per la prossima conversazione. Le regole del repository (CLAUDE.md) vogliono la
> documentazione del repository in inglese: se una parte entra in `docs/`, va tradotta.

---

## 0. Come leggere questo documento

Ogni dato numerico porta un'etichetta. Le etichette non vanno confuse fra loro:

| Etichetta | Significato |
|---|---|
| **[MISURA-C]** | Misurato in questo studio, nel container cloud (Intel Xeon 2,1 GHz, 4 vCPU con AVX-512, 16 GB, Python 3.13, CTranslate2 4.9.1 da PyPI). **Non è un PC vecchio e non è I.K.E.**: è solo il motore isolato. |
| **[UPSTREAM]** | Letto nella documentazione o nel codice sorgente ufficiale (CTranslate2, Firefox, Hugging Face, Arch Linux). |
| **[STIMA]** | Ragionamento teorico; va misurato. |
| **[DA VERIFICARE]** | Ipotesi plausibile non controllata in questo studio. |

Riepilogo in una riga: **il progetto è fattibile**. Il motore è veloce anche senza AVX2
(misura C con istruzioni limitate a SSE4.1: 48 frasi in 0,28 s), il processo separato
si spegne davvero e restituisce tutta la RAM, i modelli "tiny" di OPUS-MT pesano 20 MB.
La parte difficile non è l'inferenza: è **rimettere il testo tradotto dentro l'HTML**
(link e grassetti dentro le frasi) senza rompere le pagine.

---

## 1. Analisi dell'implementazione attuale

### 1.1 Come funziona oggi

I.K.E. **non ha un traduttore proprio**. La traduzione è un "rinvio" a servizi web esterni.

| File | Elemento | Ruolo |
|---|---|---|
| `ike/translate.py` | `PAGE`, `TEXT`, `DEFAULT_URL` | Indirizzi dei servizi: Google Translate (predefinito dalla 1.1.6), Yandex, indirizzo personalizzato; per il testo selezionato DeepL, Google, Lingva. |
| `ike/translate.py` | `page_url(cfg, page, lang, src)` | Costruisce l'indirizzo che mostra la pagina tradotta (`translate.google.com/translate?sl=…&tl=…&u=<pagina>`). |
| `ike/translate.py` | `text_url(which, text, lang, src)` | Indirizzo del servizio di testo con la selezione (max `TEXT_MAX` = 3000 caratteri). |
| `ike/translate.py` | `original(url)` | Riconosce una pagina tradotta (`*.translate.goog`, `translated.turbopages.org`, …) e ricava l'originale. |
| `ike/translate.py` | `always()`, `set_always()` | Siti "traduci sempre" (`translate_sites`, max 200). |
| `ike/translatepanel.py` | `TranslatePanel` | Pannello del pulsante fisso "Traduci" (1.1.33): lingua della pagina (`<html lang>` letto con `runJavaScript` nell'`ApplicationWorld`), da→a, pulsante principale, "Mostra la pagina originale", scelta del servizio (`ServiceCard`), pulsanti DeepL/Google/Lingva, interruttore "traduci sempre questo sito". |
| `ike/translatepanel.py` | `languages()`, `language_name()` | Elenco lingue = lingue dell'interfaccia di I.K.E. + inglese. |
| `ike/features.py` (mixin della finestra) | `translate_page()` (r. 1376) | Prende la vista corrente e fa `v.load(QUrl(target))`: **la scheda naviga sul dominio del servizio**. |
| `ike/features.py` | `translate_allowed()` (r. 1392) | Al primo uso chiede il consenso: "l'indirizzo della pagina andrà a un servizio esterno". |
| `ike/features.py` | `translate_target()`, `translate_text()`, `show_original()`, `translate_always()` | Lingua di arrivo; testo selezionato in una nuova scheda; ritorno all'originale (`view.translate_skip`); traduzione automatica dei siti scelti (mai in finestra privata). |
| `ike/window.py` | `act_tb_translate` (r. 747), `show_translate_panel()` (r. 2709), `_url_changed()` (r. 2390 → `translate_always(view)`) | Pulsante fisso nella barra degli strumenti; aggancio alla navigazione. |
| `ike/contextmenu.py` | r. 221 | Voce "Traduci pagina…" del menu contestuale. |
| `ike/config.py` (tier A) | `translate_url`, `translate_confirmed`, `translate_service`, `translate_target`, `translate_sites` | Impostazioni. |
| `ike/dialogs.py` | r. 990, 2269 | Campo "Servizio di traduzione" nelle Impostazioni (indirizzo personalizzato). |
| `ike/ikeextensions.py` | `_ext("translate", …)` | La funzione si può spegnere (`ext_on("translate")`). |
| `tests/test_translate_bar.py` | 6 test | Indirizzi dei servizi, originale, siti sempre tradotti, posizione del pulsante, finestra privata. |
| `README.md` | tabella "External services" | Elenca Google/Yandex/indirizzo personale e DeepL/Google/Lingva. |

### 1.2 Perché apre siti esterni come Google Traduttore

1. I.K.E. non contiene alcun motore di traduzione (lo dice il messaggio di `translate_allowed()`).
2. Qt WebEngine **non include** il componente di traduzione di Chromium (la barra
   "Tradurre questa pagina?" e lo script `element.js` di Google che Chrome inietta
   in un mondo isolato): Qt lo esclude dalla build. Non c'è nulla da "accendere".
3. Quindi l'unico modo era passare **l'indirizzo** della pagina a un servizio che scarica
   e riscrive la pagina da sé: Google risponde da `<sito>.translate.goog`, Yandex da
   `translated.turbopages.org`. La scheda **lascia il sito originale**: cookie, sessione,
   pagine private o con login non funzionano, e il servizio vede l'indirizzo.
4. Per il testo selezionato, il testo finisce nell'indirizzo di una nuova scheda
   (DeepL lo legge dal frammento `#…`).

### 1.3 Cosa si riutilizza e cosa si sostituisce

| Componente | Decisione | Motivo |
|---|---|---|
| Pulsante fisso `act_tb_translate` e `_show_panel("translate", …)` | **Riutilizzare** | Punto d'ingresso già deciso dal proprietario (1.1.33). |
| `TranslatePanel` (struttura, `title_row`, `link_button`, `Switch`, stile KDE) | **Riutilizzare ed estendere** | Coerente con gli altri pannelli. Riorganizzarlo **richiede il permesso del proprietario** (CLAUDE.md). |
| `_ask_language()` (lettura di `<html lang>` nel mondo isolato) | **Riutilizzare** | Diventa il primo segnale del rilevamento lingua. |
| `languages()`, `language_name()`, `translate_target()` | **Riutilizzare** | La lista delle lingue di arrivo diventa "lingue con modello disponibile". |
| `translate_sites`, `set_always()`, regola "mai in finestra privata per il salvataggio" | **Riutilizzare** | Stessa semantica per la traduzione automatica locale. |
| `translate_page()` | **Sostituire il percorso predefinito** | Oggi carica un URL esterno; il nuovo percorso inietta lo script di traduzione nella scheda. |
| `translate_allowed()` (consenso per l'invio esterno) | **Tenere solo per i servizi esterni** | Il motore locale non invia nulla: niente dialogo. |
| `show_original()` / `original()` | **Affiancare** | Locale: ripristino dei nodi originali senza ricaricare; esterno: invariato. |
| `translate_text()` (nuova scheda) | **Affiancare** con un popup locale | La traduzione della selezione diventa locale; i servizi esterni restano un'opzione. |
| Servizi esterni (`PAGE`, `TEXT`) | **Non rimuovere** | ROADMAP: "no feature removed". Diventano alternative facoltative, il predefinito diventa locale. Toglierli è una decisione del proprietario. |

### 1.4 Integrare senza regressioni

- Il nuovo motore entra come **un servizio in più** (`translate_service = "local"`), predefinito
  solo per le installazioni nuove o dopo una scelta esplicita del proprietario; le
  impostazioni esistenti restano valide (`service()` già gestisce valori vecchi).
- Nessun file del motore viene caricato finché la traduzione locale non viene usata
  (import pigri, come fa già `translatepanel.py` con `_translate_factory`).
- I sei test di `tests/test_translate_bar.py` restano; se ne aggiungono altri.
- Nessuno script nuovo nelle pagine finché l'utente non traduce (vedi §8).

### 1.5 Punti dell'architettura più adatti all'integrazione

1. `ike/window.py::_url_changed()` → dove oggi c'è `translate_always(view)`: il punto
   per la traduzione automatica e per il "resta tradotto" fra pagine dello stesso sito.
2. `ike/window.py` cambio scheda (`current_view()`) → priorità alla scheda attiva.
3. `QWebEnginePage.scripts()` **per pagina** (non per profilo): lo script di traduzione
   si aggiunge solo alle schede tradotte e si toglie al ripristino.
4. Il `QWebChannel` già creato da `ike/passwords.py::attach()` (mondo 1,
   `page.setWebChannel(channel, WORLD)`) con `window.__ikeBridge` congelato in
   `ike/resources/passwords.js`: **una pagina può avere un solo web channel**, quindi
   la traduzione deve registrare un secondo oggetto su quello stesso canale (vedi §9.3).
   Sono file tier A: modifica solo additiva, con PR di Claude approvata dal proprietario.
5. `ike/dialogs.py`, sezione `"translation"` (già apribile con `open_settings("translation")`)
   → gestione dei modelli.

---

## 2. Studio delle tecnologie upstream

### 2.1 Firefox (verificato sul codice sorgente, `mozilla-firefox/firefox`, ramo main, dicembre 2026) [UPSTREAM]

File letti: `toolkit/components/translations/content/translations-document.sys.mjs`
(6987 righe), `translations-engine.sys.mjs`, `translations-engine.worker.js`,
`actors/TranslationsParent.sys.mjs`, `actors/TranslationsEngineParent.sys.mjs`.

**Processi e motore**
- Processo padre: `TranslationsParent` (decide, scarica i modelli da Remote Settings,
  gestisce le preferenze). Processo della pagina: `TranslationsChild` + `TranslationsDocument`.
- **Un processo "inference" singleton**, creato e distrutto a richiesta
  (`TranslationsEngineParent`, JSProcessActor). Dentro, un motore per coppia di lingue,
  ognuno in un **Web Worker** con Bergamot (Marian compilato in WebAssembly).
- Comunicazione **diretta** pagina↔motore con un `MessageChannel`; il padre concede le
  porte (modello a capacità: una pagina compromessa può solo ciò che il padre le ha dato).
- **Spegnimento**: `CACHE_TIMEOUT_MS = 15_000` — ogni motore muore dopo 15 s senza
  `keepAlive`; quando non restano motori il processo viene distrutto. La pagina ricrea
  motore e porte al volo se serve.
- **Supporto CPU**: `detectSimdSupport()` valida un piccolo modulo WASM SIMD; se fallisce,
  la funzione non viene offerta.
- **Pivot**: `PIVOT_LANGUAGE = "en"`; se manca un modello diretto, due passaggi (fr→en→it).
- Il servizio Bergamot ha `cacheSize: 0`: la cache sta nel documento, non nel motore.

**Pagina (TranslationsDocument)**
- **Quattro IntersectionObserver**: contenuto e attributi × "nella vista" (`rootMargin 0%`)
  e "oltre la vista" (`150% 50%` per il contenuto, `100% 50%` per gli attributi). I nodi
  nella vista vanno a priorità massima, quelli vicini a priorità minore.
- Uno **scheduler** adatta il ritmo delle richieste alla velocità del motore.
- **Cancellazione in ogni fase** fino alla scrittura nel DOM: scheda nascosta, scorrimento
  lontano, cambio di priorità, contenuto mutato.
- **Aggiornamenti DOM raggruppati**: `DOM_UPDATE_INTERVAL_MS = 25`, con il MutationObserver
  in pausa durante le scritture (niente cicli).
- **Cache**: max 5000 voci, scadenza 10 minuti.
- **Esclusioni**: `CODE, KBD, SAMP, VAR, MATH, EMBED, OBJECT, IFRAME, NOSCRIPT, STYLE,
  SCRIPT, TEMPLATE, TEXTAREA, HEAD…`, `translate="no"`, `.notranslate`, elementi con
  `lang` diverso da quello del documento.
- **Attributi tradotti**: `alt`, `aria-label`, `placeholder` (solo input/textarea), `title`, altri.
- **Struttura HTML**: manda a Bergamot l'`innerHTML` del blocco con `isHTML: true`;
  Bergamot reinserisce i tag usando gli **allineamenti** del modello; il risultato viene
  analizzato con `DOMParser` e i **nodi originali vengono riutilizzati**
  (`data-moz-translations-id`) per non perdere gli event listener.
- **Shadow DOM**: usa `openOrClosedShadowRoot`, una API **riservata al codice del browser**
  (vede anche le shadow root chiuse).
- Imposta `document.documentElement.lang` sulla lingua di arrivo.
- Lingua: attributo `lang` + identificazione su un campione di testo (modello di tipo fastText).

**Modelli di Firefox** [UPSTREAM, `mozilla/translations`]
Studenti Marian "tiny", "base", "base-memory": encoder Transformer, **decoder SSRU**
(`transformer-decoder-autoreg: rnn`, `dec-cell: ssru`), quantizzazione intgemm 8 bit,
shortlist lessicale. Licenza del repository dei modelli: MPL-2.0.

### 2.2 Chrome, Chromium, Brave, altri [conoscenza pubblica, non riverificata sul sorgente in questo studio]

| Browser | Come traduce | Rilevanza per I.K.E. |
|---|---|---|
| Chrome | Cloud Google: inietta `element.js` in un **mondo isolato** dedicato; lingua rilevata in locale (CLD3, poi un modello TFLite). Da Chrome 138 esiste anche una "Translator API" con pacchetti di lingua **sul dispositivo**, solo in Chrome (non in Chromium), libreria chiusa. | L'idea del mondo isolato coincide con `ApplicationWorld` di Qt. Nient'altro riutilizzabile. |
| Chromium | Stesso codice, ma senza chiavi API Google la traduzione non funziona. Qt WebEngine non include questo componente. | Spiega perché I.K.E. non ha nulla di nativo. |
| Brave | Traduzione di Chromium instradata tramite i server proxy di Brave (dietro c'è un servizio cloud). [DA VERIFICARE i dettagli attuali] | Non locale: non è un modello. |
| Vivaldi, Opera | Servizi su server propri (Lingvanex). [DA VERIFICARE] | Non locale. |
| Edge | Microsoft Translator (cloud). | Non locale. |

**Conclusione**: fra i browser diffusi, **solo Firefox traduce davvero in locale** con un
progetto aperto e documentato. È il riferimento.

### 2.3 Cosa adottare, adattare, migliorare (con CTranslate2 e Qt WebEngine)

| Tecnica di Firefox | Per I.K.E. | Perché |
|---|---|---|
| Processo di inferenza singleton creato su richiesta | **Adottare** | Requisito del proprietario; con CT2 è un processo Python separato (QProcess). |
| Spegnimento dopo inattività (15 s per motore) | **Adattare**: 30 s per il processo intero, 15 s col risparmio batteria | Misura C: riavvio a caldo ≈ 0,13 s; il processo intero si spegne, non solo il modello (§7.4). |
| Porta diretta pagina↔motore | **Non applicabile** | In Qt non c'è un canale diretto pagina↔processo esterno: si passa dal processo principale (QWebChannel → Python → pipe). Costo aggiunto: pochi ms. |
| 2 livelli di IntersectionObserver + scheduler + cancellazione | **Adottare** | Le API web sono le stesse (Chromium). |
| DOM a lotti ogni 25 ms con observer in pausa | **Adottare**, con `requestAnimationFrame` come limite superiore | Evita cicli e riduce le chiamate dell'observer del Dark Engine. |
| HTML mandato al motore (`isHTML`) | **Non applicabile così** | CT2 non gestisce l'HTML. **Misura C**: i tag nel testo vengono rovinati (`<b>` → `<0x3C>b>`). Serve una proiezione via allineamenti fatta da noi (§9.6). |
| `DOMParser` + riuso dei nodi | **Migliorare**: niente parser, si scrivono solo i nodi di testo esistenti | Nessuna stringa HTML entra mai nella pagina: injection impossibile per costruzione. |
| `openOrClosedShadowRoot` | **Non disponibile** | Solo shadow root **aperte** (`element.shadowRoot`). Limite reale. |
| Pivot sull'inglese | **Adottare come fallback** | Per le coppie senza modello diretto (vedi §4). |
| Cache nel documento, motore senza cache | **Adottare** + piccola cache LRU nel coordinatore per profilo | Il motore resta senza stato: niente fughe fra profili. |
| Controllo SIMD prima di offrire la funzione | **Adottare**: controllo `sse4_1` in `/proc/cpuinfo` | I binari CT2 richiedono SSE4.1 (§5). |
| Modelli di Firefox | **Non riutilizzabili** (§4.5) | Decoder SSRU non supportato da CT2. |

---

## 3. Architettura raccomandata

### 3.1 Schema

```
┌──────────────────────── PROCESSO PRINCIPALE DI I.K.E. (Python, PyQt6) ───────────────────────┐
│                                                                                             │
│  TranslatePanel / pulsante  ──►  TranslationManager (ike/localtranslate.py, import pigro)    │
│                                   • coda con priorità (scheda attiva > visibile > vicino)    │
│                                   • deduplica, cache LRU per profilo                         │
│                                   • timer di inattività (un solo QTimer, fermo a motore spento)│
│                                   • QProcess: avvio, crash, spegnimento                       │
│        ▲  QWebChannel (mondo 1, oggetto "ikeTranslate")       │ stdin/stdout, JSON a righe     │
└────────│──────────────────────────────────────────────────────│───────────────────────────────┘
         │                                                      ▼
┌────────│───────── RENDERER (sandbox di Chromium) ──┐   ┌──── PROCESSO DI INFERENZA (solo su richiesta) ────┐
│ translate.js nel mondo isolato (solo schede      │   │ python3 -I ike/translateworker.py                 │
│ tradotte): estrazione, IntersectionObserver,      │   │ • sandbox: user+net namespace, Landlock, rlimit   │
│ MutationObserver, scrittura a lotti, ripristino   │   │ • ctranslate2.Translator (int8, CPU)               │
│ Pagina (mondo principale): non vede nulla         │   │ • sentencepiece; allineamenti per i tag           │
└───────────────────────────────────────────────────┘   │ • nessuna cache, nessuna scrittura su disco       │
                                                        └───────────────────────────────────────────────────┘
```

### 3.2 Scelta del linguaggio: API Python di CT2 in un processo separato

| Opzione | Pro | Contro | Verdetto |
|---|---|---|---|
| **A. Processo Python separato con il modulo `ctranslate2`** | Stesso linguaggio del progetto (AUTOMAT ripara Python, non C++); wheel ufficiale con dispatch AVX/AVX2/AVX-512 e MKL/oneDNN già provato da upstream; nessuna compilazione; l'inferenza è comunque C++ (la chiamata Python costa < 1 ms per lotto); tutti i metodi rilasciano il GIL. | Interprete Python: ≈ 25 MB di RSS in più [MISURA-C: 11 MB a vuoto, 35 MB dopo l'import]; il modulo è legato alla versione di Python (cp314, cp315: va scaricato quello giusto). | **Raccomandata** |
| B. Eseguibile C++ separato (API C++ di CT2) | ≈ 25 MB di RAM in meno; nessun legame con la versione di Python; seccomp facile. | Un secondo componente nativo da compilare (oltre a `ike-adblock`), build di CT2+oneDNN lunga, codice C++ che legge input non fidati, più difficile per AUTOMAT. | Solo se A fallisce un obiettivo misurato. |
| C. Dentro il processo di I.K.E. | Nessun IPC. | La RAM **non torna al sistema** dopo `unload_model()` [MISURA-C: 73 MB caricato → 71 MB scaricato → 69 MB dopo `del`]; un crash nativo chiude il browser; i thread OpenMP restano. | **Scartata** |
| D. Bergamot WASM in una pagina nascosta (come Firefox) | Già sandboxato da Chromium. | Chromium non ha i "builtin" intgemm di Firefox: WASM più lento; non è CT2; una pagina nascosta pesa 50–100 MB. | Scartata |
| Rust | — | Nessun beneficio concreto: il motore è già C++. | **Non proposto** |

### 3.3 Componenti

1. **`ike/localtranslate.py`** — `TranslationManager` (uno per applicazione): coda, priorità,
   deduplica, cache, ciclo di vita del processo (QProcess, solo segnali: niente polling,
   niente thread propri).
2. **`ike/translateworker.py`** — programma del processo di inferenza: applica la sandbox,
   carica CT2, risponde. Viaggia con l'auto-aggiornamento (sta in `ike/`).
3. **`ike/translatemodels.py`** — catalogo, download verificati, installazione atomica,
   rimozione, licenze.
4. **`ike/langdetect.py`** — rilevamento lingua leggero (puro Python).
5. **`ike/resources/translate.js`** — script della pagina (mondo isolato).
6. **`ike/resources/translate-catalog.json`** — modelli e runtime con hash SHA-256 (firmato
   insieme al payload dell'aggiornamento).

### 3.4 Protocollo coordinatore ↔ processo (JSON, una riga per messaggio)

```
→ {"op":"hello","proto":1}                       ← {"op":"ready","ct2":"4.9.1","isa":"AVX","types":["int8",...]}
→ {"op":"load","model":"en-it/tiny@1","path":"…"} ← {"op":"loaded","model":"…","ms":64}
→ {"op":"tr","id":17,"model":"…","beam":1,
   "segs":[{"k":"h1","runs":["Click ","here"," to continue."]}, …]}
                                                  ← {"op":"done","id":17,"out":[{"k":"h1","runs":["Fai clic ","qui"," per continuare."]}],"ms":41}
→ {"op":"cancel","ids":[15,16]}                   ← {"op":"cancelled","ids":[15]}
→ {"op":"bye"}                                    (uscita pulita; altrimenti SIGTERM, poi SIGKILL)
```

Limiti duri del protocollo: riga ≤ 256 KB, ≤ 64 segmenti per richiesta, ≤ 1500 caratteri
per segmento (le frasi più lunghe vengono spezzate prima), `max_input_length = 256` token.
Lettura di stdin in un thread del worker (per la cancellazione), inferenza nel thread principale.

---

## 4. Modelli linguistici consigliati

### 4.1 Famiglie valutate

| Famiglia | Compatibile CT2 | Qualità | Peso int8 | Licenza | Verdetto |
|---|---|---|---|---|---|
| **OPUS-MT tiny** (Helsinki-NLP, OpusDistillery, decoder Transformer normale) | **Sì, verificato**: convertito con `ct2-marian-converter` [MISURA-C] | en→it: Flores+ BLEU 27,6, COMET 0,841 (insegnante 30,6 / 0,860) [UPSTREAM, scheda del modello] | **19,7 MB** [MISURA-C] (npz float32: 65,5 MB) | Apache-2.0 (scheda HF) | **Predefinito "Rapido"** |
| OPUS-MT base (2020, Marian Transformer base, ~75 M parametri) | Sì (convertitore Marian/Transformers) [UPSTREAM] | Buona; più vecchia | ≈ 75–85 MB [STIMA da 327 MB float32] | Apache-2.0 sulla scheda HF; il repository OPUS-MT originale indica CC-BY 4.0 → **[DA VERIFICARE]** quale vale | **"Qualità"** per de→it, es→it |
| OPUS-MT tc-big (~220 M parametri) | Sì | La migliore della famiglia | ≈ 220–240 MB [STIMA da 442 MB float16] | CC-BY 4.0 | Solo facoltativo: troppo lento e > 300 MB di RAM su PC vecchi |
| NLLB-200 (Meta) | Sì | Buona, multilingue | ≥ 600 MB | **CC-BY-NC 4.0** (non commerciale) | **Escluso** (licenza) |
| M2M-100 418M | Sì | Inferiore ai modelli dedicati su en→it [STIMA] | ≈ 450 MB | MIT | Escluso (peso) |
| MADLAD-400 | Sì | Alta | 3 B parametri | Apache-2.0 | Escluso (peso) |
| Modelli Firefox (Bergamot) | **No** (§4.5) | Buona | 15–40 MB | MPL-2.0 | Non utilizzabili |

### 4.2 Disponibilità delle coppie verso l'italiano (verificata sull'API di Hugging Face) [UPSTREAM]

| Coppia | tiny | base diretto | big |
|---|---|---|---|
| en→it | `opus-mt_tiny_eng-ita` ✔ | `opus-mt-en-it` ✔ | `opus-mt-tc-big-en-it` ✔ |
| fr→it | ✘ (c'è `tiny_fra-eng` → pivot) | ✘ (`opus-mt-fr-it` non esiste); `opus-mt-itc-itc` (multilingue romanzo, serve il token `>>ita<<`) | `opus-mt-tc-big-itc-itc`, `opus-mt-tc-bible-big-deu_eng_fra_por_spa-itc` |
| de→it | ✘ (`tiny_deu-eng` → pivot) | `opus-mt-de-it` ✔ | `…deu_eng_fra_por_spa-itc` |
| es→it | ✘ (`tiny_spa-eng` → pivot) | `opus-mt-es-it` ✔ | `opus-mt-tc-big-itc-itc` |

Proposta iniziale:
- **en→it**: tiny (20 MB). Facoltativo base.
- **de→it, es→it**: base diretto (≈ 80 MB ciascuno) **oppure** pivot tiny (de→en + en→it,
  2×20 MB, latenza doppia, errori sommati). Da decidere con la misura di qualità (§17).
- **fr→it**: pivot tiny (fra→eng + eng→ita) **oppure** `opus-mt-itc-itc` (multilingue base).
- L'architettura è **generica**: catalogo `src→tgt` con eventuale pivot; nessuna lingua cablata.

### 4.3 Tokenizzazione e quantizzazione

- SentencePiece (`vocab.spm`, 32 000 voci nel tiny en-it). Il convertitore Marian di CT2
  vuole un vocabolario testuale: si genera dallo `.spm` (script in Appendice A).
- Quantizzazione **int8** alla conversione (`--quantization int8`); su CPU x86 il calcolo
  diventa `int8_float32` [UPSTREAM]. `int16` solo su Intel con MKL; `float16`/`bfloat16`
  ricadono su float32 in CPU [UPSTREAM].
- **Riduzione del vocabolario** (`use_vmap`): CT2 la supporta se il modello ha un file
  `vmap` generato alla conversione [UPSTREAM]. OPUS-MT non lo fornisce; si può generare
  da tabelle lessicali. Guadagno atteso modesto con vocabolari da 32 k [STIMA]: fase tarda.
- I modelli tiny hanno `tied-embeddings-all: true` (pesi condivisi fra embedding e uscita)
  e `transformer-guided-alignment-layer: last` [MISURA-C, letto dal `model.yml` interno].

### 4.4 Distribuzione dei modelli senza server Google

- **Conversione** fatta dal progetto (CI o una volta a mano), da sorgenti fissate per
  revisione Git di Hugging Face + SHA-256. Riproducibile: stesso convertitore, stessi file.
- **Pubblicazione**: asset di una release GitHub dedicata (es. tag `translate-models-1`),
  con LICENSE e attribuzione. Host già usato da I.K.E. (`github.com` e i suoi server di download).
- **Verifica**: hash e dimensioni di ogni file nel catalogo `translate-catalog.json`, che
  viaggia nel payload **firmato** dell'aggiornamento: il modello è fidato quanto l'aggiornamento.
- **Mai** download automatici: solo quando l'utente chiede una coppia.
- Gli utenti non contattano mai Hugging Face; nessun server Google.

### 4.5 Riutilizzare i modelli di Firefox? Verifica concreta

- **Tecnica**: il convertitore Marian di CT2 (`python/ctranslate2/converters/marian.py`)
  richiede `transformer-decoder-autoreg == "self-attention"`. Gli studenti di Firefox
  (`student.tiny.yml`, `student.base.yml`, `student.base-memory.yml`) usano
  `transformer-decoder-autoreg: rnn` con `dec-cell: ssru` → **conversione rifiutata**.
  In più sono distribuiti nel formato binario intgemm8 di Marian, non in `.npz`.
  Servirebbe implementare SSRU dentro CT2 (C++): non giustificato.
- **Legale**: MPL-2.0 permetterebbe la redistribuzione con avviso; il problema è solo tecnico.
- **Alternativa**: la pipeline di Mozilla (MPL-2.0) può addestrare studenti con decoder
  Transformer compatibili, ma richiede GPU e settimane: fuori portata.

---

## 5. Dipendenze necessarie

| Dipendenza | Fonte | Peso | Note |
|---|---|---|---|
| `ctranslate2` 4.9.1 | wheel PyPI `manylinux_2_27/2_28_x86_64`, per cp310…cp315 | 26 MB compresso; **83 MB** `libctranslate2` + 1,8 MB `_ext` [MISURA-C] | Contiene Intel MKL (statico), oneDNN 3.1.1 (statico), kernel CUDA (caricamento dinamico, inutilizzati), `libgomp` incluso. Compilato con `-msse4.1` [UPSTREAM, `prepare_build_environment_linux.sh`]. |
| `sentencepiece` 0.2.x | wheel PyPI | 3,3 MB + 2,1 MB | Apache-2.0. |
| numpy, PyYAML | — | — | **Non servono a runtime** [MISURA-C: import e traduzione funzionano senza]. Servono solo alla conversione (CI). |
| Python di sistema | Arch `core/python` 3.14.10 [UPSTREAM] | — | Il wheel va scelto in base a `sys.version_info`. |

**Arch Linux**: `ctranslate2` e `python-ctranslate2` esistono **solo in AUR** (4.9.1) [UPSTREAM];
in `extra` ci sono `onednn` 3.11.3, `intel-oneapi-mkl`, `sentencepiece` 0.2.3. AUR non è
accettabile (servirebbero comandi a mano). Quindi:

**Raccomandazione: "pacchetto motore" scaricato su richiesta**, separato dal payload
dell'aggiornamento (che contiene tutta la cartella `ike/` a ogni versione: aggiungere 26 MB
a ogni aggiornamento sarebbe uno spreco).
- Il catalogo firmato fissa, per ogni tag Python, URL e SHA-256 del pacchetto motore
  **compilato dal progetto senza MKL** (§6.1) su una release GitHub (il wheel ufficiale di
  `files.pythonhosted.org` solo per i prototipi). Al primo uso I.K.E. scarica quello giusto, verifica,
  estrae **solo** i file attesi in `~/.local/share/ike-browser/translate/runtime/<ver>-<cp>/`
  con rinomina atomica.
- Se Arch passa a Python 3.15, alla prossima attivazione I.K.E. nota il cambio e scarica il
  wheel cp315 (upstream lo pubblica già) [UPSTREAM].
- Nessun nuovo `depends` nel PKGBUILD, `__min_system__` invariato: rispetta la regola
  "ogni versione arriva a tutti da sola".
- Alternativa (decisione del proprietario): ri-ospitare gli stessi file sulle release GitHub
  del progetto (un host in meno, ma si redistribuisce MKL → testo della licenza Intel da includere).

**Processori supportati**: x86-64 con **SSE4.1** [UPSTREAM]. Restano esclusi i processori
senza SSE4.1 (per esempio AMD Phenom II/Athlon II e i Core 2 più vecchi): una parte dei PC
di 10–15 anni fa. Il coordinatore controlla `sse4_1` in `/proc/cpuinfo` prima di offrire
il motore e mostra un messaggio chiaro; i servizi esterni restano disponibili.
Una build propria senza `-msse4.1` (solo SSE2) è possibile ma lenta e da mantenere: **non proposta**.

**GPU**: solo CPU. Il percorso CUDA richiede librerie CUDA installate e cambia i numeri
in modo imprevedibile; la regola "nessun flag forzato" sulla grafica resta intatta.

---

## 6. Analisi delle licenze

| Componente | Licenza | Redistribuzione | Obblighi |
|---|---|---|---|
| I.K.E. | GPL-3.0-or-later | — | — |
| CTranslate2 | MIT [UPSTREAM, PyPI] | Sì | Avviso di copyright. |
| Intel oneMKL (statico dentro `libctranslate2`) [MISURA-C: 4466 simboli `mkl_`] | Intel Simplified Software License (proprietaria, ridistribuibile) | Sì, alle sue condizioni | Testo della licenza. **Compatibilità con la GPL**: vedi sotto. |
| oneDNN | Apache-2.0 | Sì | NOTICE. |
| libgomp (GCC) | GPL-3 con GCC Runtime Library Exception | Sì | — |
| SentencePiece | Apache-2.0 | Sì | NOTICE. |
| OPUS-MT tiny | Apache-2.0 (scheda HF) | Sì | Attribuzione, LICENSE. |
| OPUS-MT base | Apache-2.0 (HF) / CC-BY 4.0 (repository originale) **[DA VERIFICARE]** | Sì | Attribuzione in ogni caso. |
| OPUS-MT tc-big | CC-BY 4.0 | Sì | Attribuzione. |
| NLLB-200 | CC-BY-NC 4.0 | **No** per I.K.E. | Escluso. |
| Modelli Firefox | MPL-2.0 | Sì | Tecnicamente inutilizzabili. |

**Il punto delicato: MKL e GPL.** `translateworker.py` (codice GPL di I.K.E.) importa nello
stesso processo una libreria che contiene MKL (proprietaria). Tre strade, **decisione del
proprietario** (non è un parere legale):
1. scaricare il wheel direttamente da PyPI (I.K.E. non redistribuisce MKL) **e** aggiungere a
   `translateworker.py` un **permesso aggiuntivo GPLv3 §7** per l'uso con CTranslate2 e le
   librerie che incorpora (il proprietario è l'autore: può farlo);
2. compilare CT2 **senza MKL** (solo oneDNN Apache-2.0): tutto libero, ma build e manutenzione
   in più, e meno velocità sugli Intel;
3. tenere il motore come programma separato "aggregato" (argomento più debole con Python).

Raccomandazione (aggiornata il 2026-12-02 dopo la misura del §6.1): **2**, cioè CT2 compilato dal
progetto **senza MKL**. L'opzione 1 resta valida solo per i prototipi della Fase 0–1.

### 6.1 Senza MKL: come funziona e quanto costa

CTranslate2 ha più "motori di calcolo" (backend). Per l'int8 su x86 ne bastano due: **MKL**
(Intel, proprietario) oppure **oneDNN** (Apache-2.0) [UPSTREAM, `docs/quantization.md`].
OpenBLAS calcola solo in float32 (più lento); Ruy è pensato per ARM. Il wheel ufficiale contiene
già entrambi e **sui processori AMD usa già oneDNN** [UPSTREAM, `hardware_support.md`]: il percorso
senza MKL è quello che gli utenti AMD usano oggi.

Misura sullo stesso wheel, forzando un backend alla volta (`CT2_USE_MKL=0/1`), tiny en→it,
intra 2, beam 1, mediana di 3 [MISURA-C]:

| Istruzioni | MKL | oneDNN |
|---|---|---|
| tutte (AVX-512) | 97 ms | 145 ms |
| solo AVX (come un PC di 10–15 anni fa senza AVX2) | **321 ms** | **242 ms** |
| solo SSE4.x | 239 ms | 271 ms |

Scoperta importante: con le sole AVX la libreria Intel stampa *"Support of Intel AVX enabled only
processors has been deprecated … will use SSE4.2 instead"*. **MKL non sfrutta più i processori con
AVX ma senza AVX2**, cioè proprio i PC vecchi per cui è fatto I.K.E. Lì oneDNN è più veloce. MKL
conviene solo sui processori Intel recenti, che sono già veloci comunque.

Come si costruisce il runtime senza MKL:
- build di CTranslate2 da sorgente fissata (tag + hash), opzioni
  `-DWITH_MKL=OFF -DWITH_DNNL=ON -DOPENMP_RUNTIME=COMP -DENABLE_CPU_DISPATCH=ON -DWITH_CUDA=OFF
  -DBUILD_CLI=OFF -DCMAKE_CXX_FLAGS=-msse4.1`, con oneDNN compilato **statico** dentro la libreria;
- modulo Python di CT2 (pybind11) compilato per cp314 e cp315;
- SentencePiece resta il wheel ufficiale di PyPI (Apache-2.0, nessun problema);
- **non** usare il pacchetto `onednn` di Arch come dipendenza: servirebbe un nuovo `depends`
  installato con pacman, contro la regola "ogni versione arriva a tutti da sola", e il motore
  si romperebbe a ogni cambio di versione di oneDNN su Arch.

Dove: un job di GitHub Actions eseguito **solo** quando cambia la versione di CT2 o di oneDNN
(non a ogni PR), con risultato in cache; il pacchetto (libreria + modulo + licenze MIT/Apache)
va su una release GitHub del progetto con SHA-256 nel catalogo firmato. Tutto è libero: nessun
problema di redistribuzione e nessun permesso speciale nella licenza di I.K.E.

Costi [STIMA]: build di oneDNN + CT2 ≈ 20–40 minuti su un runner, solo agli aggiornamenti;
dimensione molto minore degli 83 MB del wheel (niente MKL, niente kernel CUDA), indicativamente
15–30 MB [DA VERIFICARE]; ≈ 100–150 righe di script di build (tier B). Rischio: un cambio delle
opzioni di build upstream; mitigazione: lo stesso confronto A/B del §12 a ogni aggiornamento.

Aggiornamenti richiesti: `licenses/` (MIT CT2, Apache sentencepiece/oneDNN, licenza Intel se
si ri-ospita, attribuzioni OPUS-MT), `docs/THIRD-PARTY.md` (generato da `tools/third-party.py`),
pagina "Crediti" del pannello modelli con "powered by CTranslate2".

---

## 7. Strategia di ottimizzazione CPU e RAM

### 7.1 Misure del motore isolato [MISURA-C]

Modello OPUS-MT tiny en→it int8 (19,7 MB), CT2 4.9.1, mediana di 3 esecuzioni, 48 segmenti
(459 token sorgente, "una schermata di un sito di notizie"):

| Configurazione | Caricamento modello | Prima frase | 48 segmenti | RSS caricato → dopo lavoro | Thread |
|---|---|---|---|---|---|
| intra 1, beam 1 | 0,061 s | 20 ms | 140 ms | 73 → 87 MB | 2 |
| **intra 2, beam 1** | 0,064 s | **13 ms** | **96 ms** | 73 → 88 MB | 3 |
| intra 2, beam 2 | 0,060 s | 15 ms | 144 ms | 73 → 92 MB | 3 |
| intra 4, beam 1 | 0,063 s | 39 ms | 196 ms | 73 → 90 MB | 5 |
| oneDNN limitato ad AVX, intra 2 | 0,056 s | 25 ms | 221 ms | 67 → 92 MB | 3 |
| **oneDNN limitato a SSE4.1, intra 2** | 0,058 s | 16 ms | **279 ms** | 67 → 89 MB | 3 |
| oneDNN limitato a SSE4.1, intra 1 | 0,060 s | 23 ms | 402 ms | 67 → 89 MB | 2 |
| MKL limitato a SSE4.2, intra 2 | 0,063 s | 13 ms | 213 ms | 72 → 85 MB | 3 |

Altre misure: import di `ctranslate2`+`sentencepiece` 0,06 s (cache del disco calda) e
0,52 s (prima volta da una cartella nuova); RSS dell'interprete vuoto 11 MB, dopo l'import
35 MB; `return_attention` costo ≈ 0; `callback` +20 %; lotto per token da 256 leggermente
più lento di un lotto unico da 64 frasi; dopo `unload_model()` la RSS **non scende**.

**Attenzione**: limitare le istruzioni (`CT2_FORCE_CPU_ISA`, `ONEDNN_MAX_CPU_ISA`,
`MKL_ENABLE_INSTRUCTIONS`) simula solo il set di istruzioni, non la frequenza, la cache e la
memoria di un PC di 10–15 anni fa. [STIMA] su un vecchio dual/quad core senza AVX2:
2–4× più lento delle righe SSE4.1 → **0,5–1,6 s per una schermata** col modello tiny.
Da misurare (Fase 0).

### 7.2 Regole di ottimizzazione

1. **int8**, **beam 1** (greedy) di default: −33 % di tempo rispetto a beam 2 [MISURA-C];
   beam 2 come opzione "qualità".
2. **`intra_threads = 2`** se ci sono ≥ 4 core logici, **1** su dual-core; mai più di
   `core fisici − 1`. `inter_threads = 1` (un lotto alla volta: la priorità la decide il
   coordinatore). Più thread può peggiorare [MISURA-C: intra 4 più lento di intra 2].
3. **`OMP_WAIT_POLICY=PASSIVE`** (e `GOMP_SPINCOUNT` basso) nell'ambiente del worker:
   i thread OpenMP non girano a vuoto fra un lotto e l'altro → meno CPU ed energia.
4. Processo a **bassa priorità**: `os.nice(10)` e `SCHED_BATCH`; `ioprio` idle per le letture
   dei modelli. Il browser resta reattivo.
5. **Lotti piccoli per la prima vista** (≈ 8 segmenti più in alto nella vista → prima
   scrittura in decine di ms), poi lotti da 32–64 segmenti ordinati per lunghezza
   (`max_batch_size`, CT2 ordina e divide da sé).
6. `max_decoding_length` proporzionale alla sorgente (es. `1,5 × token + 10`, max 256):
   limita i casi patologici (ripetizioni infinite).
7. **Deduplica** prima dell'invio (menu, piè di pagina ripetuti).
8. **Niente frasi già tradotte due volte**: cache nel documento + LRU nel coordinatore.
9. Scheda in background: richieste **sospese** (`visibilitychange`), riprese al ritorno.
10. RAM: un solo modello caricato per coppia; per il pivot due modelli tiny (≈ 115 MB in
    totale [STIMA]); modello non usato da 30 s scaricato, processo spento a coda vuota.

### 7.3 Budget di RAM del motore attivo

| Configurazione | RSS [MISURA-C o STIMA] |
|---|---|
| tiny en→it | 85–95 MB [MISURA-C] |
| pivot tiny (2 modelli) | ≈ 115 MB [STIMA] |
| base diretto | ≈ 150–200 MB [STIMA] |
| tc-big | ≈ 300–400 MB [STIMA] → oltre l'obiettivo |

### 7.4 Perché il processo va spento e non solo scaricato

[MISURA-C] RSS: 73 MB col modello, 71 MB dopo `unload_model()`, 69 MB dopo `del`:
l'allocatore e i buffer di MKL/OpenMP restano. Solo la **fine del processo** restituisce
tutta la memoria. Riavvio misurato a caldo: ≈ 0,13 s (import + caricamento).

### 7.5 Riconoscimento automatico dell'hardware

**Un solo pacchetto per tutti i processori.** CTranslate2 compilato con `ENABLE_CPU_DISPATCH=ON`
contiene i propri calcoli in più versioni (generica, AVX, AVX2, AVX-512) e sceglie all'avvio
quella del processore, tramite la libreria `cpu_features` di Google [UPSTREAM, `CMakeLists.txt`,
`.gitmodules`]. oneDNN fa lo stesso per le moltiplicazioni di matrici: riconosce il processore e
genera il codice adatto (SSE4.1, AVX, AVX2, AVX-512, VNNI). Le variabili usate nel §7.1
(`CT2_FORCE_CPU_ISA`, `ONEDNN_MAX_CPU_ISA`) servono **solo a simulare** un PC vecchio: in uso
normale non si impostano.

Registro del motore con `CT2_VERBOSE=1` [MISURA-C]:

```
CPU: GenuineIntel (SSE4.1=true, AVX=true, AVX2=true, AVX512=true)
 - Selected ISA: AVX2
 - GEMM_S8 backend: MKL (packed: true, u8s8 preferred: true)     # wheel ufficiale su Intel
 - GEMM_S8 backend: DNNL (packed: false, u8s8 preferred: true)   # con CT2_USE_MKL=0 (= build senza MKL)
```

La build senza MKL del §6.1 tiene il dispatch acceso: niente da perdere in compatibilità.

**Unico limite fisso: SSE4.1.** Il resto della libreria è compilato con `-msse4.1`, e oneDNN usa
SSE4.1 come livello minimo dei suoi calcoli veloci [DA VERIFICARE se sotto ricade su un percorso
di riferimento molto lento]. Un processore senza SSE4.1 si riconosce da `/proc/cpuinfo` prima di
avviare il motore (§5).

**Profilo automatico di I.K.E.** (scelto dal coordinatore, nessuna impostazione per l'utente):

| Dato letto | Da dove | Cosa decide |
|---|---|---|
| `sse4_1`, `avx`, `avx2`, `avx512*` | `/proc/cpuinfo` | Motore disponibile sì/no; testo del pannello |
| Core fisici | `/sys/devices/system/cpu/*/topology` | `intra_threads` (1 se ≤ 2 core, 2 se ≤ 6, al massimo 4 [DA VERIFICARE la scala su CPU vere]) |
| Mini-prova di 0,2 s al primo avvio del motore (10 frasi fisse), salvata in cache e ripetuta se cambia il processore o la versione del motore | il worker stesso | Livello proposto: "Rapido" (tiny) sui PC lenti; "Qualità" (base) proposta, mai scaricata da sola, sui PC veloci; dimensione del primo lotto |
| Risparmio batteria di I.K.E. | stato esistente | Timeout 15 s, `intra_threads` 1 |

Il profilo sceglie solo **quanto** lavorare, mai **se** proteggere: nessuna protezione dipende dall'hardware.

---

## 8. Gestione automatica del ciclo di vita del motore

### 8.1 Stati

```
SPENTO ──(prima richiesta)──► AVVIO ──(ready)──► ATTIVO ──(coda vuota)──► INATTIVO
  ▲                             │                  ▲  │                       │
  │                         (crash/timeout)        │  └──(nuova richiesta)◄───┘
  └──────(30 s senza richieste, oppure "Mostra originale" ovunque)───────────┘
```

- **SPENTO**: nessun processo, nessun thread, nessun timer attivo (il QTimer d'inattività
  è fermo). Il coordinatore è un oggetto Python con poche strutture vuote; i moduli
  `localtranslate`/`translatemodels` non sono nemmeno importati finché la funzione non
  viene usata.
- **AVVIO**: `QProcess.start()`; le richieste si accodano. Avvio **anticipato** facoltativo
  quando l'utente apre il pannello di traduzione su una pagina straniera (costa ≈ 0,1–0,5 s
  di CPU, nasconde l'attesa).
- **ATTIVO**: lotti uno alla volta; risposte con `readyReadStandardOutput` (eventi, niente polling).
- **INATTIVO**: modello caricato, processo vivo; timer di 30 s. Ogni richiesta lo azzera.
- **Spegnimento**: `{"op":"bye"}`, poi `terminate()` dopo 1 s, `kill()` dopo 3 s.

### 8.2 Timeout di inattività: 30 s e alternative

| Scelta | Pro | Contro |
|---|---|---|
| 15 s (come i motori di Firefox) | RAM liberata prima | Più riavvii mentre si legge (ognuno ≈ 0,1–0,5 s di CPU) |
| **30 s (proposta)** | Copre la lettura di una schermata e lo scorrimento | — |
| 60 s | Meno riavvii | 90 MB tenuti più a lungo |
| Adattivo (15 s con risparmio batteria, 30 s normale) | Rispetta il risparmio energetico già presente in I.K.E. | Un caso in più da testare |

Proposta: **30 s; 15 s quando il risparmio batteria di I.K.E. è attivo**. Nessuna
impostazione visibile all'inizio (semplicità); chiave nascosta in config per i test.

### 8.3 Processo spento ≠ osservatori spenti

- Lo spegnimento riguarda **solo** il processo di inferenza.
- Nelle **sole schede tradotte** restano: un MutationObserver e gli IntersectionObserver
  dei nodi non ancora tradotti. Sono guidati da eventi (zero CPU se la pagina è ferma).
- Il testo tradotto **resta nella pagina** a motore spento.
- Nuovo contenuto (scorrimento, SPA) → richiesta → il motore si riaccende da solo.
- "Mostra originale" → ripristino, `disconnect()` di tutti gli observer, script tolto dalla
  collezione `page.scripts()` della scheda. Nelle schede mai tradotte non c'è nulla.

### 8.4 Crash e riavvio

- `QProcess.finished` con `CrashExit` → richieste in volo rimesse in coda **una volta**.
- 3 crash in 5 minuti → motore sospeso per la sessione, messaggio discreto; i servizi esterni
  restano disponibili.
- `SIGILL` → "Questo processore non è supportato dal motore di traduzione" (caso SSE4.1).
- RSS controllata a fine lotto da `/proc/<pid>/statm` (lettura legata all'evento, non
  periodica): sopra 600 MB il processo viene chiuso e riavviato.

---

## 9. Strategia di integrazione con Qt WebEngine

### 9.1 Mondo isolato

- I.K.E. usa già `QWebEngineScript.ScriptWorldId.ApplicationWorld` (mondo 1) per i propri
  script (`darkengine.py`, `passwords.py`, `tabmemory.py`…). La pagina non vede quel mondo.
- `translate.js` deve stare **nel mondo 1**, perché il `QWebChannel` della pagina è legato
  a quel mondo (`passwords.py::attach`) e una pagina ha **un solo** web channel.
- IntersectionObserver e MutationObserver funzionano nei mondi isolati (come negli script
  delle estensioni di Chromium).
- La CSP della pagina non blocca uno script iniettato dal browser; le scritture usano solo
  `nodeValue`/`setAttribute` su attributi di testo (non sono "sink" Trusted Types).

### 9.2 Iniezione solo su richiesta

- Nessuno script di traduzione nelle pagine normali.
- Traduzione chiesta → `page.runJavaScript(translate_js, 1)` sulla pagina attuale **e**
  `QWebEngineScript` (DocumentReady, mondo 1) aggiunto a `page.scripts()` **solo di quella
  scheda** finché la modalità "tradotta" resta attiva (per le navigazioni seguenti dello
  stesso sito, come Firefox).
- Rilevamento lingua: **un solo** `runJavaScript` a `loadFinished` (se la funzione è accesa)
  che restituisce `lang` e ≤ 2 KB di `textContent` di `main/article/body` (non `innerText`:
  non forza il layout). Niente monitoraggio.

### 9.3 Comunicazione pagina ↔ Python

- **Python → pagina**: segnale Qt `translated(str json)` sull'oggetto del canale (come
  `fillRequested` di `passwords.py`). Niente codice JavaScript costruito con stringhe.
- **Pagina → Python**: slot `request(str json)` e `cancel(str json)`.
- Modifica **additiva** in `ike/passwords.py::attach()` (`channel.registerObject("ikeTranslate", …)`)
  e in `ike/resources/passwords.js` (aggiungere a `shared` le funzioni `translate`,
  `cancelTranslate` e il segnale congelato). File tier A → PR di Claude con l'accordo del proprietario.
- Python accetta richieste **solo** dalle schede in modalità "tradotta"; tutte le altre sono
  scartate (anche altri script del mondo 1, come quelli derivati da Dark Reader, possono
  vedere `__ikeBridge`: l'interfaccia deve restare stretta).
- Costo aggiunto stimato del passaggio QWebChannel → Python → pipe: 1–5 ms per lotto [STIMA].

### 9.4 Estrazione efficiente dei testi

1. `TreeWalker` su `SHOW_ELEMENT|SHOW_TEXT`, saltando i sottoalberi esclusi (tag della lista
   Firefox, `translate="no"`, `.notranslate`, `[contenteditable]`, `input`, `textarea`,
   `select`, `option`, `[lang]` diverso dalla pagina, `aria-hidden` facoltativo).
2. **Blocco** = elemento con display a blocco (lista di tag + `getComputedStyle` solo in caso
   di dubbio). Dentro il blocco, la sequenza dei **run** di testo (nodi di testo con il loro
   elemento inline: `a`, `b`, `em`, `span`…).
3. Lavoro **a fette** di ≤ 8 ms con `requestIdleCallback` (o `scheduler.postTask` se
   disponibile): niente scatti durante lo scorrimento.
4. Un blocco con più di ~1500 caratteri viene diviso in frasi (regole semplici per lingua).

### 9.5 Priorità della vista e traduzione progressiva

- 2 IntersectionObserver per il contenuto: vista (`rootMargin 0`) e vicino
  (`rootMargin "100% 25%"`, un po' più stretto di Firefox per risparmiare CPU sui PC vecchi);
  2 per gli attributi (`title`, `placeholder`, `aria-label`).
- Priorità nel coordinatore: **scheda attiva** > nella vista > vicino nella direzione dello
  scorrimento > vicino dall'altra parte. Le schede non attive restano in pausa.
- Un nodo che esce dalla zona "vicino" prima di essere servito → richiesta cancellata.

### 9.6 Frasi distribuite tra più elementi HTML (il problema principale)

Esempio: `Fai <a>clic qui</a> per <b>continuare</b>.` — il modello non sa gestire tag
[MISURA-C: `Click <b>here</b>` → `Fare clic su <0x3C>b>ehere<0x3C>/b>…`].

Proposta in tre livelli:
1. **Blocco con un solo run** (il caso più comune [DA VERIFICARE la percentuale]): si traduce
   e si scrive nel nodo di testo.
2. **Più run → proiezione con gli allineamenti**: il worker traduce il testo piano con
   `return_attention=True` (costo ≈ 0 [MISURA-C]), ricava per ogni token d'arrivo il token
   sorgente più allineato (argmax), mappa i token sorgente ai run tramite gli offset di
   SentencePiece e assegna a ogni run un tratto **contiguo** della traduzione.
   [MISURA-C] Gli allineamenti del tiny en-it sono buoni: `Clicca→Click, qui→here,
   per→to, leggere→read, completo→full, politica→policy, clima→climate`.
   Regole: un run con link non può restare vuoto; conflitti risolti per maggioranza;
   punteggiatura finale all'ultimo run.
3. **Ripiego**: se l'allineamento è incerto (run vuoti, ordine incrociato), si traduce
   ogni run da solo (struttura perfetta, qualità minore).

Il worker restituisce già i testi per run: lo script si limita a scrivere `nodeValue`.
I nodi elemento **non vengono mai sostituiti** (event listener, stili e Dark Engine intatti).

### 9.7 Ripristino dell'originale

`WeakMap` nodo → testo originale (e attributo → valore originale). Al ripristino si riscrive
l'originale **solo** se il valore attuale è ancora la nostra traduzione (se la pagina l'ha
cambiato nel frattempo, vince la pagina). Niente ricaricamento.

### 9.8 Pagine dinamiche, SPA, navigazione

- MutationObserver (`childList`, `characterData`, `subtree`, attributi filtrati) **solo nelle
  schede tradotte**; i record raggruppati per blocco, con deduplica.
- **Prevenzione dei cicli**: `WeakMap` dei valori scritti da noi; un record il cui valore
  corrente è la nostra traduzione viene ignorato; observer in pausa (`takeRecords()`) durante
  le scritture.
- **Limite di frequenza**: max ~200 segmenti/s per pagina dalle mutazioni; oltre, accodati a
  bassa priorità (protezione dalle pagine che riscrivono il DOM di continuo).
- SPA: `urlChanged` senza nuovo documento → lo stato resta; il contenuto nuovo arriva dagli observer.
- Nuovo documento: lo script della collezione della scheda si riattiva solo se la modalità
  "tradotta" vale per quel sito e la lingua rilevata coincide; altrimenti si spegne.
- Ogni richiesta porta un **numero di generazione del documento**: risposte di un documento
  vecchio scartate.

### 9.9 Iframe e Shadow DOM

| Caso | Soluzione | Limite |
|---|---|---|
| iframe della stessa origine | Accesso a `contentDocument` dallo script del frame principale | — |
| iframe di altra origine (processo separato) | Fase successiva: `QWebEngineFrame.runJavaScript()` per frame (classe introdotta in Qt 6.8 [DA VERIFICARE]; I.K.E. documenta Qt 6.12) in modalità "a richiesta" | Il canale nei sottoframe è **[DA VERIFICARE]**; senza canale, solo traduzione al momento della richiesta, senza observer continui |
| Shadow root aperte | `element.shadowRoot`, observer anche lì (come fa già `darkengine.js`) | — |
| Shadow root chiuse | **Non raggiungibili** da un mondo isolato in Qt | Limite reale, documentato |
| Testo in canvas, immagini, video | Non tradotto | Come Firefox |

### 9.10 Compatibilità con I.K.E. Dark Engine

- Il Dark Engine osserva `characterData: true` (`darkengine.js` r. 2501): ogni nostra
  scrittura lo risveglia. Mitigazione: scritture **a lotti** (una chiamata del suo observer
  per lotto, non per nodo). Costo da misurare (Fase 2).
- Il Dark Engine usa l'attributo `alt` per riconoscere i loghi (r. ~2225): tradurre `alt`
  potrebbe cambiare quel riconoscimento. Proposta: **niente `alt` nella prima versione**;
  test dedicato prima di aggiungerlo.
- Nessun nodo elemento sostituito, nessuno stile toccato: nessun conflitto previsto sui colori.

### 9.11 Limiti reali di Qt WebEngine

1. Un solo web channel per pagina (legato a un mondo).
2. Niente accesso alle shadow root chiuse.
3. Il canale nei sottoframe di altra origine non è garantito [DA VERIFICARE].
4. Nessun componente di traduzione o di rilevamento lingua di Chromium esposto.
5. Nessun modo di far parlare la pagina direttamente con un processo esterno: si passa da Python.

---

## 10. Sicurezza e privacy

| Tema | Progetto | Cosa si può dimostrare |
|---|---|---|
| Rete | Nessuna richiesta durante la traduzione. Il worker parte in un **namespace utente + rete** nuovo (`os.unshare(CLONE_NEWUSER\|CLONE_NEWNET)`, Python ≥ 3.12): non ha interfacce di rete. Se i namespace non utente sono vietati dal kernel, **Landlock ABI ≥ 4** blocca `connect`/`bind` TCP. | Test: socket dal worker fallisce; registro delle richieste di I.K.E. vuoto durante la traduzione. |
| Filesystem | **Landlock** (syscall 444–446 via `ctypes`): sola lettura su `/usr`, runtime, cartella modelli; nessuna scrittura altrove. `PR_SET_NO_NEW_PRIVS`. | Test: scrittura in `$HOME` dal worker fallisce. Se Landlock manca → si dice nel pannello "Informazioni", non si finge. |
| seccomp | Non nella prima versione (nessun binding nella libreria standard). | Da non promettere. |
| Risorse | `RLIMIT_NOFILE` basso, `RLIMIT_CORE = 0`, `RLIMIT_NPROC`; tetto RSS dal coordinatore; code limitate (§3.4, §9.8). Facoltativo: `systemd-run --user --scope -p MemoryMax=…` se disponibile [DA VERIFICARE il costo d'avvio]. | Test con pagine che inondano il DOM. |
| Modelli e runtime | Solo file con SHA-256 del catalogo firmato; download in cartella temporanea sullo stesso filesystem, verifica in streaming, `fsync`, `os.replace` atomico; nomi di file da una lista chiusa; niente link simbolici; estrazione del wheel senza percorsi relativi (`..`). | Test di attacco: hash sbagliato, file in più, zip con `../`. |
| Injection HTML | Mai `innerHTML`, mai `DOMParser`: solo `nodeValue` e `setAttribute` su `title/placeholder/aria-label`. | Test con traduzioni che contengono `<script>`, `"><img onerror>`. |
| Pagine malevole | Limiti di frequenza e dimensione; le risposte vanno solo al documento della generazione giusta; il bridge rifiuta schede non in modalità "tradotta". | Test di attacco. |
| Crash | Isolati nel worker (§8.4). | Test con un worker finto che si chiude. |
| Profili | Worker **senza stato** condiviso fra profili; cache del coordinatore separata per profilo. | Test. |
| Navigazione privata | Traduzione locale **permessa** (nulla esce); nessuna scrittura su disco: niente "traduci sempre" salvato, cache solo in memoria e cancellata alla chiusura. | Test (estende `test_a_site_always_translated_but_not_in_a_private_window`). |
| Campi sensibili | Mai letti: `input`, `textarea`, `select`, `[contenteditable]`, `type=password`; nessuna traduzione automatica sui servizi sensibili (login, pagamenti) già riconosciuti da I.K.E.: lì solo a mano. | Test. |
| Antifingerprinting | La traduzione non tocca `navigator.language` né le protezioni. **Però** una pagina può accorgersi che è stata tradotta (il testo cambia) e, dallo stile delle traduzioni, capire che il modello è OPUS-MT → indizio "utente I.K.E.". Non eliminabile (vale anche per Firefox). Mitigazione: niente traduzione automatica di default, mai sui servizi sensibili; documentarlo onestamente. Cambiare `lang` sulla radice: utile ai lettori di schermo, rivela la lingua (già evidente dal testo) → **decisione del proprietario**. | Nessuna promessa di invisibilità. |
| Livelli di protezione | Compatibile con tutti, Maximum compreso: nessun service worker, nessuna richiesta della pagina, nessuna protezione abbassata. | Test con Maximum. |
| Superficie d'attacco | +1 libreria nativa grande (83 MB, MKL/oneDNN) che legge **solo** file verificati e testo già tokenizzato; parser JSON della libreria standard; nessun servizio in ascolto. | Elenco nel modello di minaccia (`docs/SECURITY.md`). |

---

## 11. Integrazione grafica

Tutto dentro i componenti esistenti, stile KDE/Breeze (`panelkit`, `Switch`, pulsante
predefinito disegnato dallo stile del desktop come dalla 1.1.34).

| Elemento | Dove | Proposta |
|---|---|---|
| Icona / indicatore | Pulsante fisso `act_tb_translate` | Stati: normale; "disponibile" (piccolo punto d'accento quando la pagina è in un'altra lingua); "tradotta" (pulsante attivo); "al lavoro" (tooltip + punto pulsante discreto, nessuna animazione continua). |
| Icona nella barra degli indirizzi | **Decisione del proprietario (2026-12-02)**: un'icona di traduzione compare **a destra dell'ottagono** dello scudo **solo** quando la pagina è in una lingua diversa da quella in cui si traduce (`translate_target`, che di base è la lingua di I.K.E.) e quella lingua non è fra le escluse. Clic → stesso pannello del pulsante fisso. Pagina tradotta → icona evidenziata (clic: "Mostra l'originale"). Nessuna animazione continua. Oggi l'ottagono è l'ultimo elemento dentro il campo (`urlbar.set_end_widget`, `ike/urlbar.py` r. 89, 130) e subito dopo il campo vengono la stella e il pulsante fisso Traduci (`window.py` r. 734–750). Da confermare: (a) icona dentro il campo, dopo l'ottagono (l'ottagono si sposta di un'icona sulle pagine straniere) oppure subito fuori dal campo, prima della stella (l'ottagono resta fermo, stella e Traduci scorrono); (b) il pulsante fisso Traduci resta o viene sostituito dall'icona. Il test `test_the_octagon_stays_and_translate_is_fixed_beside_the_star` va esteso, non tolto. |
| Rilevamento lingua | `ike/langdetect.py` | `<html lang>` + profili di trigrammi per le lingue con modello (dati < 100 KB, ≈ 1 ms). Niente fastText (licenza CC-BY-SA e un'altra libreria). |
| Traduci la pagina | Pannello, pulsante principale | "Traduci in Italiano" → traduzione **nella scheda**. Prima volta: "Scarica Inglese → Italiano (20 MB)" con barra di avanzamento. |
| Selezione lingue | Pannello (combo esistenti) | Le lingue di partenza mostrano quali hanno un modello installato. |
| Ripristino | Pannello e menu contestuale | "Mostra l'originale" (istantaneo, senza ricaricare). |
| Traduzione automatica | Pannello | "Traduci sempre [Inglese]" e l'interruttore esistente "Traduci sempre questo sito". |
| Esclusioni | Pannello + Impostazioni | "Mai tradurre questo sito", "Mai proporre [lingua]". |
| Modelli | `ike/dialogs.py`, sezione "translation" | Elenco coppie: installata/da scaricare, dimensione, livello (Rapido/Qualità), licenza, "Rimuovi"; spazio usato; "I.K.E. Translation Engine, powered by CTranslate2" con versione e crediti. |
| Testo selezionato | `ike/contextmenu.py` | "Traduci la selezione" → piccolo popup accanto alla selezione (la pagina non cambia). Conveniente: stesso motore, nessun DOM da toccare. |
| Stato del motore | Riga discreta nel pannello | "Motore spento · si accende quando serve" / "Motore attivo · 90 MB". |
| Servizi esterni | Pannello, sezione richiudibile "Servizi online" | Restano (nessuna funzione tolta); spostarli in una sezione è una **riorganizzazione del pannello → permesso del proprietario**. |
| Testi | 59 pacchetti di lingua | Nuove stringhe con `_t()`/`T()`, controllate da `tools/check-lang.py`. |

---

## 12. Manutenzione futura con AUTOMAT

(Nulla di AUTOMAT viene toccato in questo studio: qui solo il progetto.)

1. **`components.json`**: nuove voci
   - `ctranslate2-runtime` (upstream PyPI, versione, SHA-256 per tag Python cp314/cp315),
   - `sentencepiece-runtime` (idem),
   - `opus-mt-models` (revisioni Git di Hugging Face fissate + SHA-256 dei file convertiti,
     versione del convertitore).
   Richiede un nuovo "kind" in `tools/inventory.py` (tier B → solo PR di persona/Claude).
2. **Aggiornamento di CT2**: il controllo quotidiano vede una nuova versione → ramo isolato
   `automation/update/ctranslate2` → il job selettivo scarica vecchio e nuovo wheel e confronta
   **nello stesso job** (A/B, così la variabilità del runner si annulla):
   - test funzionali con un insieme fisso di 50 frasi: chrF fra vecchia e nuova uscita ≥ 0,9
     (le uscite possono cambiare di poco per ragioni numeriche: niente confronto esatto);
   - latenza nuova ≤ 1,2 × vecchia; RSS ≤ 1,2 × vecchia;
   - import senza numpy; verifica SSE4.1 (`CT2_FORCE_CPU_ISA=GENERIC`, `ONEDNN_MAX_CPU_ISA=SSE41`).
3. **Modelli**: cambiano raramente; conversione riproducibile in un job manuale; un modello
   nuovo entra solo con licenza verificata e confronto di qualità (Flores+ devtest, 200 frasi).
4. **Licenze**: `tools/third-party.py` e la categoria `licences` esistente.
5. **Integrità**: hash nel catalogo firmato; il CI verifica che ogni hash corrisponda al file
   pubblicato.
6. **Test di regressione**: nella suite normale un **worker finto deterministico** (nessun
   download, pochi secondi): protocollo, coda, cancellazione, ciclo di vita, DOM in Qt headless.
   Il motore vero solo nel job selettivo.
7. **Durata della CI**: job selettivo solo se cambiano i file della traduzione o il componente
   (≈ 2–3 min, wheel e modello da 20 MB in cache). Nessun impatto sulle ottimizzazioni
   recenti (sharding, `test-select.py`).
8. **Categoria di test** `translation-engine` richiesta per i nuovi componenti in
   `tools/test-categories.py` (tier B).
9. **Protezione**: `translate.js` e `translateworker.py` (la sandbox) da aggiungere a
   `PROTECTED_JS`/`PROTECTED_PY` di `tools/fix-guard.py` (tier A, solo aggiunte). Decisione
   del proprietario.
10. **Porting futuri**: il protocollo e lo script della pagina sono indipendenti dal sistema;
    la sandbox (namespace, Landlock) è solo Linux; CT2 ha wheel per Windows/macOS.
11. **Benchmark selettivi**: settimanali o a ogni aggiornamento di CT2, mai a ogni PR.

---

## 13. Rischi e limitazioni

| Rischio | Probabilità | Impatto | Mitigazione |
|---|---|---|---|
| Proiezione dei tag via allineamenti imprecisa (link spostati, parole nel run sbagliato) | Media | Medio | Tre livelli (§9.6), test su un corpus di pagine reali salvate, ripiego per run. |
| Qualità del tiny inferiore a Firefox su alcune frasi | Media | Medio | Livello "Qualità" (base), beam 2 facoltativo; misura con COMET. |
| Pivot fr/de/es → en → it: errori sommati, latenza doppia | Alta (per fr) | Medio | Modelli base diretti per de/es; `itc-itc` per fr. |
| PC senza SSE4.1 esclusi | Certa (per quei PC) | Basso-medio | Messaggio chiaro; servizi esterni restano. |
| PC vecchi: schermata > 1 s | Media | Medio | Prima scrittura dei primi 8 segmenti; intra 1–2; misura in Fase 0. |
| Cambio di Python su Arch | Certa (prima o poi) | Basso | Wheel per tag Python, scaricato al bisogno. |
| Licenza MKL/GPL | — | Medio | Runtime compilato dal progetto senza MKL (§6.1). |
| Shadow root chiuse, iframe esterni | Certa | Basso | Documentato come limite. |
| Interazione col Dark Engine (`characterData`, `alt`) | Media | Basso | Lotti, niente `alt` all'inizio, test. |
| Fingerprinting della traduzione | Certa (se si traduce) | Basso | Niente automatico di default, documentato. |
| Peso del runtime (83 MB su disco) | Certa | Basso | Solo per chi usa la traduzione; build propria più piccola in futuro se serve. |
| Upstream CT2 abbandonato | Bassa (rilasci ogni 1–3 settimane nel 2026) | Alto | Versione fissata; il formato dei modelli resta leggibile; la build da sorgente resta possibile. |

---

## 14. Piano di implementazione suddiviso in fasi

Ogni fase: un ramo, una PR verso `main`, test, CHANGELOG, `docs/TESTING.md`.

| Fase | Contenuto | Uscita verificabile |
|---|---|---|
| **0 — Misure sul PC vecchio** (fuori dal repository) | Script dell'Appendice A sul PC senza AVX2: import/caricamento/latenza/RSS con intra 1 e 2; disponibilità di namespace utente e Landlock sul kernel Arch; canale nei sottoframe; costo del Dark Engine. | Tabella di misure reali. Se la schermata supera 2 s col tiny, rivedere (lotti più piccoli, base escluso). |
| **1 — Motore e modelli** | `translateworker.py` (protocollo, CT2, allineamenti, cancellazione), `translatemodels.py` (catalogo, download, hash, installazione atomica), `localtranslate.py` (QProcess, coda, priorità, timer, crash), controllo SSE4.1. | Test unitari con worker finto + test locale col motore vero. |
| **2 — Pagina** | `translate.js`: estrazione a fette, blocchi e run, IntersectionObserver, MutationObserver, scritture a lotti, ripristino, generazioni; aggiunte al canale (`passwords.py/js`, tier A). | Test Qt headless con worker finto su pagine di prova (SPA, shadow root aperte, iframe stessa origine, inondazione del DOM). |
| **3 — Interfaccia** | Pannello, stati del pulsante, modelli nelle Impostazioni, traduzione automatica ed esclusioni, finestra privata, stringhe nei 59 pacchetti. | Test dell'interfaccia esistenti + nuovi. |
| **4 — Sandbox e sicurezza** | Namespace, Landlock, rlimit, tetto RSS, test d'attacco, aggiornamento di `docs/SECURITY.md`. | Test che dimostrano rete e scrittura bloccate. |
| **5 — Manutenzione** | Voci in `components.json`, kind in `inventory.py`, job selettivo, categoria di test, `fix-guard.py`, licenze, README "External services", THIRD-PARTY. **Workflow e tool sono tier B: solo con il proprietario.** | CI verde, nessun runner extra nelle PR non correlate. |
| **6 — Benchmark** | Confronto con Firefox e Speedometer (§17) sul PC vecchio. | Rapporto con mediane e intervalli. |
| **7 — Facoltativo** | Popup per la selezione, modelli base/qualità, altre lingue, `vmap`, iframe di altra origine. | — |

---

## 15. File e componenti del repository da modificare

**Nuovi**
- `ike/localtranslate.py`, `ike/translateworker.py`, `ike/translatemodels.py`, `ike/langdetect.py`
- `ike/resources/translate.js`, `ike/resources/translate-catalog.json`, dati del rilevamento lingua
- `licenses/LICENSE.ctranslate2`, `licenses/NOTICE.sentencepiece`, attribuzioni OPUS-MT
  (+ licenza Intel se si ri-ospita il runtime)
- `tests/test_local_translate_engine.py` (protocollo, coda, ciclo di vita, crash),
  `tests/test_local_translate_page.py` (DOM in Qt headless, worker finto),
  `tests/test_local_translate_models.py` (hash, atomicità, zip malevoli),
  `tests/test_local_translate_sandbox.py`, `tests/fake_translate_worker.py`

**Modificati**
- `ike/translate.py` (servizio `"local"`), `ike/translatepanel.py`, `ike/features.py`
  (`translate_page`, `show_original`, `translate_always`, `translate_text`)
- `ike/window.py` (stati del pulsante, cambio scheda, `_url_changed`, chiusura scheda → cancellazione)
- `ike/config.py` **(tier A)**: `translate_engine`, `translate_auto_langs`, `translate_never_langs`,
  `translate_never_sites`, chiave nascosta del timeout — solo aggiunte
- `ike/passwords.py`, `ike/resources/passwords.js` **(tier A)**: registrazione dell'oggetto sul canale, solo aggiunte
- `ike/dialogs.py` (sezione traduzione: modelli), `ike/contextmenu.py` (selezione, ripristino)
- `ike/urlbar.py` e `ike/window.py` (icona a destra dell'ottagono, decisione del proprietario del 2026-12-02)
- `README.md` (funzione e tabella "External services": PyPI per il runtime, GitHub per i modelli),
  `CHANGELOG.md`, `docs/TESTING.md`, `docs/SECURITY.md`, `docs/THIRD-PARTY.md`, `docs/MAINTENANCE.md`
- `components.json`, `tools/inventory.py`, `tools/test-categories.py`, `tools/fix-guard.py`,
  `.github/workflows/tests.yml` (job selettivo) — **tier B, solo con il proprietario**
- `PKGBUILD`: nessun nuovo `depends`.

**Non toccare**: blocco pubblicità di YouTube, `ike_boot.py`, `updater.py`, firma.

---

## 16. Criteri di accettazione

Valutazione critica degli obiettivi proposti:

| Obiettivo | Fattibile? | Commento / alternativa |
|---|---|---|
| Processo spento: 0 MB | **Sì** | Nessun processo. Verifica: `pgrep -f translateworker` vuoto. |
| Coordinatore inattivo < 5 MB | **Sì** | Import pigri; oggetto quasi vuoto. Misura: RSS di I.K.E. prima/dopo l'import dei moduli (rumore ~1 MB). |
| CPU a riposo trascurabile | **Sì** | Nessun timer attivo a motore spento; 0 risvegli attribuibili (verifica con `perf stat`/`powertop`). |
| Caricamento modello < 1 s | **Sì su SSD**, incerto su disco meccanico a cache fredda | 0,06 s [MISURA-C]; import a freddo 0,5 s [MISURA-C]; su HDD la lettura di ~100 MB può costare ~1 s [STIMA]. Alternativa: "< 1 s a cache calda, < 2,5 s a freddo su HDD" + avvio anticipato all'apertura del pannello. |
| Prima traduzione visibile a caldo 100–300 ms | **Sì** | 13–25 ms per la frase [MISURA-C] + IPC e DOM; PC vecchio [STIMA] 50–200 ms. |
| Zona visibile a caldo < 1 s | **Sì col tiny**, incerto col base sui dual-core più vecchi | 0,1–0,4 s [MISURA-C]; PC vecchio 0,5–1,6 s [STIMA]. Alternativa: "primi segmenti < 300 ms, zona intera < 1 s col tiny su quad-core, < 2 s su dual-core". |
| RAM motore attivo < 300 MB | **Sì** con tiny e base | 85–95 MB tiny [MISURA-C]; tc-big no. |
| Speedometer a motore spento < 1 % | **Non dimostrabile come numero** | La variabilità di Speedometer è dell'ordine dell'1–2 % [STIMA]. Criterio alternativo: "nessuna differenza statisticamente significativa" (≥ 10 esecuzioni alternate per configurazione, test di Welch, 95 %), con la differenza delle mediane riportata. A motore spento non c'è codice in esecuzione: atteso 0. |
| Richieste esterne durante la traduzione: zero | **Sì** | Per costruzione + test (namespace di rete + registro delle richieste). Esclusi i download di modelli chiesti dall'utente, che non avvengono durante la traduzione. |
| Protezioni abbassate: zero | **Sì** | Nessuna impostazione toccata; test con Maximum. |

Criteri funzionali aggiuntivi:
- link, grassetti, liste e tabelle conservati (nessun nodo elemento sostituito);
- event listener della pagina funzionanti dopo la traduzione (test con clic);
- ripristino identico all'originale (confronto del `textContent`);
- nessun ciclo di traduzione su pagine che riscrivono il DOM;
- nessun dato su disco in finestra privata;
- tutti i test esistenti verdi.

---

## 17. Piano di benchmark e regressione

**Ambienti**: (1) il PC vecchio senza AVX2 (riferimento principale); (2) un PC recente;
(3) mai sui runner di CI per i numeri assoluti.

**Pagine**: copie locali statiche servite da un server HTTP locale (niente rete, niente
variabilità): 3 articoli di Wikipedia inglese, 2 siti di notizie, 1 documentazione tecnica,
1 negozio, 1 SPA di prova. Più versioni fr/de/es delle stesse pagine.

**Misura nella pagina, uguale per entrambi i browser**: ogni pagina di prova contiene un
proprio script che registra, con `performance.now()`, i cambi dei nodi di testo
(MutationObserver della pagina stessa): così si misura **anche Firefox** senza strumenti
interni. Metriche:
- T1: dal clic su "Traduci" al primo testo tradotto visibile;
- T2: dal clic a tutti i nodi inizialmente visibili tradotti;
- T3: pagina intera (scorrendo a velocità fissa con uno script di scorrimento);
- CPU: tempo CPU totale (utime+stime) di tutti i processi del motore per pagina;
- RAM: PSS (`/proc/<pid>/smaps_rollup`) del processo di inferenza al picco e a riposo;
- energia: RAPL (`/sys/class/powercap/intel-rapl`) se disponibile;
- inattività: risvegli e CPU nei 60 s dopo la fine.

**Qualità**: Flores+ devtest (200 frasi per coppia), chrF e COMET, stessi testi nei due motori
(Firefox: tramite la pagina di prova; I.K.E.: tramite il worker); in più una valutazione a occhio
di 30 frasi dal web reale.

**Speedometer 3**: copia locale dal suo repository (nessuna rete), 10 esecuzioni alternate per
configurazione (I.K.E. senza traduzione nella versione precedente / I.K.E. nuova a motore spento),
mediana, intervallo di confidenza, test di Welch.

**Regressione automatica (CI)**: solo nel job selettivo, A/B nello stesso job (§12).

**Regola di rapporto**: ogni numero con etichetta (misura su I.K.E. / misura del motore isolato /
dato upstream / stima), hardware descritto senza dati personali ("un PC vecchio senza AVX2").

---

## 18. Stima della complessità e dei tempi

| Parte | Righe [STIMA] | Sessioni di Claude [STIMA] |
|---|---|---|
| Worker + protocollo + allineamenti | 400–600 Python | 1–2 |
| Modelli e runtime (download, verifica, atomicità) | 300–400 Python | 1 |
| Coordinatore (coda, priorità, ciclo di vita) | 400–500 Python | 1–2 |
| `translate.js` | 900–1300 JavaScript | 3–4 |
| Interfaccia + 59 pacchetti di lingua | 300–500 Python | 2 |
| Sandbox | 150–250 Python (`ctypes`) | 1 |
| Test | 1000–1500 | inclusi sopra |
| AUTOMAT, CI, documentazione, licenze | — | 1–2 |
| Benchmark | — | 1 (+ tempo del proprietario sul suo PC) |
| **Totale** | **≈ 3500–5000** | **≈ 11–16 sessioni**, 3–5 settimane di calendario |

La parte più incerta è `translate.js` con la proiezione dei tag: è lì che va concentrata la
verifica su pagine reali.

---

## 19. Questioni ancora da verificare sperimentalmente

1. Prestazioni reali sul PC vecchio senza AVX2 (tiny e base, intra 1/2, cache fredda su HDD/SSD).
2. Qualità di de→it e es→it: base diretto contro pivot tiny; fr→it: pivot tiny contro `itc-itc`.
3. Qualità della proiezione dei tag con gli allineamenti sul corpus di pagine reali; quota di
   blocchi con un solo run.
4. `qt.webChannelTransport` nei sottoframe di altra origine in Qt 6.12.
5. Namespace utente e Landlock (ABI ≥ 4) sul kernel di Arch/CachyOS di default; comportamento con
   `kernel.unprivileged_userns_clone=0`.
6. Costo per il Dark Engine delle scritture a lotti (`characterData`).
7. Licenza effettiva dei modelli OPUS-MT base (Apache-2.0 contro CC-BY 4.0).
8. Costo di `OMP_WAIT_POLICY=PASSIVE` sulla latenza; utilità di `SCHED_BATCH`.
9. Costo d'avvio di `systemd-run --user --scope` per un tetto di memoria vero.
10. Percentuale di pagine con shadow root chiuse nel corpus.
11. Rilevamento lingua a trigrammi: precisione su testi brevi (< 200 caratteri).
12. Back-forward cache di Qt WebEngine: stato della traduzione nelle pagine ripristinate.
13. Dimensione e tempo di build di CT2 solo CPU senza MKL (§6.1), e velocità di oneDNN su un vero PC con AVX senza AVX2.

---

## 20. Prompt operativo per la futura implementazione

```
I.K.E. Translation Engine – implementazione, Fase <N>

Leggi CLAUDE.md, README.md, ROADMAP.md, CHANGELOG.md e poi
studio-ike-translation-engine.md (lo studio approvato del 2026-12-02): non ripetere
lo studio, usa le sue decisioni.

Decisioni già prese:
- CTranslate2 diretto (API Python) in UN processo separato (QProcess), avviato solo
  su richiesta, spento dopo 30 s senza richieste (15 s col risparmio batteria),
  condiviso fra le schede, priorità alla scheda attiva; nessun modello in RAM durante
  la navigazione normale; il processo si chiude per liberare la RAM.
- Runtime: CTranslate2 compilato dal progetto SENZA MKL (oneDNN statico, §6.1), per i
  tag Python cp314/cp315, pubblicato su una release GitHub con SHA-256 nel catalogo
  firmato, scaricato al primo uso; nessun nuovo depends nel PKGBUILD. (Il wheel PyPI
  ufficiale solo per i prototipi.)
- Modelli: OPUS-MT tiny int8 (en→it 20 MB) come predefinito; base per de/es→it;
  pivot sull'inglese come ripiego; convertiti dal progetto e pubblicati su una release
  GitHub con licenza e attribuzione; mai download senza un'azione dell'utente.
- Pagina: translate.js nel mondo 1 (ApplicationWorld), iniettato solo nelle schede
  tradotte; scrive solo nodeValue e attributi di testo (mai innerHTML); tag interni alle
  frasi proiettati con gli allineamenti (return_attention), ripiego per run.
- Comunicazione: secondo oggetto sul QWebChannel esistente di passwords.py/js (tier A,
  solo aggiunte).
- Sandbox del worker: user+net namespace, Landlock, no_new_privs, rlimit; nessuna
  promessa su ciò che non è dimostrato da un test.
- I servizi esterni restano come opzione (nessuna funzione tolta).

Fase da fare ora: <descrizione dal §14>.

Regole:
- Ramo dedicato, PR verso main, test nuovi (anche d'attacco), ruff + pytest, CHANGELOG e
  docs/TESTING.md aggiornati; documentazione del repository in inglese.
- Nessuna informazione sul proprietario nel repository.
- Non toccare il blocco pubblicità di YouTube; non riorganizzare pannelli, menu o
  impostazioni senza chiedere (l'icona a destra dell'ottagono è decisa, i suoi dettagli no;
  spostamento dei servizi online: da chiedere).
- File tier A (config.py, passwords.py/js, webview.py…): solo aggiunte.
- Workflow, tools/ e AUTOMAT (tier B): solo nella Fase 5 e con l'accordo del proprietario.
- Ogni numero di prestazioni con la sua etichetta: misura su I.K.E., misura del motore
  isolato, dato upstream o stima.
- Mai riportare un controllo che non è stato eseguito.
```

---

## Valutazione finale di fattibilità e sostenibilità

**Fattibilità tecnica: alta.**
- Il motore c'è ed è maturo (CT2 4.9.1, rilasci frequenti, licenza MIT, wheel per Python 3.10–3.15).
- I numeri misurati sul motore isolato sono molto sotto gli obiettivi: 20 MB di modello,
  ~90 MB di RAM, 13 ms per la prima frase, 0,1–0,4 s per una schermata anche con le sole
  istruzioni SSE4.1. Anche con un fattore 2–4 per i PC vecchi gli obiettivi restano raggiungibili
  col modello tiny.
- Il ciclo di vita "solo quando serve" è semplice e dimostrabile: il processo esiste o non esiste.
- L'integrazione con Qt WebEngine è realistica con le API web standard; i limiti (shadow root
  chiuse, iframe esterni) sono gli stessi di qualsiasi estensione e restano marginali.

**Il vero lavoro** è la pagina: estrazione, priorità, cancellazione e soprattutto la
**conservazione dei tag dentro le frasi**. CT2 non gestisce l'HTML (verificato): la proiezione
con gli allineamenti è il punto con più incertezza e va validata su pagine reali presto (Fase 2).

**Sostenibilità: buona**, a tre condizioni:
1. il runtime senza MKL si compila solo quando cambia CT2 (job selettivo, §6.1), non a ogni PR;
2. i test di tutti i giorni usano un worker finto, il motore vero solo in un job selettivo A/B;
3. il proprietario decide le questioni aperte: dettagli dell'icona a destra dell'ottagono (§11)
   e posto dei servizi online nel pannello (§11), `lang` della pagina tradotta (§10).

**Limite onesto**: i processori senza SSE4.1 non potranno usare il motore; per loro restano i
servizi esterni. Una pagina tradotta può accorgersi di essere stata tradotta.

---

## Appendice A — Script delle misure (da rieseguire in Fase 0)

Ambiente: `python3 -m venv venv && venv/bin/pip install ctranslate2==4.9.1 sentencepiece numpy pyyaml`
(numpy e PyYAML servono solo alla conversione). Modello: dai file di
`Helsinki-NLP/opus-mt_tiny_eng-ita` servono `final.model.npz.best-perplexity.npz` e `vocab.spm`.

`mkvocab.py` — vocabolario testuale dallo `.spm` (il convertitore Marian non legge lo `.spm`):

```python
import json, sys, sentencepiece as spm
sp = spm.SentencePieceProcessor(model_file=sys.argv[1])
with open(sys.argv[2], "w", encoding="utf-8") as f:
    for i in range(sp.get_piece_size()):
        f.write("%s: %d\n" % (json.dumps(sp.id_to_piece(i), ensure_ascii=False), i))
```

Conversione:

```
venv/bin/python -I mkvocab.py vocab.spm vocab.yml
venv/bin/ct2-marian-converter --model_path final.model.npz.best-perplexity.npz \
    --vocab_paths vocab.yml vocab.yml --output_dir tiny-en-it-int8 --quantization int8
```

`bench.py` — `python -I bench.py <modello> <intra_threads> <beam> <vocab.spm>`; stampa import,
caricamento, prima frase, 48 segmenti, RSS (da `/proc/self/status`) e thread:

```python
import os, sys, time, json
def rss():
    for l in open("/proc/self/status"):
        if l.startswith("VmRSS"): return int(l.split()[1]) // 1024
def threads(): return len(os.listdir("/proc/self/task"))
t0 = time.perf_counter(); r0 = rss()
import ctranslate2, sentencepiece as spm
t1 = time.perf_counter(); r1 = rss()
model, intra, beam = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
sp = spm.SentencePieceProcessor(model_file=sys.argv[4])
tr = ctranslate2.Translator(model, device="cpu", compute_type="int8",
                            intra_threads=intra, inter_threads=1)
t2 = time.perf_counter(); r2 = rss(); th = threads()
SENT = ["The quick brown fox jumps over the lazy dog.",
 "Click here to read the full article about the new climate policy.",
 "Our privacy policy explains how we collect, use and protect your personal data when you use our services.",
 "Sign in", "Subscribe to our newsletter",
 "Prices may vary depending on your location and the time of purchase.",
 "The European Central Bank kept interest rates unchanged on Thursday, citing persistent uncertainty about inflation.",
 "Researchers found that the new material can store twice as much energy as conventional batteries.",
 "Read more", "Terms of service", "Contact us", "Share this article on social media.",
 "He said that the project would be completed by the end of next year, although several delays have already been reported.",
 "Cookies help us deliver our services.", "Results 1 - 20 of 345", "Add to cart"]
tok = lambda s: sp.encode(s, out_type=str)
def run(b):
    res = tr.translate_batch([tok(s) for s in b], beam_size=beam, max_batch_size=32)
    return [sp.decode(r.hypotheses[0]) for r in res]
a = time.perf_counter(); run([SENT[1]]); b = time.perf_counter()
d = time.perf_counter(); run(SENT * 3); e = time.perf_counter(); r3 = rss()
tr.unload_model(); r4 = rss()
print(json.dumps(dict(import_s=round(t1 - t0, 3), load_s=round(t2 - t1, 3),
    rss_py=r0, rss_import=r1, rss_loaded=r2, threads=th,
    first_ms=round((b - a) * 1000), view48_ms=round((e - d) * 1000),
    rss_after=r3, rss_unloaded=r4)))
```

Simulazione delle istruzioni ridotte (solo il set di istruzioni, non la velocità di un PC vecchio):
`CT2_USE_MKL=0 CT2_FORCE_CPU_ISA=GENERIC ONEDNN_MAX_CPU_ISA=SSE41` oppure
`CT2_USE_MKL=1 CT2_FORCE_CPU_ISA=GENERIC MKL_ENABLE_INSTRUCTIONS=SSE4_2`.

Altre verifiche fatte (Appendice per la Fase 1):
- `callback` in greedy: restituire `True` ferma la frase (testato: 4 token poi stop) → cancellazione
  fine possibile, costo +20 %: usarla solo se i lotti piccoli non bastano.
- `return_attention=True`: forma `[token_arrivo × token_sorgente]`, costo ≈ 0, allineamenti buoni.
- Testo con tag o segnaposto (`<b>`, `⟦1⟧`): il modello li rovina → i tag restano fuori dal modello.
- Import e traduzione funzionano **senza** numpy e PyYAML.

## Appendice B — Fonti consultate

- CTranslate2 (OpenNMT/CTranslate2, master, dicembre 2026): `README.md`, `CMakeLists.txt`,
  `CHANGELOG.md`, `docs/{quantization,installation,performance,parallel,environment_variables,hardware_support,translation,memory,decoding}.md`,
  `include/ctranslate2/{translation.h,translator.h,replica_pool.h,models/model.h}`,
  `python/tools/prepare_build_environment_linux.sh`, `python/ctranslate2/converters/marian.py`;
  PyPI `ctranslate2` 4.9.1 (licenza MIT, wheel e dimensioni).
- Firefox (mozilla-firefox/firefox, main): file elencati al §2.1. Mozilla `translations`:
  `pipeline/train/configs/model/student.{tiny,base,base-memory}.yml`, `LICENSE`;
  `firefox-translations-models`: `README.md`, `LICENSE` (MPL-2.0).
- Hugging Face API: modelli Helsinki-NLP elencati al §4.2, schede di `opus-mt_tiny_eng-ita` e
  `opus-mt_tiny_ita-eng`.
- Arch Linux: ricerca pacchetti (`python` 3.14.10, `onednn`, `intel-oneapi-mkl`, `sentencepiece`),
  AUR (`ctranslate2`, `python-ctranslate2` 4.9.1).
- I.K.E. 1.1.38: file citati nei §1, §9, §12, §15.

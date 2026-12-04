> **1.1.44:** the effects were redrawn natively in `ike/cybereffects.py` (a stroke of I.K.E.'s
> circuit on each effect's own element; see CHANGELOG.md, 1.1.44). The SVG frames of this study,
> `ike/cyber-trial.dat` and `build-trial-assets.cjs`, are no longer used by the browser. The events
> listed below still start the effects, except locking the password manager (no effect) and the
> new tab (H now goes round the search field, whatever the background).

# Ramo di prova Cyber Effects

Apri **Impostazioni → Aspetto → I.K.E. Cyber Effects…**.
**Seleziona tutto** seleziona CE-A–CE-R. Conferma la finestra e applica le impostazioni.
Ogni effetto ha anche **Anteprima**, con geometrie e dati di esempio. L'impostazione generale degli effetti, il movimento ridotto e il risparmio energetico continuano a valere. Le preferenze di prova vengono salvate solo dopo un cambio esplicito.

| Effetto | Evento del browser da provare |
|---|---|
| A · Purge | Pulisci la cronologia recente, oppure cancella i dati di navigazione. La cronologia completata è distinta da richieste asincrone o parzialmente confermate. Qt non dà un esito aggregato per tutte le categorie. Un errore I/O, Qt o SQLite nella pulizia globale ha una conferma di errore separata. |
| B · Core | Avvia il controllo aggiornamenti con un canale configurato, oppure un nuovo aggiornamento delle liste. L'animazione è unica. Il feedback testuale e l'esito concreto restano quelli del gestore. |
| C · Scanner | Apri Ripara questo sito dopo che I.K.E. ha indicato una causa plausibile. Il percorso Maximum che delega allo scudo continua a farlo. |
| D · Ghost | Apri una nuova finestra privata. Il portale compare nella testata, con il browser già interattivo. |
| E · Decode | Apri il pannello Traduci e avvia una traduzione locale. L'indicazione appare con i primi blocchi del documento corrente e usa soltanto una sigla di lingua. |
| F · Vault | Apri il gestore passando da bloccato a sbloccato, oppure premi Blocca. Un blocco automatico non anima la finestra. |
| G · Matrix | Su una pagina HTTP(S), **QR · Indirizzo…** nel menu contestuale. Il QR locale appare subito. La versione di prova supporta URL fino a 106 byte codificati ed esclude URL con credenziali incorporate. Il dialogo conserva la leggibilità con movimento ridotto. |
| H · Network | Carica una nuova scheda visibile con sfondo ufficiale in modalità Riempi, zoom 100%. Prova ridotta a un impulso nativo lungo una piccola regione sull'Atlantico, anziché animare la superficie intera del prototipo. |
| I · Data Transfer | Mostra il pannello Download durante l'avvio o la ripresa di un trasferimento. L'impulso resta nella parte riempita e non parte per ogni aggiornamento percentuale. |
| J · Energy Switch | Attiva uno switch visibile con click o Space. La scarica accompagna lo scorrimento. |
| K · Tab Restore | Seleziona una scheda congelata o scartata. L'effetto viene emesso solo dopo che Qt conferma il ritorno allo stato Attivo. |
| L · Bookmark Circuit | Aggiungi un sito con la stella visibile. Il circuito prende il posto del pop in quella riproduzione, con il feedback testuale già presente. |
| M · Digital Seal | Esporta i preferiti. Il sigillo appare dopo la scrittura completata. |
| N · Kontrol HUD | Apri `ike:kontrol` con dati nella sessione. Fino a tre pad visibili pulsano in sequenza in luogo della crescita delle barre. |
| O · Workspace Coupler | Cambia spazio di lavoro. |
| P · Split Link | Apri la vista divisa. Un collegamento breve appare accanto al divisore. |
| Q · Find Lock | Cerca nella pagina passando da zero a una corrispondenza. Il feedback compare sul contatore. |
| R · Circuit Rest | Apri una nuova scheda con il logo animato consentito. Il logo usa una sequenza sola dei circuiti esistenti. |

I cambiamenti a H, N e R vengono recepiti alla prossima navigazione interna. Il cambio di impostazione sospende gli effetti già avviati. Le animazioni native Qt sono sovrapposizioni piccole, trasparenti al mouse, con timer attivi soltanto durante l'effetto. I fotogrammi vettoriali di un singolo effetto sono caricati su richiesta e rilasciati alla fine. L'archivio può essere rigenerato con `node study/cyber-effects/build-trial-assets.cjs`. Node serve durante la generazione, senza dipendenze aggiuntive per eseguire il browser. Le sovrapposizioni native non richiedono catture della pagina. Le pagine interne usano il proprio documento per gli effetti del logo e di Kontrol.

## Prove

- Test mirati in `tests/test_cyber_trial.py`. Coprono i 18 renderer, preferenze, movimento ridotto, arresto, durata, QR e zona di rispetto, e 150 sostituzioni senza overlay residui. Le prove con Qt WebEngine usano il profilo temporaneo predisposto dagli strumenti di test del progetto.
- Lettura indipendente del QR con zbar già presente nell'ambiente. Ha restituito senza differenze tre URL campione da 20, 42 e 106 byte. zbar serve alla prova e il browser non lo carica.
- Il benchmark Qt offscreen si lancia dalla radice con `PYTHONPATH=$PWD QT_QPA_PLATFORM=offscreen .venv/bin/python study/cyber-effects/bench-trial.py`. Misura CPU processo per una sovrapposizione nativa in una finestra di test e comprende tick, rendering e pulizia. Non misura KWin, la latenza input-to-present o il consumo con il compositore di produzione.

**Risultati osservati.** La selezione di regressioni (effetti, interruttori, impostazioni, password, download, riparazione, cronologia, nuova scheda e Kontrol) ha riportato 110 passati e 5 saltati. Il passaggio finale dei sette nuovi test è interamente verde. Il benchmark nativo riporta a 4K una mediana per sequenza di 11,594 ms CPU per Network e 19,700 ms per Purge, su tre ripetizioni. Il risultato a riposo del breve controllo a 4K è 1,719 ms CPU nella finestra di 1,31 s. Il banco ha un widget di fondo e non attesta equivalenza di CPU a riposo, GPU o latenza del browser completo. [Dati grezzi](bench-trial.json)

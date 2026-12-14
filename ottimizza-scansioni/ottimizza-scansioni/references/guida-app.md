# Guida all'app «Ottimizza scansioni»

L'app è una finestra che trasforma foto e scansioni in PDF leggeri, leggibili e ricercabili, pronti per i depositi telematici. Lavora **solo sul tuo computer**: nessun documento viene inviato in rete, né all'assistente né ad altri.

## Perché l'app si installa insieme alla skill

L'app e la skill sono **lo stesso programma**: la skill contiene il motore (gli script che raddrizzano, puliscono, comprimono e aggiungono il testo ricercabile); l'app è solo una finestra con i pulsanti sopra quel motore. Per questo:

- **si prepara una volta sola**: aggiungere la skill non installa da solo gli strumenti. La prima volta l'assistente controlla cosa manca sul computer (Python, OpenCV, OCRmyPDF, Tesseract con l'italiano), ti spiega cosa installerebbe e procede solo dopo il tuo sì; poi, se lo chiedi, crea il collegamento «Ottimizza scansioni» sulla Scrivania;
- **i documenti non passano dall'assistente**: con l'app scegli tu i file e premi tu i pulsanti. L'assistente non vede né le immagini né il testo, nemmeno i nomi dei file. È il modo più riservato di usare la skill, utile per gli atti con dati personali o sensibili;
- **non serve l'assistente per ogni documento**: una volta installata, l'app funziona da sola, anche senza connessione;
- **si aggiorna insieme alla skill**: il collegamento apre la copia della skill da cui è stato creato, quindi le correzioni a quella copia valgono sia per l'assistente sia per la finestra. Se installi la skill in un'altra cartella, ricrea il collegamento.

Puoi sempre usare la skill anche chiedendo all'assistente: in quel caso prepara il comando e, nelle app che lavorano nel cloud (Claude Desktop in chat, Cowork), te lo fa eseguire nel Terminale, così i documenti restano comunque sul tuo computer.

## Come si usa, passo per passo

1. **Scegli i file**: «Aggiungi file…» per foto o PDF, «Aggiungi cartella…» per una cartella di foto. Le pagine seguono l'ordine dell'elenco; i file scelti insieme vanno in ordine di nome.
2. **Profilo**: «Deposito» va bene quasi sempre (pulizia, colore automatico, file leggero). «Fedele» raddrizza ma tiene sempre il colore e non corregge la luce, quando colori e aspetto contano; «Conserva» lascia le immagini come sono (le converte solo se il formato non entra direttamente nel PDF, e lo segnala) e aggiunge il testo ricercabile; «Penale, atto formato dalla parte» forza il bianco e nero a 200 dpi.
3. **Rito**: scegli il tuo, e l'app controlla che il file rientri nei limiti di peso del deposito.
4. **Analizza** (consigliato): il pulsante dice quante pagine e quanto tempo servono. L'app prova tutte le pagine senza creare file, mostra il peso stimato per ogni scelta di colore e imposta da sola le opzioni consigliate (colore, ricerca dei bordi, «Pagine in grigio»), che puoi cambiare. Durante l'analisi vedi la pagina in corso e il tempo rimanente.
5. **Ottimizza**: crea il PDF accanto al primo file, con il nome che finisce in `.ottimizzato.pdf` (se esiste già, `.ottimizzato-2.pdf` e così via). L'originale non viene mai modificato. Con «Mostra l'anteprima» si apre il confronto prima/dopo.
6. **Controlla**: «Apri la cartella del risultato» e guarda ogni pagina. «Copia il riepilogo» copia l'esito da incollare dove vuoi (anche all'assistente: contiene solo numeri e avvisi).

## Il colore

- **Automatico**: l'app decide pagina per pagina fra bianco e nero (il più leggero), grigio e colore (per timbri, firme ed evidenziatori).
- **Bianco e nero**: il file più leggero; va bene per il testo stampato. Controlla che matita, timbri e tratti deboli restino leggibili.
- **Pagine in grigio / Pagine a colori**: eccezioni pagina per pagina, per esempio «1, 3-4». L'analisi compila da sola «Pagine in grigio» per le pagine a rischio; «Pagine a colori» la compili tu.
- Le ombre colorate delle foto fatte col telefono di solito vengono neutralizzate, così una pagina di solo testo fotografata in ombra resta in bianco e nero. Un'ombra dal bordo molto netto può restare: in quel caso scegli tu il colore della pagina.

## Foto e scansioni del telefono (WhatsApp)

- Spunta **«Il PDF contiene foto»** se il PDF è fatto di foto (tavolo ai bordi, foglio a trapezio): l'app cerca i bordi del foglio e lo raddrizza.
- Se il foglio **non viene trovato** (per esempio perché esce dall'inquadratura), dopo «Analizza» l'app ti chiede se vuoi indicare gli angoli a mano.
- **Indica gli angoli a mano…**: si apre una finestra per ogni foto o pagina. Trascina i 4 cerchi gialli sugli angoli del foglio (anche nella cornice grigia, se il foglio esce dalla foto: la parte mancante diventa bianca), poi premi **«Salva gli angoli (Invio)»** oppure **«Salta questa pagina (Esc)»**. Gli angoli si salvano in un file accanto al PDF (`….pdf.angoli.json`) e valgono finché il PDF non cambia.
- **Togli gli angoli salvati**: li cancella, per ricominciare da capo.
- Il riepilogo dice quante pagine sono state raddrizzate con ciascun metodo: «angoli a mano», «ricerca automatica», «DocAligner» (componente facoltativo) o «nessuna correzione».
- L'app raddrizza fogli piatti: un foglio **piegato** resta in parte storto. In quel caso conviene rifare la foto col foglio ben steso.

## Avvisi da non ignorare

- **«Il file non pesa meno dell'originale»**: con le opzioni scelte non conviene; tieni l'originale o prova il bianco e nero controllandolo.
- **«Il bordo degli angoli passa su segni scuri»**: gli angoli potrebbero tagliare del testo; controlla i margini nell'anteprima.
- **PDF firmati o con testo nativo**: quelli riconosciuti come tali vengono rifiutati, perché la firma si invaliderebbe e un atto nativo non va trasformato in immagine. Il riconoscimento non è infallibile: non dare all'app PDF firmati.

## Cosa resta a te

L'app non attesta la conformità all'originale: prima di depositare confronta ogni pagina con l'originale (timbri, firme, cifre, margini). L'attestazione resta dell'avvocato.

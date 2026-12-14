# Ottimizza scansioni

Trasforma **foto fatte col telefono e scansioni venute male** in PDF **leggeri, leggibili e ricercabili**, da controllare prima di allegarli ai depositi telematici (civile, penale, amministrativo, tributario).

> **Stato:** in prova sul ramo `feat/ottimizza-scansioni`, non ancora pubblicata come versione stabile. Esiti e limiti nel [rapporto delle prove](./TEST-REPORT.md).

## Cosa fa

- **Raddrizza** la pagina fotografata storta o in prospettiva e ritaglia il tavolo intorno al foglio. Se non è sicura di dove sia il foglio **non ritaglia** e lo dice.
- **Toglie ombre e luce irregolare**, ma i segni tenui o vicini ai bordi possono alterarsi.
- **Sceglie il colore pagina per pagina**: bianco e nero per il solo testo, colore se ci sono timbri, firme o evidenziature.
- **Alleggerisce il file**, con compressione senza perdita per il bianco e nero e JPEG per grigio e colore: i dettagli vanno controllati.
- **Aggiunge il testo ricercabile** (OCR), così puoi cercare una parola nel PDF.
- **Controlla il peso** rispetto ai limiti del rito scelto e ti avvisa se il file è troppo grande.

L'originale **non viene mai modificato**: il risultato è un nuovo file `nome.ottimizzato.pdf` accanto all'originale.

## Riservatezza

I documenti **restano sul tuo computer**: l'elaborazione avviene con strumenti gratuiti e open source installati in locale, senza servizi online.

L'assistente **non guarda le immagini né i PDF**: vede riepiloghi e avvisi (pagine, peso), senza contenuti dei documenti. In Claude Desktop e Cowork l'assistente ti prepara il comando e sei tu a eseguirlo nel Terminale (o in PowerShell su Windows), per evitare che i documenti siano elaborati nel cloud. Dettagli in [`references/riservatezza.md`](./ottimizza-scansioni/references/riservatezza.md).

Consiglio pratico: usa **nomi di file neutri** (per esempio `doc1.jpg`), perché i nomi possono comparire nella conversazione. Evita cartelle sincronizzate con iCloud, OneDrive o servizi simili.

## Come si usa

1. Installa la skill scaricando il file [`ottimizza-scansioni.skill`](./ottimizza-scansioni.skill).
2. Chiedi all'assistente, per esempio: *«Ottimizza le foto nella cartella Allegati per un deposito nel processo civile telematico»*.
3. L'assistente controlla quali strumenti ci sono sul computer. Se manca qualcosa ti spiega **cosa installerebbe, perché, con quale comando e come annullare**, e aspetta il tuo sì.
4. Chiedi l'**anteprima prima/dopo** per controllare ordine e ritagli. Per timbri, firme e cifre, ingrandisci il PDF finale accanto all'originale.

### Profili

| Profilo | Quando usarlo |
|---|---|
| `deposito` (predefinito) | Uso normale: pulizia, colore automatico, file leggero |
| `fedele` | Ritaglia e raddrizza, mantiene il colore e non corregge la luce; ricomprime comunque l'immagine. Per documenti contestati preferire `conserva` |
| `conserva` | Quando conta ogni tratto (colori, carta, cancellature): nessuna elaborazione: JPEG, PNG e TIFF compatibili restano invariati, negli altri casi avviene una conversione segnalata nel rapporto; si aggiunge solo il testo ricercabile. Il file pesa circa quanto le foto |
| `atto-della-parte-penale` | Atti formati personalmente dalle parti, depositati come atto principale nel penale: bianco e nero a 200 dpi, come chiedono le specifiche |

## Usarla come programma, senza assistente

La guida completa all'app, con il motivo per cui si installa insieme alla skill, è in [`ottimizza-scansioni/references/guida-app.md`](ottimizza-scansioni/references/guida-app.md).

Dopo la prima installazione puoi chiedere all'assistente di **creare un collegamento sulla Scrivania** («Ottimizza scansioni»). Con un doppio clic si apre una finestra (su Linux, al primo avvio, può servire un clic destro sull'icona e «Consenti l'avvio»; se la Scrivania non mostra icone, apri il collegamento dalla cartella Scrivania):

1. **Aggiungi file…** oppure **Aggiungi cartella…**: le pagine seguono l'ordine dell'elenco;
2. scegli **profilo** e **rito**; solo con il profilo **Deposito** puoi scegliere anche il **colore** (per esempio «Bianco e nero», più leggero) e, nei campi **Pagine in grigio** e **Pagine a colori**, le eccezioni pagina per pagina (es. «1, 3-4»);
3. se vuoi un consiglio, premi **Analizza**: prova tutte le pagine (circa 20 secondi a pagina), ti mostra il peso stimato per ogni scelta di colore nel profilo Deposito, senza testo ricercabile, e imposta le opzioni consigliate compatibili con le scelte attuali, che puoi cambiare;
4. se il PDF contiene foto con il tavolo ai bordi o il foglio a trapezio (tipico delle scansioni del telefono o di WhatsApp), spunta **«Il PDF contiene foto»**; se dopo **Analizza** il foglio non viene trovato, l'app ti chiede se vuoi indicare gli angoli a mano (oppure usa tu il pulsante **Indica gli angoli a mano…**): trascina i 4 angoli su ogni pagina, anche nella cornice grigia se il foglio esce dalla foto, e premi Invio per salvare oppure Esc per saltare. Per questa funzione scegli i singoli file con **Aggiungi file…**;
5. premi **Ottimizza**: una barra mostra che sta lavorando, il riepilogo compare nella finestra (con **Copia il riepilogo** lo copi), il PDF nasce accanto al primo file e, se lo hai scelto, si apre l'anteprima prima/dopo;
6. **Apri la cartella del risultato** e controlla il PDF.

L'assistente non partecipa: tutto resta sul tuo computer. Per togliere il collegamento basta cestinarlo. Se sposti o aggiorni la skill, chiedi all'assistente di rifarlo.

## Requisiti

- Python con un ambiente dedicato (l'assistente usa `uv`), OpenCV e OCRmyPDF.
- Tesseract con la lingua italiana, per il testo ricercabile. **Senza Tesseract la skill funziona lo stesso**, ma il PDF non sarà ricercabile.
- Funziona su macOS, Windows e Linux. I test automatici girano sui tre sistemi; la prova di installazione su un PC Windows reale è ancora da fare.

Istruzioni per ogni sistema in [`references/installazione.md`](./ottimizza-scansioni/references/installazione.md).

## Limiti da conoscere

- **Lo strumento non attesta la conformità**: l'attestazione resta dell'avvocato, dopo aver confrontato il PDF con l'originale.
- La skill serve agli **allegati**, salvo l'eccezione penale per gli atti formati personalmente dalle parti.
- Le **annotazioni a matita molto tenui** possono schiarirsi troppo: se ci sono, usa il profilo `conserva`.
- Nelle **ombre molto scure** il testo può restare poco leggibile: meglio rifare la foto con più luce.
- I **limiti di peso** dei depositi cambiano: sono raccolti al 13 dicembre 2026, ma alcuni valori sono ancora da confermare ([`references/limiti-deposito.md`](./ottimizza-scansioni/references/limiti-deposito.md)).

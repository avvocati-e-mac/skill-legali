# PDF evidenziato e link alle pagine

Apri questa guida solo quando l'utente chiede di **evidenziare nel PDF** i passi
citati da un memo, un atto o un documento scritto con l'IA, oppure di rendere
**cliccabili** le citazioni verso le pagine. Le citazioni ordinarie non ne hanno
bisogno.

Il risultato è una **copia** del PDF (`contratto.evidenziato.pdf`) con i passi
evidenziati in giallo, più un documento i cui link portano alla pagina giusta di
quella copia. L'originale non viene mai modificato.

## Prima di installare: chiedi e spiega

Gli script richiedono `pypdfium2` (trova le parole nella pagina) e `pypdf`
(scrive le evidenziazioni e legge i link dei PDF). Controlla prima con
`scripts/check_environment.py`, eseguito con il Python che userai.

Se manca qualcosa, **fermati e scrivi all'utente**, senza gergo e prima di
eseguire qualsiasi comando:

1. **Cosa manca**: per esempio «il componente gratuito pypdf, circa 5 MB
   installato, licenza BSD» oppure «pypdfium2, circa 8 MB installato, licenze
   BSD/Apache». Misura le dimensioni reali se devi essere preciso.
2. **Perché serve**: «per aggiungere le evidenziazioni gialle a una copia del
   PDF; il tuo originale non viene toccato».
3. **Dove lo installerai e con quale comando**: un ambiente dedicato in una
   cartella precisa, con il comando esatto che eseguirai (esempi sotto).
4. **Cosa non farai**: nessuna modifica al Python di sistema, nessun `sudo` o
   permesso di amministratore, nessun invio dei documenti in rete. Lo
   scaricamento riguarda soltanto il componente, dal registro ufficiale PyPI.
5. **Come annullare**: basta cancellare la cartella dell'ambiente dedicato.
6. **L'alternativa senza installazione**: citazioni con pagina e link semplici,
   senza evidenziazione e senza controllo automatico dei link.

Poi **attendi un sì esplicito**. Un permesso già dato nella stessa conversazione
per la stessa installazione non va chiesto di nuovo. Senza permesso usa
l'alternativa e dichiaralo. Non usare mai `--break-system-packages`, `sudo` o
installazioni globali per aggirare un rifiuto del sistema.

Esempio Mac/Linux, con una cartella scelta insieme all'utente:

```sh
python3 -m venv '/percorso/scelto/pdf-venv'
'/percorso/scelto/pdf-venv/bin/python' -m pip install pypdfium2 pypdf
```

Esempio Windows (PowerShell):

```powershell
py -3 -m venv 'C:\PercorsoScelto\pdf-venv'
& 'C:\PercorsoScelto\pdf-venv\Scripts\python.exe' -m pip install pypdfium2 pypdf
```

Se esiste già l'ambiente Docling creato con pip, puoi proporre di aggiungervi i
due componenti, con le stesse sei informazioni. Su macOS e su molte
distribuzioni Linux il Python di sistema rifiuta `pip install`: è normale ed è
un motivo in più per usare l'ambiente dedicato.

**Per runtime:**

- **Claude Code, Codex CLI e app Codex:** esegui i comandi solo dopo il sì,
  nella shell disponibile.
- **Claude Cowork / Claude Desktop:** gli script possono girare in un ambiente
  isolato diverso dal computer dell'utente. Verifica dove finisce la copia
  evidenziata e consegnala nella cartella della pratica; se non puoi, dillo.
- **Runtime che non permette installazioni:** fornisci all'utente i comandi e
  spiega in una riga cosa fa ciascuno; non fingere di averli eseguiti.

## Flusso

1. **Riscontra i passi** come in [citazioni.md](citazioni.md). I passi da
   evidenziare vengono dal **registro** (il testo realmente estratto dal PDF),
   mai dalla parafrasi del memo: una parafrasi non si trova nel PDF.
2. **Prepara un file JSON** con un elemento per citazione:

   ```json
   [{"id": "C01", "quote": "consegna avvenuta il 12 marzo 2026", "pages": [2]},
    {"id": "C02", "quote": "restituire l'immobile entro il 30 giugno", "pages": [4, 5]}]
   ```

   `pages` contiene le pagine fisiche contigue in cui cercare (la prima pagina
   del PDF è 1).
3. **Crea la copia evidenziata:**

   ```sh
   python3 '/percorso/SKILL/scripts/highlight_pdf_quotes.py' \
     --pdf '/pratica/originali/contratto.pdf' --quotes '/pratica/lavoro/citazioni.json' \
     --report '/pratica/lavoro/contratto.evidenziazione.json'
   ```

   Senza `--output` la copia si chiama `contratto.evidenziato.pdf` e sta
   accanto all'originale. Lo script non sovrascrive mai file esistenti.
   Evidenzia **solo** i passi con un'unica corrispondenza; ambigui, non trovati
   o con confini incerti vengono saltati ed elencati in `skipped_ids`. Se
   nessun passo è utilizzabile, la copia non viene creata.
4. **Collega le citazioni alla copia**, con link relativi e la barra `/`.
   Il documento e i PDF devono stare nella stessa cartella o in sottocartelle:

   - Markdown: `(p. 4)` → `([p. 4](<contratto.evidenziato.pdf#page=4>))`
   - Word: collegamento ipertestuale a `contratto.evidenziato.pdf#page=4`
   - PDF prodotto con Pandoc/LaTeX: in prova ha scritto il nome del file con
     `%20` letterale e la destinazione con nome `page=4` invece della pagina 4,
     quindi il link non porta alla pagina e, con spazi nel nome, nemmeno al file.
     Controllalo sempre con il punto 5. Se serve un memo in PDF con link alle
     pagine, preferisci nomi di file senza spazi e avvisa l'utente che il link
     può aprire il documento alla prima pagina; in alternativa consegna il memo
     in `.docx` o Markdown. Questa skill non corregge automaticamente quei link.

   La citazione scritta `(p. 4)` resta sempre visibile: il link è un aiuto, non
   la sostituisce.
5. **Controlla i link:**

   ```sh
   python3 '/percorso/SKILL/scripts/check_links.py' '/pratica/lavoro/memo.docx'
   ```

   Funziona con `.md`, `.docx` e `.pdf` e non modifica nulla. Segnala file
   mancanti, pagine inesistenti, percorsi assoluti o con `\`, destinazioni con
   nome e **differenze di maiuscole o di accenti** nei nomi dei file. Sul Mac e
   su Windows quei link funzionano lo stesso, su Linux o dopo uno spostamento no.
   Nei PDF legge l'azione grezza: in `/GoToR` un `%20` fa parte del nome e non
   viene decodificato. Correggi solo i link davvero guasti, sul documento di
   lavoro o su una sua copia.
6. **Guarda la copia.** Apri le pagine evidenziate o rendile in immagine e
   **guardale**. Riferisci quali pagine hai controllato davvero: il numero di
   annotazioni nel report non prova che siano tutte giuste o complete.

## Limiti da dichiarare

- **Lettori PDF:** `#page=N` funziona di solito con Acrobat e nei browser.
  Anteprima di macOS e Word possono aprire il file alla prima pagina. Lo script
  verifica che file e pagina esistano, non che il lettore dell'utente segua il
  link: se l'utente lo chiede, fai una prova di clic e riferiscine l'esito.
- **Completezza:** riporta `highlight_covers_all_citations`. Se è `false`,
  elenca i passi non evidenziati e il motivo.
- **PDF firmati digitalmente:** la copia aggiunge le annotazioni in coda al
  file e l'originale resta identico byte per byte (`original_bytes_preserved_as_prefix`).
  La copia resta comunque una **copia di lavoro**: la firma va verificata solo
  sull'originale e la copia non va depositata come originale firmato. Un file
  `.p7m` va prima estratto, con il permesso dell'utente.
- **PDF protetti da password:** lo script li rifiuta. Chiedi all'utente una
  copia non protetta, se può fornirla.
- **Scansioni senza testo:** non si possono evidenziare con questo metodo,
  perché l'OCR di Docling non è dentro il PDF. Dichiaralo e cita la pagina.
- **Parole spezzate con il trattino a fine riga** o numeri di pagina in mezzo al
  passo: il passo può risultare `text_not_found`. Non forzare l'evidenziazione:
  scegli un frammento più breve, verificato, oppure dichiara il limite.
- **Riservatezza:** la copia contiene l'intero documento. Tienila nella cartella
  della pratica. Le annotazioni contengono solo l'ID della citazione, non il
  nome dell'utente né commenti.

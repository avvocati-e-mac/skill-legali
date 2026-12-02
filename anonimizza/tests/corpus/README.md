# Corpus sintetico per il collaudo dell'anonimizzazione

Tutti i dati di questo corpus sono **inventati**: nomi, codici fiscali, IBAN, partite IVA,
telefoni, indirizzi, numeri di ruolo e documenti non appartengono a persone o società reali.
Hanno solo la forma corretta (cifre di controllo valide). Sono reali soltanto le istituzioni
(es. Tribunale di Bologna, Corte di cassazione) e i riferimenti normativi, usati come controlli negativi.

## Contenuto

- `sviluppo`: 19 documenti. I primi 9 (citazione, ricorso lavoro, locazione, verbale, perizia, diffida PEC,
  sentenza, modulo di procura, documento misto difficile) e 10 aggiunti: ricorso monitorio con decreto
  ingiuntivo, comparsa di costituzione e risposta, querela, atto di precetto e pignoramento presso terzi,
  verbale di assemblea condominiale, contratto di lavoro subordinato, scambio di email informali
  (con inoltri e citazioni), trascrizione OCR sporca di una scansione, relazione del CTU medico-legale,
  ricorso per separazione con figli minori.
- `verifica`: 10 documenti di stile diverso, per la verifica finale (decreto ingiuntivo, precetto, verbale di
  conciliazione, relazione CTU, nota spese, capitoli di prova, chat, amministrazione di sostegno, verbale di
  dibattimento a dialogo, cessione di quote).
- I documenti nuovi coprono forme irregolari: codici fiscali e IBAN con spazi o in minuscolo, telefoni in molte
  forme (anche esteri), date di nascita in formati diversi, numeri di ruolo con sigla prima o dopo, indirizzi senza
  via o con "c/o", nomi stranieri, con particelle o uguali a parole comuni o a città, nomi di battesimo e
  soprannomi, e testi con danni da OCR (anche sui dati, registrati in `menzioni_md`).

Per ogni documento: `<id>.docx`, `<id>.pagine.md` (formato di `export_page_references.py`, righe a 72 colonne),
`<id>.md` (markdown semplice) e `<id>.gold.json`.

## Schema del file gold

- `entita`: persone, società e dati (codici, contatti, indirizzi...). Ogni voce ha `id`, `categoria`,
  `classe` (`diretto` o `indiretto`) e `menzioni` (testi esatti presenti nel docx).
  Le persone hanno anche `nome`, `cognome`, `genere`, `ruolo`, `menzioni_md` (varianti solo del markdown:
  OCR o sillabazione), `dove` e `solo_revisione_cancellata` (vero se il nome compare solo in una
  revisione tracciata cancellata: dopo l'accettazione non deve comparire).
- `negativi`: testi che devono restare intatti (tribunali, norme, citazioni di sentenze).
- `da_segnalare`: dati particolari, minori, tentativi di iniezione nel testo.
- `casi`: etichette dei casi difficili presenti nel documento.
- `dati_oracolo`: l'elenco che un utente scriverebbe a mano (persone, società, altri).

## Come generarlo

```bash
python3 anonimizza/tests/corpus/genera_corpus.py --uscita /percorso/cartella            # entrambi gli insiemi
python3 anonimizza/tests/corpus/genera_corpus.py --uscita cartella --insieme sviluppo --semi 1,2,3
```

Lo stesso seme produce file identici byte per byte. Collaudo del generatore:
`python3 -B -m unittest discover -s anonimizza/tests -v`.

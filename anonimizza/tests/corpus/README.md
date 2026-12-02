# Corpus sintetico per il collaudo dell'anonimizzazione

Tutti i dati di questo corpus sono **inventati**: nomi, codici fiscali, IBAN, partite IVA,
telefoni, indirizzi, numeri di ruolo e documenti non appartengono a persone o società reali.
Hanno solo la forma corretta (cifre di controllo valide). Sono reali soltanto le istituzioni
(es. Tribunale di Bologna, Corte di cassazione) e i riferimenti normativi, usati come controlli negativi.

## Contenuto

- `sviluppo`: 9 documenti (citazione, ricorso lavoro, locazione, verbale, perizia, diffida PEC,
  sentenza, modulo di procura, documento misto difficile).
- `verifica`: 4 documenti di stile diverso, per la verifica finale.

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

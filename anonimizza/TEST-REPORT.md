# Test della skill anonimizza — misure sul corpus sintetico

Data: 2 dicembre 2026. Branch `feat/anonimizza`, non pubblicato su main.

## Come si riproducono

```bash
python3 -B -m unittest discover -s anonimizza/tests -v          # livelli A, B, C (offline)
python3 -B anonimizza/tests/misura.py --residui                  # tabella qui sotto
python3 -B anonimizza/tests/misura.py --motore VECCHIO_MOTORE.py # confronto con un'altra versione
```

Il corpus è inventato: nessuna persona, società o pratica reale. Lo crea `tests/corpus/genera_corpus.py`
con semi fissi, sempre identico byte per byte. Comprende 9 documenti di sviluppo, ciascuno in tre formati:

- `.docx` costruito a mano, con nomi spezzati su più frammenti, revisioni, commenti, note, intestazioni e metadati;
- `.md` semplice;
- `.pagine.md` nello stile della skill Docling.

Altri 4 documenti formano l'**insieme di verifica**: non si usano per mettere a punto il motore e si misurano solo alla fine.

## Cosa si misura

- **Richiamo per entità (livello B):** al motore si danno i DATI giusti, come se il modello avesse classificato tutto senza errori. Una persona conta come protetta solo se **nessuna** delle sue menzioni resta nel file. La ricerca dei residui avviene in tutte le parti del `.docx` e in forma normalizzata: maiuscole, accenti, lettere cirilliche sosia, spazi invisibili, «Ros-\nsi».
- **Negativi conservati:** tribunali, articoli di legge e numeri di Cassazione che **non** devono sparire.
- **Copertura dell'analisi (livello C):** quota di entità che l'analisi propone da sola (segnaposto automatici, candidati, parole da classificare), prima di qualsiasi modello. Quello che l'analisi non propone, il modello non lo vede.

## Risultati — insieme di sviluppo

| Motore | Formato | Richiamo per entità | Diretti | Indiretti | Negativi | Copertura analisi |
|---|---|---|---|---|---|---|
| v1.9 originale | docx | 83,1% | 129/152 | 9/14 | 40/40 | 76,7% |
| v1.9 originale | .md / .pagine.md | non gestiti | — | — | — | — |
| 2.0-dev | docx | **100%** | 152/152 | 14/14 | 40/40 | 96,6% |
| 2.0-dev | .pagine.md | **100%** | 143/143 | 14/14 | 40/40 | 92,2% |
| 2.0-dev | .md | **100%** | 143/143 | 14/14 | 40/40 | 93,8% |

Cosa sfuggiva alla v1.9 nel docx: URL e profili (0/11), conti correnti (0/3), comuni (1/5), documenti d'identità (3/6), date di nascita, CAP e alcune persone.

I correttivi che hanno chiuso le ultime lacune emerse dal corpus sono quattro:

- **campi dei moduli con etichetta** («Luogo di nascita: Brescia», anche quando etichetta e valore stanno in due celle di tabella Word);
- **varianti da OCR** dei nomi classificati («Gall0», «Orlandl»), sostituite con avviso;
- **nomi in MAIUSCOLO dopo un'etichetta** («Dipendente: FERRARA LAURA»);
- **misuratore che distingue le maiuscole**: «il gallo» minuscolo non è un residuo di «Gallo».

`tests/test_soglie.py` blocca questi valori: una modifica che li abbassa fa fallire i test.

## Limiti — leggere prima di fidarsi dei numeri

1. **Il 100% del livello B non significa «documento anonimo».** Vale solo se il modello classifica tutto bene; il livello D, con un modello locale vero, non è ancora stato eseguito.
2. **Il corpus è stato scritto conoscendo i difetti del motore.** L'insieme di verifica e il red team finale «alla cieca» servono a misurare quanto i numeri reggono su casi nuovi.
3. **La copertura resta sotto il 100%.** L'analisi non propone ancora da sola:
   - sigle di società come «E.C. Costruzioni», «T.I. Impianti»;
   - studi legali composti da cognomi;
   - nomi a inizio riga in MAIUSCOLO nei .md («BRAMBILLA CHIARA»);
   - qualifiche lavorative rare («Responsabile del reparto fonderia»).

   Se l'avvocato o il modello non le indicano, restano in chiaro.
4. **Identificativi indiretti** (date, importi, eventi, datore di lavoro): il motore ne protegge solo una parte e il resto lo segnala. La revisione umana resta necessaria, guidata dalla scheda `_REVISIONE.md`.

## Ancora da misurare

- Insieme di verifica (alla fine della messa a punto).
- Livello D: classificazione con un modello locale (Qwen 3.6 35B A3B, Gemma 4 26B A4B), solo con il consenso di Filippo perché il Mac è carico.
- Livello E: giro completo con ripristino; confronto tra gli stili «scuola» e «codici».
- Livello F: tentativo di reidentificazione.

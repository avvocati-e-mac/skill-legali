# Preregistrazione — misura sul quarto insieme di verifica

Scritta il 3 dicembre 2026 **prima** di generare o misurare `verifica4`.
Il commit che contiene questo file fissa il motore, le regole e i criteri. Dopo la misura non si cambia nulla per migliorare i numeri di questo insieme.

## Perché un quarto insieme

La misura su `verifica3` (`PREREGISTRAZIONE-verifica3.md`) non ha raggiunto la soglia sugli elementi da lasciare in chiaro: 92,3% contro 98%. Le cause trovate dopo sono state corrette:
- date «gg.mm.aaaa» prese per telefoni;
- «Persona A Mevia» letto come comune seguito da indirizzo.

`verifica3` non è quindi più indipendente. Da allora sono cambiati anche, su indicazione del red team di Astra e con le scelte dell'utente:
- il file `_ANON` prende il nome definitivo solo dopo i controlli;
- le chiamate al modello non usano proxy né reindirizzamenti;
- la rilettura usa pezzi sovrapposti con un limite rigido e scarta solo gli pseudonimi assegnati davvero (dalla TABELLA);
- nei Word le immagini diventano riquadri vuoti e gli oggetti incorporati vengono tolti;
- i nomi in minuscolo si sostituiscono dopo un titolo o quando nome e cognome compaiono insieme.

## Insieme

- `tests/corpus/modelli_verifica4.py`: scritto da Codex GPT-6 Astra senza accesso al motore, ai risultati e agli altri insiemi di verifica; mai letto da chi sviluppa il motore.
- 8 tipi di atto × 5 semi (401–440) = 40 documenti, formato docx.
- Valgono come **8 famiglie strutturali**, non come 40 prove indipendenti.

## Procedura (identica a verifica3)

1. Oracolo: `misura.py --insieme verifica4 --semi 401-440`.
2. `livello_d.py --insieme verifica4 --semi 401-440 --documenti 40 --secondo-passaggio --cartella DIR --etichetta qwen --timeout 900` con Qwen3.6-35B-A3B UD-Q3_K_XL.
3. `livello_d.py ... --solo-rilettura --etichetta ds4 --timeout 1800` con ds4 Qwen3.8-Flash-Next Q2.
4. `rizzo_pii.py salva DIR` (rizzo-pii-0.3B ONNX, soglia 0,5).
5. `combinazioni.py DIR --nomi "<configurazioni qui sotto>"`, una sola esecuzione.

Il registro completo di ogni passo viene conservato, senza filtri, per poter diagnosticare i documenti bloccati.

## Configurazioni misurate (solo queste)

| Nome in `combinazioni.py` | Ruolo |
|---|---|
| `nessuna` | base: solo classificazione Qwen + regole |
| `rizzo_orig + ds4 [categoria] [+sedi]` | **principale** |
| `rizzo_orig + qwen [categoria] [+sedi]` | **riserva** (senza ds4) |
| `ds4 [+sedi]` | descrittiva |
| `qwen [+sedi]` | descrittiva |

## Indicatori da riportare

1. Documenti prodotti / 40 (bloccati separati dalle fughe).
2. Richiamo per entità sui soli documenti prodotti (diretti e indiretti separati).
3. Richiamo complessivo, con i bloccati contati come «non protetti».
4. Negativi conservati.
5. Segnalazioni per documento e quota non attesa.
6. Risultati per famiglia e confronto appaiato con la base (valori *p* descrittivi).

## Soglie fissate in anticipo (configurazione principale)

- Documenti prodotti ≥ 38/40.
- Negativi conservati ≥ 98%.
- Richiamo sui documenti prodotti ≥ 95%.

Se le soglie non vengono raggiunte, lo si dichiara così com'è. Le correzioni successive andranno misurate su un insieme nuovo.

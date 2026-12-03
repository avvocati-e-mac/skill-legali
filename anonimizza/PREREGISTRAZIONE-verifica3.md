# Preregistrazione — misura finale sul terzo insieme di verifica

Scritta il 3 dicembre 2026 **prima** di generare o misurare `verifica3`.
Il commit che contiene questo file fissa il motore, le regole e i criteri. Dopo la misura non si cambia nulla per migliorare i numeri di questo insieme.

## Insieme

- `tests/corpus/modelli_verifica3.py`: scritto da Codex GPT-6 Astra senza accesso al motore né ai risultati, e mai letto da chi sviluppa il motore.
- 8 tipi di atto × 5 semi (301–340) = 40 documenti, formato docx.
- Valgono come **8 famiglie strutturali**, non come 40 prove indipendenti: semi diversi cambiano le identità, non la struttura (osservazione del red team di Astra).

## Procedura (identica a quella usata sullo sviluppo)

1. `livello_d.py --insieme verifica3 --semi 301-340 --documenti 40 --secondo-passaggio --cartella DIR --etichetta qwen` con Qwen3.6-35B-A3B UD-Q3_K_XL (classificazione e rilettura Qwen).
2. `livello_d.py ... --solo-rilettura --etichetta ds4` con ds4 Qwen3.8-Flash-Next Q2, `--timeout 1800`.
3. `rizzo_pii.py salva DIR` (rizzo-pii-0.3B ONNX, soglia 0,5).
4. `combinazioni.py DIR --nomi "<configurazioni qui sotto>"`, una sola esecuzione.

## Configurazioni misurate (solo queste)

| Nome in `combinazioni.py` | Ruolo |
|---|---|
| `nessuna` | base: solo classificazione Qwen + regole |
| `rizzo_orig + ds4 [categoria] [+sedi]` | **principale** (con ds4) |
| `rizzo_orig + qwen [categoria] [+sedi]` | **riserva** (senza ds4, per computer comuni) |
| `ds4 [+sedi]` | descrittiva: contributo di ds4 da solo |
| `qwen [+sedi]` | descrittiva: contributo di Qwen da solo |

## Perché queste

- **Sviluppo** (38 documenti nuovi, semi 191–228):
  - principale: 100% (744/744 diretti, 149/149 indiretti), negativi 204/204, 1,2 segnalazioni per documento;
  - riserva: 99,8%, negativi 203/204, 1,0 segnalazioni per documento;
  - base: 99,4%.
- **Lo sviluppo è vicino al tetto** e non distingue il contributo di rizzo. La scelta di tenere rizzo (solo nomi e codici sicuri, sul file originale, conteggiati solo se rimasti in chiaro) viene dall'insieme di verifica 2. Quell'insieme è stato già usato per 8 configurazioni e va considerato **esplorativo**: lo dichiariamo.
- **Le regole che sommano tutte le segnalazioni** (unione) coprono tribunali e citazioni (negativi 195–198/204 sullo sviluppo): escluse.

## Indicatori da riportare

1. Documenti prodotti / 40 (bloccati separati dalle fughe).
2. Richiamo per entità sui soli documenti prodotti (diretti e indiretti separati).
3. Richiamo complessivo, con i bloccati contati come «non protetti».
4. Negativi conservati.
5. Segnalazioni per documento e quota non attesa.
6. Risultati per famiglia (tipo di atto) e confronto appaiato per documento con la base. I valori *p* sono descrittivi.

## Soglie fissate in anticipo (per la configurazione principale)

- Documenti prodotti ≥ 38/40.
- Negativi conservati ≥ 98%.
- Richiamo sui documenti prodotti ≥ 95%.

Se le soglie non vengono raggiunte, lo si dichiara così come è. Le correzioni successive andranno misurate su un insieme nuovo.

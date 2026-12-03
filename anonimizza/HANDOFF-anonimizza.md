# Handoff — skill anonimizza (branch feat/anonimizza, NON su main)

Stato al 2026-12-02. La skill è ancora in prova: niente merge su main, niente README/CLAUDE.md/AGENTS.md su main.

## Fatto
- Motore 2.0-dev: .docx/.md/.pagine.md, classificazione con modello locale, ripristino, esportazione Anonimator,
  `modello_locale.py` (cerca/avvia con consenso/ferma). Catena con docling-citazioni-pdf.
- Red team alla cieca: 28 casi + 2 di ripristino in `tests/red_team/casi.py`, tutti chiusi tranne
  `c32b_via_abbreviata_v` («v. Roma 7», ambiguo con «v. Cass.»: lasciato aperto di proposito).
- Corpus: 19 modelli di sviluppo, 10 di verifica (holdout: NON leggere `tests/corpus/modelli_verifica.py`
  e non usarlo per la messa a punto; va misurato solo alla fine: `misura.py --insieme verifica`).
- Oracolo: i soprannomi scritti nel testo («Gianni») ora sono `varianti` nei DATI attesi (`modello_doc.soprannomi`).

## Misure (classificazione perfetta, 190 documenti, `python3 -B tests/misura.py --semi 1-190 --residui`)
docx 99.9% · pagine.md 99.8% · md 99.8% richiamo per entità; negativi 1010/1020; 0 file non prodotti.
Livello D con Qwen3.6-35B-A3B su 27 documenti (motore precedente ai fix telefoni/IBAN/OCR): 98.4%, negativi 120/120.

Confronto livello D sui 19 tipi di atto (semi 1-19, motore attuale, 2026-12-02):
- Qwen3.6-35B-A3B Q3_K_XL (llama-server): 19/19 completati, 97.3% (435/447), negativi 101/102, 20-68 s/doc.
- ds4 Qwen3.8-Flash-Next Q2 (ds4-server --ssd-streaming, porta 8000): 16/19 (3 fermati al timeout di 300 s),
  ~97% sui completati, negativi 84/85, 90-234 s/doc. Decisione: Qwen 35B A3B predefinito; ds4 solo secondo parere.
- 8 residui su 12 di Qwen sono numeri di pratica interni («2024/0062-MO», «M-61262»): serve una regola fissa nel motore.

## Fatto dopo il primo handoff
Numeri di pratica, matricole, «Tribunale di Padova» protetto, città dopo l'indirizzo, documenti con cifre OCR, codici
alfanumerici senza etichetta, partita IVA con IT, carte (Luhn), cascina/vocabolo. Città sede esclusa dai luoghi di
nascita casuali del generatore. Soglie piene su 190 documenti (100%, 1020/1020). ai4privacy: `tests/ai4privacy.py`,
dati in scratchpad (fuori repo), 68,3% totale (vedi TEST-REPORT). TEST-REPORT aggiornato.

## Stato al 3 dicembre 2026 (sera)
- Riepilogo leggibile: `RISULTATI-TEST.md`; dettagli e comandi: `TEST-REPORT.md`; red team: `REDTEAM-astra.md`.
- Secondo passaggio (rilettura) e combinazione dei rilettori: `tests/livello_d.py --cartella/--solo-rilettura`,
  `tests/rizzo_pii.py salva` (venv `~/.cache/anonimizza/rizzo-venv`), `tests/combinazioni.py`.
- Verifica 3 misurata una volta secondo `PREREGISTRAZIONE-verifica3.md`: principale rizzo_orig + ds4 97,1% sui
  prodotti, 39/40 prodotti, negativi 92,3% (soglia 98% NON raggiunta). Cause corrette dopo (7451c28): date
  gg.mm.aaaa prese per telefoni; «Persona A Mevia» letto come comune + via. Verifica 1, 2 e 3 ormai NON indipendenti.

- Correzioni di Astra fatte: scrittura dopo i controlli, niente proxy/redirect, rilettura sovrapposta con TABELLA,
  immagini tolte nei docx (`--tieni-immagini`), minuscolo dal contesto.
- Verifica 4 (`PREREGISTRAZIONE-verifica4.md`): principale rizzo_orig + ds4 96,0%, negativi 266/270, 40/40 → soglie
  raggiunte. Riserva senza ds4 no (93,4%, 254/270). Anche verifica 4 ora è consumata.

## Da fare
1. Nome dei file di uscita = `documento-<sha256 del contenuto originale, 10 cifre>` (deciso dall'utente, semplice,
   senza chiave segreta).
2. Omonimi (decisione dell'utente da chiedere); codici d'uscita.
3. Comando `ricontrolla` da riga di comando e SKILL.md con il secondo passaggio facoltativo.
4. Da gennaio 2027 (Mac Studio 96 GB) rimisurare i tempi di ds4.
5. Restano aperti: «v. Roma 7»; date e città senza contesto (scelta di progetto, da discutere con l'utente).

## Regole
Dopo ogni modifica al motore: rigenerare `anonimizza.skill` (`zip -qrD anonimizza.skill anonimizza -x '*/__pycache__/*' '*.DS_Store'`),
`python3 -B -m unittest discover -s tests`, commit atomico e push su `origin feat/anonimizza`.

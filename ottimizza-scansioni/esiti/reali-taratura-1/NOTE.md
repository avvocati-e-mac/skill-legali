# Taratura su foto reali DocUNet (documenti 1–32): note

- **taratura-0**: metodo vecchio di rilevamento del foglio (OpenCV), che trova il foglio in 2 foto su 64. La skill peggiora l'OCR rispetto alla foto grezza: parole ritrovate da 0,28 a 0,19.
- **taratura-1**: DocAligner (DocsaidLab, Apache-2.0, `fastvit_sa24`) trova il foglio in 42 foto su 64. Parole ritrovate in media 0,53 (0,69 dove trova il foglio).
  Esito: R1 80%, R3 88,5% e R5 81% **non superati**; R2, R4 e R6 superati.
- **uvdoc.json**: sulle 42 foto con il foglio trovato, solo raddrizzamento 0,63; con UVDoc 0,72 (migliora 26 foto e ne peggiora 5). UVDoc da solo, senza angoli: 0,31.

## Controllo visivo (13/12/2026)

- 27_1: il ritaglio sugli angoli di DocAligner **taglia la parte alta del titolo**. È un ritaglio sbagliato.
- 17_1: UVDoc **comprime e taglia** la parte bassa e la tabella a destra.
- 6_2: la correzione della luce sbiadisce l'intestazione blu scura.
- Dove il foglio non viene trovato, elaborare la foto intera la peggiora (da 0,31 a 0,24).

Le immagini del dataset e i fogli di contatto non sono nel repository (vedi `FONTI-DATI.md`).

SmartDoc 2015 (450 fotogrammi): DocAligner trova il foglio nel 100% dei fotogrammi, con IoU 0,993; il metodo vecchio nello 0%. Il dato è
**non indipendente**, perché SmartDoc è fra i dati di addestramento di DocAligner.

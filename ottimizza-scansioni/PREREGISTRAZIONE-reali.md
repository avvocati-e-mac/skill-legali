# Preregistrazione: prova su foto reali (DocUNet) — 13 dicembre 2026

Scritta e pubblicata **prima** di elaborare qualunque foto del dataset.

## Materiale

**DocUNet benchmark** (Ma et al., CVPR 2018, Stony Brook University):

- 130 fotografie reali, scattate con il cellulare, di 65 documenti cartacei. Ogni documento è
  fotografato due volte, in situazioni diverse: pieghe, curvature, prospettiva, luce,
  sfondi, ombre, documenti di tipo diverso (lettere, ricevute, articoli, moduli, locandine);
- per ogni documento, la scansione piana dello stesso foglio come riferimento.

Le immagini **non entrano nel repository**: la licenza non ne autorizza con certezza la
ridistribuzione. Si scaricano da <https://www3.cs.stonybrook.edu/~cvl/docunet.html>
(`original.zip`, `scan.zip`). Nel repository vanno solo misure, esiti e indice.

I documenti sono quasi tutti in inglese: l'OCR di riferimento usa la lingua `eng`.

## Divisione taratura / prova

- **Taratura**: documenti 1–32 (64 foto). Si possono guardare, diagnosticare e usare per
  correggere il programma.
- **Prova**: documenti 33–65 (66 foto). Si elaborano **una volta sola**, con la versione
  finale; gli esiti si riportano così come sono.

La divisione è per documento, così le due foto dello stesso foglio non finiscono in parti
diverse.

## Riferimento e misure

- **Testo di riferimento**: Tesseract 5 (`eng`) sulla scansione piana.
- **Base di confronto**: Tesseract 5 (`eng`) sulla foto originale, senza alcun trattamento.
- **Uscita**: il testo ricercabile incorporato nel PDF prodotto da `ottimizza.py` (profilo
  `deposito`, impostazioni predefinite).
- **Parole ritrovate**: quota delle parole di riferimento (almeno 4 caratteri alfanumerici,
  minuscole, contate con molteplicità) presenti nel testo valutato. Una misura che non
  dipende dall'ordine di lettura.
- **Numeri ritrovati**: la stessa misura sui gruppi di almeno 3 cifre.
- **Peso**: byte del PDF prodotto e byte della foto originale.
- **Forma**: se il foglio è stato riconosciuto, rapporto fra i lati della pagina prodotta
  confrontato con quello della scansione.

## Criteri (soglie fissate ora)

| # | Criterio | Superato se |
|---|---|---|
| R1 | Nessuna perdita di testo | parole ritrovate (uscita) ≥ parole ritrovate (foto) − 0,05 in **almeno il 90%** delle foto |
| R2 | Miglioramento | mediana di (uscita − foto) delle parole ritrovate **≥ 0** |
| R3 | Numeri | numeri ritrovati (uscita) ≥ numeri ritrovati (foto) − 0,05 in **almeno il 90%** delle foto con numeri |
| R4 | Peso | PDF prodotto non più pesante della foto originale in **almeno il 95%** delle foto |
| R5 | Forma | se il foglio è riconosciuto: rapporto fra i lati entro il ±10% di quello della scansione in **almeno il 90%** dei casi |
| R6 | Robustezza | codice d'uscita 0 su **tutte** le foto |
| V | Controllo visivo | foglio di contatto foto / uscita / scansione per ogni foto; nessun testo tagliato via dal ritaglio, nessun timbro o segno sparito. Un difetto evidente boccia la foto anche con le misure in soglia |

## Limiti dichiarati in anticipo

- La skill **non spiana** fogli curvi o piegati: corregge solo prospettiva e rotazione. Molte
  foto di DocUNet hanno pieghe forti: ci si aspetta un vantaggio limitato su quelle.
- Il riferimento è un OCR, non una trascrizione umana: gli errori dell'OCR sulla scansione
  pesano su tutte e due le misure allo stesso modo.
- Un solo dataset, in inglese: non rappresenta documenti italiani con timbri e firme.

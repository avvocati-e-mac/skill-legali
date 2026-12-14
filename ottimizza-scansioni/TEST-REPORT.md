# TEST-REPORT — ottimizza-scansioni

Stato al 13 dicembre 2026, branch `feat/ottimizza-scansioni`. Non ancora unito a `main`.

## In breve

- **Pagine sintetiche** (verità nota, soglie preregistrate in `PREREGISTRAZIONE.md`): 17/20 nell'esecuzione 3. Dopo le modifiche successive la suite completa dà 40/41 controlli superati. Fallisce il test 17 (fine a fine), già fallito nell'esecuzione 3: un codice con caratteri confondibili letto male dall'OCR.
- **Foto reali DocUNet, taratura** (documenti 1–32, 64 foto; soglie in `PREREGISTRAZIONE-reali.md`):
  - solo automatico: R1 83%, R3 90%, R5 83%;
  - **con gli angoli indicati a mano** nelle 22 foto in cui il foglio non viene trovato: R1 **92%**, R2 +0,37, R3 **100%**, R4 100%, R6 64/64. **R5 resta sotto soglia (85%).**
- **Prova finale DocUNet** (documenti 33–65): **non ancora eseguita**. Si fa una sola volta, a modifiche concluse.
- **Altri dati reali**: timbri (StaVer), ombre (Jung, OSR) e scontrini (SROIE). Esiti in `esiti/reali-altri-NOTE.md`.

## Cosa è stato verificato

| Area | Come | Esito |
|---|---|---|
| Funzioni della pipeline (prospettiva, raddrizzamento, luce, colore, compressione, OCR, limiti, originali intatti, riservatezza su stdout) | `tests/test_accettazione.py`, fogli visivi in `esiti/esecuzione-*` | vedi `esiti/esecuzione-3/INDICE.md` |
| Angoli indicati a mano | `tests/test_angoli.py` | 3/3 |
| Rilievi del red team (trasparenza, 16 bit, stderr senza percorsi, profilo penale, argomenti) | `tests/test_redteam.py` | 7/7 |
| Struttura, description ≤ 1024, archivio `.skill` allineato | `tests/test_struttura.py` | superato |
| Foto reali | `tests/prova_reale.py`, `tests/prova_altri.py` | `esiti/reali-*` |
| Controllo visivo | fogli di contatto guardati da Claude e da Filippo | annotazioni in `esiti/*/NOTE.md` |

## Scelte tecniche nate dalle prove

- **Rilevamento del foglio**: il metodo geometrico trovava il foglio in 2 foto reali su 64. Ora il percorso è:
  1. metodo geometrico, con un controllo del contrasto ai bordi che evita di scambiare il blocco di testo per il foglio;
  2. se manca il risultato, **DocAligner** (facoltativo), accettato solo se almeno 2 lati separano la carta dallo sfondo;
  3. se manca ancora, **angoli indicati a mano** con `scripts/angoli.py`, perché spesso la foto non si può rifare.
- **UVDoc** (spianatura dei fogli piegati): migliora 26 foto su 42 e ne peggiora 5. In alcune comprime o taglia il contenuto. **Non adottato** nel percorso ordinario.
- **Super-risoluzione con IA**: esclusa, vedi `RICERCA-upscaling.md`. Anche `--oversample` è stato tolto, perché peggiorava l'OCR.
- **Contrasto nelle ombre profonde**: provato e annullato, perché peggiorava tutte le misure. È un limite dichiarato.

- **Seconda revisione di Astra (14/12/2026, `REDTEAM-astra-2.md`).**
  - **Profilo `conserva`:** nessun ritaglio né ritocco; JPEG, PNG e TIFF ordinari entrano nel PDF identici, quando non è possibile (foto specchiate, trasparenze, TIFF a più pagine, HEIC, WebP, 16 bit, dati del file anomali) l'immagine viene convertita e il rapporto lo segnala pagina per pagina. In prova i JPEG di DocUNet sono identici byte per byte dentro il PDF, anche dopo l'OCR.
  - **`--senza-ritaglio`:** tiene la foto intera.
  - **Firme e timbri sottili:** il colore si cerca con un filtro che non cancella più i tratti sottili. Si cerca anche sulla pagina prima della correzione della luce, ma solo se il foglio è stato ritagliato.
    - Effetto: una sigla blu di 2 pixel in una scansione prima finiva in bianco e nero, ora resta a colori.
    - Controllo su 176 foto reali (DocUNet di taratura, StaVer, Jung, SROIE): cambia una sola foto, una rivista a colori passata da grigio a colore (+0,1 MB).
    - Un primo tentativo con cornice dell'1% anche sulle foto ne mandava a colori 13, per le strisce di tavolo rimaste lungo il ritaglio: scartato.

## Limiti noti

- Scrittura a mano in ombre molto scure: può sbiadire. In quel caso usare il profilo `fedele`.
- Fogli piegati o accartocciati: la pagina resta ondulata.
- La carta intestata gialla chiara può schiarirsi.
- Con foto piccole e già molto compresse, il PDF può pesare più dell'originale: il programma lo segnala.
- Il riconoscimento dei PDF nativi o firmati è euristico (rilievo 9 di Astra).
- Rilievi di Astra ancora aperti:
  - operazione non indivisibile sui file d'uscita (12);
  - limite dei 50 file non applicato (13);
  - anteprima ridotta, non adatta a controllare ogni cifra (14).

## Sistemi operativi

- **macOS**: provato a mano (questo Mac, Python 3.13 nell'ambiente uv).
- **Windows e Linux**: solo nella CI GitHub Actions. **Non** sono provati con un'installazione reale da utente, né l'installazione con winget, né DocAligner, né la finestra `angoli.py`.
- La CI su Windows usa Chocolatey per Tesseract, non winget come la guida, e può saltare i test di compressione (rilievo 10 di Astra).

## Cosa resta alla verifica umana

- Confronto a vista di ogni pagina prima del deposito: timbri, firme, cifre, margini. L'attestazione di conformità resta dell'avvocato.
- Prova semi-reale con documenti fittizi italiani stampati e fotografati.
- Prova su un PC Windows pulito.

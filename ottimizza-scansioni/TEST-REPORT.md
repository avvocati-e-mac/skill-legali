# TEST-REPORT — ottimizza-scansioni

Stato al 14 dicembre 2026, branch `feat/ottimizza-scansioni`. Non ancora unito a `main`.

## In breve

- **Pagine sintetiche** (verità nota, soglie preregistrate in `PREREGISTRAZIONE.md`): 17/20 nell'esecuzione 3. Al 13/12/2026 la suite completa dava 40/41 controlli superati. Al 14/12/2026 i test sono 71 e su questo Mac ne falliscono 2: il 4b (vedi sotto) e il 17 (fine a fine), già fallito nell'esecuzione 3: un codice con caratteri confondibili e un importo letti male dall'OCR.
  Il 14/12/2026 il test 4b (matita) è stato reso più severo, come chiedeva Astra.
  - **Cosa misura ora:** ogni tratto separatamente, senza i pixel vicini al testo nero, con 1 pixel di tolleranza sull'allineamento. La soglia del 60% resta quella preregistrata.
  - **Cosa ha fatto emergere:** un difetto vero. Il grigio a 200 dpi riduceva le sottolineature a matita al 33-38% del contrasto, mentre la foto d'ingresso ne conservava il 64-77%.
  - **Correzione:** grigio a 300 dpi, qualità 70.
  - **Risultato:** i tratti sono al 53-97%. Uno resta sotto il 60%, quindi **il test 4b fallisce ed è registrato come difetto aperto**. La soglia non è stata abbassata dopo aver visto i dati.
  - **Costo in peso** sulle 176 foto reali: DocUNet +10%, SROIE +22%, StaVer invariato, Jung −6%.
- **Foto reali DocUNet, taratura** (documenti 1–32, 64 foto; soglie in `PREREGISTRAZIONE-reali.md`):
  - solo automatico: R1 83%, R3 90%, R5 83%;
  - **con gli angoli indicati a mano** nelle 22 foto in cui il foglio non viene trovato: R1 **92%**, R2 +0,37, R3 **100%**, R4 100%, R6 64/64. **R5 resta sotto soglia (85%).**
- **Prova finale DocUNet** (documenti 33–65): **non ancora eseguita**. Si fa una sola volta, a modifiche concluse.
- **Altri dati reali**: timbri (StaVer), ombre (Jung, OSR) e scontrini (SROIE). Esiti in `esiti/reali-altri-NOTE.md`.

## Cosa è stato verificato

| Area | Come | Esito |
|---|---|---|
| Funzioni della pipeline (prospettiva, raddrizzamento, luce, colore, compressione, OCR, limiti, originali intatti, riservatezza su stdout) | `tests/test_accettazione.py`, fogli visivi in `esiti/esecuzione-*` | vedi `esiti/esecuzione-3/INDICE.md` |
| Angoli indicati a mano | `tests/test_angoli.py` | 7/7 (14/12/2026) |
| Rilievi delle due revisioni di Astra (trasparenza, 16 bit, percorsi, profilo penale, argomenti, conserva, scritture, memoria, limiti) | `tests/test_redteam.py` | 33/33 (14/12/2026) |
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

- **Terzo passaggio di Astra (14/12/2026), corretti:**
  - limite di memoria applicato anche alla pagina di lavoro e a ogni pagina dei TIFF in `conserva`;
  - residui temporanei non cancellati ora segnalati;
  - `conserva` con un PDF che ha già il testo unito a foto nuove: OCR con `--skip-text`, testo contato pagina per pagina;
  - test 10 registrato come saltato, non superato, se nessuna variante è verificabile;
  - prova di riservatezza in un processo separato, sui descrittori veri.

  Punto 6 chiuso: la misura dei numeri nelle prove reali confronta importi e date interi (`123,45`, `12/03/2026`), non più i soli gruppi di 3 cifre; la soglia R3 resta invariata, la misura è più severa.
- **Rilievi di Astra ancora aperti dopo il 14/12/2026:**
  - **Memoria:** le pagine si elaborano una alla volta. Ogni pagina ha un tetto di circa 150 milioni di pixel, calcolato sulla tela già ruotata, ma il conteggio non tiene conto delle copie intermedie che la libreria crea durante il calcolo. Le pagine già compresse restano tutte in memoria fino alla fine, quindi non c'è un limite complessivo.
  - **Test della matita:** il 4b misura ogni tratto e controlla che la carta intorno non venga scurita. Non misura ancora la continuità lungo il tratto: un'interruzione breve può sfuggire alla media.
  - **Scritture in cartelle condivise:** se due programmi scrivono contemporaneamente nella stessa cartella, non c'è coordinamento fra loro. Prima di cancellare un proprio file il programma verifica che sia ancora quello creato da lui, ma fra la verifica e la cancellazione resta un istante scoperto. Se non riesce a togliere un proprio file, anche una copia interrotta, lo segnala con un errore.
  - **Prodotto consegnato (C6):** il test 17 controlla ora il testo incorporato nel PDF e i suoi dati critici. Il test 18 sull'ingrandimento Lanczos misura però una trasformazione separata, non il PDF prodotto. Altri test (colore, risoluzione) misurano ancora l'immagine e non il testo del PDF.

- Scrittura a mano in ombre molto scure: può sbiadire. In quel caso usare il profilo `fedele`.
- Fogli piegati o accartocciati: la pagina resta ondulata.
- La carta intestata gialla chiara può schiarirsi.
- Con foto piccole e già molto compresse, il PDF può pesare più dell'originale: il programma lo segnala.
- Il riconoscimento dei PDF nativi o firmati è euristico (rilievo 9 di Astra).
- Rilievi 12, 13 e 14 della prima revisione di Astra: chiusi il 14/12/2026.
  - **12:** pubblicazione dei risultati alla fine.
  - **13:** controllo del numero di parti.
  - **14:** l'anteprima è dichiarata adatta solo a ordine e ritagli.

## Sistemi operativi

- **macOS**: provato a mano (questo Mac, Python 3.13 nell'ambiente uv).
- **Windows e Linux**: solo nella CI GitHub Actions. **Non** sono provati con un'installazione reale da utente, né l'installazione con winget, né DocAligner, né la finestra `angoli.py`.
- La CI su Windows usa Chocolatey per Tesseract, non winget come la guida, e può saltare i test di compressione (rilievo 10 di Astra).
- **Ultima CI osservata (commit `a1d00a6`, 14/12/2026, prima della divisione in due parti): rossa su tutti i sistemi.**
  - **Ovunque:** fallisce il test 17, difetto noto. Dal commit `6f29dac` fallisce anche il 4b, che non usa l'OCR.
  - **macOS:** falliscono anche i test 8 e 9. Il Tesseract della CI legge un carattere in modo diverso: CER 0,0058 contro 0,0054, e il codice fittizio `COD. Oml-OnO-n0`.
  - **Linux:** falliva anche il test 10, perché mancava il decodificatore JBIG2 che il test usa per verificare il risultato. Dal 14/12/2026 la CI lo installa (`jbig2dec`).
  - Questi fallimenti c'erano già il 13/12/2026: non dipendono dalle modifiche del 14/12. Le soglie dei test 8 e 9 non si cambiano: `PREREGISTRAZIONE.md` vieta di rincorrere i test dopo l'esecuzione 3 e indica la variabilità dell'OCR sui codici confondibili come rischio residuo. Dal 14/12/2026, su decisione del maintainer, la CI è divisa in due parti:
    - **Bloccanti:** `test_struttura`, `test_redteam` e `test_angoli`, uno per passo. Devono passare, altrimenti la CI è rossa.
    - **Non bloccanti:** **tutto** il modulo `test_accettazione`, comprese le verifiche su originali intatti, rifiuto dei PDF firmati o nativi e riservatezza sul terminale, non solo le misure dell'OCR. Gira anche se un passo bloccante fallisce. I suoi esiti si leggono nel log di ogni esecuzione e nei fogli visivi.

    Una CI verde quindi **non** vuol dire che i test di accettazione sono superati: per quelli fanno fede il log della singola esecuzione e, per lo stato generale, questo resoconto.

## Cosa resta alla verifica umana

- Confronto a vista di ogni pagina prima del deposito: timbri, firme, cifre, margini. L'attestazione di conformità resta dell'avvocato.
- Prova semi-reale con documenti fittizi italiani stampati e fotografati.
- Prova su un PC Windows pulito.

## Ombre colorate (14 dicembre 2026)

Prova reale: in una scansione di WhatsApp l'ombra calda (gialla) faceva risultare «a colori»
tutte le pagine; l'analisi consigliava il grigio, più pesante dell'originale. Criteri
preregistrati in `PREREGISTRAZIONE-ombre.md`, pagine sintetiche in `tests/fixture_ombre.py`.

**Modifica**: la tinta della carta si stima zona per zona (`tinta_locale`), non più una sola
volta per tutta la pagina; nella correzione della luce i colori in ombra riprendono vivacità
nella stessa misura della carta (al massimo il doppio).

**Partenza (taratura, semi 1–6)**: 6 pagine di solo testo su 6 classificate «colore».

**Verifica unica (semi 1001–1012, mai visti)**:

| Criterio | Soglia | Esito |
|---|---|---|
| O1 niente falso colore | ≥ 11/12 | 12/12 bianco e nero — superato |
| O2 il colore vero resta | 12/12 | 12/12 — superato |
| O3 ombra neutralizzata (croma ≤ 6) | ≥ 11/12 | 12/12 (croma 0–1) — superato |
| O4 timbro ≥ 80% del croma | 12/12 | 12/12 (minimo 82%) — superato |
| O5 nessuna regressione | — | invariati: falliscono solo 4b e 17, già dichiarati — superato |

**Seconda esecuzione (dichiarata)**: il controllo di Astra ha trovato che i riquadri colorati
estesi (un'intestazione gialla, una fascia blu) perdevano tutto il colore, difetto che le
pagine preregistrate non contenevano. Correzione: la tinta locale vale solo dove la carta è
più scura (ombra) e la tinta è da ombra (calda o neutra, poco satura). Dopo la correzione la
verifica è stata ripetuta sulle stesse pagine, non più «mai viste»: O1 12/12, O2 12/12, O3
12/12, O4 12/12 (minimo 82%). Nuovo test non preregistrato: i riquadri colorati estesi
conservano almeno l'80% del colore (misurati 99% e 93%). Le pagine di prova ora sono le stesse
in qualunque ordine si eseguano i test (prima dipendevano da uno scarto dei semi globale).

**Terzo controllo di Astra**: un'intestazione giallo scuro (ocra), senza ombra, perdeva quasi
tutto il colore: per tinta e luminosità sembra un'ombra. Correzione: le zone con un salto netto
di luminosità (bordi stampati) non vengono trattate come ombra; un'ombra sfuma. Nuovi test non
preregistrati, con soglie fissate prima di misurare: ocra conservata almeno all'80% (misurato
100%), evidenziatore almeno all'80% su 12 pagine su 12, rumore (95° percentile del croma della
carta in ombra) ≤ 8. Tutti superati; la verifica O1–O4 resta 12/12. Limite: un'ombra dal bordo
molto netto (il profilo del telefono) può non essere corretta, a favore della conservazione
del colore stampato.

**Quarto controllo di Astra**: un riquadro nero dentro un'ombra bloccava la correzione di tutta
l'ombra. Correzioni: si escludono solo i riquadri racchiusi da bordi netti, non l'intera zona;
la tinta dell'ombra si toglie in proporzione alla luce del pixel (l'ombra tinge molto la carta e
poco i segni scuri), così i segni scuri in ombra non diventano bluastri. Nuovo test: riquadro
nero in ombra, carta neutralizzata (croma 1) e pagina in bianco e nero, sia con il riquadro
«fotografato» sia con il nero puro.

**Quinto controllo di Astra**: una cornice nera larga escludeva anche la carta interna.
Correzioni: l'interno di un contorno grande (oltre un quarto della pagina) è carta e si
corregge; la fascia del bordo stesso non si esclude; le zone molto scure non entrano nella
stima della tinta. Nuovo test: cornice nera, ombra neutralizzata e pagina non a colori. Sesto controllo: un'intestazione ocra dentro la cornice perdeva di nuovo il colore; i
riquadri piccoli dentro una cornice restano ora protetti (nuovo test combinato).

**Imprecisione della preregistrazione**: diceva che prima della correzione il croma dell'ombra
fosse ≥ 12 «per costruzione»; nella pagina 1004 era 11,4. Non cambia l'esito.

**Limiti**: l'ombra sintetica è morbida e grande; non sono provate ombre nette (bordo del
telefono) né carte intestate a colori estese, che una mediana ampia potrebbe in parte
scambiare per tinta della carta. Va confermato su foto reali.

**DocAligner sulla scansione di WhatsApp di prova**: 0 pagine su 6 con il foglio trovato
(il foglio esce dall'inquadratura). Resta facoltativo e non consigliato per questo tipo di
scansioni: servono gli angoli a mano.

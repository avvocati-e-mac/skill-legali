# Preregistrazione delle soglie di accettazione — ottimizza-scansioni

Scritta il 13 dicembre 2026, **prima** di misurare qualunque risultato della pipeline.
Le soglie non si cambiano dopo aver visto gli esiti. Se una soglia si rivela sbagliata,
lo si scrive in `TEST-REPORT.md` con il motivo, e la nuova soglia vale solo per le misure
successive, dichiarate come tali.

Materiale: solo pagine sintetiche generate da `tests/make_fixture.py`, con verità nota
(immagine pulita, testo esatto, posizioni di timbro, firma, evidenziatore e matita, angoli
della pagina). Nessun documento reale.

## Definizioni

- **CER**: distanza di Levenshtein fra il testo OCR e il testo vero, divisa per la lunghezza
  del testo vero. Prima del confronto: spazi multipli ridotti a uno, a capo trattati come spazio.
- **Token critici**: date, importi, numeri di ruolo e codici fittizi presenti nella pagina.
  Un token è **esatto** se compare identico nel testo OCR.
- **Ingresso allineato**: la foto rovinata riportata alle dimensioni della verità solo con un
  ridimensionamento, senza correzioni. Serve a confrontare ingresso e uscita con la stessa misura.
- **ΔE00**: differenza di colore CIEDE2000, media sui pixel della maschera indicata.

## Cancello G: «nessuna perdita»

Vale per ogni test in cui la pagina passa dall'OCR.

| Condizione | Soglia |
|---|---|
| CER dell'uscita | ≤ CER dell'ingresso allineato + 0,002 |
| CER assoluto, pagine con un solo difetto | ≤ 0,03 |
| CER assoluto, pagine realistiche (tutti i difetti) | ≤ 0,05 |
| Token critici | tutti esatti, se lo sono sull'OCR della pagina pulita |
| SSIM dell'uscita con la verità | ≥ SSIM dell'ingresso allineato con la verità |

## Soglie per funzione

| # | Funzione | Soglia |
|---|---|---|
| 1 | Prospettiva | errore medio degli angoli ≤ 1% della diagonale dell'immagine; cancello G |
| 1b | Prospettiva, bordi invisibili | nessun ritaglio (area d'uscita ≥ 95% di quella attesa senza ritaglio) e avviso «bassa fiducia» |
| 2 | Raddrizzamento | angolo residuo ≤ 0,3° |
| 3 | Rotazione 90° e 180° | CER ≤ 0,03 dopo la rotazione |
| 4 | Ombre e luce | deviazione standard dello sfondo nelle zone bianche note ridotta di almeno il 50%; cancello G |
| 4b | Matita tenue | contrasto dei tratti a matita ≥ 60% di quello della verità |
| 5 | Colore conservato | ΔE00 medio nella maschera del timbro ≤ 12 e pagina classificata «colore» |
| 6 | Decisione colore | 100% delle pagine della serie classificate come atteso |
| 7 | Bianco e nero | immagine 1-bit nel PDF; CER ≤ CER della stessa pagina in grigio + 0,005; token critici esatti |
| 8 | Risoluzione | pagina A4 595,3 × 841,9 pt ± 1; dpi come da profilo; CER minore di quello dell'ingresso |
| 9 | Compressione | peso ridotto di almeno il 50% rispetto al PDF «ingenuo» della stessa foto; cancello G |
| 10 | G4 e JBIG2 senza perdita | immagine estratta dal PDF identica pixel per pixel all'immagine 1-bit prima della codifica |
| 11 | Livello OCR | immagine visibile identica pixel per pixel prima e dopo ocrmypdf; CER ≤ 0,03 |
| 12 | Limiti e suddivisione | ogni parte sotto il limite; numero e ordine delle pagine conservati |
| 13 | Originale intatto | SHA-256 dell'originale invariato; sovrascrittura dell'uscita rifiutata |
| 14 | PDF firmato o nativo | rifiuto con codice d'uscita diverso da zero e nessun file prodotto |
| 15 | Riservatezza | lo stdout non contiene parole del testo vero (lunghe almeno 4 lettere) né nomi dei file |
| 16 | Profilo `fedele` | ΔE00 medio sull'intera pagina ≤ 3 rispetto all'ingresso corretto solo nella geometria |
| 17 | Fine a fine | cancello G con soglia 0,05; peso per pagina: b/n ≤ 100 KB, grigio ≤ 300 KB, colore ≤ 500 KB |
| 18 | Ingrandimento | con `--oversample`: CER ≤ CER senza, nessuna cifra scambiata in più, immagine visibile identica; con Lanczos: riportata alla scala originale, SSIM con l'ingresso ≥ 0,98 |

## Controllo visivo

Per ogni test si genera un foglio **prima | dopo | verità** con le metriche sopra le immagini.
Il test numerico non sostituisce lo sguardo: un foglio che mostra un difetto evidente
(timbro sparito, testo tagliato, cifra diversa) rende il test **non superato** anche con le
metriche in soglia. Chi guarda i fogli e con quale esito si annota in `TEST-REPORT.md`.

## Emendamento 1 — 13 dicembre 2026, dopo l'esecuzione 1 e prima dell'esecuzione 2

**Esecuzione 1** (pagine di prova con scarto dei semi 7919, mai usate per la taratura):
17 superati e 3 non superati su 20. Esiti integrali in `esiti/esecuzione-1/INDICE.md`.

- **5, colore conservato**: ΔE00 14,3 > 12. Cause trovate sulle pagine di taratura (scarto 0):
  sottocampionamento del colore nel JPEG (4:2:0) e punto di bianco che schiariva anche gli
  inchiostri.
- **17, fine a fine**: un codice con caratteri confondibili (`B6l-116-8B`) letto male
  nell'uscita, esatto sulla verità. Sulle pagine di taratura nessuna risoluzione (200–300 dpi)
  lo corregge: è un limite dell'OCR, non una regolazione mancante.
- **18, ingrandimento**: `--oversample` peggiorava l'OCR (CER 0,262 contro 0,206; più token
  sbagliati). L'ipotesi «l'oversample aiuta il testo piccolo» è **smentita**.

**Modifiche alla pipeline** (decise sulle pagine di taratura, non su quelle dell'esecuzione 1):

1. JPEG a colori senza sottocampionamento (4:4:4).
2. Punto di bianco «a ginocchio»: i toni sotto 200 restano invariati.
3. Profilo `deposito`: colore a 250 dpi, qualità 75 (prima 200 dpi, qualità 80).
4. Oversample automatico tolto. Avviso nel riepilogo quando i caratteri sono molto piccoli.
5. Il file `.log` nasce solo se c'è qualcosa da scrivere.

**Modifica dei test**: il test 18 non misura più un oversample che la pipeline non usa.
Verifica che non venga usato, che compaia l'avviso sul testo piccolo e che l'andata e ritorno
Lanczos resti con SSIM ≥ 0,98. Le altre soglie restano **invariate**.

**Esecuzione 2**: su pagine nuove, con scarto dei semi **104729**, mai viste prima. Se un test
fallisce, resta fallito e si dichiara.

## Emendamento 2 — 13 dicembre 2026, dopo l'esecuzione 2 e prima dell'esecuzione 3

**Esecuzione 2** (scarto 104729): 15 superati e 5 non superati su 20. Esiti integrali in
`esiti/esecuzione-2/INDICE.md`. I test 5 e 17 ora passano.

- **1, 4, 7**: token critici esatti sulla verità ma non nell'uscita, quasi tutti codici con
  caratteri confondibili (O/0, l/1/I) e in un caso un importo.
- **8**: CER dell'uscita 0,0067 contro 0,0058 dell'ingresso a 120 dpi: nessun miglioramento.
- **18**: l'avviso sul testo piccolo non compariva. Era un errore di implementazione:
  l'altezza dei caratteri era misurata dopo l'ingrandimento.

**Verifica di un'ipotesi** sulle pagine di taratura (scarti 11 e 22, 10 pagine): «l'OCR
legge peggio il bianco e nero del grigio». Esito: differenza minima (39 contro 42 token
sbagliati; CER 0,0054 contro 0,0056). **Ipotesi non sostenuta**: nessuna modifica. I
fallimenti 1, 4, 7 e 8 si considerano variabilità intrinseca dell'OCR sui codici
confondibili e si dichiarano come rischio residuo.

**Unica modifica**: l'altezza dei caratteri si misura nella foto d'origine; avviso sotto i 14 px.
Soglie e test **invariati**.

**Esecuzione 3**: scarto dei semi **1299709**, pagine mai viste. Dopo l'esecuzione 3 non si
fanno altre modifiche per rincorrere i test: gli esiti si riportano così come sono.

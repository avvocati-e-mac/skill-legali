# Prova semi-reale: documenti fittizi stampati e fotografati

Scopo: provare la skill su foto vere di documenti italiani di cui conosciamo il testo esatto. Nomi, numeri e importi sono inventati, quindi le foto si possono guardare e condividere senza problemi di riservatezza.

## Preparazione

1. Crea il PDF da stampare e il file con il testo vero:
   `python tests/stampa_prova.py crea <cartella>`
2. Stampa `prova-da-stampare.pdf` (6 pagine A4, ognuna con «pN» in basso a destra).
   - p1 verbale d'udienza;
   - p2 fattura con timbro rosso e firma blu;
   - p3 contratto fitto a caratteri piccoli;
   - p4 ricevuta stretta;
   - p5 lettera su carta intestata gialla;
   - p6 nota con evidenziatore e matita.
3. Fotografa i fogli con il telefono nelle situazioni elencate sotto. Chiama ogni foto `pN-situazione.jpg`, per esempio `p2-12-ombra-mano.jpg`.
4. Misura: `python tests/stampa_prova.py misura <cartella foto> <cartella>/verita.json <cartella esiti>`

Per ogni foto lo script confronta la foto grezza con il PDF prodotto e misura:
- le **parole ritrovate**, senza badare all'ordine;
- il **CER**, cioè la quota di caratteri sbagliati;
- i **token critici**: date, importi, numeri di ruolo.

Se il programma non trova il foglio, indica gli angoli con `scripts/angoli.py` e rilancia la misura.

## Situazioni di scatto (30)

Ogni situazione su almeno una pagina; le pagine indicate sono quelle più utili.

| # | Situazione | Pagine |
|---|---|---|
| 1 | Foglio sul tavolo, dall'alto, luce buona (caso di riferimento) | tutte |
| 2 | Inclinato di circa 30°, prospettiva forte | p1, p3 |
| 3 | Inclinato di circa 45° | p1 |
| 4 | Ruotato nel piano di circa 10° | p1, p2 |
| 5 | Capovolto (180°) | p1 |
| 6 | Ruotato di 90° | p3 |
| 7 | Ombra del telefono e della mano su metà foglio | p1, p2, p6 |
| 8 | Ombra netta di un oggetto (lampada, finestra) | p1, p5 |
| 9 | Luce gialla di lampadina, sera | p2, p5 |
| 10 | Controluce vicino alla finestra | p1 |
| 11 | Riflesso del flash al centro | p2 |
| 12 | Stanza poco illuminata, senza flash (rumore) | p1, p3 |
| 13 | Foglio su sfondo bianco (tavolo o letto chiaro) | p1, p4 |
| 14 | Foglio su sfondo a disegni (tovaglia, legno venato) | p2 |
| 15 | Foglio piegato in tre e riaperto | p1, p3 |
| 16 | Foglio stropicciato e lisciato a mano | p1 |
| 17 | Foglio tenuto in mano, in aria | p4 |
| 18 | Due fogli affiancati nella stessa foto | p1 + p2 |
| 19 | Foglio che riempie tutta la foto, bordi tagliati | p3 |
| 20 | Foto da lontano, foglio piccolo nell'inquadratura | p1, p4 |
| 21 | Leggermente mossa | p1 |
| 22 | Leggermente sfocata | p3 |
| 23 | Foto inviata con WhatsApp e salvata dalla chat (compressa) | p1, p2, p3 |
| 24 | Screenshot della foto (risoluzione dello schermo) | p1 |
| 25 | Foto di una fotocopia della pagina | p2 |
| 26 | Foto del foglio dentro una busta di plastica trasparente | p1 |
| 27 | Pagina di un fascicolo pinzato, con la piega dei fogli sopra | p1, p3 |
| 28 | Foto con lo zoom digitale del telefono | p3 |
| 29 | Foto HEIC dell'iPhone, senza conversione | p1 |
| 30 | Foglio sul cruscotto o sul sedile dell'auto | p2 |

## Cosa registrare

Per ogni foto:
- le misure dello script;
- l'esito del controllo a vista, fatto da Filippo e da Claude: il timbro, la firma, l'evidenziatore e la matita ci sono ancora? Le cifre sono leggibili? I margini sono stati tagliati?

Le foto restano fuori dal repository. Nel repository vanno solo le misure e le note.

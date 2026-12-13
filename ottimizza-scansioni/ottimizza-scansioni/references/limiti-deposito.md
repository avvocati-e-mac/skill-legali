Apri questa guida quando l'utente indica un rito (`--rito`) o chiede se il PDF è abbastanza leggero per il deposito.

# Limiti di peso dei depositi

Stato delle fonti: **verificato il 13/12/2026**, salvo dove scritto «fonte secondaria, da verificare». Se sono passati molti mesi dal 13/12/2026, ricontrolla.

## Come leggere i limiti

- Il limite vale per **l'intero deposito** (atto, allegati, attestazioni). La skill misura soltanto il proprio PDF e mostra quanta parte del limite occupa.
- I megabyte sono contati in modo decimale (1 MB = 1.000.000 byte): è la scelta prudente.
- Se si supera il limite: depositi complementari o successivi, dove il rito li consente.

## Tabella

| Rito (`--rito`) | Limite | Fonte e stato |
|---|---|---|
| Civile (PCT), anche Giudice di pace e Cassazione civile (`civile`) | 60 MB per l'atto.enc (la busta telematica) | Provvedimento DGSIA 7 agosto 2024, specifiche tecniche ex art. 34 DM 44/2011, in vigore dal 30/9/2024, art. 17 c. 4: «La dimensione massima consentita per la busta telematica è pari a 60 Megabyte». La rettifica DGSIA del 16/9/2024 legge «l'atto.enc» al posto di «la busta telematica». **Verificato sul testo** (PDF su https://pst.giustizia.it/PST/it/paginadettaglio.page?contentId=ACC3429) |
| Penale (PDP) (`penale`) | 60 MB per file, fino a 600 MB per l'intero deposito | Stesso provvedimento, art. 19 c. 15: «60 Megabyte per singolo file, fino ad un massimo di 600 Megabyte per l'intero deposito». **Verificato** |
| Amministrativo, PAT (`amministrativo`) | 300 MB per file e per deposito, massimo 50 file (Formweb) | Decreto del Segretario generale n. 38/2026 (23 aprile 2026). **Fonte secondaria**: il PDF ufficiale dava errore 404 il 13/12/2026. **Da verificare** su giustizia-amministrativa.it |
| Amministrativo via PEC (`amministrativo-pec`) | valori prudenziali della skill: 10 MB per file, 30 MB per PEC | Nessuna cifra ufficiale confermata; derivano da buone pratiche del 2021, forse superate. **Da verificare** |
| Tributario, PTT/SIGIT (`tributario`) | dal 4 giugno 2026: 50 MB per file, 100 MB per invio, massimo 50 file | Nota DGT 3/6/2026, riportata dalla stampa specializzata. **Fonte secondaria, da verificare** su dgt.mef.gov.it |

## Formati e regole utili

**Civile**

- Allegati: PDF o PDF/A (il PDF/A **non** è obbligatorio), senza elementi attivi. I formati ammessi dall'art. 16 comprendono PDF, JPEG, TIFF, GIF; PNG non compare nell'elenco secondo la nostra lettura: **da verificare**.
- Atto principale: PDF ottenuto da documento testuale; «non è ammessa la scansione di immagini» (art. 15). **Questa skill non va usata per l'atto principale.**
- L'OCR non è richiesto per gli allegati: serve solo a rendere il PDF ricercabile.

**Penale**

- Per gli atti che le parti formano personalmente, **se depositati come atto principale**, è consentita la scansione «purché in bianco e nero e con una risoluzione pari a 200 dpi» (art. 15, c. 1, lett. g). È l'unica eccezione al divieto di scansione dell'atto principale. Usa il profilo `atto-della-parte-penale`. **Verificato**.

**Tributario**

- Gli atti processuali devono essere PDF/A-1a o 1b firmati; gli allegati in PDF sono ammessi. Fonte secondaria, da verificare.

## Cosa dire all'utente

Riporta il peso del PDF e la percentuale del limite. Ricorda che altri file del deposito contano nello stesso limite, e invita a controllare la fonte aggiornata del proprio ufficio prima del deposito.

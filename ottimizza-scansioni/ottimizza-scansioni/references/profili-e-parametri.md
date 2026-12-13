Apri questa guida quando l'utente chiede perché una pagina è venuta in un certo modo, o quando devi scegliere profilo, modalità o risoluzione.

# Profili e parametri

## I tre profili (`--profilo`)

| Profilo | Quando | Cosa fa |
|---|---|---|
| `deposito` (predefinito) | allegati ordinari | colore deciso pagina per pagina; bianco e nero 300 dpi; grigio e colore 200 dpi |
| `fedele` | colori, carta o cancellature contano | solo geometria, sempre a colori, 300 dpi, JPEG qualità 90, nessuna correzione della luce |
| `atto-della-parte-penale` | scansione di atti formati dalle parti, penale | bianco e nero 200 dpi |

Compressione: il bianco e nero usa G4, **senza perdita**; grigio e colore usano JPEG qualità 80 (il `fedele` qualità 90). Il JBIG2 con perdita non viene mai usato: è stato rimosso da OCRmyPDF 17 e può scambiare una cifra con un'altra.

## Come si sceglie il colore (profilo `deposito`)

Per ogni pagina lo script misura i pixel colorati:

- **Colore** se i pixel colorati superano lo 0,2% della pagina, oppure se c'è un piccolo timbro con colore forte.
- **Grigio** se ci sono tratti grigi isolati (per esempio una matita). Nel dubbio si sceglie il grigio.
- **Bianco e nero** in tutti gli altri casi.

Il testo molto piccolo (caratteri sotto circa 16 pixel) tende a restare in grigio di proposito, perché la conversione in bianco e nero lo rovinerebbe.

Le soglie sono nel codice (`SOGLIE_CLASSIFICA` in `scripts/ottimizza.py`). Sono state tarate su pagine sintetiche e poi controllate su altre pagine sintetiche nuove. **Le foto vere possono comportarsi in modo diverso**: il controllo con `--anteprima` è indispensabile.

Per forzare la scelta: `--modalita bn|grigio|colore` (tutte le pagine) oppure `--modalita-pagina 3:colore` (una pagina, ripetibile).

## Cosa fa all'immagine

- **Ombre e luce irregolare**: l'immagine è divisa per lo sfondo stimato, solo sulla luminosità. I colori non vengono toccati e la tinta della carta è neutralizzata. Il profilo `fedele` salta questo passaggio.
- **Prospettiva e ritaglio**: solo se i bordi del foglio sono trovati con sicurezza. Altrimenti niente ritaglio e un avviso («bordi non trovati»).
- **Inclinazione**: la pagina viene raddrizzata.
- **Ingrandimento**: se la foto è sotto la risoluzione obiettivo, si ingrandisce con il metodo Lanczos fino a 3 volte. Non aggiunge dettagli che la foto non ha.
- **OCR sul testo piccolo**: lo script usa `--oversample`, che cambia solo la rasterizzazione per il riconoscimento. L'immagine visibile resta identica.

## Niente IA generativa per «ingrandire»

La skill non usa intelligenza artificiale che inventa dettagli. Ricerca del 13/12/2026: nessun confronto pubblicato mostra un OCR migliore del semplice ingrandimento bicubico sui documenti; sono invece documentati caratteri inventati (per esempio su targhe, «3» diventato «J»). È lo stesso tipo di rischio del caso Xerox del 2013, dove un 6 divenne un 8 per la compressione JBIG2.

## Limiti da dire all'utente

- Una foto troppo sfocata o troppo piccola non si recupera: meglio rifarla.
- Gli avvisi («risoluzione molto bassa», «poco testo riconosciuto») vanno presi sul serio.
- Il testo riconosciuto può sbagliare nomi, date e importi.

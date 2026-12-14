Apri questa guida quando l'utente chiede perché una pagina è venuta in un certo modo, o quando devi scegliere profilo, modalità o risoluzione.

# Profili e parametri

## I tre profili (`--profilo`)

| Profilo | Quando | Cosa fa |
|---|---|---|
| `deposito` (predefinito) | allegati ordinari | colore deciso pagina per pagina; bianco e nero 300 dpi; grigio 200 dpi, colore 250 dpi |
| `fedele` | colori, carta o cancellature contano | solo geometria, sempre a colori, 300 dpi, JPEG qualità 90, nessuna correzione della luce |
| `atto-della-parte-penale` | scansione di atti formati dalle parti, penale | bianco e nero 200 dpi |

Compressione: il bianco e nero usa G4, **senza perdita**; il grigio usa JPEG qualità 80 e il colore JPEG qualità 75 senza sottocampionamento del colore (4:4:4) (il `fedele` qualità 90). Il JBIG2 con perdita non viene mai usato: è stato rimosso da OCRmyPDF 17 e può scambiare una cifra con un'altra.

## Come si sceglie il colore (profilo `deposito`)

Per ogni pagina lo script misura i pixel colorati:

- **Colore** se i pixel colorati superano lo 0,2% della pagina, oppure se c'è un piccolo timbro con colore forte.
- **Grigio** se ci sono tratti grigi isolati (per esempio una matita). Nel dubbio si sceglie il grigio.
- **Bianco e nero** in tutti gli altri casi.

La dimensione dei caratteri non entra nella scelta. Se i caratteri sono molto piccoli (sotto circa 14 pixel nella foto) il programma lo segnala: in quel caso conviene controllare la pagina e, se il bianco e nero la rovina, forzare `--modalita-pagina N:grigio`.

Le soglie sono nel codice (`SOGLIE_CLASSIFICA` in `scripts/ottimizza.py`). Sono state tarate su pagine sintetiche e poi controllate su altre pagine sintetiche nuove. **Le foto vere possono comportarsi in modo diverso**: il controllo con `--anteprima` è indispensabile.

Per forzare la scelta: `--modalita bn|grigio|colore` (tutte le pagine) oppure `--modalita-pagina 3:colore` (una pagina, ripetibile).

## Cosa fa all'immagine

- **Ombre e luce irregolare**: l'immagine è divisa per lo sfondo stimato, soprattutto sulla luminosità. Anche i colori cambiano un poco: la tinta della carta (giallina, azzurrina) viene portata al bianco, e lo stesso spostamento si applica a timbri e firme. Il profilo `fedele` salta questo passaggio.
- **Prospettiva e ritaglio**: solo se i bordi del foglio sono trovati con sicurezza. Prima si prova il metodo geometrico (OpenCV), poi, se installato, il modello DocAligner, accettato solo se almeno 2 lati separano la carta dallo sfondo. Altrimenti niente ritaglio e un avviso («bordi non trovati»): l'utente può indicare gli angoli con `scripts/angoli.py`, che li salva in `<foto>.angoli.json` accanto alla foto, e `ottimizza.py` li usa (nel rapporto: `"prospettiva": "manuale"`).
- **Raddrizzamento fine**: applicato solo se la metà sinistra e quella destra della pagina danno lo stesso angolo (±1°). Con il testo fotografato di sbieco le righe non sono parallele e la rotazione peggiorerebbe la pagina.
- **Inclinazione**: la pagina viene raddrizzata.
- **Ingrandimento**: se la foto è sotto la risoluzione obiettivo, si ingrandisce con il metodo Lanczos fino a 3 volte. Non aggiunge dettagli che la foto non ha.
- **OCR sul testo piccolo**: nessun `--oversample`. Nella prova (emendamento 1 di PREREGISTRAZIONE.md) peggiorava il riconoscimento. Se i caratteri della foto d'origine sono alti meno di 14 pixel, compare l'avviso «caratteri molto piccoli: il testo ricercabile può contenere errori».

## Niente IA generativa per «ingrandire»

La skill non usa intelligenza artificiale che inventa dettagli. Ricerca del 13/12/2026: nessun confronto pubblicato mostra un OCR migliore del semplice ingrandimento bicubico sui documenti; sono invece documentati caratteri inventati (per esempio su targhe, «3» diventato «J»). È lo stesso tipo di rischio del caso Xerox del 2013, dove un 6 divenne un 8 per la compressione JBIG2.

## Limiti da dire all'utente

- Una foto troppo sfocata o troppo piccola non si recupera: meglio rifarla.
- Gli avvisi («risoluzione molto bassa», «poco testo riconosciuto») vanno presi sul serio.
- Il testo riconosciuto può sbagliare nomi, date e importi.

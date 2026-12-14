Apri questa guida quando l'utente chiede perché una pagina è venuta in un certo modo, o quando devi scegliere profilo, modalità o risoluzione.

# Profili e parametri

## I quattro profili (`--profilo`)

| Profilo | Quando | Cosa fa |
|---|---|---|
| `deposito` (predefinito) | allegati ordinari | colore deciso pagina per pagina; bianco e nero 300 dpi; grigio 300 dpi, colore 250 dpi |
| `conserva` | colori, carta, cancellature o singoli tratti contano | nessuna elaborazione: JPEG, PNG e TIFF ordinari entrano nel PDF byte per byte; quando non è possibile (foto specchiate, trasparenze, TIFF a più pagine, HEIC, WebP, 16 bit, dati del file anomali) l'immagine viene convertita e il rapporto lo segnala pagina per pagina. Le conversioni sono senza perdita, salvo le immagini a 16 bit e quelle CMYK da convertire, che diventano RGB a 8 bit. I PDF con livelli (contenuti nascosti) vengono rifiutati. Le foto senza dpi validi stanno in un A4. Solo OCR. Il file pesa circa quanto le foto |
| `fedele` | serve una pagina raddrizzata ma con la luce originale | ritaglio e raddrizzamento, sempre a colori, 300 dpi, JPEG qualità 90, nessuna correzione della luce. Attenzione: l'immagine viene ricampionata e ricompressa, quindi non è una copia identica |
| `atto-della-parte-penale` | scansione di atti formati dalle parti, penale | bianco e nero 200 dpi |

Compressione: il bianco e nero usa G4, **senza perdita**; il grigio usa JPEG qualità 70 a 300 dpi (a 200 dpi la matita sottile perdeva metà del contrasto) e il colore JPEG qualità 75 senza sottocampionamento del colore (4:4:4) (il `fedele` qualità 90). Il JBIG2 con perdita non viene mai usato: è stato rimosso da OCRmyPDF 17 e può scambiare una cifra con un'altra.

## Come si sceglie il colore (profilo `deposito`)

Per ogni pagina lo script misura i pixel colorati:

- **Colore** se i pixel colorati superano lo 0,2% della pagina, oppure se c'è un piccolo timbro con colore forte.
- **Grigio** se ci sono tratti grigi isolati (per esempio una matita). Nel dubbio si sceglie il grigio.

Nelle scansioni anche un tratto grigio tenue (matita chiara) si cerca prima della correzione della luce: se c'è, la pagina va in grigio e non in bianco e nero. Nelle foto no, perché le ombre sembrerebbero matita.

Il colore si cerca sulla pagina corretta e, se il foglio è stato ritagliato, anche sulla pagina prima della correzione della luce: una firma tenue che la correzione schiarisce viene vista lo stesso. I tratti colorati sottili (2 pixel nella scansione a 300 dpi) vengono riconosciuti; quelli di un solo pixel possono sfuggire. Nelle foto si ignora una cornice del 4% lungo i bordi, dove restano spesso strisce di tavolo; nelle scansioni solo l'1%. Una sigla a colori proprio sul bordo di una foto può quindi non essere vista: in quel caso usa `--modalita-pagina N:colore` o il profilo `conserva`.
- **Bianco e nero** in tutti gli altri casi.

La dimensione dei caratteri non entra nella scelta. Se i caratteri sono molto piccoli (sotto circa 14 pixel nella foto) il programma lo segnala: in quel caso conviene controllare la pagina e, se il bianco e nero la rovina, forzare `--modalita-pagina N:grigio`.

Le soglie sono nel codice (`SOGLIE_CLASSIFICA` in `scripts/ottimizza.py`). Sono state tarate su pagine sintetiche e poi controllate su altre pagine sintetiche nuove. **Le foto vere possono comportarsi in modo diverso**: il controllo con `--anteprima` è indispensabile.

Per forzare la scelta: `--modalita bn|grigio|colore` (tutte le pagine) oppure `--modalita-pagina 3:colore` (una pagina, ripetibile).

## Cosa fa all'immagine

- **Ombre e luce irregolare**: l'immagine è divisa per lo sfondo stimato, soprattutto sulla luminosità. Anche i colori cambiano un poco: la tinta della carta (giallina, azzurrina) viene portata al bianco, e lo stesso spostamento si applica a timbri e firme. Il profilo `fedele` salta questo passaggio.
- **Prospettiva e ritaglio**: solo se i bordi del foglio sono trovati con sicurezza. Prima si prova il metodo geometrico (OpenCV), poi, se installato, il modello DocAligner, accettato solo se almeno 2 lati separano la carta dallo sfondo. Altrimenti niente ritaglio e un avviso («bordi non trovati»): l'utente può indicare gli angoli con `scripts/angoli.py`, che li salva in `<foto>.angoli.json` accanto alla foto, e `ottimizza.py` li usa (nel rapporto: `"prospettiva": "manuale"`). Il rapporto indica per ogni pagina anche `"metodo_foglio"` («a mano», «automatico», «docaligner» o nessuno) e il riepilogo lo riassume nella riga «Foglio raddrizzato con (pagine): …».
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

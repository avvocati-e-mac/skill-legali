# Preregistrazione — ombre colorate (14 dicembre 2026)

Scritta **prima** di modificare il codice e prima di misurare. Le soglie non si cambiano
dopo aver visto i risultati.

## Problema (prova reale, scansione di WhatsApp)

Nelle foto fatte col telefono l'ombra della mano o del telefono è spesso calda (gialla).
La tinta della carta oggi si stima **una sola volta per tutta la pagina**: la zona d'ombra
resta «colorata» rispetto al resto. Effetti osservati:

- ogni pagina viene classificata «a colori», anche se contiene solo testo stampato nero;
- il consiglio dell'analisi diventa il grigio o il colore, più pesante dell'originale;
- dopo la correzione della luce l'ombra resta come macchia gialla o grigia.

## Pagine di prova

Sono pagine sintetiche, con la verità nota: `tests/fixture_ombre.py` disegna la pagina pulita
con `make_fixture.pagina` e poi aggiunge **un'ombra calda** di forma e intensità casuali,
morbida e grande (dal 15 al 45% della pagina). L'ombra riduce la luminosità del 25–45% e
sposta la tinta verso il giallo (b* da +12 a +28, a* da 0 a +6). Due tipi di pagina:

- **testo**: solo testo nero stampato (verità: non a colori);
- **timbro**: timbro rosso, firma blu ed evidenziatore (verità: a colori).

**Pagine di taratura** (per sviluppare): semi 1–6. **Pagine di verifica** (una sola
esecuzione, a codice finito): semi 1001–1012, mai usati prima.

## Criteri di superamento, sulle pagine di verifica

1. **O1 – niente falso colore**: almeno 11 su 12 pagine «testo» classificate bianco e nero
   o grigio, cioè non «colore».
2. **O2 – il colore vero resta**: 12 su 12 pagine «timbro» classificate «colore».
3. **O3 – ombra neutralizzata**: dopo la correzione della luce, nella zona d'ombra (pixel di
   carta della verità), la mediana del croma è **≤ 6** su almeno 11 pagine «testo» su 12.
   Prima della correzione la stessa misura è ≥ 12 per costruzione.
4. **O4 – il timbro conserva il colore**: dopo la correzione, mediana del croma sui pixel
   del timbro (maschera della verità) ≥ 80% del valore sulla pagina pulita, su 12 su 12.
5. **O5 – nessuna regressione**: tutti i test esistenti che passavano prima continuano a
   passare (in particolare la decisione colore, la carta ingiallita uniforme e la matita).

Se un criterio fallisce sulle pagine di verifica, resta fallito e si dichiara in
`TEST-REPORT.md`; non si modifica il codice per rincorrerlo.

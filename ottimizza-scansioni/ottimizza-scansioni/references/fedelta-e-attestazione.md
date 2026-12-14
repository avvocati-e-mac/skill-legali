Apri questa guida quando si parla di conformità della copia, di documenti contestati o di firma digitale.

# Fedeltà della copia e attestazione di conformità

## Cosa cambia l'elaborazione

- **Geometria e luminosità cambiano**: raddrizzamento, ritaglio, correzione delle ombre, carta resa più uniforme.
- **Colori**: timbri e firme restano a colori sulle pagine a colori.
- **Bianco e nero**: toglie l'informazione di colore e può ispessire tratti molto deboli.
- **Testo ricercabile**: è un livello aggiunto; può contenere errori di lettura.

## Quando non usare il profilo `deposito`

Se sono in discussione i colori, la carta, le cancellature, le correzioni o l'ordine dei tratti (inchiostri, sovrapposizioni), usa `--profilo conserva`: niente ritagli né ritocchi, JPEG, PNG e TIFF ordinari entrano nel PDF identici e si aggiunge solo il testo ricercabile; quando non è possibile (foto specchiate, trasparenze, TIFF a più pagine, HEIC, WebP, 16 bit, dati del file anomali) l'immagine viene convertita e il rapporto lo segnala pagina per pagina. Le conversioni sono senza perdita, salvo le immagini a 16 bit e quelle CMYK da convertire, che diventano RGB a 8 bit. Il profilo `fedele` invece raddrizza e ricomprime l'immagine, quindi non è una copia identica.

## L'attestazione di conformità è dell'avvocato

La skill non attesta nulla. Per il processo civile telematico le norme di riferimento sono quelle delle disposizioni di attuazione del codice di procedura civile (art. 196-octies e seguenti): **verifica la norma applicabile al tuo caso**. Non sono indicati precedenti giurisprudenziali.

## Controllo a vista, pagina per pagina

Prima di attestare, guarda ogni pagina. L'anteprima «prima | dopo» è ridotta: va bene per numero, ordine, orientamento e margini. Per cifre, virgole, timbri e firme apri il PDF finale e ingrandiscilo accanto alla foto originale. Controlla:

- [ ] il numero di pagine è giusto;
- [ ] l'ordine è giusto;
- [ ] i margini non sono tagliati;
- [ ] timbri e firme ci sono;
- [ ] ogni cifra e ogni data è leggibile;
- [ ] nessuna ombra residua copre il testo.

Se una pagina è venuta male: `--modalita-pagina N:colore`, `--senza-ritaglio` se il ritaglio ha tagliato il foglio, oppure `--profilo conserva`.

## Cosa conservare

- le foto o le scansioni originali;
- il file `.rapporto.json` (contiene le impronte SHA-256 dei file in ingresso e in uscita, per dimostrare quale file ha prodotto quale);
- conserva tutto insieme al fascicolo.

## Firma digitale

Firma **dopo** l'ottimizzazione: modificare un PDF già firmato ne invalida la firma. Lo script rifiuta i PDF firmati (codice d'uscita 3) e non li tocca.

# Red teaming di Astra (Codex CLI, gpt-6-astra, sola lettura) — 13 dicembre 2026

Comando: `codex exec -m gpt-6-astra -s read-only`. Istruzioni in fondo. Oggetto: commit 18c54b0 del branch feat/ottimizza-scansioni.

## Rapporto

**La skill non è ancora pronta per l’uso controllato sui documenti di una pratica.** Il problema più serio è già visibile nel materiale sintetico: un risultato con ritaglio anomalo viene classificato “SUPERATO”. Le protezioni degli originali e la separazione fra elaborazione locale e assistente sono buone intenzioni, ma non ancora garanzie complete.

Ho letto tutti i file richiesti e guardato i 18 fogli dell’esecuzione 3. Nessuna modifica, installazione o connessione di rete. Non ho eseguito la suite, perché scrive file; ho effettuato verifiche aggiuntive soltanto in memoria. Le affermazioni esterne su norme, prodotti e servizi restano quindi **non riverificate**, come richiesto.

**Rilievi critici**

1. **Il riconoscimento del foglio può ritagliare il blocco di testo; il test 18 promuove proprio un risultato sospetto.**

   Nel [foglio 18](<ottimizza-scansioni/esiti/esecuzione-3/foglio-18-ingrandimento.jpg) il “DOPO” perde quasi completamente i margini, presenta righe inclinate e testo a filo del bordo destro, mentre ingresso e verità hanno margini ampi. È compatibile con il riconoscimento del blocco testuale come foglio.

   Il rilevatore accetta un quadrilatero sulla base di area, convessità, angoli e distanza dal bordo: non verifica che fuori dal ritaglio non rimangano segni. Il ritaglio viene poi applicato anche dal profilo `fedele`. Prove: [ottimizza.py:328](<ottimizza-scansioni/ottimizza-scansioni/scripts/ottimizza.py:328), [ottimizza.py:352](<ottimizza-scansioni/ottimizza-scansioni/scripts/ottimizza.py:352), [ottimizza.py:565](<ottimizza-scansioni/ottimizza-scansioni/scripts/ottimizza.py:565).

   Il valore SSIM 0,9919 del test 18 **non riguarda questo risultato**: misura un ingrandimento e successiva riduzione della verità sintetica, eseguiti separatamente. Una pipeline che ritaglia male può quindi superarlo. Prova: [test_accettazione.py:703](<ottimizza-scansioni/tests/test_accettazione.py:703).

   Questo foglio richiede una bocciatura visiva o, almeno, una sospensione motivata del verdetto, secondo la stessa [preregistrazione:59](<ottimizza-scansioni/PREREGISTRAZIONE.md:59).

2. **Segni deboli e colori ai margini possono essere cancellati senza un avviso specifico.**

   La correzione della luce porta a bianco tutti i valori di luminosità normalizzata da 235 in su. La classificazione avviene **dopo** questa correzione: un segno già cancellato non può più indurre la scelta prudente del grigio. Inoltre, per decidere il colore, il codice ignora una cornice del 4% e rimuove componenti sottili con un’apertura morfologica. Prove: [ottimizza.py:435](<ottimizza-scansioni/ottimizza-scansioni/scripts/ottimizza.py:435), [ottimizza.py:407](<ottimizza-scansioni/ottimizza-scansioni/scripts/ottimizza.py:407), [ottimizza.py:465](<ottimizza-scansioni/ottimizza-scansioni/scripts/ottimizza.py:465), [ottimizza.py:589](<ottimizza-scansioni/ottimizza-scansioni/scripts/ottimizza.py:589).

   Sono esposti annotazioni a matita molto chiare, piccoli segni colorati e timbri marginali. La promessa «timbri, firme ed evidenziature restano a colori» è troppo forte; la guida parla di possibile **ispessimento**, ma non spiega adeguatamente la possibile **scomparsa**. Prove: [SKILL.md:24](<ottimizza-scansioni/ottimizza-scansioni/SKILL.md:24), [fedelta-e-attestazione.md:7](<ottimizza-scansioni/ottimizza-scansioni/references/fedelta-e-attestazione.md:7).

**Rilievi importanti**

3. **Il test “matita tenue” non misura soltanto la matita e può premiare alterazioni.**

   La “maschera” è il rettangolo che contiene tutti i segni, non una maschera dei singoli tratti. Dentro quel rettangolo il test seleziona qualsiasi pixel grigio fra 100 e 200: comprende anche bordi antialias del testo stampato. Inoltre impone soltanto un contrasto minimo: annerire pesantemente la zona può aumentare il punteggio.

   Prove: [make_fixture.py:170](<ottimizza-scansioni/tests/make_fixture.py:170), [make_fixture.py:187](<ottimizza-scansioni/tests/make_fixture.py:187), [test_accettazione.py:355](<ottimizza-scansioni/tests/test_accettazione.py:355).

   La matita generata vale RGB 150: non esercita il caso dei segni prossimi al punto di bianco. Il rapporto 0,9724 del foglio 4b non dimostra quindi la conservazione di annotazioni davvero molto tenui.

4. **Il cancello SSIM favorisce l’uscita; ECC può nascondere errori o fallire senza invalidare la misura.**

   L’uscita viene corretta mediante omografia ECC prima del confronto; l’ingresso viene soltanto ridimensionato. Il miglioramento SSIM mescola quindi quello prodotto dalla pipeline con quello introdotto dallo strumento di misura. Prova: [test_accettazione.py:197](<ottimizza-scansioni/tests/test_accettazione.py:197).

   Non esiste una soglia di accettabilità della correlazione ECC. Il foglio 1 mostra `cc_ECC=0,1278`, ma la misura SSIM viene comunque utilizzata. Se tutti i tentativi ECC falliscono, la funzione restituisce ancora una trasformazione; il test di raddrizzamento può leggere un angolo nullo dalla trasformazione iniziale diagonale. Prove: [misure.py:181](<ottimizza-scansioni/tests/misure.py:181), [misure.py:206](<ottimizza-scansioni/tests/misure.py:206), [test_accettazione.py:311](<ottimizza-scansioni/tests/test_accettazione.py:311).

   Anche il ΔE medio del profilo `fedele`, calcolato sull’intera pagina e a risoluzione dimezzata, diluisce la perdita di una piccola firma o di un timbro nel vasto sfondo. Non è una misura sufficiente della fedeltà locale. Prova: [test_accettazione.py:653](<ottimizza-scansioni/tests/test_accettazione.py:653).

5. **Il test “fine a fine” non verifica sistematicamente il testo ricercabile effettivamente consegnato.**

   Il cancello G esegue nuovamente Tesseract sull’immagine renderizzata, con italiano e `psm 3`; la produzione usa OCRmyPDF, anche con `ita+eng`. Sono due percorsi differenti. Il test 17 non richiede nemmeno esplicitamente che `rapporto["ocr"]` sia vero. Può quindi misurare un buon riconoscimento esterno mentre il PDF consegnato manca dell’OCR o contiene un testo diverso.

   Prove: [test_accettazione.py:201](<ottimizza-scansioni/tests/test_accettazione.py:201), [misure.py:344](<ottimizza-scansioni/tests/misure.py:344), [ottimizza.py:703](<ottimizza-scansioni/ottimizza-scansioni/scripts/ottimizza.py:703), [test_accettazione.py:662](<ottimizza-scansioni/tests/test_accettazione.py:662).

   Il test 11 legge correttamente il livello testuale, ma su una sola pagina. Per l’identità visiva confronta la prima immagine incorporata, non l’intera pagina renderizzata: non esclude sovrapposizioni visibili o cambiamenti nelle istruzioni di disegno. Prova: [test_accettazione.py:512](<ottimizza-scansioni/tests/test_accettazione.py:512).

6. **Le conclusioni metodologiche sono più forti delle prove.**

   Gli emendamenti dichiarano apertamente i fallimenti e le modifiche: questo è positivo. Tuttavia:

   - cambiare seme mantiene lo stesso font, gran parte del testo, disposizione, posizione e colore del timbro, intensità della matita e famiglie di difetti; è una prova interna alla stessa distribuzione, non una validazione indipendente;
   - 39 contro 42 token errati su dieci pagine non dimostrano equivalenza fra grigio e bianco e nero;
   - le prove su immagini diverse non dimostrano una «variabilità intrinseca» dell’OCR: restano possibili effetti sistematici di ricampionamento, binarizzazione e geometria;
   - il peggioramento con oversample giustifica toglierlo dal comportamento automatico, ma non smentisce in generale l’utilità dell’oversample.

   Prove: [make_fixture.py:100](<ottimizza-scansioni/tests/make_fixture.py:100), [make_fixture.py:189](<ottimizza-scansioni/tests/make_fixture.py:189), [PREREGISTRAZIONE.md:74](<ottimizza-scansioni/PREREGISTRAZIONE.md:74), [PREREGISTRAZIONE.md:106](<ottimizza-scansioni/PREREGISTRAZIONE.md:106).

   Inoltre manca `TEST-REPORT.md`, richiesto per annotare il controllo visivo; i fogli delle esecuzioni 1 e 2 non sono presenti, nonostante i link negli indici. Non posso quindi confermare la completezza dell’audit storico.

7. **La riservatezza non è garantita su stderr e nei percorsi d’errore.**

   Ho riprodotto in memoria due casi con un nome sintetico:

   - `argparse` ristampa il valore non valido di un’opzione;
   - un’eccezione precedente all’installazione del gestore del log produce il traceback su stderr tramite il logger predefinito.

   Prove: [ottimizza.py:806](<ottimizza-scansioni/ottimizza-scansioni/scripts/ottimizza.py:806), [ottimizza.py:826](<ottimizza-scansioni/ottimizza-scansioni/scripts/ottimizza.py:826), [ottimizza.py:840](<ottimizza-scansioni/ottimizza-scansioni/scripts/ottimizza.py:840), [ottimizza.py:969](<ottimizza-scansioni/ottimizza-scansioni/scripts/ottimizza.py:969).

   `open` e `xdg-open` ereditano stdout/stderr e possono stampare percorsi; `anteprima.py` autonomo non intercetta le eccezioni generiche. Prova: [anteprima.py:75](<ottimizza-scansioni/ottimizza-scansioni/scripts/anteprima.py:75).

   Il test di riservatezza controlla soltanto stdout, in un’esecuzione riuscita, senza anteprima; esclude anche tutte le parole presenti nei letterali del programma. **Non copre i canali problematici.** Prova: [test_accettazione.py:622](<ottimizza-scansioni/tests/test_accettazione.py:622).

   Non ho individuato un’esfiltrazione deliberata del contenuto nel rapporto JSON; il difetto accertato riguarda soprattutto nomi e diagnostica.

8. **Trasparenza e immagini a 16 bit possono cambiare radicalmente il documento visibile.**

   L’ingresso viene convertito direttamente con `convert("RGB")`, senza composizione dell’alfa su bianco, normalizzazione dei 16 bit o gestione esplicita dei profili colore. Prova: [ottimizza.py:174](<ottimizza-scansioni/ottimizza-scansioni/scripts/ottimizza.py:174).

   Verifica in memoria con Pillow:

   - un pixel rosso completamente trasparente diventa rosso visibile;
   - valori a 16 bit 256 e 32768 diventano entrambi bianco RGB 255.

   Nel primo caso può apparire contenuto che prima non era visibile; nel secondo spariscono gradazioni. Il profilo `fedele` non protegge da queste conversioni, che avvengono prima della scelta del profilo. CMYK e profili ICC non hanno test dedicati.

9. **Il rifiuto dei PDF nativi e firmati è euristico, non completo.**

   Un PDF nativo con al massimo 200 caratteri per pagina passa; passa anche testo nativo accompagnato da un’immagine abbastanza grande. Viceversa una scansione con OCR composta da più immagini piccole può essere rifiutata. Prova: [ottimizza.py:210](<ottimizza-scansioni/ottimizza-scansioni/scripts/ottimizza.py:210).

   Per le firme si controllano `SigFlags`, `/Perms` e attributi diretti delle annotazioni, senza percorrere l’albero dei campi. Il test costruisce soltanto un PDF con `SigFlags=3`, non una serie di firme con strutture differenti. Prove: [ottimizza.py:194](<ottimizza-scansioni/ottimizza-scansioni/scripts/ottimizza.py:194), [test_accettazione.py:593](<ottimizza-scansioni/tests/test_accettazione.py:593).

   I PDF accettati vengono interamente rasterizzati: un OCR preesistente, eventualmente corretto a mano, viene sostituito senza un avviso specifico.

10. **La copertura Windows può risultare verde senza verificare la compressione.**

    Nel test 10, su Windows senza jbig2, la variante “con jbig2” viene saltata; quella “senza jbig2” viene anch’essa saltata perché il relativo contesto restituisce sempre `False` su Windows. Il test termina comunque come superato. Prove: [test_accettazione.py:475](<ottimizza-scansioni/tests/test_accettazione.py:475), [test_accettazione.py:731](<ottimizza-scansioni/tests/test_accettazione.py:731).

    La CI tollera il fallimento delle installazioni OCR, non impone un minimo di prove effettivamente eseguite e su Windows usa Chocolatey, mentre la guida prescrive winget. Non collauda quindi la procedura pubblicata. Prova: [workflow:36](<.github/workflows/ottimizza-scansioni-tests.yml:36).

    Il codice cerca correttamente Tesseract fuori dal PATH e aggiunge la sua directory al processo OCR. Restano scoperti i percorsi Windows reali, i nomi Unicode e la decodifica dei sottoprocessi con `text=True` senza codifica esplicita. `os.startfile` è una scelta appropriata, ma il suo fallimento non è collaudato.

11. **Installazione e verifica dell’ambiente hanno lacune operative.**

    La guida propone `~/…` e `$env:LOCALAPPDATA\…`, poi ordina di lasciare le virgolette semplici: queste impediscono l’espansione della tilde nella shell e della variabile in PowerShell. Bisogna prima risolvere un percorso assoluto oppure fornire comandi specifici per ciascuna shell. Prova: [installazione.md:42](<ottimizza-scansioni/ottimizza-scansioni/references/installazione.md:42).

    Le **sei voci del consenso sono presenti**, compreso il sì esplicito. È invece incompleta la promessa «cancellare l’ambiente: niente altro è stato modificato»: `uv` può scaricare un interprete gestito e mantenere cache esterne. Prove: [installazione.md:21](<ottimizza-scansioni/ottimizza-scansioni/references/installazione.md:21), [installazione.md:50](<ottimizza-scansioni/ottimizza-scansioni/references/installazione.md:50).

    `check_environment.py` usa soprattutto `find_spec`: presenza non significa importabilità o funzionamento. Può inoltre dichiarare OCR possibile senza una lingua effettivamente utilizzabile. Prova: [check_environment.py:60](<ottimizza-scansioni/ottimizza-scansioni/scripts/check_environment.py:60).

12. **Output e file temporanei non sono gestiti come un’operazione indivisibile.**

    Il PDF finale viene copiato prima della suddivisione, del controllo finale degli originali e della scrittura del rapporto. Un errore successivo lascia un PDF e, talvolta, alcune parti, ma nessun rapporto completo. I conflitti nei nomi delle parti vengono controllati mentre si scrivono. Prove: [ottimizza.py:764](<ottimizza-scansioni/ottimizza-scansioni/scripts/ottimizza.py:764), [ottimizza.py:876](<ottimizza-scansioni/ottimizza-scansioni/scripts/ottimizza.py:876).

    Ulteriori punti:

    - il controllo `lexists` non rende esclusiva la successiva `copyfile`;
    - il `.log` non viene controllato contro collegamenti simbolici o collisioni;
    - `--rapporto` uguale all’uscita fallisce soltanto dopo aver prodotto il PDF;
    - numeri pagina inesistenti in `--modalita-pagina` vengono ignorati;
    - tutte le pagine vengono caricate in memoria; manca un limite cumulativo per PDF e TIFF multipagina.

    Prove: [ottimizza.py:243](<ottimizza-scansioni/ottimizza-scansioni/scripts/ottimizza.py:243), [ottimizza.py:831](<ottimizza-scansioni/ottimizza-scansioni/scripts/ottimizza.py:831), [ottimizza.py:847](<ottimizza-scansioni/ottimizza-scansioni/scripts/ottimizza.py:847).

    TIFF multipagina è implementato, ma non collaudato dalla suite; mancano anche prove dedicate per pagina bianca, HEIC, PDF misti e immagini enormi. Il test chiamato “90/180” prova soltanto 180°.

13. **I controlli di deposito non equivalgono a conformità, e il profilo penale può contraddire i propri requisiti.**

    I valori numerici di `RITI` corrispondono alla tabella. Non vengono però applicati il massimo di 50 file né un blocco sul totale; si divide secondo il limite per file e si stampa una percentuale. Il peso dei file risultanti dalla suddivisione non viene sommato per ricalcolare il totale. Prova: [ottimizza.py:880](<ottimizza-scansioni/ottimizza-scansioni/scripts/ottimizza.py:880).

    Il profilo `atto-della-parte-penale` può essere superato da `--modalita colore`; con un’immagine molto piccola, il limite d’ingrandimento 3× abbassa anche i dpi sotto 200. Può quindi produrre un file contrario ai requisiti che la guida attribuisce al profilo. Prova: [ottimizza.py:590](<ottimizza-scansioni/ottimizza-scansioni/scripts/ottimizza.py:590).

    Le fonti secondarie sono correttamente dichiarate come tali, ma la frase generale «il limite vale per l’intero deposito» non distingue limiti per file, messaggio, invio e busta. Prova: [limiti-deposito.md:9](<ottimizza-scansioni/ottimizza-scansioni/references/limiti-deposito.md:9). Senza rete non confermo la correttezza giuridica delle cifre o dell’asserita “unica eccezione”.

14. **Anteprime e affermazioni sugli ambienti richiedono maggiore precisione.**

    L’anteprima utente riduce ogni pagina a 1400 pixel d’altezza e la ricomprime in JPEG qualità 85. È utile per ordine, orientamento e grossi ritagli, ma non sufficiente per controllare ogni cifra o tratto sottile; ingrandire il PDF dell’anteprima non recupera i dettagli eliminati. Prova: [anteprima.py:23](<ottimizza-scansioni/ottimizza-scansioni/scripts/anteprima.py:23).

    La scelta “comando eseguito dall’utente” per Desktop/Cowork è prudente. Anche la guida riconosce correttamente che negare l’accesso alla cartella impedisce allo script di elaborarla. Tuttavia date, piani Cowork, efficacia dei permessi e tempi di conservazione sono affermazioni esterne non dimostrate dagli artefatti locali. La frase sui cinque anni/trenta giorni non distingue adeguatamente fornitori e prodotti. Prove: [riservatezza.md:12](<ottimizza-scansioni/ottimizza-scansioni/references/riservatezza.md:12), [riservatezza.md:40](<ottimizza-scansioni/ottimizza-scansioni/references/riservatezza.md:40), [riservatezza.md:49](<ottimizza-scansioni/ottimizza-scansioni/references/riservatezza.md:49).

**Rilievi minori e valutazione delle formule**

- La documentazione indica colore a **200 dpi/JPEG 80**, mentre il codice esegue **250 dpi/JPEG 75**. Afferma inoltre che viene usato `--oversample`, ormai disattivato. Prove: [profili-e-parametri.md:9](<ottimizza-scansioni/ottimizza-scansioni/references/profili-e-parametri.md:9), [profili-e-parametri.md:35](<ottimizza-scansioni/ottimizza-scansioni/references/profili-e-parametri.md:35), [ottimizza.py:45](<ottimizza-scansioni/ottimizza-scansioni/scripts/ottimizza.py:45).
- Gli avvisi su poco testo e caratteri piccoli vengono aggiunti dopo la creazione del rapporto: compaiono nel riepilogo, ma non nell’elenco degli avvisi JSON. Prova: [ottimizza.py:926](<ottimizza-scansioni/ottimizza-scansioni/scripts/ottimizza.py:926).
- **CER/Levenshtein:** nessun errore trovato; 14.641 confronti in memoria con un algoritmo indipendente hanno coinciso. **SSIM e CIEDE2000:** le formule lette sono coerenti con le definizioni dichiarate; i problemi principali riguardano selezione dei pixel, allineamento e interpretazione.
- `token_esatti` usa una ricerca per sottostringa: ho verificato che considera `1234` presente in `912345`. Non controlla posizione, numero di occorrenze o eventuali versioni contraddittorie. Prova: [misure.py:72](<ottimizza-scansioni/tests/misure.py:72).

I fogli mostrano miglioramenti reali di luminosità e orientamento, ma non autorizzano “nessuna perdita”. Nel foglio 17, per esempio, il risultato colore appare più pulito mentre il CER passa da **0,0229 a 0,0498**. Il test lo boccia correttamente. Nel foglio 18, invece, il verde non è sostenuto dal controllo del documento prodotto.

**(a) Giudizio:** adatta ancora a sperimentazione su materiale sintetico; **non pronta per l’impiego su pratiche reali**, neppure facendo affidamento sulla sola anteprima proposta. Non emerge una falsificazione intenzionale degli esiti: emergono controlli incompleti, conclusioni eccessive e almeno un esito visivo da rivalutare.

**(b) Le cinque correzioni prioritarie, nell’ordine:**

1. **Bloccare i ritagli dubbi**, verificare i segni esclusi e offrire un percorso conservativo senza ritaglio automatico; riesaminare subito il foglio 18.
2. **Proteggere il contenuto visibile:** alfa su sfondo esplicito, gestione dei 16 bit e del colore, conservazione dei segni deboli e marginali; avvisi chiari sulle trasformazioni distruttive.
3. **Rifare i controlli sul PDF finale:** testo OCR realmente incorporato, pagina renderizzata completa, maschere separate per firme/timbri/matita, ECC validato e confronti geometricamente simmetrici.
4. **Chiudere le fughe su stdout/stderr**, includendo errori iniziali, parser e apertura delle anteprime; provarle con nomi sintetici sensibili.
5. **Completare una validazione indipendente e riproducibile** su tutti i sistemi, senza falsi verdi o salti silenziosi, includendo installazione, input problematici, profilo penale e pubblicazione del controllo visivo.
## Istruzioni date ad Astra

> Sei un revisore avversario (red team). Lavori in SOLA LETTURA sul repository corrente: non modificare file, non installare nulla, non usare la rete. Rispondi in italiano.
> 
> Oggetto: la nuova skill `ottimizza-scansioni/` (branch feat/ottimizza-scansioni). Scopo dichiarato: trasformare foto da cellulare e scansioni di documenti cartacei in PDF leggeri, leggibili e ricercabili (OCR) per i depositi telematici italiani, tutto in locale, su macOS, Windows e Linux, con strumenti open source installati solo con consenso; i documenti non devono arrivare all'assistente online.
> 
> Leggi: `ottimizza-scansioni/ottimizza-scansioni/SKILL.md`, `references/*.md`, `scripts/ottimizza.py`, `scripts/check_environment.py`, `scripts/anteprima.py`, `ottimizza-scansioni/PREREGISTRAZIONE.md` (con gli emendamenti 1 e 2), `ottimizza-scansioni/tests/*.py`, gli esiti `ottimizza-scansioni/esiti/esecuzione-{1,2,3}/INDICE.md` e i fogli visivi in `ottimizza-scansioni/esiti/esecuzione-3/` (guarda le immagini: sono materiale sintetico), `.github/workflows/ottimizza-scansioni-tests.yml`.
> 
> Cerca attivamente, con prove (file:riga), e classifica per gravità (critico / importante / minore):
> 
> 1. **Verifica dei risultati**: i test misurano davvero quello che dichiarano? Ci sono test che passerebbero anche se la funzione non funzionasse (tautologie, soglie lasche, confronti con se stessi, allineamenti che nascondono errori, misure calcolate sul file sbagliato)? Le metriche (CER, SSIM, CIEDE2000, allineamento ECC) sono implementate correttamente? I fogli visivi mostrano ciò che le metriche dicono?
> 2. **Integrità del metodo**: preregistrazione ed emendamenti sono onesti? C'è sovradattamento (soglie interne tarate sugli stessi dati, pagine di prova troppo simili a quelle di taratura, tipi di difetto identici)? Le conclusioni tratte dagli emendamenti («variabilità intrinseca dell'OCR», «ipotesi non sostenuta») sono giustificate dai dati?
> 3. **Fedeltà del documento** (uso legale): casi in cui la pipeline può cancellare, alterare o inventare contenuto visibile (timbri, firme, cifre, matita, margini tagliati, ritaglio sbagliato della prospettiva, binarizzazione, punto di bianco, JPEG), e se l'utente ne viene avvisato.
> 4. **Riservatezza**: punti in cui il contenuto dei documenti o i nomi dei file possono arrivare all'assistente (stdout, stderr, eccezioni, log, rapporto JSON, anteprima, istruzioni di SKILL.md ambigue per Claude Desktop, Cowork, Claude Code, Codex). Le affermazioni su Cowork e sui permessi sono formulate correttamente?
> 5. **Portabilità e installazione**: cosa può rompersi su Windows (percorsi, codifica, Tesseract fuori dal PATH, jbig2 assente, os.startfile) e Linux; correttezza dei comandi in installazione.md; consenso all'installazione con le sei voci.
> 6. **Robustezza**: input strani (PDF con più pagine miste, PDF già con OCR, TIFF multipagina, immagini enormi, immagini 16 bit/CMYK/trasparenza, HEIC, pagina bianca, foto orizzontale), sovrascritture, file temporanei, codici d'uscita.
> 7. **Regole di deposito** in `references/limiti-deposito.md`: incoerenze con il codice (RITI) o affermazioni non supportate.
> 
> Chiudi con: (a) un giudizio sintetico se la skill è pronta per un uso controllato da parte di un avvocato; (b) le 5 correzioni più importanti, in ordine.

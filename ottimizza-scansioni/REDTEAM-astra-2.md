**La skill ha una buona impostazione prudenziale, ma non la considererei ancora pronta per l’uso ordinario su fascicoli reali.** Le priorità sono proteggere i segni deboli e marginali, rendere sicuri i ritagli manuali, chiudere le fughe diagnostiche e verificare il PDF effettivamente consegnato.

Ho letto i file richiesti, il workflow CI e alcuni rapporti testuali di supporto. **Non ho eseguito script o test, usato la rete, né aperto immagini o PDF.** I risultati sperimentali citati sono quelli dichiarati nel repository, non riprodotti in questa revisione. Il controllo iniziale con Git ha tentato una scrittura di cache di sistema, bloccata dalla sandbox; successivamente ho usato soltanto letture.

Nei riferimenti, `scripts/`, `references/` e `SKILL.md` appartengono a `ottimizza-scansioni/ottimizza-scansioni/`; `tests/` e `TEST-REPORT.md` a `ottimizza-scansioni/`. **Verificato** significa accertato dalla lettura del codice; **rischio** indica una conseguenza plausibile da collaudare.

## 1. RED TEAMING

**R1 — Segni deboli e marginali possono essere eliminati prima della scelta della modalità. Gravità alta.**

Riferimenti: `scripts/ottimizza.py:518`, `:555`, `:590`, `:722`; `SKILL.md:24`.

- **Verificato:** la classificazione avviene dopo la correzione della luce. La trasformazione porta a bianco i valori normalizzati sufficientemente chiari; la classificazione ignora una cornice del 4% e la maschera del colore subisce un’apertura morfologica 3×3.
- **Scenario:** una sigla blu sottile nel margine, un timbro pallido o un’annotazione a matita non influenzano la classificazione; la pagina diventa bianco e nero. Una matita già cancellata dalla correzione della luce non viene recuperata forzando successivamente `colore`.
- **Correzione:** analizzare anche l’immagine prima della pulizia; proteggere segni marginali e deboli con maschere dedicate; scegliere una modalità conservativa quando le analisi discordano. Sostituire la promessa «timbri, firme ed evidenziature restano a colori» con un comportamento condizionato e verificabile.

**R2 — Il rilevamento dei bordi non garantisce che tutto il documento sia conservato. Gravità alta.**

Riferimenti: `scripts/ottimizza.py:392`, `:448`, `:700`, `:948`; `TEST-REPORT.md:10`.

- **Verificato:** DocAligner può accettare quadrilateri che occupano appena il 3% dell’immagine e hanno contrasto su due lati. Non viene verificata la presenza di contenuto documentale escluso; manca un’opzione per disattivare esplicitamente ritaglio e raddrizzamento.
- **Scenario:** una fotografia contiene due fogli, oppure un riquadro interno molto contrastato: viene conservata soltanto una parte. Anche `fedele` percorre questa geometria.
- **Correzione:** aggiungere un percorso «pagina intera, nessuna geometria», segnalare candidati multipli e richiedere controllo locale del poligono nei casi dubbi. Un controllo dei segni esterni può aiutare, ma non deve confondere il tavolo con contenuto documentale.

Inoltre, larghezza e altezza derivano dalle lunghezze apparenti dei lati fotografati: **quattro angoli corretti non garantiscono proporzioni fisiche corrette**. Offrire dimensioni o rapporto noto del foglio, senza imporre A4 a ricevute e formati diversi.

**R3 — Angoli manuali non validati e non legati alla fotografia. Gravità alta.**

Riferimenti: `scripts/angoli.py:26`, `:132`; `scripts/ottimizza.py:280`, `:691`, `:713`.

- **Verificato:** il JSON controlla soltanto che esistano quattro coppie convertibili in numeri. Mancano finitezza, limiti dell’immagine, distinzione dei punti, convessità, area minima e identificazione della foto.
- **Scenario:** punti coincidenti, coordinate enormi, `NaN`, oppure un vecchio JSON rimasto dopo la sostituzione della foto producono geometria invalida, ritagli sbagliati o allocazioni eccessive.
- **Difetto ulteriore:** l’ordinamento tramite minimo/massimo di somme e differenze può duplicare vertici in caso di parità. Per esempio, con un quadrato a rombo, due selezioni possono scegliere lo stesso punto.
- **Correzione:** validatore geometrico unico per GUI, JSON e rilevatori; ordinamento ciclico robusto; dimensioni e SHA-256 della foto nel JSON, riferiti all’orientamento EXIF applicato. Un file presente ma invalido deve generare un avviso, non essere ignorato silenziosamente.

**R4 — Il profilo `fedele` conserva meno di quanto suggerisce il nome. Gravità alta.**

Riferimenti: `scripts/ottimizza.py:50`, `:174`, `:723`, `:749`, `:772`; `references/fedelta-e-attestazione.md:14`.

- **Verificato:** ricampiona, comprime JPEG e applica geometria automatica. `--modalita bn` prevale sul colore fisso del profilo. La conversione RGB non gestisce esplicitamente i profili ICC.
- **Scenario:** una scansione ad alta risoluzione con tratti sottili viene ridotta; una foto con profilo colore non sRGB cambia resa; una combinazione di opzioni produce bianco e nero pur dichiarando `fedele`.
- **Correzione:** impedire opzioni contraddittorie; distinguere «senza correzione della luce» da una modalità di conservazione dell’immagine. Per quest’ultima: nessun ritaglio automatico, nessuna riduzione e incorporamento dell’immagine originale quando possibile. Gestire esplicitamente ICC/CMYK oppure dichiararne il limite.

**R5 — La promessa di terminale privo di percorsi non vale per tutti gli script. Gravità alta.**

Riferimenti: `scripts/angoli.py:62`, `:128`, `:132`, `:140`; `scripts/ottimizza.py:133`, `:857`, `:1129`.

- **Verificato:** `angoli.py` non intercetta errori di apertura, GUI o scrittura. Un’immagine corrotta può produrre un traceback contenente il percorso. `ottimizza.py` ristampa inoltre l’estensione non supportata, che è testo controllato dall’ingresso.
- **Scenario:** il nome della pratica arriva all’assistente tramite stderr. I log locali possono contenere percorsi e diagnostica esterna; non è garantito che siano privi di contenuto sensibile.
- **Correzione:** applicare messaggi sanitizzati a tutti gli entry point; usare codici d’errore e numeri di pagina; non riportare suffissi arbitrari. Rendere esplicita la natura potenzialmente sensibile dei log e limitarne contenuto e conservazione.

**Da verificare:** anche librerie native e DocAligner potrebbero scrivere direttamente sui descrittori stdout/stderr. I `try/except` Python non costituiscono una protezione completa.

**R6 — L’elaborazione non è rigorosamente offline. Gravità alta.**

Riferimenti: `scripts/ottimizza.py:372`, `:382`, `:697`; `scripts/angoli.py:48`; `references/installazione.md:67`; `scripts/ottimizza.py:4`.

- **Verificato:** DocAligner viene attivato automaticamente se installato; la guida documenta download al primo uso. Il programma non verifica preventivamente disponibilità dei pesi o autorizzazione a questa fase.
- **Scenario:** un ambiente con DocAligner già presente ma cache vuota avvia download mentre tratta una pratica. Anche l’apertura della finestra degli angoli può innescarli.
- **Correzione:** separare preparazione autorizzata dei componenti ed elaborazione; verificare pesi e impronte prima dell’uso, offrire una scelta esplicita del rilevatore e impedire download durante il trattamento.

Non ho trovato evidenza di invio delle immagini. Il rilievo riguarda **connessioni implicite e consenso non verificabile**, non un’esfiltrazione dimostrata.

**R7 — Memoria non limitata, soprattutto per PDF e TIFF multipagina. Gravità alta.**

Riferimenti: `scripts/ottimizza.py:189`, `:252`, `:266`, `:631`, `:1002`; `scripts/anteprima.py:31`.

- **Verificato:** tutte le pagine vengono caricate in memoria; i PDF vengono rasterizzati a 300 dpi; l’anteprima carica nuovamente originali e risultati. Mancano limiti applicativi cumulativi e controlli preventivi sulle dimensioni renderizzate.
- **Scenario:** 200 pagine A4 a 300 dpi richiedono circa **5,2 GB per i soli array RGB**, prima di copie e matrici temporanee. Un PDF con pagina enorme può esaurire la memoria anche se piccolo su disco.
- **Correzione:** elaborazione per pagina, rilascio tempestivo delle risorse, limiti su pagine/pixel/rapporto fra lati e budget di memoria. Per ingressi non affidabili, valutare un processo separato con timeout e limiti di risorse.

**R8 — Protezione dalle sovrascritture incompleta e risultati parziali. Gravità alta.**

Riferimenti: `scripts/ottimizza.py:899`, `:973`, `:984`, `:1026`, `:1069`; `scripts/angoli.py:132`.

- **Verificato:** il controllo di esistenza precede una `copyfile` non esclusiva; le parti vengono controllate mentre sono già scritte; il PDF finale nasce prima del rapporto e delle verifiche conclusive.
- **Scenario:** una collisione sulla seconda parte lascia la prima e il PDF completo senza rapporto. Due processi concorrenti possono superare entrambi il controllo iniziale.
- **Ulteriore rischio concreto:** il log segue eventuali collegamenti simbolici; il salvataggio degli angoli tronca il percorso di destinazione. Un collegamento predisposto può indirizzare queste scritture verso un altro file, anche un originale.
- **Correzione:** preparare gli artefatti in un’area privata, controllare tutte le destinazioni, pubblicare senza sovrascrittura e registrare il completamento soltanto alla fine. Gestire anche collegamenti, collisioni fra log/rapporto/parti e pulizia dei soli file creati dall’esecuzione corrente.

**R9 — Rifiuto dei PDF firmati o nativi incompleto. Gravità alta.**

Riferimenti: `scripts/ottimizza.py:213`, `:244`, `:259`; `tests/test_accettazione.py:587`.

- **Verificato:** passa un PDF nativo con non più di 200 caratteri per pagina; può passare testo nativo accompagnato da un’immagine grande. Non viene percorso integralmente l’albero dei campi firma.
- **Scenario:** una breve dichiarazione nativa viene rasterizzata; una firma con struttura non coperta dal controllo viene persa nel derivato; un OCR preesistente corretto a mano viene sostituito.
- **Correzione:** ispezione strutturale più completa delle firme e classificazione per pagina con stato «incerto». Nei casi incerti fermarsi; distinguere scansione, scansione con OCR e pagina mista. Dichiarare espressamente la sostituzione dell’OCR preesistente.

**R10 — L’anteprima proposta non basta al controllo delle cifre. Gravità alta.**

Riferimenti: `scripts/anteprima.py:23`, `:34`, `:51`, `:63`; `references/fedelta-e-attestazione.md:22`.

- **Verificato:** ogni pannello viene ridotto a 1400 pixel d’altezza e ricompresso JPEG.
- **Scenario:** una virgola decimale o un tratto di firma scompare nella miniatura; ingrandire l’anteprima non recupera il dettaglio.
- **Correzione:** qualificare questa anteprima come controllo di ordine, orientamento e ritaglio. Per cifre e segni servono originali e PDF finale alla risoluzione disponibile, con zoom o ritagli locali non degradati.

**R11 — Recupero dopo un risultato insoddisfacente poco praticabile. Gravità media.**

Riferimenti: `SKILL.md:88`; `scripts/ottimizza.py:124`, `:970`, `:973`; `scripts/angoli.py:62`.

- **Verificato:** il rilancio suggerito dopo la scelta degli angoli incontra normalmente il PDF già esistente. Inoltre, l’espansione di una cartella esclude soltanto nomi contenenti `.ottimizzato`: risultati con nomi personalizzati e relative anteprime possono rientrare fra gli ingressi.
- **Scenario:** l’avvocato corregge gli angoli ma riceve un errore; scegliendo una nuova uscita può includere per errore il precedente risultato e duplicare pagine.
- **Correzione:** cartella di uscita separata, elenco degli ingressi congelato e nuove versioni del risultato con nomi automatici.

`angoli.py` usa inoltre un lettore diverso: non registra HEIC e non applica `_in_rgb`. Va condivisa la preparazione dell’immagine, altrimenti la GUI può fallire su HEIC o mostrare una trasparenza diversamente dalla pipeline.

**R12 — Controlli di deposito e validazione degli argomenti incompleti. Gravità media.**

Riferimenti: `scripts/ottimizza.py:726`, `:959`, `:1031`, `:1043`; `references/limiti-deposito.md:33`.

- **Verificato:** il profilo penale può scendere sotto 200 dpi e terminare con successo; il limite dei 50 file non viene applicato; il totale usa il PDF intero anziché sommare le parti effettive.
- **Scenario:** il programma produce un risultato che contraddice i requisiti dichiarati dal proprio profilo. `--limite-mb nan` rende inoltre inefficace il confronto dimensionale.
- **Correzione:** accettare soltanto limiti finiti e positivi; distinguere elaborazione riuscita da requisiti soddisfatti; verificare numero e peso degli artefatti finali. Non presentare i dpi ottenuti per interpolazione come recupero di dettaglio.

La correttezza giuridica dei limiti non è stata riverificata: la revisione resta offline.

**R13 — Verifica dell’ambiente e installazione non riproducibili. Gravità media.**

Riferimenti: `scripts/check_environment.py:63`, `:87`, `:101`; `references/installazione.md:50`, `:61`, `:97`.

- **Verificato:** `find_spec` accerta soprattutto la presenza, non il funzionamento; `ocr_possibile` non richiede una lingua utilizzabile. Le installazioni non fissano versioni, mentre diverse garanzie dipendono da OCRmyPDF 17.
- **Scenario:** DLL incompatibile su Windows, italiano assente o Tk non funzionante: il controllo rassicura, ma il lavoro fallisce.
- **Correzione:** controlli isolati di importabilità e capacità, lingue effettivamente disponibili, versioni supportate e distinta delle dipendenze collaudate. Verificare separatamente Tk e disponibilità di una sessione grafica.

Le **sei informazioni sul consenso e l’attesa del sì sono presenti**. Il problema principale è il download implicito descritto in R6.

**R14 — Documentazione e rapporto non descrivono sempre il comportamento effettivo. Gravità media.**

Riferimenti: `SKILL.md:118`; `references/profili-e-parametri.md:23`, `:31`; `scripts/ottimizza.py:45`, `:567`, `:1065`, `:1081`.

- **Verificato:** SKILL indica colore a 200 dpi, codice e guida dettagliata a 250; la correzione modifica anche le componenti cromatiche; la dimensione dei caratteri non determina direttamente la modalità, nonostante la spiegazione sul testo piccolo.
- **Scenario:** l’assistente propone una correzione inefficace oppure interpreta come completo un rapporto che non contiene gli avvisi su poco testo e caratteri piccoli, aggiunti soltanto al terminale.
- **Correzione:** produrre avvisi una sola volta e riusarli nel JSON e nel riepilogo; allineare le descrizioni. Registrare anche parametri effettivi, trasformazione geometrica e identificazione degli angoli manuali: oggi l’impronta della sola fotografia non documenta tutte le decisioni applicate.

## 2. STRADE ALTERNATIVE

Sono **proposte da collaudare**, non confronti prestazionali eseguiti. Le licenze indicate sono quelle note dei progetti, da confermare sulla versione scelta e sulle dipendenze; non ho consultato fonti esterne. Gli strumenti citati non richiedono normalmente canoni: il costo principale è integrazione, manutenzione e controllo umano.

| Approccio e riferimento | Problema affrontato, gravità | Costi e licenze | Rischi e convenienza |
|---|---|---|---|
| **Percorso conservativo con img2pdf, pikepdf e OCRmyPDF** — `scripts/ottimizza.py:259`, `:749` | Ricampionamento evitabile di scansioni già buone. **Alta** | Circa **2–4 giorni**. img2pdf LGPL-3.0; pikepdf e OCRmyPDF MPL-2.0; Tesseract Apache-2.0. Componenti già presenti. | Incorporare JPEG senza ricompressione quando possibile; conservare pagine PDF idonee aggiungendo soltanto OCR. Riduzione di peso meno marcata, ma meno alterazioni. **Prima alternativa da sviluppare.** |
| **Immagine visibile conservativa, immagine separata per OCR** — `scripts/ottimizza.py:753`, `:830` | La pulizia utile al riconoscitore può danneggiare la copia visibile. **Alta** | **5–10 giorni**, usando lo stesso insieme di librerie. | Richiede mappatura rigorosa delle coordinate del testo e delle rotazioni. Può migliorare OCR senza cancellare la matita nella copia. **Merita un prototipo**, dopo le correzioni di sicurezza. |
| **NAPS2 come percorso grafico alternativo** — `references/installazione.md:89`; `scripts/angoli.py:57` | Installazione e operazioni manuali difficili per utenti non tecnici. **Media** | **1–3 giorni** per collaudo e guida; GPL-2.0. | Da verificare importazione, OCR italiano, compressione e piattaforme nelle distribuzioni scelte. Non presumere che risolva la prospettiva di fotografie difficili. **Utile soprattutto per scansioni ordinarie.** |
| **ScanTailor Advanced per lavorazioni manuali difficili** — `scripts/ottimizza.py:406`, `:531` | Ritagli, margini e geometria che l’automatismo interpreta male. **Alta** | **2–4 giorni** di valutazione; GPL-3.0. Più intervento per pagina. | Distribuzioni e disponibilità per ciascun sistema da verificare; binarizzazione e pulizia restano trasformazioni da controllare. **Possibile strumento specialistico**, poco adatto come percorso predefinito. |
| **Spianatura locale con UVDoc, soltanto sperimentale** — `TEST-REPORT.md:31` | Fogli curvi non correggibili con una sola omografia. **Media** | Almeno **3–5 giorni** di prototipo, più risorse di calcolo. Licenza di codice e pesi **non accertata dai file letti**. | Il rapporto locale dichiara peggioramenti su 5 foto e possibili compressioni/tagli del contenuto. **Non lo introdurrei nel percorso ordinario**; prima servono verifica delle licenze e prove sui dettagli conservati. |

La scelta più utile non richiede necessariamente un altro motore: **offrire un risultato conservativo quando la foto non può essere rifatta** risolve un problema oggi scoperto.

## 3. MIGLIORAMENTI DEL CODICE

**C1 — Separare le responsabilità delle funzioni principali. Gravità media.**

Riferimenti: `scripts/ottimizza.py:680`, `:966`.

`elabora_pagina` e `esegui` mescolano decisioni, trasformazioni, scritture e comunicazione. **Scenario:** una modifica agli avvisi o ai profili lascia incoerenti rapporto e risultato. Separare pianificazione, geometria, trattamento tonale, codifica, validazione e pubblicazione. Usare tipi espliciti per esito e stato della geometria: `PaginaElaborata.prospettiva` non documenta neppure il valore `manuale` (`:651`).

**C2 — Ridurre calcoli e copie a piena risoluzione. Gravità media.**

Riferimenti: `scripts/ottimizza.py:713`, `:722`, `:753`, `:631`.

La correzione della luce viene calcolata prima per classificare e poi sul risultato finale. Sauvola mantiene più matrici `float64`. **Scenario:** foto da 48 megapixel rallentano e consumano molta RAM. Valutare classificazione su una rappresentazione ridotta, riuso delle statistiche e `float32` dove numericamente adeguato. Le soglie vanno nuovamente collaudate: non è una sostituzione automaticamente equivalente.

**C3 — Suddivisione potenzialmente quadratica. Gravità media.**

Riferimento: `scripts/ottimizza.py:878`.

Per ogni pagina si riserializza il gruppo crescente. **Scenario:** fascicolo lungo sotto un limite elevato, con molte riscritture quasi identiche. Usare stime per localizzare il confine e poche misure esatte, verificando comunque ogni parte finale. Chiudere esplicitamente i documenti temporanei.

**C4 — Eliminare residui e duplicazioni. Gravità bassa.**

Riferimenti: `scripts/ottimizza.py:40`, `:830`, `:846`; `tests/misure.py:298`; `tests/make_fixture.py:260`.

- `LATO_LUNGO_A4_MM` non viene usato.
- `oversample` resta un parametro operativo benché tutte le chiamate correnti passino `None`.
- La ricerca di Tesseract è duplicata e differisce fra produzione e test.
- `not (spost[1] > 0.02 and False)` contiene un ramo logicamente morto.

**Scenario:** manutenzione ambigua, test che saltano mentre produzione trova Tesseract, riattivazione accidentale di comportamenti dismessi. Rimuovere i residui e condividere soltanto le utilità di ambiente, mantenendo indipendenti gli oracoli di verifica.

**C5 — I test di fedeltà devono misurare i segni, non la media della pagina. Gravità alta.**

Riferimenti: `tests/make_fixture.py:170`, `:187`; `tests/test_accettazione.py:355`, `:653`.

**Verificato:** la maschera della matita è un rettangolo comprendente anche altro testo; la soglia impone solo contrasto minimo. Il profilo fedele viene giudicato tramite una media cromatica sull’intera pagina ridotta.

**Scenario:** cancellare parte della matita o annerire troppo alcuni tratti può non far fallire il test; una piccola firma persa pesa poco nella media.

**Correzione:** maschere per singolo elemento, controllo sia della perdita sia dell’aggiunta di inchiostro, continuità dei tratti, limiti locali di colore e contrasto. Aggiungere matita molto chiara, timbri ai bordi e firme di uno o due pixel.

**C6 — Alcuni test non verificano il prodotto consegnato. Gravità alta.**

Riferimenti: `tests/test_accettazione.py:197`, `:201`, `:662`, `:703`; `tests/misure.py:194`.

**Verificato:**

- Il test finale riesegue OCR sulle immagini e non impone sempre l’esistenza dell’OCR nel PDF.
- L’uscita beneficia di un allineamento ECC che l’ingresso non riceve.
- Il fallimento dell’allineamento non invalida necessariamente la misura.
- Il test Lanczos misura una trasformazione separata dal risultato prodotto.

**Scenario:** PDF senza OCR, ritaglio sbagliato o deformazione compensata dal misuratore risultano promossi.

**Correzione:** verificare testo realmente incorporato, pagina finale renderizzata, numero/ordine delle pagine e dettagli critici. Separare la valutazione geometrica da quella tonale; dichiarare non valutabili le misure con allineamento fallito.

**C7 — Metriche sui numeri e sui token troppo permissive. Gravità alta.**

Riferimenti: `tests/misure.py:72`; `tests/prova_reale.py:56`, `:183`, `:187`; `PREREGISTRAZIONE-reali.md:48`.

**Verificato:** `token_esatti` usa sottostringhe; la prova reale considera gruppi di almeno tre cifre e tollera peggioramenti. Il nome «nessuna perdita» eccede il significato della metrica.

**Scenario:** `1234` viene considerato presente in `912345`; un importo di due cifre o una virgola alterata non rientra nella misura; una percentuale aggregata positiva nasconde un nuovo errore grave.

**Correzione:** confini dei token, molteplicità, contesto e conteggio esplicito degli errori «corretto prima, errato dopo». Conservare le soglie storiche, rinominandole correttamente, e aggiungere criteri separati sui dati critici.

**C8 — Copertura di sicurezza e Windows insufficiente. Gravità alta.**

Riferimenti: `tests/test_struttura.py:32`, `:83`; `tests/test_redteam.py:34`; `tests/test_accettazione.py:475`, `:731`; `.github/workflows/ottimizza-scansioni-tests.yml:36`.

**Verificato:** l’assenza di import di rete non copre le dipendenze; cercare `lexists` nel sorgente non prova l’assenza di sovrascritture; alcune varianti di compressione possono essere tutte omesse su Windows senza fallimento del test.

**Scenario:** suite apparentemente positiva con rete indiretta, errori su stderr nativo o compressione non verificata.

**Correzione:** test in sottoprocesso con cattura dei descrittori reali; prove offline con cache DocAligner vuota; test di collisioni, collegamenti, errori tardivi e memoria. In CI distinguere verifiche obbligatorie e facoltative e imporre un minimo di casi eseguiti.

Mancano inoltre prove mirate per angoli degeneri, HEIC nella GUI, TIFF multipagina, ICC/CMYK, PDF misti, rotazione di 90°, nomi Unicode e percorsi Windows reali. La prova finale DocUNet e quella semi-reale italiana risultano ancora da svolgere (`TEST-REPORT.md:11`, `:56`).

## 4. PRIORITÀ

Stime per uno sviluppatore esperto, comprensive di test mirati; non comprendono installazioni da autorizzare né tempi della verifica umana.

| Ordine | Azione | Gravità e riferimenti | Sforzo |
|---:|---|---|---|
| **1** | Introdurre modalità conservativa senza ritaglio, pulizia o riduzione automatica; correggere le promesse di fedeltà | **Alta**, R1–R4; `scripts/ottimizza.py:680` | **2–4 giorni** |
| **2** | Validare tutti gli angoli, correggere l’ordinamento e legare il JSON alla foto | **Alta**, R3; `scripts/angoli.py:26` | **1–2 giorni** |
| **3** | Proteggere segni deboli e marginali, con test locali su timbri, firme e matita | **Alta**, R1/C5; `scripts/ottimizza.py:518` | **3–5 giorni** |
| **4** | Sanificare tutti gli entry point e isolare la diagnostica delle dipendenze | **Alta**, R5; `scripts/angoli.py:112` | **1–2 giorni** |
| **5** | Separare download autorizzati ed elaborazione rigorosamente offline | **Alta**, R6; `scripts/ottimizza.py:372` | **1–2 giorni** |
| **6** | Rendere sicure scritture, log, parti e pubblicazione del rapporto | **Alta**, R8; `scripts/ottimizza.py:966` | **2–4 giorni** |
| **7** | Elaborare una pagina alla volta e introdurre limiti preventivi di risorse | **Alta**, R7; `scripts/ottimizza.py:266` | **3–5 giorni** |
| **8** | Rafforzare riconoscimento dei PDF firmati, nativi, misti e già OCRizzati | **Alta**, R9; `scripts/ottimizza.py:213` | **2–4 giorni** |
| **9** | Verificare il PDF finale e fornire un controllo visivo a pieno dettaglio | **Alta**, R10/C5–C7; `tests/test_accettazione.py:662` | **3–5 giorni** |
| **10** | Collaudare Windows/Linux reali, completare prove indipendenti e correggere rilancio, limiti e documentazione | **Media**, R11–R14/C8; `TEST-REPORT.md:47` | **3–6 giorni**, più controllo umano |

La base da preservare è già buona: consenso esplicito, originali separati, impronte, esclusione della ricostruzione generativa e registrazione trasparente dei fallimenti. La condizione decisiva per la release è che **un risultato più pulito non venga scambiato per un risultato più fedele**.
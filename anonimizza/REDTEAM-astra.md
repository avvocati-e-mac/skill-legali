# Red team del lavoro — Codex GPT-6 Astra (sola lettura), 3 dicembre 2026

Descrizione fornita: `prompt` con metodo e risultati di RISULTATI-TEST.md. Rapporto integrale:

**Non la considero pronta per l’uso ordinario su atti reali, nemmeno aggiungendo genericamente “con revisione dell’avvocato”.** È adatta a una sperimentazione controllata, interamente locale. Il lavoro dimostra progressi del motore, ma non ancora l’affidabilità del processo completo: riconoscimento, revisione umana, invio e ripristino.

Ho svolto un’ispezione statica, senza modifiche, internet, modelli o accesso ai tre file vietati. Non ho eseguito i test: la suite include automaticamente gli insiemi di verifica ([test_corpus.py:61](tests/test_corpus.py:61)); entrambi i comandi proposti creano inoltre file temporanei. I rilievi sul codice sotto non sono quindi riproduzioni sperimentali.

**Il metodo è utile per sviluppare il motore, meno per stimare il rischio reale.** Il richiamo per entità, che richiede di eliminare tutte le menzioni, è una buona scelta. Tuttavia:

- **“Protetta” significa soltanto “nessuna menzione annotata ritrovata”.** Non misura reidentificazione, conservazione del significato o correttezza dell’associazione tra persone. Servono anche percentuale di documenti senza residui diretti, residui per documento, gravità e danni al contenuto.
- **I bloccati vanno separati dalle fughe.** Contarli come zero evita selezione favorevole nella riuscita operativa; chiamarli “dati non protetti” confonde però indisponibilità e divulgazione. Pubblicare tre indicatori: documenti prodotti, sicurezza dei prodotti, riuscita complessiva. Anche i denominatori dei negativi devono rendere visibili i documenti esclusi.
- **190 documenti non equivalgono a 190 strutture indipendenti.** Semi diversi verificano soprattutto variazioni d’identità. Analogamente, verifica 3 offre otto famiglie strutturali, non quaranta prove indipendenti di generalizzazione. I tre formati condividono il contenuto.
- Verifiche 1 e 2 sono ormai materiale di sviluppo. Congelare prima di verifica 3 motore, gold, configurazione, soglie, criterio di scelta e gestione degli errori. I 38 nuovi esemplari degli stessi modelli non risolvono il sovradattamento strutturale.
- **McNemar sulle singole entità sottostima la dipendenza** entro documento e modello d’atto. Preferire confronti appaiati per documento e intervalli raggruppati per famiglia, dichiarando la scarsa potenza con otto famiglie. Le molte configurazioni esplorate rendono i valori *p* descrittivi, non confermativi.
- Il gold incompleto impedisce di chiamare le segnalazioni aggiuntive “falsi positivi”. Servono annotazione indipendente, risoluzione dei disaccordi e una politica esplicita per luoghi, salute, ruoli e combinazioni identificanti.
- L’oracolo non rappresenta una revisione umana realisticamente disponibile: presume già risolto il problema difficile. Il divario dall’oracolo misura lavoro potenziale dell’avvocato, non lavoro che l’avvocato saprà effettivamente svolgere.

**Nel codice emergono debolezze concrete.**

1. **Il controllo finale non garantisce assenza di residui.** Le forme minuscole dei dati conosciuti diventano semplici note; anche nuove parole dubbie producono note, non blocchi ([motore:1794](anonimizza/scripts/anonimizza_motore.py:1794)). Il misuratore cerca soltanto forma annotata, maiuscola e iniziali maiuscole ([valutazione.py:79](tests/valutazione.py:79)): può quindi non penalizzare lo stesso residuo. Distinguere le occorrenze mediante contesto, invece di escludere globalmente il minuscolo.

2. **Il blocco non è atomico.** `_ANON` viene scritto prima dei controlli e cancellato soltanto nel ramo degli errori rilevati ([motore:1914](anonimizza/scripts/anonimizza_motore.py:1914)). Un’interruzione può lasciare un file non verificato. Inoltre `anonimizza` termina dalla CLI con codice zero anche quando si ferma ([motore:2489](anonimizza/scripts/anonimizza_motore.py:2489)). Occorrono area privata di lavorazione, pubblicazione atomica dopo verifica e codici d’errore coerenti.

3. **DOCX non testuale fuori controllo.** Immagini e incorporati vengono mantenuti e solo segnalati ([motore:1970](anonimizza/scripts/anonimizza_motore.py:1970)); il misuratore legge XML e relazioni, non quei contenuti. Una fotografia firmata o un allegato possono sopravvivere al “100%”. Bloccare l’esportazione finché tali componenti non sono rimossi o verificati esplicitamente.

4. **Perdita del contesto e possibili attribuzioni sbagliate.** Per ogni parola viene conservato un solo contesto breve ([motore:1290](anonimizza/scripts/anonimizza_motore.py:1290)); nomi/cognomi condivisi sono assegnati alla prima persona ([motore:1495](anonimizza/scripts/anonimizza_motore.py:1495)). Questo può nascondere correttamente il nome ma attribuire una dichiarazione alla parte sbagliata. Classificare occorrenze e risolvere separatamente l’identità.

5. **Rilettura con esclusioni troppo ampie.** Il filtro esclude tutti i nomi di scuola e societari predefiniti, senza conoscere quelli effettivamente assegnati: una vera “Alfa” residua può essere scartata. Scarta inoltre segnalazioni contenenti un segnaposto anche quando includono altro testo identificante ([motore:2153](anonimizza/scripts/anonimizza_motore.py:2153)). I blocchi non hanno sovrapposizione e un singolo paragrafo può superare arbitrariamente 2500 caratteri. Usare tabella effettiva, posizioni, limite rigido e contesto sovrapposto.

6. **Valutazioni ancora permissive.** `livello_d.py` esclude dalla misura i fallimenti dopo pseudonimizzazione e dopo rilettura ([riga 71](tests/livello_d.py:71), riga 113). `combinazioni.py` corregge questo, ma considera accordo una semplice inclusione di stringhe ([riga 92](tests/combinazioni.py:92)): concordare su “Roma” e “via Roma” non significa concordare sulla stessa occorrenza. Nel confronto dei rilettori basta analogamente una sottostringa per contare un residuo trovato ([confronto_ricontrollo.py:102](tests/confronto_ricontrollo.py:102)). Misurare la copertura effettiva dopo sostituzione.

7. **“Locale” e “riservato” sono garanzie incomplete.** Il controllo verifica l’hostname iniziale; la chiamata usa `urlopen` senza una politica esplicita contro proxy/reindirizzamenti ([motore:2060](anonimizza/scripts/anonimizza_motore.py:2060)). Un servizio locale potrebbe inoltre inoltrare richieste. I nomi originali dei file vengono stampati anche nel percorso riservato, per esempio durante la classificazione ([motore:2293](anonimizza/scripts/anonimizza_motore.py:2293)). Possono già contenere nomi e oggetto della pratica.

L’architettura regole–classificatore–rilettura è ragionevole, ma condivide punti ciechi: ciò che le regole non propongono non raggiunge il classificatore; la rilettura non vede necessariamente tutti i componenti. JSON valido garantisce struttura, non giudizio corretto. La conclusione “LLM sull’originale no” resta un’ipotesi da confrontare, non una proprietà dimostrata.

Gli pseudonimi scolastici favoriscono collisioni con esempi astratti: il ripristino sostituisce e avvisa dopo. Preferire identificatori distintivi legati alla pratica, verificando comunque le associazioni. `[dato riservato]` è **già numerato dal motore**, quindi non distrugge necessariamente la reversibilità; impoverisce però il significato. Segnaposto tipizzati conservano più utilità. Date, importi, uffici e vicende rare possono identificare insieme: conservare tutti i “negativi” non equivale sempre a proteggere meglio.

Per Claude/Codex la barriera è comportamentale; per Bionic, Unsloth e Hermes bisogna verificare anche strumenti, registri e configurazione del modello. Docling deve restare locale lungo tutta la conversione. Nessuna di queste proprietà è provata dal solo richiamo.

**Priorità dei prossimi test, per valore/costo:**

1. **Guasti e contenitori, senza LLM:** interruzione tra scrittura e controllo, output preesistente, immagini, allegati, metadati e nomi-file identificanti. Misurare file effettivamente esportabili e divulgazioni nei log. Decide se l’esportazione è tecnicamente affidabile.
2. **Trasformazioni controllate, senza LLM:** minuscole, omonimi, codice con checksum errato, URL con query, prefissi XML diversi, tabelle spezzate. Misuratore indipendente con posizioni annotate. Decide quali “100%” sopravvivono a variazioni equivalenti.
3. **100 brani bilanciati, anche senza residui:** confini dei blocchi, paragrafi lunghi, lingue miste e istruzioni ostili. Circa 6 minuti Qwen, 35 ds4, 40 secondi Rizzo, escluso caricamento. Misurare residui realmente eliminati e danni; scegliere originali/pseudonimizzati e combinazione.
4. **20 documenti con struttura realistica e PDF→Docling effettivo**, tutto locale: circa 13 minuti di classificazione Qwen, più OCR/rilettura. Misurare prestazioni per lunghezza, layout e qualità OCR; decidere formati supportabili.
5. **Tre avvocati, sei casi ciascuno**, confronto con revisione manuale: minuti, segnalazioni vagliate, residui mancati e attribuzioni errate dopo ripristino. Aggiungere reidentificazione contro un archivio ausiliario locale. Decide se la revisione umana è una protezione concreta.

Prima della pubblicazione stabile servono queste correzioni, una verifica finale congelata, il giro completo di ripristino e la prova con avvocati. Pubblicabile prima soltanto come **prototipo sperimentale**, eliminando formule come “controlla che non resti nulla” e chiarendo che l’esito positivo non autorizza da solo l’invio al cloud.

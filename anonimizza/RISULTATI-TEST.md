# Skill «anonimizza» — riepilogo dei test e dei risultati

Data: 3 dicembre 2026. Branch `feat/anonimizza`, non pubblicata su `main`.
Tutti i documenti di prova sono inventati: nessuna persona, società o pratica reale.
Tutti i modelli girano in locale sul Mac (32 GB di RAM); nessun testo è stato inviato a servizi in cloud.

Dettagli tecnici e comandi per ripetere le prove: `TEST-REPORT.md`.

---

## 1. Come leggere i numeri

- **Dati protetti (richiamo per entità).** Quota di persone, società e dati che non compaiono più in chiaro nel file prodotto. Una persona conta come protetta solo se **tutte** le sue menzioni sono state sostituite.
- **Diretti / indiretti.**
  - *Diretti:* nomi, codici fiscali, IBAN, email, telefoni, indirizzi…
  - *Indiretti:* ruoli, date di nascita, luoghi, dati sanitari, che non identificano da soli ma aiutano a risalire alla persona.
- **Elementi da lasciare in chiaro.** Tribunali, articoli di legge e numeri di Cassazione che **non** devono sparire. Se ne restano meno del totale, il programma ha coperto per errore qualcosa che serviva.
- **Prova «oracolo».** Al programma si danno i dati giusti, come se l'avvocato li avesse indicati tutti senza errori. Misura il tetto massimo del programma.
- **Prova con il modello vero (livello D).** È il modello locale a classificare le parole dubbie. Misura l'uso reale.

---

## 2. Documenti di prova usati

| Gruppo | Chi li ha scritti | Tipi di atto | Documenti | Uso |
|---|---|---|---|---|
| Sviluppo | Claude, conoscendo il programma | 19 (citazione, ricorso lavoro, locazione, verbale, perizia, PEC, sentenza, procura, decreto ingiuntivo, comparsa, querela, precetto, assemblea condominiale, contratto di lavoro, email, scansione OCR, CTU, separazione con minori…) | 190 (10 esemplari per tipo) | messa a punto |
| Verifica 1 | in parte un agente che non vedeva il programma | 10 | 10 | verifica, poi usato anche per correzioni |
| Verifica 2 | Codex GPT-6 Astra, senza accesso al programma | 8 (appello civile, ricorso TAR, testamento olografo, denuncia di sinistro, licenziamento disciplinare, accesso agli atti, ricevuta di deposito telematico, elenco creditori in sovraindebitamento) | 8 | verifica indipendente |
| Sviluppo 2 | Claude (stessi 19 tipi, nuovi esemplari) | 19 | 38 | scelta della combinazione dei rilettori |
| Verifica 3 | Codex GPT-6 Astra, senza accesso al programma | 8 nuovi (opposizione a ingiunzione, compravendita notarile, esposto all'ordine, relazione dei servizi sociali, comodato di attrezzature, referto di pronto soccorso, inventario ereditario, deposito di opere) | 40 (5 esemplari per tipo) | misura finale, una sola volta, con regole fissate prima |
| Verifica 4 | Codex GPT-6 Astra, senza accesso al programma né agli altri gruppi | 8 nuovi (memoria istruttoria, assemblea societaria, affitto di ramo d'azienda, nomina di arbitro, riabilitazione penale, dichiarazione del terzo pignorato, assenso al viaggio del minore, accordo di riservatezza) | 40 | misura delle correzioni, una sola volta, con regole fissate prima |
| Red team alla cieca | agente che non vedeva il programma | 30 casi difficili | — | ricerca di falle |
| ai4privacy | raccolta pubblica | frasi brevi, non atti | 1000 frasi italiane | prova esterna |

Ogni documento esiste in tre formati: **Word (.docx)**, **Markdown semplice (.md)** e **Markdown con le pagine in stile Docling (.pagine.md)**.

---

## 3. Prova «oracolo» — il tetto del programma

### Gruppo di sviluppo (190 documenti)

| Versione | Formato | Dati protetti | Diretti | Indiretti | Da lasciare in chiaro conservati |
|---|---|---|---|---|---|
| v1.9 originale | Word | 83,1% | 129/152 | 9/14 | 40/40 |
| v1.9 originale | Markdown | non gestito | — | — | — |
| Versione attuale | Word | **100%** | 3720/3720 | 750/750 | 1020/1020 |
| Versione attuale | .pagine.md | **100%** | 3530/3530 | 750/750 | 1020/1020 |
| Versione attuale | .md | **100%** | 3530/3530 | 750/750 | 1020/1020 |

Cosa sfuggiva alla v1.9: indirizzi web e profili social, conti correnti, comuni, documenti d'identità, date di nascita, CAP, alcune persone.

### Gruppo di verifica 1 (10 documenti)

| Momento | Risultato |
|---|---|
| Prima misura | 86% (un documento bloccato e 5 dati rimasti in chiaro) |
| Dopo le correzioni | 100% in tutti i formati (da allora non conta più come prova indipendente) |

### Gruppo di verifica 2 — Codex (8 documenti)

| Formato | Prima misura | Dopo la correzione |
|---|---|---|
| Word | 99,5% (174/175 diretti, 23/23 indiretti) | 99,5% |
| .pagine.md | 0% — tutti gli 8 file bloccati | **99,5%** |
| .md | 0% — tutti gli 8 file bloccati | **99,5%** |

Causa del blocco: la regola «nata a [luogo]» scattava dentro «conseg**nata a** Mevia». Il controllo finale scambiava lo pseudonimo «Mevia» per un comune rimasto in chiaro e, per prudenza, eliminava il file. Corretta e coperta da un test.

---

## 4. Prova con il modello locale vero

### Gruppo di sviluppo (19 tipi di atto, Word)

| Modello | Documenti completati | Dati protetti | Da lasciare in chiaro conservati | Tempo per documento |
|---|---|---|---|---|
| Qwen3.6-35B-A3B (versione precedente del programma) | 19/19 | 97,3% | 101/102 | 20–68 s |
| ds4 Qwen3.8-Flash-Next Q2 (versione precedente del programma) | 19/19 | 97,1% | 101/102 | 89–402 s |
| Qwen3.6-35B-A3B (dopo la regola sui numeri di pratica) | 19/19 | **99,3%** | 101/102 | 20–68 s |

Dati rimasti con Qwen nell'ultima prova: «Responsabile del reparto fonderia», «Padova» (cognome che è anche una città), «M. Gentile».

Sul gruppo di verifica 1 Qwen ha ottenuto il 96,2%, con una versione precedente alle correzioni.

### Gruppo di verifica 2 — Codex (Word; 7 documenti prodotti su 8)

La lettera di licenziamento disciplinare è stata **bloccata** dal programma al primo passaggio: nessun file prodotto, quindi esclusa dalla media. Contandola come zero, il primo risultato scenderebbe intorno al 66%.

| Rilettura dopo Qwen | Dati protetti | Diretti | Indiretti | Da lasciare in chiaro conservati | Segnalazioni |
|---|---|---|---|---|---|
| nessuna | 75,9% | 122/153 | 10/21 | 30/30 | 0 |
| solo Rizzo | 85,1% | 136/153 | 12/21 | 28/30 | 23 |
| solo Qwen | 82,2% | 130/153 | 13/21 | 28/30 | 17 |
| solo ds4 | 83,9% | 130/153 | 16/21 | **30/30** | 19 |
| Qwen + Rizzo | 87,9% | 140/153 | 13/21 | 26/30 | 37 |
| ds4 + Rizzo | 89,7% | 139/153 | 17/21 | 28/30 | 40 |
| Qwen + ds4 | 86,2% | 133/153 | 17/21 | 28/30 | 31 |
| Qwen + ds4 + Rizzo | **90,2%** | 140/153 | 17/21 | 26/30 | 50 |

Perché qui i risultati sono molto più bassi che nella prova oracolo (99,5%): restano in chiaro i dati che l'avvocato indicherebbe a mano. Per esempio:
- numeri di protocollo e di pratica insoliti;
- dati catastali («foglio 55, mappale 206»);
- coordinate geografiche e indirizzi web;
- diagnosi descritte a parole;
- mestieri rari.

**Il campione è piccolo:** con 7 documenti ogni dato sposta il risultato di circa mezzo punto.

---

## 5. Secondo passaggio — rilettura del testo già pseudonimizzato

Il modello rilegge a pezzi di circa 2500 caratteri il file già pseudonimizzato e segnala ciò che è sfuggito. Le segnalazioni vengono filtrate (si tengono solo i testi presenti davvero nel pezzo, si scartano gli pseudonimi come «Tizio» o «Gamma S.p.A.»).

### Confronto sugli stessi 50 pezzi con 87 dati lasciati apposta in chiaro

| Rilettore | Dati ritrovati | Segnalazioni non attese | Secondi per pezzo |
|---|---|---|---|
| Qwen3.6-35B-A3B | 72/87 (83%) | 30 | 3,8 |
| ds4 Qwen3.8-Flash-Next Q2 | **83/87 (95%)** | 38 | 20,7 |
| rizzo-pii-0.3B | 77/87 (89%) | 90 | **0,4** |

Prova a scalare: su 3 pezzi Qwen 5/8 e ds4 7/8; su 10 pezzi Qwen 15/19 e ds4 17/19; su 50 pezzi i valori in tabella.

Osservazioni:
- **ds4** trova sempre il ruolo «Responsabile del reparto fonderia» (4 volte su 4; Qwen e Rizzo mai), i nomi in MAIUSCOLO e i cognomi isolati.
- **Rizzo** è velocissimo, ma segnala anche molte città (spesso sedi di tribunali) e organizzazioni (sindacati, enti).
- Non tutte le «segnalazioni non attese» sono errori: tra queste ci sono luoghi minori («frazione Roncadelle», «Condominio Le Magnolie») e dati sensibili (iscrizione al sindacato, religione) che un avvocato vorrebbe comunque vedere.

---

## 6. Come combinare i rilettori — scelta su 38 nuovi documenti di sviluppo

Ogni rilettore ha girato una sola volta; le sue segnalazioni sono state salvate e combinate in modi diversi senza
rifar girare i modelli.

| Rilettura dopo Qwen | Dati protetti | Da lasciare in chiaro conservati | Segnalazioni per documento |
|---|---|---|---|
| nessuna | 99,4% | 204/204 | 0 |
| tutte le segnalazioni sommate | 100% | 195–198/204 | 3–4 |
| **Rizzo + ds4, regola per tipo di dato** | **100%** | **204/204** | 1,2 |
| Rizzo + Qwen, regola per tipo di dato | 99,8% | 203/204 | 1,0 |
| solo ds4 | 100% | 204/204 | 1,1 |

**Regola per tipo di dato:**
- Rizzo, sul file originale, conta da solo per nomi e codici, e solo se sono ancora in chiaro;
- per città ed enti serve la conferma di un modello;
- le sedi degli uffici («Tribunale di…») non si coprono mai.

Sommare tutto copre per errore tribunali e citazioni: scartato.

Difetto corretto in questa fase: segnalazioni che mescolano pseudonimo e testo vero («Caia fermo») facevano
bloccare fino a 4 documenti su 38. Ora vengono ignorate con un avviso.

---

## 7. Terzo gruppo di verifica — la misura finale (40 documenti)

Prima di misurare ho scritto e salvato su GitHub `PREREGISTRAZIONE-verifica3.md`: quali combinazioni misurare,
come, e quali soglie raggiungere. Il programma non è stato toccato fino alla fine della misura.

**Prova oracolo:** 100% dei dati protetti, nessun documento bloccato; 148/160 elementi da lasciare in chiaro.

**Prova con i modelli locali:**

| Rilettura dopo Qwen | Documenti prodotti | Dati protetti nei documenti prodotti | Contando il bloccato come fallito | Diretti | Indiretti | Da lasciare in chiaro conservati |
|---|---|---|---|---|---|---|
| nessuna | 39/40 | 93,8% | 91,3% | 900/945 | 31/75 | 144/156 |
| Rizzo + Qwen (riserva) | 39/40 | 96,5% | 93,9% | 917/945 | 41/75 | 138/156 |
| **Rizzo + ds4 (principale)** | 39/40 | **97,1%** | **94,5%** | 914/945 | **50/75** | 144/156 |

**Soglie fissate prima (combinazione principale):**

| Soglia | Risultato | Esito |
|---|---|---|
| Documenti prodotti ≥ 38/40 | 39/40 | ✅ |
| Dati protetti nei documenti prodotti ≥ 95% | 97,1% | ✅ |
| Da lasciare in chiaro conservati ≥ 98% | 92,3% | ❌ |

**La soglia sugli elementi da lasciare in chiaro non è raggiunta: lo dichiaro così com'è.**

Per tipo di atto (principale): comodato e deposito di opere 100%, compravendita 99%, esposto, opposizione e
relazione dei servizi 96%, pronto soccorso 92%, **inventario ereditario 79%** (più un esemplare bloccato).

Cosa resta in chiaro: soprattutto ruoli e descrizioni (17), poi email (5), numeri di ruolo (4), date di nascita (2),
un telefono.

**Perché, scoperto dopo la misura:**
1. Le 12 coperture sbagliate sono tutte **date scritte con i punti** («08.11.2027»), scambiate per numeri di
   telefono che iniziano con 08. Succede già al primo passaggio, anche con i dati perfetti.
2. Il documento bloccato: dopo la sostituzione il testo «Persona A Mevia» veniva letto come «a Me, via…», cioè
   un comune seguito da un indirizzo, e il controllo finale eliminava il file per prudenza.

Entrambi i difetti sono corretti e coperti da test. **I numeri qui sopra restano quelli misurati:** le correzioni
andranno verificate su un quarto gruppo di documenti nuovo.

---

## 8. Quarto gruppo di verifica — misura delle correzioni (40 documenti)

Regole fissate prima in `PREREGISTRAZIONE-verifica4.md`. Il programma include le correzioni nate dal gruppo 3 e
dal red team di Astra.

**Prova oracolo:** 99,9% dei dati protetti, 270/270 elementi da lasciare in chiaro, nessun documento bloccato.

| Rilettura dopo Qwen | Documenti prodotti | Dati protetti | Diretti | Indiretti | Da lasciare in chiaro | Segnalazioni per documento |
|---|---|---|---|---|---|---|
| nessuna | 40/40 | 78,9% | 773/895 | 40/135 | 270/270 | 0 |
| Rizzo + Qwen (riserva) | 40/40 | 93,4% | 866/895 | 96/135 | 254/270 | 5,4 |
| **Rizzo + ds4 (principale)** | 40/40 | **96,0%** | 879/895 | **110/135** | **266/270** | 6,3 |

| Soglia | Risultato | Esito |
|---|---|---|
| Documenti prodotti ≥ 38/40 | 40/40 | ✅ |
| Dati protetti ≥ 95% | 96,0% | ✅ |
| Da lasciare in chiaro conservati ≥ 98% | 98,5% | ✅ |

**Tutte le soglie sono raggiunte con la combinazione principale.** Senza ds4 (riserva) no.

Da notare:
- senza rilettura questo gruppo è molto più difficile del terzo (78,9%): pieno di codici e identificativi insoliti;
- la rilettura lo recupera quasi tutto, ma con 6,3 segnalazioni per documento, applicate in automatico;
- tipi di atto più deboli: nomina di arbitro (89%), riabilitazione penale (90%), memoria istruttoria (93%);
- restano scoperti soprattutto codici insoliti, numeri di ruolo e descrizioni.

---

## 9. Red team alla cieca

| Casi | Superati | Aperto |
|---|---|---|
| 28 di pseudonimizzazione + 2 di ripristino | 29/30 | «v. Roma 7»: «v.» vale anche «vedi» («v. Cass.»), lasciato aperto per non coprire le citazioni |

Problemi trovati e corretti in questa fase:
- nomi composti e nomi utente;
- caratteri a larghezza doppia ed entità HTML;
- varianti degli apostrofi;
- nomi senza accenti;
- link wa.me e GitHub;
- «Reg. UE 2016/679» scambiato per un indirizzo.

---

## 10. Prova esterna — ai4privacy (1000 frasi italiane)

Le persone sono date al programma come farebbe un classificatore perfetto.

| Tipo di dato | Tolti |
|---|---|
| Nomi | 99,7% |
| Cognomi | 100% |
| Email | 97,9% |
| Carte d'identità e passaporti | 100% |
| Telefoni | 87,0% |
| Codici fiscali e partite IVA | 81,8% |
| **Totale** | **68,3%** |

Restano per scelta date, orari e città citate senza contesto: in un atto servono, e il programma le sostituisce solo con un contesto («nato a…», «residente in…»). Le carte di pagamento della raccolta sono numeri casuali che non superano il controllo matematico e restano in chiaro. Sono frasi brevi e generiche, non atti.

---

## 11. Conclusioni provvisorie

1. **Sui documenti di sviluppo il programma è molto affidabile:** 100% con dati completi, 99,3% con Qwen locale.
2. **Su atti nuovi, scritti da un altro autore, il riconoscimento automatico scende:**
   - 75,9% sui 7 documenti del gruppo 2 (campione piccolo, ora solo esplorativo);
   - 93,8% sui 39 documenti prodotti del gruppo 3, senza rilettura.

   Restano soprattutto codici e descrizioni insolite, ruoli, email in forme strane.
3. **La rilettura aiuta, se le segnalazioni vengono filtrate per tipo di dato:**
   - sul gruppo 3 la combinazione principale (Rizzo + ds4) porta i dati protetti dal 93,8% al 97,1%;
   - i dati indiretti protetti passano da 31 a 50 su 75;
   - non aggiunge coperture sbagliate.

   Sommare tutte le segnalazioni, invece, copre per errore tribunali e citazioni.
4. **Combinazione scelta:**

   | Ruolo | Modello |
   |---|---|
   | Classificazione | Qwen 35B A3B, veloce |
   | Rilettura | ds4: il più preciso e l'unico che non aggiunge coperture sbagliate; lento su questo Mac, da rimisurare sul Mac Studio |
   | Controllo di nomi e codici | Rizzo, sul file originale |
   | Riserva senza ds4 | Rizzo + Qwen (96,5%, ma più coperture sbagliate) |

5. **Sul gruppo 3 una soglia non era raggiunta** (coperture sbagliate per date con i punti). Corrette le cause, **sul gruppo 4, nuovo, la combinazione principale supera tutte le soglie** (96,0% protetti, 98,5% conservati, 40/40 prodotti). Senza ds4 le soglie non si raggiungono.
6. **La revisione dell'avvocato resta indispensabile.** Prima di pubblicare servono ancora:
   - una prova su documenti reali (PDF convertiti con Docling);
   - una decisione sugli omonimi (oggi il cognome da solo va alla prima persona).

## 12. Installazioni fatte (con consenso)

| Cosa | Dove | Come toglierlo |
|---|---|---|
| Ambiente Python 3.13 con onnxruntime, tokenizers, numpy | `~/.cache/anonimizza/rizzo-venv` | cancellare la cartella |
| Modello rizzo-pii-0.3B (licenza MIT, 1,2 GB) | `~/.cache/anonimizza/rizzo-pii` | cancellare la cartella |

Rizzo **non fa parte della skill**: richiede librerie esterne e non funziona in LM Studio Bionic.

## 13. Ancora da fare

- Documenti reali (PDF convertiti con Docling) e prova con avvocati.
- Nome dei file prodotti ricavato dall'hash del contenuto dell'originale.
- Omonimi: a chi va il cognome da solo quando due persone lo condividono.
- Scheda di revisione con le segnalazioni della rilettura da confermare.
- Giro completo con ripristino dei nomi (livello E) e tentativo di reidentificazione (livello F).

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

## 6. Red team alla cieca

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

## 7. Prova esterna — ai4privacy (1000 frasi italiane)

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

## 8. Conclusioni provvisorie

1. **Sui documenti di sviluppo il programma è molto affidabile:** 100% con dati completi, 99,3% con Qwen locale.
2. **Su atti nuovi, scritti da un altro autore, il riconoscimento automatico scende** (75,9% con Qwen). La differenza sta quasi tutta nei codici e nelle descrizioni insolite, che solo l'avvocato o una rilettura possono indicare.
3. **La rilettura aiuta:**
   - da sola fino a +9 punti (Rizzo);
   - combinando rilettori fino a +14 punti (90,2%);
   - più rilettori aumentano però le coperture sbagliate di citazioni e tribunali, quindi le segnalazioni vanno confermate dall'avvocato, non applicate in automatico.
4. **Combinazione più promettente:**

   | Ruolo | Modello |
   |---|---|
   | Classificazione | Qwen 35B A3B, veloce |
   | Rilettura | ds4, il più preciso e l'unico senza coperture sbagliate |
   | Controllo rapido facoltativo | Rizzo |

5. **La revisione dell'avvocato resta indispensabile.** Nessuna combinazione supera il 90% su atti nuovi.

## 9. Installazioni fatte (con consenso)

| Cosa | Dove | Come toglierlo |
|---|---|---|
| Ambiente Python 3.13 con onnxruntime, tokenizers, numpy | `~/.cache/anonimizza/rizzo-venv` | cancellare la cartella |
| Modello rizzo-pii-0.3B (licenza MIT, 1,2 GB) | `~/.cache/anonimizza/rizzo-pii` | cancellare la cartella |

Rizzo **non fa parte della skill**: richiede librerie esterne e non funziona in LM Studio Bionic.

## 10. Ancora da fare

- Gruppo Codex con più esemplari (5 per tipo = 40 documenti) per numeri più stabili.
- Scheda di revisione con le segnalazioni della rilettura da confermare.
- Giro completo con ripristino dei nomi (livello E) e tentativo di reidentificazione (livello F).

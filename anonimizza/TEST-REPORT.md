# Test della skill anonimizza — misure sul corpus sintetico

Data: 2 dicembre 2026. Branch `feat/anonimizza`, non pubblicato su main.

## Come si riproducono

```bash
python3 -B -m unittest discover -s anonimizza/tests -v          # livelli A, B, C (offline)
python3 -B anonimizza/tests/misura.py --semi 1-190 --residui     # tabella qui sotto (190 documenti)
ANONIMIZZA_LLM_URL=http://127.0.0.1:PORTA/v1 python3 -B anonimizza/tests/livello_d.py --semi 1-19 --documenti 19 [--timeout 1800]
python3 -B anonimizza/tests/test_red_team.py --riepilogo        # casi del red team alla cieca
python3 -B anonimizza/tests/ai4privacy.py scarica|misura CARTELLA # prova esterna, dati fuori dal repository
python3 -B anonimizza/tests/misura.py --motore VECCHIO_MOTORE.py # confronto con un'altra versione
```

Il corpus è inventato: nessuna persona, società o pratica reale. Lo crea `tests/corpus/genera_corpus.py`
con semi fissi, sempre identico byte per byte. Comprende 19 modelli di atto di sviluppo (190 documenti con dieci identità
diverse ciascuno: citazione, ricorso, locazione, verbale, perizia, PEC, sentenza, procura, decreto ingiuntivo, comparsa,
querela, precetto, assemblea condominiale, contratto di lavoro, email, scansione OCR sporca, CTU, separazione…),
ciascuno in tre formati:

- `.docx` costruito a mano, con nomi spezzati su più frammenti, revisioni, commenti, note, intestazioni e metadati;
- `.md` semplice;
- `.pagine.md` nello stile della skill Docling.

Altri 10 modelli, scritti in parte da un agente che non vedeva il motore, formano l'**insieme di verifica**: non si usano per mettere a punto il motore e si misurano solo alla fine.

## Cosa si misura

- **Richiamo per entità (livello B):** al motore si danno i DATI giusti, come se il modello avesse classificato tutto senza errori. Una persona conta come protetta solo se **nessuna** delle sue menzioni resta nel file. La ricerca dei residui avviene in tutte le parti del `.docx` e in forma normalizzata: maiuscole, accenti, lettere cirilliche sosia, spazi invisibili, «Ros-\nsi».
- **Negativi conservati:** tribunali, articoli di legge e numeri di Cassazione che **non** devono sparire.
- **Copertura dell'analisi (livello C):** quota di entità che l'analisi propone da sola (segnaposto automatici, candidati, parole da classificare), prima di qualsiasi modello. Quello che l'analisi non propone, il modello non lo vede.

## Risultati — insieme di sviluppo

| Motore | Formato | Richiamo per entità | Diretti | Indiretti | Negativi | Copertura analisi |
|---|---|---|---|---|---|---|
| v1.9 originale | docx | 83,1% | 129/152 | 9/14 | 40/40 | 76,7% |
| v1.9 originale | .md / .pagine.md | non gestiti | — | — | — | — |
| 2.0-dev, 9 documenti | docx | 100% | 152/152 | 14/14 | 40/40 | 96,6% |
| 2.0-dev, 190 documenti | docx | **100%** | 3720/3720 | 750/750 | 1020/1020 | 94,0% |
| 2.0-dev, 190 documenti | .pagine.md | **100%** | 3530/3530 | 750/750 | 1020/1020 | 92,5% |
| 2.0-dev, 190 documenti | .md | **100%** | 3530/3530 | 750/750 | 1020/1020 | 92,5% |

Cosa sfuggiva alla v1.9 nel docx: URL e profili (0/11), conti correnti (0/3), comuni (1/5), documenti d'identità (3/6), date di nascita, CAP e alcune persone.

I correttivi che hanno chiuso le ultime lacune emerse dal corpus sono quattro:

- **campi dei moduli con etichetta** («Luogo di nascita: Brescia», anche quando etichetta e valore stanno in due celle di tabella Word);
- **varianti da OCR** dei nomi classificati («Gall0», «Orlandl»), sostituite con avviso;
- **nomi in MAIUSCOLO dopo un'etichetta** («Dipendente: FERRARA LAURA»);
- **misuratore che distingue le maiuscole**: «il gallo» minuscolo non è un residuo di «Gallo».

`tests/test_soglie.py` blocca questi valori: una modifica che li abbassa fa fallire i test.

## Livello D — modello locale vero (19 tipi di atto, docx)

| Modello | Completati | Richiamo per entità | Diretti | Negativi | Tempo per documento |
|---|---|---|---|---|---|
| Qwen3.6-35B-A3B UD-Q3_K_XL (llama-server) | 19/19 | 97,3% | 370/372 | 101/102 | 20–68 s |
| ds4 Qwen3.8-Flash-Next Q2 (SSD streaming), attesa 30 min | 19/19 | 97,1% | 369/372 | 101/102 | 89–402 s |

Prove eseguite prima delle ultime correzioni del motore: 8 dei 12 residui di Qwen erano numeri di pratica interni
(«2024/0062-MO»), ora riconosciuti da una regola fissa. Gli altri: «G. Ferrara», «Padova» (cognome che è anche città),
«Rodari», «Responsabile del reparto fonderia». Il modello consigliato resta Qwen 35B A3B; ds4 solo come secondo parere.

## Secondo passaggio — rilettura del testo pseudonimizzato (50 pezzi con residui noti)

`tests/confronto_ricontrollo.py`: 50 pezzi da 2500 caratteri in cui restano apposta una persona e i dati che
l'avvocato avrebbe aggiunto a mano (87 residui).

| Modello | Residui trovati | Segnalazioni non attese | Secondi per pezzo |
|---|---|---|---|
| Qwen3.6-35B-A3B | 72/87 (83%) | 30 | 3,8 |
| ds4 Qwen3.8-Flash-Next Q2 | **83/87 (95%)** | 38 | 20,7 |

ds4 trova in più soprattutto il ruolo «Responsabile del reparto fonderia» (4/4 contro 0/4), nomi in MAIUSCOLO e
cognomi isolati. Molte «segnalazioni non attese» non sono errori: luoghi minori («frazione Roncadelle», «Condominio Le
Magnolie»), dati particolari (sindacato, religione) e resti di denominazioni («Alfa casanova srl») che il corpus non
conta come entità ma che un avvocato vorrebbe vedere.

## Secondo insieme di verifica (Codex GPT-6 Astra, 8 tipi di atto, 1 esemplare ciascuno)

Misurato una volta prima di ogni correzione. Oracolo (DATI completi): docx 99,5%; md e pagine.md 0%, perché tutti
gli 8 file sono stati bloccati: la regola «nata a» scattava dentro «conseg**nata a** Mevia» e il controllo
finale scambiava lo pseudonimo per un comune. Corretto (confine di parola): 99,5% in tutti i formati.

Livello D (docx), classificazione Qwen3.6-35B-A3B; 1 documento su 8 bloccato al primo passaggio (nessun file,
escluso dalla media); rilettura come secondo passaggio, segnalazioni applicate come `[dato riservato]`:

| Rilettura | Riconoscimento | Diretti | Indiretti | Negativi conservati | Segnalazioni |
|---|---|---|---|---|---|
| nessuna | 75,9% | 122/153 | 10/21 | 30/30 | 0 |
| rizzo-pii | 85,1% | 136/153 | 12/21 | 28/30 | 23 |
| Qwen | 82,2% | 130/153 | 13/21 | 28/30 | 17 |
| ds4 | 83,9% | 130/153 | 16/21 | 30/30 | 19 |
| Qwen + rizzo-pii | 87,9% | 140/153 | 13/21 | 26/30 | 37 |
| ds4 + rizzo-pii | 89,7% | 139/153 | 17/21 | 28/30 | 40 |
| Qwen + ds4 | 86,2% | 133/153 | 17/21 | 28/30 | 31 |
| Qwen + ds4 + rizzo-pii | 90,2% | 140/153 | 17/21 | 26/30 | 50 |

Il distacco dall'oracolo viene dai dati che l'avvocato indica a mano (codici di pratica e di protocollo insoliti,
dati catastali, URL, coordinate, dati sanitari descritti a parole). rizzo-pii (0,4 s per pezzo) va in un ambiente
Python separato e non fa parte della skill (`tests/rizzo_pii.py`). Campione piccolo: 7 documenti misurati.

## Combinazioni dei rilettori — scelta su 38 nuovi documenti di sviluppo (semi 191–228)

Rilevazioni salvate una volta (`livello_d.py --cartella`, `rizzo_pii.py salva`) e regole confrontate offline con
`tests/combinazioni.py`. Classificazione Qwen3.6-35B-A3B; documenti bloccati contati come «non protetti».

| Configurazione | Protetti | Negativi | Segnalazioni/doc |
|---|---|---|---|
| nessuna rilettura | 99,4% (741/744 diretti, 147/149 indiretti) | 204/204 | 0 |
| unioni di tutte le segnalazioni | 100% | 195–198/204 | 3–4 |
| `rizzo_orig + ds4 [categoria] [+sedi]` | **100%** | **204/204** | 1,2 |
| `rizzo_orig + qwen [categoria] [+sedi]` | 99,8% | 203/204 | 1,0 |
| `ds4 [+sedi]` | 100% | 204/204 | 1,1 |

Regola «per categoria»: rizzo sul file originale conta da solo per nomi e codici con punteggio ≥ 0,8 e solo se il
testo è ancora in chiaro nel file pseudonimizzato; città ed enti di rizzo solo se un modello linguistico concorda;
mai coperte le sedi d'ufficio. Corretto in questa fase: le segnalazioni che contengono uno pseudonimo («Caia fermo»)
bloccavano fino a 4 documenti su 38; ora le voci di `altri` assenti dall'originale sono ignorate con una nota.

## Terzo insieme di verifica — misura preregistrata (Codex GPT-6 Astra, 8 tipi × 5 semi = 40 docx)

Procedura, configurazioni e soglie fissate prima in `PREREGISTRAZIONE-verifica3.md` (commit 6deea39); una sola
misura, motore invariato. Gli 8 tipi di atto valgono come 8 famiglie strutturali, non 40 prove indipendenti.

**Oracolo:** 100% (945/945 diretti, 75/75 indiretti) in tutti i formati, nessun file bloccato, negativi 148/160.

**Livello D:**

| Configurazione | Documenti prodotti | Protetti nei prodotti | Complessivo | Diretti | Indiretti | Negativi | Segnalazioni/doc |
|---|---|---|---|---|---|---|---|
| nessuna rilettura | 39/40 | 93,8% | 91,3% | 900/945 | 31/75 | 144/156 | 0 |
| `qwen [+sedi]` | 39/40 | — | 93,3% | 915/945 | 37/75 | 138/156 | 1,3 |
| `ds4 [+sedi]` | 39/40 | — | 94,1% | 914/945 | 46/75 | 144/156 | 1,3 |
| riserva `rizzo_orig + qwen` | 39/40 | 96,5% | 93,9% | 917/945 | 41/75 | 138/156 | 1,6 |
| **principale `rizzo_orig + ds4`** | 39/40 | **97,1%** | **94,5%** | 914/945 | **50/75** | 144/156 | 1,6 |

Il complessivo conta il documento bloccato come «non protetto»; la differenza con la base è significativa in modo
appaiato (McNemar, +33/−0; valore descrittivo).

**Soglie preregistrate (configurazione principale):** documenti prodotti 39/40 ≥ 38 ✅; richiamo sui prodotti
97,1% ≥ 95% ✅; negativi 92,3% < 98% ❌. **Soglia non raggiunta.**

Per famiglia (principale): comodato attrezzature e deposito opere 100%, compravendita notarile 99%, esposto
all'ordine, opposizione a ingiunzione e relazione dei servizi 96%, pronto soccorso 92%, inventario ereditario 79%
(e un esemplare bloccato). Restano scoperti 17 indiretti «altro» (ruoli, descrizioni), 5 email, 4 numeri di ruolo,
2 date di nascita, 1 telefono.

**Cause trovate dopo la misura** (diagnosi, non nuova misura):
1. Tutti i 12 negativi persi sono date «gg.mm.aaaa» coperte come `[telefono]` (prefisso «08» + 6 cifre).
   Accade già al primo passaggio e anche con l'oracolo.
2. Il documento bloccato: dopo la sostituzione, «Persona A Mevia» veniva letto come «a Me» + «via…» (regola
   comune seguito da indirizzo) e il controllo finale eliminava il file.

Entrambe corrette nel commit 7451c28, con test. **Le correzioni non cambiano i numeri qui sopra**: andranno misurate
su un quarto insieme nuovo.

## Quarto insieme di verifica — misura preregistrata (Codex GPT-6 Astra, 8 tipi × 5 semi = 40 docx)

Procedura, configurazioni e soglie in `PREREGISTRAZIONE-verifica4.md` (commit c0969ec); una sola misura. Motore con
le correzioni nate da verifica3 e dal red team di Astra (date non telefoni, comune+via, scrittura dopo i controlli,
niente proxy, rilettura sovrapposta con TABELLA, immagini tolte, minuscolo dal contesto).

**Oracolo:** 99,9% (895/895 diretti, 134/135 indiretti), negativi 270/270, nessun file bloccato.

**Livello D:**

| Configurazione | Prodotti | Protetti | Diretti | Indiretti | Negativi | Segnalazioni/doc | Non attese |
|---|---|---|---|---|---|---|---|
| nessuna rilettura | 40/40 | 78,9% | 773/895 | 40/135 | 270/270 | 0 | 0 |
| `qwen [+sedi]` | 40/40 | 90,0% | 846/895 | 81/135 | 254/270 | 3,5 | 28 |
| `ds4 [+sedi]` | 40/40 | 94,6% | 871/895 | 103/135 | 266/270 | 4,5 | 8 |
| riserva `rizzo_orig + qwen` | 40/40 | 93,4% | 866/895 | 96/135 | 254/270 | 5,4 | 28 |
| **principale `rizzo_orig + ds4`** | 40/40 | **96,0%** | 879/895 | **110/135** | **266/270** | 6,3 | 8 |

**Soglie preregistrate (principale):** prodotti 40/40 ≥ 38 ✅; richiamo 96,0% ≥ 95% ✅; negativi 98,5% ≥ 98% ✅.
**Tutte raggiunte.** La riserva senza ds4 non le raggiunge (negativi 94,1%, richiamo 93,4%).

Senza rilettura il richiamo è molto più basso che su verifica3 (78,9% contro 93,8%): restano soprattutto codici e
identificativi insoliti («altro» diretto: 115 entità). Per famiglia (principale): assemblea societaria e
dichiarazione del terzo 100%, affitto di ramo d'azienda e assenso al viaggio del minore 99%, accordo di riservatezza
97%, memoria istruttoria 93%, riabilitazione penale 90%, nomina di arbitro 89%. Restano 16 «altro» diretti,
12 numeri di ruolo, 11 indiretti, 2 comuni. Costo: 6,3 segnalazioni per documento applicate in automatico; la
rilettura ds4 ha richiesto circa 30 minuti per 40 documenti su Mac 32 GB.

## Red team alla cieca

28 casi di pseudonimizzazione e 2 di ripristino, scritti da un agente che non vedeva il motore (`tests/red_team/casi.py`):
tutti superati tranne «v. Roma 7», lasciato aperto perché «v.» vale anche «vedi» («v. Cass.»).

## Prova esterna — ai4privacy (1000 frasi italiane, persone date come da classificatore perfetto)

Nomi 99,7%, cognomi 100%, email 97,9%, carte d'identità e passaporti 100%, codici fiscali e partite IVA 81,8%,
telefoni 87,0%, totale 68,3%. Restano per scelta date (12%), orari, città citate senza contesto (8%) e titoli: in un atto
servono e il motore li sostituisce solo con un contesto («nato a…», «residente in…», etichette). Le carte di pagamento
della raccolta sono numeri casuali che non superano il controllo di Luhn e restano in chiaro (6%). Frasi brevi, generiche
e in parte svizzere: misurano le regole su testi scritti da altri, non il flusso sugli atti.

## Limiti — leggere prima di fidarsi dei numeri

1. **Il 100% del livello B non significa «documento anonimo».** Vale solo se il modello classifica tutto bene; con Qwen locale il richiamo scende intorno al 97%.
2. **Il corpus è stato scritto conoscendo i difetti del motore.** L'insieme di verifica e il red team finale «alla cieca» servono a misurare quanto i numeri reggono su casi nuovi.
3. **La copertura resta sotto il 100%.** L'analisi non propone ancora da sola:
   - sigle di società come «E.C. Costruzioni», «T.I. Impianti»;
   - studi legali composti da cognomi;
   - nomi a inizio riga in MAIUSCOLO nei .md («BRAMBILLA CHIARA»);
   - qualifiche lavorative rare («Responsabile del reparto fonderia»).

   Se l'avvocato o il modello non le indicano, restano in chiaro.
4. **Identificativi indiretti** (date, importi, eventi, datore di lavoro): il motore ne protegge solo una parte e il resto lo segnala. La revisione umana resta necessaria, guidata dalla scheda `_REVISIONE.md`.

## Ancora da misurare

- Documenti reali (PDF → Docling) e revisione di avvocati, come proposto dal red team di Astra (`REDTEAM-astra.md`).
- Livello E: giro completo con ripristino; confronto tra gli stili «scuola» e «codici».
- Livello F: tentativo di reidentificazione.

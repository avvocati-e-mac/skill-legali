# CLAUDE.md / AGENTS.md — Contesto del progetto skill-legali

Questo file contiene informazioni di contesto per gli agenti AI che lavorano su questo repository. Leggilo all'inizio di ogni sessione.

---

## Regola di reciprocità CLAUDE.md / AGENTS.md

`CLAUDE.md` e `AGENTS.md` sono file gemelli e devono restare allineati.

- Se modifichi `CLAUDE.md`, applica la stessa modifica anche ad `AGENTS.md`.
- Se modifichi `AGENTS.md`, applica la stessa modifica anche a `CLAUDE.md`.
- La regola vale anche per i file annidati con gli stessi nomi nelle sottocartelle.
- Prima di concludere un lavoro che tocca uno dei due file, verifica che i file gemelli abbiano contenuto equivalente.

---

## Cos'è questo progetto

`skill-legali` è un repository pubblico GitHub che raccoglie **skill per assistenti AI** dedicate alla pratica legale italiana. Le skill sono istruzioni comportamentali che insegnano all'assistente come agire in specifici contesti legali o professionali.

**Repository GitHub:** `avvocati-e-mac/skill-legali`  
**Maintainer:** Filippo Strozzi (avvocato)  
**Target utenti finali:** avvocati italiani, **non tecnici** — le istruzioni devono sempre essere semplici e prive di gergo tecnico

Le skill devono restare compatibili con:

- Claude Desktop
- Claude for Work / Cowork
- Claude Code
- Codex e ambienti OpenAI che leggono skill `SKILL.md`

Quando una procedura dipende dal runtime, differenzia sempre in modo esplicito:

- **Modelli Claude:** usa i tool, i subagenti e i fallback disponibili nell'ambiente Claude.
- **Modelli OpenAI/Codex:** usa i tool MCP, shell, browser o subagenti disponibili nell'ambiente OpenAI/Codex.
- Se un tool non è disponibile nel runtime corrente, non inventare un equivalente: usa il fallback documentato nella skill oppure chiedi conferma all'utente.

---

## Skill presenti

### docling-citazioni-pdf

- **Cartella:** `docling-citazioni-pdf/`; skill interna e archivio `.skill` omonimi.
- **Scopo:** citazioni puntuali dei PDF della pratica tramite Docling MCP, con registro affermazione–fonte–pagina e controllo sull’originale.
- **Requisiti:** distingue motore Docling (anche `docling-slim`), pacchetto server, connessione alla chat e accessibilità dei file; guida di installazione con `docling-mcp[local]` e modalità locale esplicita. Avvio ufficiale con uvx, oppure pip/venv; nessun launcher o profilo personale. Modalità sullo stesso computer predefinita; server su altro host via VPN soltanto come opzione esplicita, in `references/server-remoto.md`. Il parametro di conversione resta `local` sul server.
- **Invarianti:** pagine candidate non sono citazioni verificate; numeri stampati separati da pagine fisiche; niente attribuzione multipagina alla prima provenienza o promozione automatica dei profili degli indici. Il riscontro testuale non certifica supporto semantico o controllo visivo. Citazioni semplici con un solo PDF, fonte riconoscibile con più PDF e preferenza utente prioritaria. Documenti integrali nel contesto quando possibile; avviso prima di selezioni/lotti, OCR e CPU. Istruzioni dettagliate solo nelle guide pertinenti.
- **Evidenziazione e link (2026-12-02):** su richiesta `scripts/highlight_pdf_quotes.py` crea `*.evidenziato.pdf` con i soli passi a riscontro unico (pypdfium2 per le posizioni, pypdf per gli oggetti). L'aggiornamento è incrementale e scritto in proprio: originale come prefisso identico e tabella dei riferimenti dello stesso tipo dell'originale. Non usare `PdfWriter(incremental=True)` di pypdf, che su file a tabella classica aggiunge un xref stream rifiutato da PDFKit e perde `/Info`. `scripts/check_links.py` controlla in sola lettura i link di .md, .docx e .pdf (maiuscole/NFC, percorsi assoluti o con `\`, `/GoToR` con `%20` letterale e destinazioni con nome di Pandoc). Guida in `references/evidenziazione-e-link.md`. Nata dalle istruzioni della skill `pdf` di Hermes, che non avevano script. Niente PyMuPDF (AGPL).
- **Consenso alle installazioni:** prima di installare Docling, uv, pypdfium2 o pypdf l'assistente spiega cosa manca, perché, dove e con quale comando, cosa non fa, come annullare e l'alternativa, poi attende un sì esplicito. Mai `sudo` o `--break-system-packages`. Un test verifica che le sei voci restino nella guida.
- **Test:** `python3 -B -m unittest discover -s docling-citazioni-pdf/tests -v`; i test reali richiedono pypdfium2 e pypdf (altrimenti vengono saltati); `qpdf --check` facoltativo. CI GitHub Actions `.github/workflows/docling-tests.yml` su Windows, Linux e macOS con Python 3.10 e 3.13. Prova MCP locale opzionale con `tests/mcp_smoke.py` e PDF sintetico da `tests/make_fixture.py`. Esiti e limiti in `docling-citazioni-pdf/TEST-REPORT.md`; rigenerare `.skill` con `zip -qrD` dopo ogni modifica ai sorgenti.
- **Portabilità:** `.gitattributes` della skill impone LF, perché altrimenti il checkout Windows rompe il confronto con l'archivio. Le uscite si rifiutano con `os.path.lexists`, perché Windows crea il file di destinazione di un collegamento simbolico orfano.
- **Compatibilità:** istruzioni per Codex, Claude Code, Cowork/Desktop; nessuna garanzia di MCP locale disponibile in tutti i client. Non modificare le copie installate senza richiesta.

### normattiva

- **Cartella:** `normattiva/`
- **Scopo:** genera link cliccabili verso [Normattiva.it](https://www.normattiva.it) per ogni riferimento normativo italiano nel testo, usando il formato URN-NIR
- **Trigger:** qualsiasi risposta che contiene citazioni normative (art. X c.c., d.lgs., legge n., r.d., d.p.r., Cost., ecc.)
- **Comportamento:** l'assistente non produce riferimenti normativi "nudi": ogni citazione diventa un link inline
- **File chiave:** `normattiva/normattiva/SKILL.md`, `normattiva/normattiva/references/atti.md` (tabella di 167 atti), `references/versioni-e-portale.md`, `references/verifica.md`, `references/api-e-verifica.md`, `scripts/verifica.py`
- **File installazione Claude:** `normattiva/normattiva.skill`
- **Versione 3 (convegno di Ravenna, 7 ottobre 2026)**, sviluppata in Cowork come `demora-normattiva` e adottata qui il 2026-10-17. Il 2026-10-17 tutte le righe di `atti.md` sono state verificate: le 157 righe `urn:nir:stato:` con l'API, i 10 d.m./D.P.C.M. e 4 casi che l'API non sa leggere sul portale con `scripts/verifica.py`.
- **L'API non è l'unico oracolo:** rifiuta d.m. e D.P.C.M. (`urn:nir:ministero...`, codice 1003) anche quando il link è giusto. Per quelli vale solo `scripts/verifica.py`, che apre il portale e confronta atto, allegato, articolo e versione.
- **Prima di modificare `atti.md`**, esegui il livello C dei test:
  `NORMATTIVA_LIVE=1 pytest normattiva/tests/test_api_live.py` (si ferma su 403/429,
  nessun ritento) e, per le righe non `stato`, lo script sul portale. I test
  strutturali da soli non possono accorgersi di un URN formalmente perfetto che
  punta al nulla: e' cosi' che due errori sono sopravvissuti fino al 2026-08-06.

### buddalaw

- **Cartella:** `buddalaw/`
- **Scopo:** ricerca live di sentenze, normativa, contratti e atti processuali italiani tramite MCP BuddaLaw
- **Trigger:** quesiti che richiedono sentenze italiane, verifica giurisprudenziale, contratti, atti processuali, prassi tributaria o provvedimenti del Garante Privacy
- **Comportamento:** l'assistente non cita sentenze specifiche dalla memoria interna; ogni riferimento deve provenire da ricerca live
- **File chiave:** `buddalaw/buddalaw/SKILL.md`, `buddalaw/buddalaw/references/`, `buddalaw/REPORT-sondaggio-v9.md` (comportamenti reali del server), `buddalaw/tests/` (README, CHECKLIST, fixture dello schema)
- **File installazione Claude:** `buddalaw/buddalaw.skill`
- **Versione 9.2, revisione conclusiva con limiti (2026-10-19):** conserva l’inventario dei 48 tool del server MCP 1.30.0 e il confronto locale del catalogo. Rende esplicito il passaggio ai tool MCP e aggiunge `scripts/verifica_link.py`, utilizzabile prima dell’invio soltanto con bozza e risposte MCP originali già su file. Non certifica origine dei file, estremi o pertinenza e non blocca tecnicamente l’invio. Esiti in `buddalaw/REPORT-test-v9.2.md`, ripresa in `buddalaw/HANDOFF-v9.md`.
- **Decisione:** revisione chiusa, non promossa a stabile sui modelli leggeri. C7 Haiku 5/6 risposte promosse; C8 fermata dopo due bocciature critiche (B01/B02): massimo residuo 15/17, sotto il 90%. B02 omette la ricerca MCP. Nessuna impossibilità assoluta dichiarata, nessun ritento sulla stessa candidata per cancellare gli errori.
- **Test:** `python3 -m pytest buddalaw/tests` (177 controlli offline; 12 live saltati senza `BUDDALAW_LIVE`). La rivalutazione verifica anche che numero/anno e `public_url` provengano dallo stesso oggetto, e usa la versione della copia congelata per B00. Livello C invariato: `BUDDALAW_LIVE=1 python3 -m pytest buddalaw/tests/test_mcp_live.py`; estrae l’intero catalogo, non una selezione di nomi noti.
- **Runtime e risorse:** 16 turni Claude per ogni profilo. Per nuovi test con modelli usare solo l’abbonamento Claude, `--runtime claude --solo-abbonamento` e un modello esplicito; niente OpenRouter o proxy API senza nuova istruzione. I valori USD sono stime dei token, non fatturazione attestata. I test Luna del 19 ottobre usano subagenti nativi dell’abbonamento OpenAI su richiesta esplicita: sei risposte e un controllo locale, non una suite completa. Nessuna copia installata aggiornata.
- **Prove e arresto:** risultati C3/C6/C7/C8 conservati; `tests/e2e/results/20261019-c7/STOP` registra la chiusura per soglia irraggiungibile, non un guasto o esaurimento quota. Non cancellarlo o riavviare la campagna già conclusa come lavoro rimasto in sospeso.
- **Prima di modificare la skill:** se il livello C segnala un cambio di schema, rigenera la fixture con `python3 buddalaw/tests/tools/estrai_schema.py` e aggiorna l'inventario di `SKILL.md`. Dopo ogni modifica rigenera `buddalaw.skill`, altrimenti il livello A resta rosso.

### GestioLex Corpus

- **Cartella:** `Gestiolex Corpus/`
- **Scopo:** ricerca testi normativi italiani e massime giurisprudenziali tramite MCP GestioLex Corpus
- **Trigger:** richieste su articoli di codice, basi normative, orientamenti giurisprudenziali, massime o principi di diritto italiani
- **Comportamento:** l'assistente sceglie il percorso piu preciso tra lettura esatta dell'articolo, ricerca normativa e ricerca giurisprudenziale, evitando ricerche parallele non necessarie
- **File chiave:** `Gestiolex Corpus/gestiolex-corpus/SKILL.md`, `Gestiolex Corpus/gestiolex-corpus/references/query-patterns.md`
- **File installazione Claude:** `Gestiolex Corpus/gestiolex-corpus.skill`

### memo-legale-strutturato

- **Cartella:** `memo-legale-strutturato/`
- **Scopo:** redige memo legali italiani chiari, sintetici e operativi per uso interno dell'avvocato o dello studio
- **Trigger:** memo legale, memorandum, parere interno, nota per avvocato, case assessment, legal risk assessment, strategia precontenziosa/processuale o trasformazione di ricerche/fonti in memo operativo
- **Comportamento:** usa progressive disclosure per consumare pochi token, sceglie tra memo rapido/standard/complesso, adatta i modelli di legal memo al diritto italiano e verifica BuddaLaw/Perplexity quando disponibili
- **File chiave:** `memo-legale-strutturato/memo-legale-strutturato/SKILL.md`, `memo-legale-strutturato/memo-legale-strutturato/references/`
- **File installazione Claude:** `memo-legale-strutturato/memo-legale-strutturato.skill`

### chiarisci-e-agisci

- **Cartella:** `chiarisci-e-agisci/`
- **Scopo:** accompagna l'avvocato dall'incertezza alla prima azione concreta mediante domande maieutiche, scomposizione e checkpoint
- **Trigger:** difficoltà a iniziare o organizzare un lavoro, preparazione dei prodromi alla redazione, scelta delle priorità per urgenza e importanza
- **Comportamento:** durante il chiarimento pone domande mirate, segnala lacune e contraddizioni, distingue dati forniti/inferiti/mancanti e non modifica file o workflow senza approvazione
- **File chiave:** `chiarisci-e-agisci/chiarisci-e-agisci/SKILL.md`, `chiarisci-e-agisci/chiarisci-e-agisci/references/`
- **File installazione Claude:** `chiarisci-e-agisci/chiarisci-e-agisci.skill`

### ricerca-web-searXNG

- **Cartella:** `ricerca con SearXNG e test/ricerca-web-seaXNG/`
- **Scopo:** ricerca web privata e ottimizzata tramite MCP SearXNG, con routing verso BuddaLaw e Normattiva per il diritto italiano
- **Trigger:** richieste di cercare online, trovare informazioni aggiornate, documentazione tecnica, news, ricette, dottrina o fonti web
- **Comportamento:** usa progressive disclosure, legge pagine solo quando serve e dichiara i parametri usati
- **File chiave:** `ricerca con SearXNG e test/ricerca-web-seaXNG/ricerca-web-searXNG/SKILL.md`, `references/`
- **File installazione Claude:** `ricerca con SearXNG e test/ricerca-web-seaXNG/ricerca-web-searXNG.skill`

### audio-transcription

- **Cartella:** `trascrizione audio/`
- **Scopo:** trascrive file audio o video in SRT/VTT/TXT in locale, scegliendo lo strumento in base all'hardware
- **Trigger:** richieste di trascrizione audio/video, sottotitoli, installazione o configurazione di parakeet, whisper o faster-whisper
- **Comportamento:** lavora in locale quando possibile e carica solo il reference della piattaforma rilevata
- **File chiave:** `trascrizione audio/audio-transcription/SKILL.md`, `trascrizione audio/audio-transcription/references/`
- **File installazione Claude:** `trascrizione audio/audio-transcription.skill`

### concilio-llm-prompt-legale (Concilio di LLM per valutazione risposta legale)

- **Cartella:** `concilio-llm-prompt-legale/`
- **Scopo:** valuta e confronta risposte di IA su quesiti di diritto italiano (civile, penale, tributario, amministrativo) con un "concilio" di giudici LLM; caso d'uso primario = confronto risposta base vs versione da miglioratore di prompt sullo stesso quesito (estrazione da DOCX/PDF/testo, confronto A/B/C, scoring su rubrica /39, verifica fonti, report leggibile)
- **Trigger:** richieste di confrontare/valutare la risposta di un'IA prima e dopo un miglioratore di prompt, confrontare più IA (A/B/C), controllare citazioni, GDPR/privacy o affidabilità della giurisprudenza, preparare workflow di giudizio e verifica fonti
- **Comportamento:** è controllo di qualità e non sostituisce mai la verifica dell'avvocato; nel confronto base-vs-migliorato usa ID neutri (A/B) per evitare bias; lavora in locale/offline finché l'utente non autorizza esplicitamente una verifica online; non installa tool né spende chiamate live senza approvazione
- **File chiave:** `concilio-llm-prompt-legale/concilio-llm-prompt-legale/SKILL.md`, `concilio-llm-prompt-legale/concilio-llm-prompt-legale/references/`, `concilio-llm-prompt-legale/concilio-llm-prompt-legale/scripts/legal_panel.py`
- **File installazione Claude:** `concilio-llm-prompt-legale/concilio-llm-prompt-legale.skill`

### miglioratore-prompt-legale (Miglioratore di prompt legale)

- **Cartella:** `miglioratore-prompt-legale/`
- **Scopo:** trasforma un quesito giuridico italiano (anche abbozzato) in un prompt ottimizzato e strutturato per ricerche legali affidabili; vale per qualsiasi ramo del diritto italiano (civile, penale, tributario, lavoro, amministrativo, crisi d'impresa)
- **Trigger:** quesiti giuridici su cui l'utente vuole una ricerca/parere affidabile; richieste tipo "migliora questo prompt legale", "scrivimi un prompt per un parere su…"; domande di diritto vaghe o incomplete che migliorerebbero con un prompt strutturato
- **Comportamento:** restituisce SOLO il prompt migliorato (meno di 750 parole), eventualmente dopo domande di chiarimento; non risponde al quesito e non inventa norme o sentenze; lavora offline di default e propone la ricerca online (ricerca-web-searXNG → perplexity-web-mcp → web nativo) solo per colmare lacune utili al prompt e dopo conferma dell'utente
- **File chiave:** `miglioratore-prompt-legale/miglioratore-prompt-legale/SKILL.md`, `miglioratore-prompt-legale/miglioratore-prompt-legale/references/`
- **File installazione Claude:** `miglioratore-prompt-legale/miglioratore-prompt-legale.skill`

### verifica-citazioni-legali

- **Cartella:** `verifica-citazioni-legali/`
- **Scopo:** verifica le citazioni di un atto, parere, memoria o contratto già scritto (specie se generato o rivisto con IA): esistenza ed estremi delle pronunce, verbatim, natura e pertinenza del passo, passi contrari, norme e vigenza
- **Trigger:** richieste di verificare, controllare o revisionare citazioni, sentenze, massime, riferimenti normativi o virgolettati; «esiste questa sentenza?», «controlla l'atto prima del deposito», ricerca di allucinazioni in testi scritti con IA
- **Comportamento:** verifica solo sulla fonte letta, mai a memoria; non dichiara «inesistente» senza prova positiva; chiede all'utente quali banche dati usare; produce un report con tabella delle azioni e testo da incollare; non modifica mai l'atto originale e applica solo le correzioni scelte, su una copia
- **File chiave:** `verifica-citazioni-legali/verifica-citazioni-legali/SKILL.md`, `references/`, `scripts/estrai_citazioni.py`, `scripts/confronta_verbatim.py`, `assets/test/` (atto di collaudo con verdetti attesi)
- **File installazione Claude:** `verifica-citazioni-legali/verifica-citazioni-legali.skill`
- **Riservatezza:** gli esempi e l'atto di collaudo non contengono dati di parti o pratiche reali; mantenerli così

### ricerca-giurisprudenza-online

- **Cartella:** `ricerca-giurisprudenza-online/` (skill del convegno CC Ravenna, 9 ottobre 2026, importata il 2026-11-07)
- **Scopo:** ricostruisce un indirizzo giurisprudenziale cercando le pronunce su un sito pubblico (es. ilcaso.it, giustizia-amministrativa.it): schede JSON, controlli deterministici delle citazioni (`controlli.py`), conteggi e tabelle (`conteggi.py`), red team obbligatorio, report e download dei PDF (`scarica.py`/`scarica.sh`)
- **Trigger:** richieste di cercare, raccogliere o scaricare pronunce su un tema da un sito pubblico; non per domande di diritto, atti, pareri o sola ricerca di norme
- **Ambienti e browser:** in Fase 0 sceglie il browser dagli strumenti presenti, riconosciuti per sottostringa: browser integrato (`Claude_Browser`, app desktop: ramo invariato) > Claude in Chrome (`claude-in-chrome`, Claude Code da terminale/IDE) > browser di Codex > nessuno (arresto b). Con Chrome: schede nuove, solo pagine pubbliche, stop su contenuti in abbonamento visibili grazie agli accessi dell'utente, niente download in massa dal browser, estrazione solo dall'orchestratore in sequenza. Dettagli in `references/ambienti.md`
- **Regola robots / termini d'uso (decisa dall'autore):** siti pubblici e istituzionali → lettura mirata ammessa anche se robots.txt vieta (atti pubblici, nessuna raccolta in massa, report e non database); siti privati → prima i termini d'uso. Lo scaricamento automatico rispetta sempre robots.txt. Captcha e blocchi anti-robot mai aggirati: il captcha lo risolve l'utente. Ogni profilo indica "Tipo di sito: pubblico/privato"
- **User-agent onesto:** `scarica.py` e `scarica.sh` si identificano come `ricerca-giurisprudenza-online/1.0` con l'URL del repository; se un sito rifiuta, niente camuffamento né ritento. Non reintrodurre un user-agent da browser
- **File chiave:** `ricerca-giurisprudenza-online/ricerca-giurisprudenza-online/SKILL.md`, `references/ambienti.md`, `references/profili/`, `scripts/`, `ricerca-giurisprudenza-online/ARCHITETTURA.md` (decisioni e red teaming)
- **File installazione Claude:** `ricerca-giurisprudenza-online/ricerca-giurisprudenza-online.skill`
- **Test:** `python3 -B -m unittest discover -s ricerca-giurisprudenza-online/tests -v` (offline: struttura, archivio allineato, `controlli.py` e `conteggi.py` su fixture sintetica). Rigenerare il `.skill` dopo ogni modifica ai sorgenti, altrimenti il test dell'archivio fallisce
- **Verificato (2026-11-07):** Claude in Chrome (estensione in Brave) legge i PDF di ilcaso.it con pdf.js via `javascript_tool` (`get_page_text` no); download con user-agent onesto riuscito. Esiti in `ARCHITETTURA.md`
- **Schede e report generali:** `conseguenze_legate_al_tema` è una lista di frasi libere (non più voci fisse del tema del convegno); bozza con sezione Contrasti obbligatoria; interrogazioni distinte per grado/organo
- **Modelli:** `references/modelli.md` assegna a ogni compito il modello più economico capace (Claude: haiku per estrazione meccanica, sonnet per giudizio, bozza, red team e report; Codex: piccolo/intermedio) con regola di risalita; controlli e conteggi restano script
- **Profili verificati (2026-11-07):** giustizia-amministrativa (terminale), Garante, ANAC, AGCM (terminale), giustizia tributaria (Chrome, lettura via download con consenso), ilcaso (privato); Corte di giustizia UE solo browser (da provare); Corte costituzionale (captcha) ed EUR-Lex (anti-robot) bloccati
- **Integrazione Docling:** `scripts/pagine.py` (0 token) dà la pagina fisica delle citazioni nei PDF: usa `check_pdf_quote.py` della skill docling-citazioni-pdf se installata (con pypdfium2), altrimenti pdftotext; prima verifica che la skill Docling sia installata, poi il server MCP (anche remoto via VPN: verificato il 2026-11-07 che il server converte dall'URL pubblico; pagine con `export_docling_document_to_markdown` + `page_no`, 8/8 uguali a pdftotext; uso consigliato per PDF scansionati). Gli HTML si citano per punto/paragrafo. Non invocare il flusso della skill Docling (carica i PDF interi)
- **Aperto:** prova con pypdfium2; profilo cassazione; prova browser su Corte di giustizia UE; la ricerca web non copre tutto l'archivio di giustizia-amministrativa (valutare la ricerca interna del sito); taratura della soglia di risalita in `modelli.md`

### ottimizza-scansioni

- **Cartella:** `ottimizza-scansioni/` (branch `feat/ottimizza-scansioni`, non ancora su `main`)
- **Scopo:** foto e scansioni → PDF leggeri, leggibili e ricercabili per i depositi telematici: prospettiva, raddrizzamento, ombre, colore automatico, G4/JPEG con img2pdf, OCR con ocrmypdf + Tesseract `ita`, controllo dei limiti per rito
- **Riservatezza:** tutto in locale; gli script stampano riepiloghi e avvisi senza contenuti dei documenti (file indicati come «file 1..n»); l'assistente non apre immagini né PDF. In Claude Desktop e Cowork solo comando eseguito dall'utente
- **Profili:** `deposito` (predefinito), `fedele`, `conserva` (JPEG/PNG/TIFF compatibili invariati, altrimenti conversione segnalata; solo OCR con `--skip-text`), `atto-della-parte-penale`; `--senza-ritaglio`, angoli a mano con `scripts/angoli.py`
- **Invarianti:** originale mai modificato, uscite rifiutate se esistono (`os.path.lexists`); niente JBIG2 con perdita né super-risoluzione IA; PDF riconosciuti come firmati rifiutati (riconoscimento non infallibile); niente PyMuPDF; installazioni solo dopo consenso a 6 voci
- **Test:** `python3 -B -m unittest discover -s ottimizza-scansioni/tests -p "test_*.py"`. Soglie preregistrate in `PREREGISTRAZIONE.md` e `PREREGISTRAZIONE-reali.md`: non si cambiano dopo aver visto i risultati. 4b (matita) e 17 (fine a fine) falliscono e sono dichiarati. CI `.github/workflows/ottimizza-scansioni-tests.yml` su 3 OS: struttura, red team e angoli bloccanti; accettazione non bloccante
- **Programma autonomo:** finestra tkinter `scripts/app.py` (avvia `ottimizza.py` come processo separato) e `scripts/crea_collegamento.py` per il collegamento sulla Scrivania (.app macOS, .lnk Windows con pythonw se disponibile, altrimenti il Python usato per crearlo, .desktop Linux); collegamento solo con consenso, mai sovrascritto senza `--sostituisci`
- **Dati reali:** dataset pubblici fuori dal repo, fonti in `FONTI-DATI.md`, da cancellare a fine prove. La prova finale DocUNet 33–65 si esegue una sola volta
- **Revisioni:** red team di Astra (Codex) in `REDTEAM-astra*.md`; esiti e limiti in `TEST-REPORT.md`. Rigenerare `.skill` con `zip -qrD` dopo ogni modifica

---

## Struttura standard di una skill

Ogni skill segue questa struttura di cartelle:

```text
nome-skill/
├── nome-skill/
│   ├── SKILL.md                    ← frontmatter YAML + istruzioni comportamentali
│   ├── agents/                     ← (opzionale) metadati per ambienti OpenAI/Codex
│   │   └── openai.yaml
│   └── references/                 ← (opzionale) tabelle, lookup, documenti di supporto
│       └── nome-riferimento.md
└── nome-skill.skill                ← file ZIP preconfezionato per installazione Claude
```

Il file `.skill` è un archivio ZIP che contiene la cartella interna `nome-skill/` con `SKILL.md`, `references/` ed eventuale `agents/`. Viene generato comprimendo la cartella interna.

### Frontmatter SKILL.md

Ogni `SKILL.md` inizia con un frontmatter YAML obbligatorio:

```yaml
---
name: nome-skill
description: >
  Descrizione concisa di cosa fa la skill e quando si attiva.
  MANDATORY TRIGGERS: condizioni che devono far scattare la skill.
---
```

Il frontmatter deve restare compatibile con Claude e Codex: non usare campi proprietari che rendano il file illeggibile da uno dei due ambienti.

> ⚠️ **Limite description: massimo 1024 caratteri.** Il campo `description` non può superare i 1024 caratteri, altrimenti Claude Cowork rifiuta l'installazione con l'errore `field 'description' in SKILL.md must be at most 1024 characters`. Il limite vale sul valore "appiattito" dallo YAML (con `description: >` le righe non vuote vengono unite da spazi singoli). Tieni la description concisa e, in caso di dubbio, verifica la lunghezza prima di rigenerare il `.skill`.

---

## Come aggiungere una nuova skill

1. Crea la cartella `nome-skill/` nella root del repository.
2. Al suo interno, crea la sottocartella `nome-skill/nome-skill/` con il file `SKILL.md`.
3. Se la skill usa tabelle di riferimento, aggiungile in `nome-skill/nome-skill/references/`.
4. Se serve metadata per Codex/OpenAI, aggiungi `nome-skill/nome-skill/agents/openai.yaml` senza rendere obbligatorio quel file per Claude.
5. Crea il file `.skill` comprimendo la cartella interna:

   ```bash
   cd nome-skill
   zip -r nome-skill.skill nome-skill/
   ```

6. Aggiorna la tabella "Skill disponibili" nel `README.md` se cambia l'elenco o la descrizione pubblica.
7. Fai un commit atomico e descrittivo, poi push.

---

## Compatibilità Claude / OpenAI

Quando aggiorni una skill:

- Mantieni `SKILL.md` come entry point principale.
- Mantieni il frontmatter YAML semplice: `name`, `description` e, se già presenti, metadati non bloccanti come `version` o `metadata`.
- Non sostituire istruzioni Claude con istruzioni solo Codex. Se il comportamento cambia per runtime, scrivi due rami:
  - **Se stai operando in Claude Desktop, Claude for Work/Cowork o Claude Code:** usa il comportamento Claude.
  - **Se stai operando in Codex o in un ambiente OpenAI:** usa il comportamento OpenAI/Codex.
- Non rimuovere i file `.skill`: servono a Claude Desktop, Cowork e Claude Code.
- Se modifichi sorgenti dentro una skill, rigenera anche il relativo `.skill`.
- Evita riferimenti esclusivi a "Claude" quando la regola vale per ogni assistente; usa "assistente" o "agent". Usa "Claude" o "Codex/OpenAI" solo nei rami runtime-specifici.

---

## Regola: commit atomici, descrittivi e push automatico

I commit devono essere **atomici e descrittivi**.

- Ogni commit deve contenere una sola modifica logica coerente: non mescolare cambi di skill, README, test e packaging se possono essere separati.
- Il commit deve includere tutti i file necessari a rendere completa quella modifica logica: se aggiorni una skill, includi anche il relativo `.skill` rigenerato; se tocchi `CLAUDE.md`, includi anche `AGENTS.md`.
- Il messaggio deve descrivere chiaramente cosa cambia, usando preferibilmente il formato `tipo(scope): descrizione`.
- Evita messaggi generici come `update`, `fix`, `varie`, `misc`.

Esempi:

```bash
git commit -m "docs(repo): aggiungi regole per compatibilità codex"
git commit -m "feat(normattiva): aggiungi metadata openai"
git commit -m "chore(skills): rigenera archivi installabili"
```

In questo repository, **ogni volta che fai un commit devi fare subito anche il `git push`** verso `origin` (`avvocati-e-mac/skill-legali`), senza chiederlo all'utente. Il repo è pubblico e va mantenuto allineato al remote: non lasciare commit solo in locale.

```bash
git commit -m "tipo(scope): descrizione"
git push
```

Unica eccezione: se sei su un branch diverso da `main` creato per una specifica revisione, pusha comunque quel branch (`git push -u origin <branch>`) salvo diversa indicazione dell'utente.

### Autenticazione per il push

Sul Mac di Filippo ci sono **due account GitHub** autenticati via `gh`. L'account di default `a2podcast` **non ha permessi di scrittura** su questo repo: un `git push` diretto fallisce con errore **403**. Il push va fatto con l'account proprietario **`avvocati-e-mac`**.

Quando il push dà 403 (o prima di pushare), usa `gh` per impostare l'account giusto:

```bash
gh auth switch --user avvocati-e-mac
gh auth setup-git
git push
```

In generale, **usa `gh` per gestire autenticazione e push**: è il modo affidabile per evitare il 403.

---

## Note tecniche

### MCP BuddaLaw

- Il server MCP `buddalaw` può essere configurato localmente negli ambienti che lo supportano.
- BuddaLaw è un servizio di ricerca giurisprudenziale e normativa italiana.
- Le skill non devono presumere che il tool sia sempre disponibile: se manca, dichiararlo e usare il fallback previsto.

### MCP GestioLex Corpus

- Il server MCP `gestiolex_corpus` è sviluppato e messo a disposizione da GestioLex.
- Endpoint remoto: `https://corpus.gestiolex.it/mcp`.
- Serve a interrogare corpus normativi italiani e massime giurisprudenziali tramite strumenti MCP come `leggi_articolo`, `cerca_norma` e `cerca_giurisprudenza`.
- Per Codex si configura in `~/.codex/config.toml`; per Claude Code e Claude Desktop si configura nelle impostazioni MCP o con il comando MCP remoto supportato dalla versione in uso.
- La skill non contiene il server MCP: contiene solo le istruzioni per usarlo correttamente.

### File da non committare

- `.DS_Store` e artefatti `__MACOSX`
- file di impostazioni locali con credenziali o preferenze personali
- output temporanei generati da test o benchmark, salvo siano report intenzionali

---

## Workflow di release

Per pubblicare una nuova versione di una skill:

1. Modifica `SKILL.md` e/o i file in `references/` o `agents/`.
2. Rigenera il file `.skill`:

   ```bash
   cd nome-skill && zip -r nome-skill.skill nome-skill/ && cd ..
   ```

3. Aggiorna `README.md` se necessario.
4. Commit atomico e push:

   ```bash
   git add .
   git commit -m "feat(normattiva): descrizione della modifica"
   git push
   ```

5. Opzionale: crea un tag di versione:

   ```bash
   git tag v1.1.0 && git push --tags
   ```

---

## Tono e comunicazione

- Gli utenti finali sono avvocati italiani, non programmatori.
- Il README deve sempre usare linguaggio semplice, istruzioni passo-passo, niente abbreviazioni tecniche non spiegate.
- Se si aggiungono nuove sezioni al README, mantieni lo stesso tono accessibile.
- Le skill sono scritte in italiano, con linguaggio tecnico-giuridico appropriato quando serve.

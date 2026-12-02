---
name: anonimizza
display-name: Anonimizza Word
description: Pseudonimizza un file Word (.docx) sostituendo persone e società con nomi di scuola (Tizio, Caio, Alfa…) e i dati identificativi con segnaposto, così che il documento possa essere inviato a un servizio cloud; ripristina poi i nomi veri nella risposta ricevuta. Usala quando l'utente chiede di anonimizzare o pseudonimizzare un documento Word, oppure di ripristinare i nomi in una risposta.
---

# Anonimizza Word

Il lavoro lo fa il MOTORE, `anonimizza_motore.py`, che si trova nella cartella di questa skill. Non leggerlo, non modificarlo e non ricopiarlo: va solo caricato ed eseguito con `run_python`. Il tuo compito è uno solo: classificare le parole che il MOTORE ti segnala.

Durante tutta la skill non usare strumenti web (web_search, fetch_web_content o simili): il documento contiene dati personali.

## Quale file

Usa il .docx indicato dall'utente. Se non lo indica, cerca con find_files i file `*.docx` nella cartella del progetto, escludendo quelli che finiscono con `_ANON` o `_RIPRISTINATO`. Se ne trovi più di uno, chiedi quale. È l'unica domanda che puoi fare prima di aver finito.

In ogni chiamata a `run_python` usa questi stage_files:

```
stage_files = [{"source_path": "<percorso del file .docx>", "sandbox_path": "/inputs/originale.docx"},
               {"source_path": "<cartella di questa skill>/anonimizza_motore.py", "sandbox_path": "/inputs/anonimizza_motore.py"}]
```

Se il MOTORE non si riesce a caricare dalla cartella della skill, copialo nella cartella del progetto con `copy` e riprova da lì.

## PSEUDONIMIZZAZIONE — tutto in UNA SOLA risposta

Non chiedere conferme e non scrivere messaggi di annuncio: esegui i passi uno dopo l'altro fino al rapporto finale. Il file creato esiste solo finché la risposta è aperta.

1. **Analisi.** Esegui `run_python` con code =
   ```python
   exec(open("/inputs/anonimizza_motore.py", encoding="utf-8").read())
   analizza("/inputs/originale.docx")
   ```
2. **Classificazione.** Compila DATI. **Ogni** parola elencata in «PAROLE DA CLASSIFICARE» e ogni nome in «CANDIDATI» deve finire in una delle quattro liste:
   - `persone`: persone fisiche, compresi avvocati, giudici, consulenti, notai, testimoni. Nome e cognome separati, genere `M` o `F`, ruolo nel documento.
   - `societa`: la denominazione SENZA la forma giuridica («Acme Costruzioni», non «Acme Costruzioni S.r.l.»). In `varianti` metti solo sigle diverse dal nome che compaiono nel testo (per esempio «A.C.» per «Acme Costruzioni»). Le forme in maiuscolo e il nome breve li aggiunge da solo il MOTORE.
   - `altri`: SOLO dati che identificano qualcuno e che il MOTORE non ha già trovato (nome di un immobile, di un fondo, numero di una pratica interna), con un segnaposto tra parentesi quadre, per esempio `[luogo]`. Non ripetere qui i «SEGNAPOSTO AUTOMATICI» (comuni, indirizzi, codici, email, telefoni…): li sostituisce già il MOTORE, e solo dove servono.
   - `ignora`: tutto ciò che non è un dato personale: enti, autorità, tribunali, città sede di uffici, termini giuridici, titoli, parole comuni.
   Nel dubbio tra `persone` e `ignora`, scegli `persone`.
3. **Creazione.** Esegui `run_python` con gli stessi stage_files e code = solo questo, compilato:
   ```python
   DATI = {
       "persone": [{"nome": "Mario", "cognome": "Rossi", "genere": "M", "ruolo": "attore", "varianti": []}],
       "societa": [{"nome": "Acme Costruzioni", "varianti": []}],
       "altri": [{"testo": "Cascina Bianca", "segnaposto": "[luogo]"}],
       "ignora": ["Tribunale", "Napoli"],
   }
   exec(open("/inputs/anonimizza_motore.py", encoding="utf-8").read())
   anonimizza("/inputs/originale.docx", DATI, nome_file="<nome del file originale>.docx")
   ```
   Leggi l'ultima riga dell'output:
   - «ESITO: TUTTI I CONTROLLI SUPERATI» → vai al passo 4;
   - «ESITO: FERMATO» → aggiungi tu le parole della riga «NON CLASSIFICATE» alla lista giusta e riesegui, al massimo due volte;
   - «ESITO: CONTROLLI FALLITI» o «ERRORE:» → mostrami l'output e fermati.
4. **Consegna** dei DUE file indicati nelle righe «FILE:» e «TABELLA:»:
   a) get_scratchpad_folder;
   b) find_files con path = quella cartella e glob = `**/<nome del file>`; se trova più file, usa quello nella cartella `python-runs/<run_id>` dell'ultima esecuzione riuscita;
   c) deliver_file_to_user con source_path = il percorso trovato, target_path = il nome del file, overwrite = true.
   Non usare mai replace_file, edit_file_tool o shell_command sui .docx.
5. **Rapporto.** Chiudi SOLO con queste righe, copiando l'output del MOTORE alla lettera:
   ```
   PERSONE: …
   SOCIETÀ: …
   SEGNAPOSTO: …
   PULIZIA: …
   DA CONTROLLARE: <l'elenco numerato del MOTORE, completo, oppure «nulla da segnalare»>
   MOTORE: …
   ESITO: …
   CONSEGNA: <risposte di deliver_file_to_user>
   ```
   Poi aggiungi solo: «Controlla le righe DA CONTROLLARE: se una è un dato personale, scrivimelo (per esempio "Gallo è una persona") e rifaccio il file. Il file _TABELLA.json contiene i dati veri: non inviarlo a servizi cloud.»
   Se un passo non è stato eseguito, scrivi «NON ESEGUITO». Non dichiarare successi che gli strumenti non confermano.

## CORREZIONI

Se dopo il rapporto ti indico una correzione («Gallo è una persona», «Napoli va lasciata»), riprendi i DATI dell'ultima esecuzione, applica la correzione e rifai i passi 3, 4 e 5 in una sola risposta, senza rifare l'analisi.

## RIPRISTINO DEI NOMI VERI

Quando chiedo di ripristinare i nomi in una risposta ricevuta:
1. Mi servono il file della risposta (.docx, .md o .txt) e il file `_TABELLA.json` dello stesso documento. Se ho incollato la risposta in chat, chiedimi di salvarla in un file .md.
2. Esegui `run_python` con
   ```
   stage_files = [{"source_path": "<risposta>", "sandbox_path": "/inputs/risposta.<estensione>"},
                  {"source_path": "<tabella>", "sandbox_path": "/inputs/tabella.json"},
                  {"source_path": "<cartella di questa skill>/anonimizza_motore.py", "sandbox_path": "/inputs/anonimizza_motore.py"}]
   ```
   e code =
   ```python
   exec(open("/inputs/anonimizza_motore.py", encoding="utf-8").read())
   ripristina("/inputs/risposta.<estensione>", "/inputs/tabella.json", nome_file="<nome del file della risposta>")
   ```
3. Consegna il file della riga «FILE:» come al passo 4 e chiudi copiando le righe RIPRISTINATI, NOTA ed ESITO.

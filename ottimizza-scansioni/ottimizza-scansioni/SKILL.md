---
name: ottimizza-scansioni
description: >
  Trasforma foto da cellulare e scansioni di documenti cartacei (ombre, pagine
  storte o in prospettiva, colori, file pesanti) in PDF leggeri, leggibili e
  ricercabili con OCR, pronti da allegare ai depositi telematici (civile,
  penale, amministrativo, tributario). Tutto avviene sul computer con strumenti
  open source su macOS, Windows e Linux: i documenti non vanno all'assistente
  né in rete. Controlla gli strumenti e ne guida l'installazione solo con il
  consenso dell'utente. Usa quando l'utente chiede di ottimizzare, pulire,
  raddrizzare, alleggerire o rendere ricercabili scansioni o foto di documenti,
  di preparare allegati per il PCT o altri depositi, o di ridurre il peso di un
  PDF scansionato. Non usare per PDF nativi o firmati digitalmente, né per
  l'atto principale, che non può essere una scansione (salvo, nel penale, gli
  atti formati personalmente dalle parti).
---

# Ottimizza scansioni e foto di documenti

Questa skill guida l'uso di `scripts/ottimizza.py`, che sul computer dell'utente:

- trova il foglio nella foto e corregge prospettiva e inclinazione;
- toglie ombre e luce irregolare;
- sceglie per ogni pagina bianco e nero, grigio o colore (timbri, firme ed
  evidenziature restano a colori);
- comprime senza perdita per il bianco e nero e con JPEG controllato per grigio
  e colore;
- aggiunge il testo ricercabile (OCR) con OCRmyPDF e Tesseract;
- controlla i limiti di peso del rito e, se serve, divide il PDF.

L'originale non viene mai modificato. Accanto al PDF finale nascono un rapporto
JSON (solo numeri e impronte SHA-256) e, su richiesta, un'anteprima «prima | dopo».

## Regola di riservatezza (vale sempre)

I documenti **non devono arrivare all'assistente**. Quindi:

- **non** aprire, leggere o guardare immagini, PDF, anteprime o file `.log`
  dell'utente: niente Read, niente visione, niente `cat`, `pdftotext` o simili;
- **non** passare i file a docling, ad altre skill o a strumenti online;
- **non** chiedere all'utente di allegarli alla chat;
- leggi soltanto il riepilogo stampato dallo script e, se serve, il rapporto
  `.rapporto.json`: contengono numeri e avvisi, mai testo del documento né nomi;
- consiglia nomi di file e cartelle neutri (es. `allegato-3`): i percorsi
  compaiono nella conversazione.

Dettagli, rischi residui e blindatura facoltativa: [references/riservatezza.md](references/riservatezza.md).

## Chi esegue il comando: dipende dall'ambiente

**Claude Desktop (chat) e Claude Cowork:** non eseguire lo script. Nei piani
Pro, Max e Ultra le attività di Cowork girano nel cloud dal 6 ottobre 2026:
i file che Claude apre o elabora vengono copiati sui server. Prepara invece il
comando completo e chiedi all'utente di incollarlo nel Terminale (Mac/Linux) o
in PowerShell (Windows), poi di riportarti, se vuole, solo il riepilogo numerico.

**Claude Code e Codex sul computer dell'utente:** puoi eseguire tu lo script,
perché vedi solo il riepilogo. Se l'utente preferisce non far toccare i file
all'assistente, usa la modalità «comando all'utente» descritta sopra.
In Claude Code puoi proporre la blindatura con regole di permesso (vedi
riservatezza.md), da applicare solo con il suo consenso.

Se non sai in quale ambiente sei, usa la modalità «comando all'utente».

## Flusso

1. **Chiarisci in breve**:
   - quali file (foto, cartella o PDF di scansione) e in che ordine;
   - per quale deposito (`civile`, `penale`, `amministrativo`, `amministrativo-pec`,
     `tributario` o nessuno);
   - se colori e aspetto sono materia di discussione: in quel caso usa il profilo
     `conserva` (nessun ritaglio né ritocco: JPEG, PNG e TIFF ordinari
     entrano nel PDF identici, si aggiunge solo l'OCR; quando non è possibile (foto specchiate, trasparenze, TIFF a più pagine, HEIC, WebP, 16 bit, dati del file anomali) l'immagine viene convertita e il rapporto lo segnala pagina per pagina; il file pesa di più).
   Se il PDF è nativo o firmato digitalmente, spiega che non va rielaborato e fermati.
2. **Controlla gli strumenti** con `scripts/check_environment.py`, che è in sola
   lettura. Se mancano componenti, apri [references/installazione.md](references/installazione.md):
   spiega le sei informazioni richieste e attendi un sì esplicito prima di installare.
   Senza Tesseract si può procedere lo stesso: il PDF sarà pulito e leggero, ma
   non ricercabile.
3. **Analisi preliminare** (consigliata): esegui o fai eseguire lo stesso comando con
   `--analizza`. Non crea file: prova tutte le pagine e stampa il peso stimato in
   automatico, bianco e nero, grigio e colore e la riga «Opzioni consigliate»; quando
   consiglia il bianco e nero, consiglia in grigio le pagine con colore o
   tratti grigi (`--modalita-pagina N:grigio`), perché in bianco e nero i tratti deboli
   possono sparire. Le stime riguardano il profilo deposito, senza testo ricercabile: proponi solo
   opzioni compatibili con il profilo scelto e lascia decidere l'utente, ricordando di
   guardare le pagine indicate se sceglie il bianco e nero.
4. **Esegui o fai eseguire** il comando (vedi sotto).
5. **Riferisci il riepilogo**:
   - peso prima e dopo, pagine per modalità, testo ricercabile (sì, in parte o no);
   - avvisi per pagina: «bordi non trovati», «risoluzione molto bassa»,
     «poco testo riconosciuto»;
   - per i limiti del rito, ricorda che il limite vale per l'intero deposito;
   - se compare «ATTENZIONE: il risultato non rispetta un requisito del deposito»,
     dillo chiaramente: il PDF esiste, ma così non va depositato.
   Se l'utente rilancia sugli stessi file, il nuovo risultato si chiama
   `.ottimizzato-2.pdf`, `-3` e così via: i precedenti non vengono toccati.
6. **Controllo a vista**: proponi `--anteprima`, che apre sul computer
   dell'utente il confronto «prima | dopo». L'anteprima è ridotta: serve a
   controllare numero, ordine, orientamento e ritaglio delle pagine. Cifre,
   virgole, timbri e firme si controllano ingrandendo il PDF finale accanto
   alla foto originale. Ricorda che la conformità della
   copia la attesta l'avvocato dopo aver guardato ogni pagina: timbri, firme,
   cifre, margini. Se una pagina è venuta male, rielabora con `--modalita-pagina N:colore`
   o `--profilo conserva`. Se il ritaglio ha tagliato una parte del foglio, rilancia
   con `--senza-ritaglio`. Se il PDF è una scansione di WhatsApp o del telefono con
   tavolo ai bordi o pagina a trapezio, rilancia con `--cerca-bordi`. Spesso la foto non si può rifare: se compare «bordi non
   trovati» e la foto contiene anche il tavolo, fai eseguire all'utente
   `'<PY>' '<SKILL>/scripts/angoli.py' 'foto.jpg'`. Vale anche per un PDF di foto
   (scansioni di WhatsApp in cui il foglio esce dall'inquadratura). Sul suo
   computer si apre una finestra per foto o per pagina: trascina i 4 angoli sul
   foglio e preme Invio, oppure Esc per saltare. Se il foglio esce dalla foto, gli
   angoli si possono portare nella cornice grigia intorno (fino a circa il 20%):
   la parte mancante del foglio resta bianca. Poi rilancia
   `ottimizza.py`, che usa da solo gli angoli salvati. Gli angoli valgono
   solo per quella foto o quel PDF: se il file cambia, o se gli angoli non formano un
   foglio plausibile, il programma li ignora e lo dice. La finestra la guarda
   l'utente, mai l'assistente.

## Comandi

`<SKILL>` è la cartella di questa skill e `<PY>` è il Python dell'ambiente
dedicato (vedi installazione.md). Usa sempre le virgolette intorno ai percorsi.

macOS e Linux:

```sh
'<PY>' '<SKILL>/scripts/check_environment.py'
'<PY>' '<SKILL>/scripts/ottimizza.py' '/percorso/cartella-foto' --rito civile --anteprima
```

Windows (PowerShell):

```powershell
& '<PY>' '<SKILL>\scripts\check_environment.py'
& '<PY>' '<SKILL>\scripts\ottimizza.py' 'C:\percorso\cartella-foto' --rito civile --anteprima
```

| Opzione | Effetto |
|---|---|
| `--uscita file.pdf` | nome del PDF da creare (predefinito: `<primo file>.ottimizzato.pdf`); non sovrascrive mai |
| `--profilo deposito` | predefinito: colore automatico, bianco e nero 300 dpi, grigio 300 dpi, colore 250 dpi |
| `--profilo conserva` | nessun ritaglio né ritocco: JPEG, PNG e TIFF ordinari entrano nel PDF identici; quando non è possibile (foto specchiate, trasparenze, TIFF a più pagine, HEIC, WebP, 16 bit, dati del file anomali) l'immagine viene convertita e il rapporto lo segnala pagina per pagina; solo OCR; più pesante |
| `--profilo fedele` | ritaglio e raddrizzamento, sempre a colori, 300 dpi, nessuna correzione della luce; l'immagine viene comunque ricampionata e ricompressa |
| `--cerca-bordi` | per i PDF che contengono foto (scansioni di WhatsApp o di app del telefono): cerca il foglio, corregge la prospettiva e ritaglia come per le foto. Senza questa opzione i PDF si trattano come scansioni già piane. Non vale con `conserva` né con `--senza-ritaglio`. Se i bordi non si trovano, usa `angoli.py` sul PDF |
| `--senza-ritaglio` | tiene la foto intera: utile se il ritaglio automatico taglia una parte del foglio o se nella foto ci sono più fogli |
| `--profilo atto-della-parte-penale` | bianco e nero 200 dpi: nel penale, atti formati personalmente dalle parti e depositati come atto principale (art. 15, lett. g, specifiche DGSIA 2024) |
| `--rito ...` | controlla i limiti di peso e divide il PDF se necessario |
| `--modalita bn\|grigio\|colore` | forza la modalità per tutte le pagine. Se la scelta automatica mette tutte le pagine in grigio (il riepilogo lo suggerisce), proponi all'utente una seconda prova con `--modalita bn` e `--uscita` diversa: le fotocopie di testo stampato hanno macchie grigie che somigliano alla matita, e in bianco e nero pesano molto meno. Decide l'utente guardando l'anteprima |
| `--modalita-pagina 3:colore` | forza la modalità di una pagina (ripetibile) |
| `--senza-ocr` | niente testo ricercabile |
| `--anteprima` | crea e apre il confronto «prima \| dopo» per l'utente |
| `--analizza` | non crea file: prova tutte le pagine, stima il peso per modalità e consiglia le opzioni |

Codici d'uscita: 0 riuscito; 2 ingresso non valido; 3 PDF rifiutato (firmato o
nativo); 4 file d'uscita già esistente; 5 componenti mancanti; 1 errore interno.

## Programma autonomo: la finestra

Guida per l'utente (come si usa e perché si installa con la skill): `references/guida-app.md`.
Quando l'utente chiede come funziona l'app, rimandalo a quella guida invece di riassumerla.

Lo stesso programma si usa anche senza assistente, da una finestra: si scelgono
i file, il profilo e il rito, poi «Ottimizza». Il riepilogo compare nella
finestra e resta sul computer. Proponilo a fine lavoro, o quando l'utente chiede
di usarlo da solo.

- **Aprire la finestra**: `'<PY>' '<SKILL>/scripts/app.py'` (Windows:
  `& '<PY>' '<SKILL>\scripts\app.py'`).
- **Collegamento sulla Scrivania**: `'<PY>' '<SKILL>/scripts/crea_collegamento.py'`
  (Windows: `& '<PY>' '<SKILL>\scripts\crea_collegamento.py'`).
  Crea «Ottimizza scansioni.app» su macOS, un collegamento `.lnk` su Windows e un
  lanciatore `.desktop` su Linux. Prima chiedi il permesso e spiega
  in breve:
  - cosa scrive e dove: un solo collegamento sulla Scrivania;
  - che usa l'ambiente dedicato e questa cartella della skill: se uno dei due
    viene spostato o aggiornato, va rifatto con `--sostituisci`;
  - come toglierlo: basta cestinarlo.
  Non sovrascrive mai un collegamento esistente senza `--sostituisci`.
- In Claude Desktop e Cowork, come sempre, il comando lo esegue l'utente.

## Limiti da dire con chiarezza

- La skill migliora la leggibilità ma **non** recupera dettagli che la foto non
  contiene. Non usa IA generativa per «ingrandire»: potrebbe inventare cifre.
- Il riconoscimento del testo può sbagliare nomi, date e importi: il testo
  ricercabile aiuta la ricerca, ma non sostituisce la lettura dell'immagine.
- I limiti di deposito sono aggiornati alla data indicata in
  [references/limiti-deposito.md](references/limiti-deposito.md): se sono passati
  molti mesi, invita a verificarli.
- Profili e soglie sono spiegati in [references/profili-e-parametri.md](references/profili-e-parametri.md).
  Fedeltà e attestazione di conformità: [references/fedelta-e-attestazione.md](references/fedelta-e-attestazione.md).

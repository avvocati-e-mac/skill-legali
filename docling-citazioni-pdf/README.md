# Docling: trovare nei PDF la pagina da cui proviene un'affermazione

Questa skill aiuta l'assistente IA a preparare riassunti, cronologie e appunti
indicando **in quale pagina del documento si trova il passaggio utilizzato**.
È pensata per il lavoro dell'avvocato con contratti, lettere, perizie e altri
PDF della pratica.

Esempio di richiesta:

> Leggi il contratto e le lettere. Prepara una cronologia e, per ogni fatto,
> indica la pagina del documento da cui lo ricavi. Segnala le contraddizioni
> e ciò che non riesci a verificare.

**Prima di usare documenti riservati:** Docling può estrarne il contenuto sul
tuo computer, oppure su un computer dello studio scelto per la modalità
remota opzionale. Se poi usi Claude o ChatGPT per analizzarlo, il contenuto che
l'assistente legge viene inviato ai server del rispettivo fornitore:
**Anthropic per Claude, OpenAI per ChatGPT**. Questo vale anche quando il PDF
originale resta nella cartella della pratica e l'app è installata sul computer.

## Come funziona: la scrivania e il collaboratore esterno

Immagina due passaggi del lavoro di studio.

1. **Docling prepara le copie sulla tua scrivania.** Legge il PDF, ne estrae
   testo e tabelle e annota i riferimenti alle pagine. Nella configurazione
   locale descritta dalla guida, questo lavoro avviene sul tuo computer.
2. **L'assistente legge le copie e prepara la risposta.** Se l'assistente è
   Claude o ChatGPT, è come affidare le copie a un collaboratore che lavora
   in un altro ufficio: il contenuto necessario all'analisi deve raggiungerlo
   attraverso Internet. I server sono i computer del fornitore che elaborano
   la richiesta e producono la risposta.

La **skill** è il foglio di istruzioni dato a questo collaboratore: gli spiega
come leggere, controllare e citare. Il collegamento chiamato **MCP** permette
all'assistente di chiedere il lavoro a Docling e riceverne i risultati.
La presenza di questo collegamento sul computer non impedisce l'invio di quei
risultati al servizio IA online.

## Riservatezza: quali informazioni escono dal computer

**Docling locale significa che la conversione avviene sul computer che lo
esegue: può essere il tuo o un altro computer autorizzato dello studio.
L'analisi di Claude o ChatGPT continua invece a usare il servizio online.**

Per esempio, `contratto.pdf` contiene nome del cliente, indirizzo e codice
fiscale. Docling ne ricava il testo sul computer. Quando quel testo viene
fornito a Claude per ottenere un riassunto, quei dati vengono trasmessi ad
Anthropic; usando ChatGPT, vengono trasmessi a OpenAI. Lo stesso vale per le
immagini delle pagine mostrate all'assistente per controllare una scansione.
Non è necessario inviare il PDF originale perché il suo contenuto venga
comunicato all'esterno: anche il testo estratto contiene le informazioni.

È come fotocopiare un fascicolo in studio e poi spedire le copie a un
collaboratore esterno. La fotocopiatrice è in studio, ma le copie escono.

Tieni distinti tre aspetti:

- **Invio per ottenere la risposta:** il servizio online riceve il contenuto
  che deve analizzare.
- **Conservazione:** per quanto tempo e con quali modalità il servizio
  conserva conversazioni, allegati o altri dati.
- **Uso per migliorare i modelli:** se quei contenuti possono essere impiegati
  anche per sviluppare il sistema IA.

Le condizioni degli ultimi due aspetti dipendono dal servizio, dal piano e
dalle impostazioni effettive. Un'opzione che esclude l'uso per migliorare i
modelli **non impedisce l'invio necessario a ottenere la risposta online**.
Questa guida non attribuisce a tutti gli abbonamenti le stesse condizioni.

Prima di usare una pratica riservata, verifica quali contenuti lo studio può
affidare al servizio scelto e le condizioni applicabili. Se prepari una copia
con dati oscurati, controlla che siano stati rimossi davvero: chiamare il file
`contratto-anonimo.pdf` non cancella il nome del cliente scritto al suo interno.

Se l'esigenza è che **nessun contenuto lasci il computer**, serve un ambiente
in cui anche l'assistente che svolge l'analisi e gli strumenti usati lavorino
localmente, senza trasmettere i documenti a servizi esterni. La sola
installazione locale di Docling, usata insieme a Claude o ChatGPT online,
non soddisfa questa esigenza.

## Come vengono scritte le citazioni

Con un solo PDF, il riferimento resta breve:

> Il pagamento è previsto entro trenta giorni (p. 4).

Con più PDF viene aggiunto il nome del documento:

> Il pagamento è previsto entro trenta giorni (p. 4 del documento `contratto.pdf`).

Puoi scegliere il tuo stile. Per esempio:

> Usa «pag.» e il numero dell'allegato: «all. 3, pag. 4».

Se non dai indicazioni diverse, i numeri contano le pagine del PDF partendo
dalla prima, compresa un'eventuale copertina. È la numerazione usata quando
sfogli il file dall'inizio. Un numero stampato sulla pagina può essere diverso:
la terza pagina del PDF potrebbe riportare «41». L'assistente deve distinguere
le due numerazioni e può usare quella stampata se l'ha controllata e glielo chiedi.

## Evidenziare i passi citati e collegare le pagine

Se lo chiedi, per esempio con «evidenzia nel PDF i passi citati nel memo»,
l'assistente crea una **copia** del PDF con i passaggi evidenziati in giallo:
`contratto.pdf` diventa `contratto.evidenziato.pdf`, nella stessa cartella.
L'originale non viene toccato. Vengono evidenziati solo i passi ritrovati una
sola volta, parola per parola; quelli ambigui o non trovati vengono elencati.

Le citazioni del memo possono diventare **link** che aprono la copia alla pagina
giusta. Un controllo automatico verifica che file e pagine esistano davvero e
segnala, per esempio, un link che funziona sul Mac ma non funzionerebbe su un
altro computer. Alcune app, come Anteprima o Word, possono aprire il PDF alla
prima pagina anche con il link corretto. Per questo la citazione scritta
«(p. 4)» resta sempre nel testo.

Per un PDF firmato digitalmente la copia evidenziata è solo una copia di lavoro:
la firma va verificata sull'originale. Le scansioni senza testo non si possono
evidenziare con questo metodo.

## Che cosa viene controllato e che cosa resta da verificare

Il riferimento di pagina dato da Docling è come un **segnalibro provvisorio**:
indica dove cercare. L'assistente deve confrontare il passaggio con l'originale
prima di presentarlo come verificato. Se non può farlo, deve dirlo chiaramente.

Conta anche il significato del passaggio. Se una lettera dice «il fornitore
dichiara di avere consegnato», il riassunto deve conservare questa distinzione:
la lettera documenta una dichiarazione, non dimostra da sola la consegna.

La skill aiuta a ritrovare e controllare le fonti. La rilettura dell'avvocato
resta necessaria per scegliere i passaggi da utilizzare, valutarne il peso e
controllare le citazioni importanti. Per stabilire se una norma è aggiornata
o una sentenza è pertinente occorre anche la verifica sulle fonti giuridiche.

## Se il PDF è una scansione

Una scansione può contenere soltanto l'immagine della pagina. Per ricavarne
parole utilizzabili serve l'**OCR**, cioè il riconoscimento automatico del testo.
Pensalo come la trascrizione di una fotocopia: una cifra poco chiara può essere
letta male.

La skill cerca gli indizi di scansione e avvisa prima dell'elaborazione quando
è previsto l'OCR. Deve distinguere un controllo su tutte le pagine da un
controllo soltanto su alcune. Se non riesce ad accertare il tipo del PDF o le
impostazioni di riconoscimento, deve segnalare il dubbio.

Una scansione può anche avere già un testo selezionabile ricavato in precedenza
con OCR. Quel testo può essere sbagliato: in una prova l'immagine mostrava
**1.200 euro**, mentre il testo associato riportava **12.000 euro**. Per questo
nomi, date, importi e citazioni delicate richiedono il confronto con l'immagine
originale, anche quando il testo si riesce a selezionare.

## Se il fascicolo è troppo grande

Pensa allo spazio di lavoro dell'assistente come a una **scrivania di dimensioni
limitate**. I file conservati nell'armadio sono disponibili, ma non sono per
questo tutti aperti sulla scrivania nello stesso momento.

Quando c'è spazio, la skill richiede di rendere disponibile all'assistente
l'intero contenuto dei documenti per l'analisi. Con Claude o ChatGPT online,
questo comporta l'invio di quel contenuto al servizio, come spiegato sopra.

Se non entra tutto insieme, l'assistente deve avvertirti **prima** di procedere
con estratti, riassunti o gruppi di documenti. Per esempio:

> Il fascicolo non entra tutto insieme nello spazio disponibile. Posso esaminarlo
> per gruppi, tenendo un registro dei passaggi e delle pagine. Nei confronti fra
> documenti dovrò riaprire i brani originali: il registro non sostituisce il
> contenuto integrale di tutti i PDF.

La skill carica invece le proprie istruzioni di dettaglio solo quando servono:
è come consultare il capitolo pertinente di un manuale. Questo risparmio sulle
istruzioni non autorizza a leggere soltanto pezzi dei documenti senza avvisarti.

## Come inserirla nel lavoro dello studio

Puoi mantenere la cartella della pratica che usi già. Indica all'assistente i
PDF da esaminare e, dopo avere valutato l'invio dei dati al servizio scelto,
concedi l'accesso necessario. Gli originali vengono conservati.

Per una risposta breve bastano le citazioni vicino alle frasi. Per una
cronologia o un lavoro con più documenti, la skill prepara anche un **registro
delle fonti**: un elenco che collega ogni affermazione al documento, al passo
e alla pagina controllati. Puoi usarlo mentre scrivi in Word o in altri programmi.

Il registro conserva anche un'impronta digitale del file: un codice che cambia
se cambia il contenuto. È come il numero identificativo di una particolare
copia del fascicolo. Se sostituisci un PDF con una versione diversa, le sue
citazioni devono essere ricontrollate.

## Opzione avanzata: una fotocopiatrice centrale per più computer

La scelta predefinita resta Docling sul computer da cui lavori. Se preferisci,
puoi far eseguire la conversione a **un altro computer autorizzato dello studio**,
collegato tramite Tailscale o un'altra rete privata VPN. È come avere una
fotocopiatrice centrale: lavori dal portatile, ma il lavoro più impegnativo
viene svolto dalla macchina dedicata.

| Scelta | Dove lavora Docling | Che cosa serve |
|---|---|---|
| Sullo stesso computer, predefinita | Sul computer da cui usi l'assistente | Installazione locale e collegamento funzionante |
| Su un altro computer, opzionale | Sul computer scelto per la conversione | Collegamento privato, PDF leggibili da quel computer e recupero dei risultati |

Esempio di richiesta:

> Vorrei usare Docling sul computer dedicato dello studio e lavorare dal
> portatile. I due computer sono collegati con una VPN privata. Verifica se
> il collegamento è utilizzabile e come mettere a disposizione i PDF e
> recuperare i risultati, prima di proporre modifiche.

L'assistente chiederà solo ciò che manca: quale rete collega i computer,
quale macchina farà il lavoro, le sue caratteristiche e se Docling funziona
già. Un computer senza accelerazione grafica può comunque essere utilizzabile;
per capire i tempi può essere utile una piccola prova rappresentativa.

**La VPN è il corridoio, non l'archivio condiviso:** collegare due computer non
fa comparire automaticamente le rispettive cartelle. Il computer che converte
deve poter leggere i PDF; sul portatile devono tornare il testo, i riferimenti
e le immagini necessarie per controllare le citazioni. Il salvataggio riuscito
sul server non significa che quei file siano già disponibili sul portatile.

La rete privata riguarda questo corridoio fra i computer. **Non impedisce
l'invio del contenuto a Claude o ChatGPT quando li usi per l'analisi online.**
Inoltre, un collegamento avviato dal computer e uno avviato dai server del
fornitore non hanno automaticamente gli stessi accessi: un indirizzo VPN non
può essere dato per raggiungibile da qualunque applicazione.

La [guida alla modalità remota](docling-citazioni-pdf/references/server-remoto.md)
si consulta soltanto quando serve. Mantiene l'installazione standard di Docling
e distingue accesso diretto tramite VPN e proxy privato, come Tailscale Serve.
L'esposizione pubblica con Funnel non fa parte di questa opzione. Le modifiche
alla rete e all'avvio dei programmi vengono presentate per l'autorizzazione
necessaria, senza alterare configurazioni funzionanti come conseguenza della
semplice richiesta di leggere un PDF.

## Che cosa serve e come si installa

Servono due cose: le istruzioni della skill nell'assistente e il programma
Docling collegato correttamente. Installare le sole istruzioni è come
consegnare il manuale di una fotocopiatrice senza avere ancora la macchina.

- **Codex:** copia la cartella interna `docling-citazioni-pdf/`, quella che
  contiene `SKILL.md`, in `~/.agents/skills/` oppure nella cartella
  `.agents/skills/` del progetto.
- **Claude Code:** copia la stessa cartella in `~/.claude/skills/` oppure in
  `.claude/skills/` del progetto. Puoi richiamarla con `/docling-citazioni-pdf`.
- **Cowork/Claude Desktop:** carica [il pacchetto della skill](docling-citazioni-pdf.skill)
  attraverso la gestione delle skill disponibile nella tua versione.

Il file `.skill` è il pacchetto pronto da installare. Se il programma Docling
o il collegamento mancano, la skill aiuta a individuare il problema e prepara
la procedura adatta. La disponibilità del collegamento dipende dall'applicazione
che usi: installare una skill non concede da solo accesso ai file del computer.

Per evidenziare i PDF servono due piccoli componenti gratuiti (`pypdfium2` e
`pypdf`). Se mancano, l'assistente **non li installa da solo**: ti spiega
cosa manca, perché serve, dove verrà messo e con quale comando, come annullare
e cosa puoi fare senza installare nulla. Poi aspetta il tuo sì.

La [guida di installazione](docling-citazioni-pdf/references/installazione.md)
contiene i passaggi tecnici per l'installazione standard ufficiale di Docling
MCP. Puoi seguirla con l'assistente o affidarla a chi cura i computer dello
studio. Per fascicoli lunghi, specialmente con scansioni e tabelle, un computer
senza accelerazione grafica può impiegare più tempo: l'assistente deve avvisarti.
I dettagli e i confronti pubblicati sono nella
[guida ai tempi di elaborazione](docling-citazioni-pdf/references/prestazioni.md).

## Verifiche e approfondimenti

Il [rapporto delle prove](TEST-REPORT.md) descrive i controlli eseguiti e quelli
ancora non coperti. I documenti di prova sono inventati e non contengono dati
di clienti. Le prove non garantiscono che ogni PDF, ogni versione dell'app o
ogni risposta dell'IA funzioni allo stesso modo.

<details>
<summary>Per chi cura il repository: verifiche tecniche</summary>

Dalla cartella principale del repository:

```sh
python3 -B -m unittest discover -s docling-citazioni-pdf/tests -v
```

I requisiti delle prove facoltative sono indicati nel rapporto. Non usare
fascicoli riservati nei test pubblici. GitHub Actions esegue la stessa suite su
Windows, Linux e macOS a ogni modifica della skill
(`.github/workflows/docling-tests.yml`).

Fonti per l'installazione delle skill: [Codex](https://learn.chatgpt.com/docs/build-skills)
e [Claude Code](https://code.claude.com/docs/en/skills).

</details>

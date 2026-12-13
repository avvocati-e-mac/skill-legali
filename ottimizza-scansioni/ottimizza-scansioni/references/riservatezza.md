Apri questa guida quando l'utente chiede se l'assistente online può vedere i documenti, o prima di proporre di eseguire lo script al suo posto.

# Riservatezza: l'assistente vede i documenti?

**Risposta breve:** nessun ambiente ha una modalità «solo locale». Tutto ciò che un comando stampa, o che l'assistente apre, arriva al fornitore del servizio. La protezione più forte è che **il comando lo esegua l'utente** e riporti all'assistente solo il riepilogo numerico.

## Ambiente per ambiente

| Ambiente | Cosa succede | Cosa fare con questa skill |
|---|---|---|
| Claude Desktop (chat) | Gli allegati vengono caricati ed elaborati nel cloud. L'unico modo per evitarlo è non allegare. | L'assistente prepara il comando; lo esegue l'utente |
| Cowork | Verificato su support.claude.com/en/articles/15520349 e 13364135: dal 6 ottobre 2026 le nuove attività Pro/Max/Ultra girano nel cloud. «When a task needs a file in the cloud, Claude fetches a copy of just that file». L'opzione «Only on your computer» è stata rimossa. Team ed Enterprise hanno ancora sessioni locali in una macchina virtuale (support.claude.com/en/articles/13455879). L'accesso è per cartella, non per singolo file. | Solo «comando all'utente» |
| Claude Code | Le regole di divieto di lettura (`permissions.deny` su `Read`) sono applicate dal programma. Ma `Bash` può ancora leggere i file, a meno che sia attivo il sandbox; con il sandbox attivo le regole valgono anche per i comandi eseguiti dentro. Gli «hook» `PreToolUse` sono un secondo livello. Il sandbox non esiste su Windows nativo: serve WSL2. Documenti: code.claude.com/docs/en/permissions, /sandboxing, /hooks | Puoi eseguire tu lo script; blindatura facoltativa (sotto) |
| Codex | Profili di permesso con divieto per percorso (in beta), applicati dal sistema operativo su Linux. Il comportamento nella visione delle immagini non è documentato: **da verificare**. Gli hook sono protezioni, non un confine completo. Documenti: developers.openai.com/codex/agent-approvals-security | Puoi eseguire tu lo script, oppure «comando all'utente» |

Se non sai in quale ambiente sei: «comando all'utente».

## Le difese di questa skill

- il riepilogo contiene solo numeri e avvisi, mai testo del documento;
- nessun file con il testo dell'OCR viene mostrato o letto;
- i nomi dei file non compaiono nell'output;
- l'anteprima «prima | dopo» si apre sul computer, per gli occhi dell'utente, non dell'assistente.

L'assistente **non** apre mai immagini, PDF, anteprime o file `.log`.

## Blindatura facoltativa per Claude Code

Non applicarla mai senza il consenso dell'utente. Esempio di impostazioni (cartella da sostituire con quella reale):

```json
{
  "permissions": {
    "deny": ["Read(//percorso/assoluto/cartella-documenti/**)"]
  },
  "sandbox": { "enabled": true }
}
```

Con questa regola l'assistente non può leggere quella cartella, **ma nemmeno eseguire lo script su di essa**: si passa alla modalità «comando all'utente».

## Rischi che restano

- **Nomi di file e cartelle**: compaiono nella conversazione. Usa nomi neutri (`allegato-3`).
- **Errori**: lo script li riduce a un messaggio generico; i dettagli stanno in un file `.log` locale che l'assistente non deve leggere.
- **Controllo di qualità «a occhio»**: l'assistente potrebbe voler aprire un'immagine. La skill lo vieta, ma nessun programma lo impedisce tecnicamente.
- **Testo dell'OCR**: se altri strumenti leggono poi il PDF ricercabile, il testo esce comunque.
- **Cartelle sincronizzate** (iCloud, OneDrive e simili): i file vanno nel cloud indipendentemente dall'assistente.
- **Conservazione dei dati**: nei piani consumer l'addestramento è su scelta dell'utente (conservazione 5 anni se attivo, 30 giorni se disattivo); nei piani commerciali per impostazione predefinita non c'è addestramento. Verifica le impostazioni del tuo piano (privacy.claude.com; pagine di aiuto di OpenAI).

## Nota sul GDPR

I documenti possono contenere dati giudiziari (art. 10 GDPR) e dati di terzi. Il consiglio prudente è tenerli sul computer e non caricarli su servizi online.

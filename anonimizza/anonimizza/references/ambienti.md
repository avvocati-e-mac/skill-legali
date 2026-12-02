# Ambienti e modelli locali

## Quanto contesto serve

Poco. Il modello locale vede solo le parole dubbie, ciascuna con circa 35 caratteri prima e dopo, mai il documento
intero. Il comando `classifica` le invia a lotti di 40 parole: circa 2.000 token in entrata e 1.000 in uscita per
chiamata. Bastano **8k** di contesto; `modello_locale.py` usa 16k per margine.

Quando classifica il modello della chat (Bionic, Unsloth Studio, Hermes), quel modello tiene in memoria anche la skill,
l'analisi e la conversazione: meglio **32k**.

Il **ragionamento** (thinking) va spento: allunga i tempi e, su Qwen 3.5/3.6, fa ignorare il formato JSON richiesto.
`classifica` lo spegne da sé (`enable_thinking: false`, temperatura 0); `modello_locale.py avvia` lo spegne anche nel
server.

## Modelli

Va bene un modello medio, perché il compito è semplice (classificare parole):

- Qwen 3.6 35B A3B (Q3/Q4);
- Gemma 4 26B A4B;
- Qwen 3.8 27B.

Un modello da 4–8B è più rapido, ma va misurato con il livello D dei test prima di fidarsi. I file GGUF con «mmproj»
servono alla visione e vanno ignorati.

**ds4 con Qwen 3.8 Flash Next.** Espone un server compatibile OpenAI (`http://127.0.0.1:8000/v1` o `:8090/v1`), quindi
`classifica --llm-url` funziona. Su un Mac con 32 GB legge però dal disco un file da 137 GB, a pochi token al secondo:
va usato solo come secondo parere su pochi documenti, non come modello abituale.

## Programmi

**Indirizzi locali:**

| Programma | Indirizzo |
|---|---|
| LM Studio | `http://127.0.0.1:1234/v1` |
| llama-server | `http://127.0.0.1:8080/v1` |
| Ollama | `http://127.0.0.1:11434/v1` |

`python3 scripts/modello_locale.py cerca` li prova tutti e indica i modelli presenti.

**Unsloth Studio.** Contiene llama.cpp (`~/.unsloth/llama.cpp/build/bin/llama-server`), che `modello_locale.py` trova e,
con il consenso dell'utente, avvia. Se l'utente usa la chat di Unsloth Studio con un modello locale, il modello della
chat può classificare come nel ramo A:

1. si esegue `python3 scripts/anonimizza_motore.py analizza <file>` da terminale;
2. si compilano i DATI in un file JSON;
3. si esegue `anonimizza <file> --dati <file>`.

*Da verificare*: come Unsloth Studio carica le skill e se espone strumenti per eseguire comandi.

**Hermes.** Le istruzioni sono le stesse di Unsloth Studio: motore da terminale, classificazione del modello locale della
chat, oppure `classifica` verso il server locale. *Da verificare*: come Hermes legge le skill `SKILL.md`.

## Se non c'è un modello locale

L'avvocato può compilare i DATI a mano. Si apre `_ANALISI.json` (creato da `analizza --riservato`) sul proprio computer
e per ogni parola si sceglie una lista, con lo stesso formato del ramo A. Poi si esegue `anonimizza --dati`.

Un assistente in cloud non deve leggere quel file né proporre di farlo.

## Avvio del modello: cosa dire all'utente prima del sì

Prima di avviare il modello, spiega all'utente:

- quale file GGUF verrà caricato e quanta memoria serve (`cerca` la stima);
- che il server ascolterà solo su questo computer (127.0.0.1), su una porta libera;
- che non si scarica né si installa nulla;
- come fermarlo: `python3 scripts/modello_locale.py ferma` (ferma solo il processo avviato dallo script);
- l'alternativa: DATI compilati a mano.

Apri questa guida quando `scripts/check_environment.py` segnala che manca qualcosa (ambiente dedicato, Tesseract o lingua italiana).

# Installazione degli strumenti

## Cosa serve (insieme minimo)

| Componente | A cosa serve | Obbligatorio |
|---|---|---|
| `uv` | crea l'ambiente dedicato e scarica da solo un Python adatto (OCRmyPDF 17 richiede Python 3.11 o più recente) | sì |
| Ambiente dedicato con `ocrmypdf`, `opencv-python-headless`, `numpy` | elaborazione delle immagini e del PDF (ocrmypdf porta con sé pypdfium2, pikepdf, img2pdf e Pillow); misurato su macOS: circa 210 MB | sì |
| Tesseract con i dati della lingua italiana | testo ricercabile (OCR) | no: senza, il PDF resta pulito e leggero ma non ricercabile |
| jbig2enc | bianco e nero ancora più leggero; solo macOS e Linux, nessun pacchetto per Windows | no |
| pillow-heif | lettura delle foto HEIC. Su Mac basta il comando già presente `sips -s format jpeg in.heic --out out.jpg` | no |

Ghostscript **non** serve: OCRmyPDF 17 funziona senza, con `--output-type pdf` (verificato su macOS).

## Prima di installare: chiedi e spiega

Controlla prima con `scripts/check_environment.py`. Se manca qualcosa, **fermati e scrivi all'utente**, senza gergo e prima di eseguire qualsiasi comando:

1. **Cosa manca**: per esempio «l'ambiente dedicato (circa 210 MB) e Tesseract con l'italiano», più DocAligner se l'utente lo vuole (vedi sotto).
2. **Perché serve**: «per raddrizzare, pulire e comprimere le pagine e per renderle ricercabili; i tuoi originali non vengono toccati».
3. **Dove e con quale comando**: la cartella precisa e il comando esatto (esempi sotto).
4. **Cosa non farai**: niente `sudo` eseguito di nascosto, niente `--break-system-packages`, nessuna modifica al Python di sistema, nessun documento inviato in rete. Si scaricano soltanto i componenti, dai registri ufficiali.
5. **Come annullare**: cancellare la cartella dell'ambiente; per gli altri programmi, la disinstallazione normale del sistema.
6. **L'alternativa senza installazione**: se manca solo Tesseract, si procede senza testo ricercabile; altrimenti nessuna elaborazione.

Poi **attendi un sì esplicito**. Un permesso già dato nella stessa conversazione per la stessa installazione non va richiesto. Senza permesso usa l'alternativa e dichiaralo.

**Chi esegue i comandi.** In Claude Code e Codex eseguili tu, solo dopo il sì. In Claude Desktop (chat) e Cowork **non eseguirli**: dai i comandi all'utente da incollare nel Terminale (Mac/Linux) o in PowerShell (Windows).

## 1. Installare uv

- **macOS**: `brew install uv` se Homebrew è presente; altrimenti l'installatore ufficiale da https://docs.astral.sh/uv/getting-started/installation/
- **Windows**: `winget install -e --id astral-sh.uv`
- **Linux**: installatore ufficiale (stessa pagina). Non richiede `sudo` e installa nella cartella dell'utente.

Per rimuovere `uv` segui la guida ufficiale: https://docs.astral.sh/uv/getting-started/installation/

## 2. Creare l'ambiente dedicato

Cartella suggerita (`<DIR>`):

- macOS e Linux: `~/ottimizza-scansioni-ambiente`
- Windows: `$env:LOCALAPPDATA\ottimizza-scansioni-ambiente`

Nei comandi, `<DIR>` va sostituito con il **percorso completo già scritto per esteso**: per esempio `/Users/nome/ottimizza-scansioni-ambiente` o `C:\Users\nome\AppData\Local\ottimizza-scansioni-ambiente`. Dentro le virgolette semplici `~` e `$env:` non vengono espansi. Le virgolette semplici vanno lasciate.

```sh
uv venv --python 3.12 '<DIR>'
uv pip install --python '<DIR>' ocrmypdf opencv-python-headless numpy
```

Il Python da usare nei comandi della skill (`<PY>`) è:

- macOS e Linux: `<DIR>/bin/python`
- Windows: `<DIR>\Scripts\python.exe`

**Annullare:** cancella la cartella `<DIR>`. Restano la cache dei pacchetti di uv ed eventualmente il Python scaricato da uv: si tolgono con `uv cache clean` e `uv python uninstall 3.12`.

Il Python installato da uv include la finestra grafica usata da `scripts/angoli.py`. Alcuni Python di sistema (per esempio quello di Homebrew) non la includono.

### Facoltativo: DocAligner, per trovare il foglio nelle foto difficili

Senza DocAligner la skill funziona lo stesso. Il foglio viene però trovato solo quando i bordi sono netti, e negli altri casi l'utente indica gli angoli a mano con `scripts/angoli.py`. Nella prova su foto reali, DocAligner ha trovato il foglio in circa 2 foto su 3 in cui il metodo di base falliva.

Prima di installarlo, nel messaggio di consenso spiega anche:
- **Peso**: circa 450 MB in più nell'ambiente.
- **Download subito dopo l'installazione**: il modello (circa 83 MB, da Google Drive) e un carattere tipografico di circa 34 MB, con il secondo comando qui sotto. Sono le uniche connessioni. **Le immagini non escono dal computer**: il modello lavora in locale. Finché questi file mancano, `ottimizza.py` non usa DocAligner e non scarica nulla durante il lavoro su una pratica.
- **Licenza**: Apache-2.0 (DocsaidLab).
- **Windows**: non ancora provato.

```sh
uv pip install --python '<DIR>' docaligner-docsaid
'<PY>' -c "from docaligner import DocAligner; DocAligner(model_type='heatmap', model_cfg='fastvit_sa24')"
```

Il secondo comando scarica modello e carattere. Poi `check_environment.py` deve indicare DocAligner come presente, senza la nota «modello non ancora scaricato».

Per annullare: `uv pip uninstall --python '<DIR>' docaligner-docsaid` oppure cancella l'ambiente.

## 3. Installare Tesseract con l'italiano

### macOS

```sh
brew install tesseract tesseract-lang
```

Il pacchetto `tesseract` di Homebrew include solo l'inglese. `tesseract-lang` aggiunge tutte le lingue, italiano compreso: è un pacchetto grande, dillo all'utente. Senza Homebrew: da verificare (non si assume che ci sia).

### Windows

```powershell
winget install -e --id tesseract-ocr.tesseract
```

L'identificativo è stato verificato su winget-pkgs (versione 5.5.3). L'altro, `UB-Mannheim.TesseractOCR`, si ferma alla 5.4.0.

- Se l'installatore comprenda i dati dell'italiano e si aggiunga al percorso di sistema: **da verificare**. `check_environment.py` cerca anche in `Program Files\Tesseract-OCR`.
- Se manca la lingua `ita`, il file `ita.traineddata` (da https://github.com/tesseract-ocr/tessdata_fast) va copiato nella cartella `tessdata` dell'installazione. Servono i **permessi di amministratore** (Windows chiederà conferma, UAC): dillo prima all'utente.

### Linux

- Debian/Ubuntu: `sudo apt install tesseract-ocr tesseract-ocr-ita`
- Fedora: `sudo dnf install tesseract tesseract-langpack-ita`

`sudo` chiede la **password dell'utente**: avvisalo esplicitamente. Non eseguirlo tu in modo silenzioso; in Claude Code lascia che sia l'utente a digitarla.

## 4. Controllo finale

```sh
'<PY>' '<SKILL>/scripts/check_environment.py'
```

Su Windows: `& '<PY>' '<SKILL>\scripts\check_environment.py'`. Riferisci all'utente solo l'esito (presente / mancante) di ogni componente.

## 5. Facoltativo: la finestra e il collegamento sulla Scrivania

La finestra (`scripts/app.py`) usa tkinter, di solito già incluso nel Python che
uv scarica. Se `check_environment.py` lo segnala come mancante, la finestra non
si apre, ma il programma funziona dal Terminale.

Il collegamento si crea con `'<DIR>/bin/python' '<SKILL>/scripts/crea_collegamento.py'`
(Windows: `& '<DIR>\Scripts\python.exe' '<SKILL>\scripts\crea_collegamento.py'`),
solo dopo un sì dell'utente. Per annullare basta cestinare il collegamento.
Se l'ambiente o la skill cambiano posto, rilancialo con `--sostituisci`.

## Se qualcosa non va

- Tesseract c'è ma manca l'italiano: ripeti il passaggio della lingua.
- Errore di rete o di permessi: non insistere con altri metodi, non usare `sudo` o `--break-system-packages`. Riferisci l'errore all'utente e proponi l'alternativa senza installazione.
- Facoltativi (jbig2enc, pillow-heif): proponili solo se l'utente li chiede o se servono davvero (file molto pesanti in bianco e nero; foto HEIC su Windows/Linux). Anche per loro vale il consenso a sei punti.

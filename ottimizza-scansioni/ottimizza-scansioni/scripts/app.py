"""Finestra di «Ottimizza scansioni»: lo stesso programma, senza Terminale e senza assistente.

Uso:  python app.py

Si sceglie una o più foto (o un PDF di scansione), il profilo e il rito, poi «Ottimizza».
Il lavoro lo fa ottimizza.py, avviato come processo separato con le stesse regole: il PDF
nuovo nasce accanto al primo file, gli originali non vengono toccati e nella finestra
compare il riepilogo (solo numeri e avvisi). Tutto resta sul computer: nessuna rete.
"""
from __future__ import annotations

import os
import queue
import re
import subprocess
import sys
import threading
from pathlib import Path

QUI = Path(__file__).resolve().parent
OTTIMIZZA = QUI / "ottimizza.py"

PROFILI = [
    ("deposito", "Deposito: pulizia, colore automatico, file leggero (consigliato)"),
    ("conserva", "Conserva: immagini come sono, solo testo ricercabile"),
    ("fedele", "Fedele: raddrizza, sempre a colori, nessuna correzione della luce"),
    ("atto-della-parte-penale", "Penale, atto formato dalla parte: bianco e nero 200 dpi"),
]
RITI = [
    ("nessuno", "Nessun controllo dei limiti"),
    ("civile", "Civile (PCT)"),
    ("penale", "Penale"),
    ("amministrativo", "Amministrativo (Formweb)"),
    ("amministrativo-pec", "Amministrativo via PEC"),
    ("tributario", "Tributario"),
]
MODALITA = [
    ("auto", "Automatico"),
    ("bn", "Bianco e nero (più leggero)"),
    ("grigio", "Grigio"),
    ("colore", "Colore"),
]
ESTENSIONI = (".jpg", ".jpeg", ".png", ".tif", ".tiff", ".heic", ".heif", ".webp", ".pdf")


def comando(file: list[str], profilo: str = "deposito", rito: str = "nessuno", modalita: str = "auto",
            anteprima: bool = True, senza_ritaglio: bool = False, senza_ocr: bool = False,
            cerca_bordi: bool = False,
            python: str | None = None) -> list[str]:
    """La riga di comando di ottimizza.py che corrisponde alle scelte della finestra."""
    if not file:
        raise ValueError("nessun file scelto")
    argv = [python or sys.executable, str(OTTIMIZZA), *file, "--profilo", profilo, "--rito", rito]
    # «conserva» e i profili a modalità fissa non accettano una modalità forzata.
    if modalita != "auto" and profilo in ("deposito",):
        argv += ["--modalita", modalita]
    if senza_ritaglio and profilo != "conserva":
        argv.append("--senza-ritaglio")
    if cerca_bordi and profilo != "conserva" and not senza_ritaglio:
        argv.append("--cerca-bordi")
    if senza_ocr:
        argv.append("--senza-ocr")
    if anteprima:
        argv.append("--anteprima")
    return argv


def ordine_naturale(percorso: str):
    """«foto2» prima di «foto10», come fa ottimizza.py con le cartelle."""
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", Path(percorso).name)]


def prepara_tcl(base: Path | None = None, versioni: tuple[str, str] | None = None) -> None:
    """Il Python di uv, avviato da un ambiente dedicato, non trova da solo i file di Tcl/Tk
    (errore «Can't find a usable init.tcl»): li indica, se esistono e se non sono già indicati.
    Solo la versione con cui è compilato tkinter (8.6, 9.0...), mai un'altra."""
    if versioni is None:
        try:
            import _tkinter  # noqa: PLC0415
        except ImportError:
            return
        versioni = (str(_tkinter.TCL_VERSION), str(_tkinter.TK_VERSION))
    base = base or Path(sys.base_prefix)
    for variabile, nome, versione, file in (("TCL_LIBRARY", "tcl", versioni[0], "init.tcl"),
                                            ("TK_LIBRARY", "tk", versioni[1], "tk.tcl")):
        if os.environ.get(variabile):
            continue
        for radice in (base / "lib", base / "tcl"):
            cartella = radice / f"{nome}{versione}"
            if (cartella / file).exists():
                os.environ[variabile] = str(cartella)
                break


def apri_cartella(cartella: Path) -> None:
    if sys.platform == "darwin":
        subprocess.Popen(["open", str(cartella)])
    elif os.name == "nt":
        os.startfile(str(cartella))  # type: ignore[attr-defined]
    else:
        subprocess.Popen(["xdg-open", str(cartella)])


def avvia() -> int:
    prepara_tcl()
    try:
        import tkinter as tk
        from tkinter import filedialog, ttk
    except ImportError:
        print("Errore: manca tkinter, necessario per la finestra. Vedi references/installazione.md.")
        return 5

    finestra = tk.Tk()
    finestra.title("Ottimizza scansioni")
    finestra.minsize(640, 520)
    scelti: list[str] = []
    righe: queue.Queue = queue.Queue()

    corpo = ttk.Frame(finestra, padding=12)
    corpo.pack(fill="both", expand=True)

    ttk.Label(corpo, text="1. Scegli le foto o il PDF di scansione. Le pagine seguono l'ordine dell'elenco;\n    i file scelti insieme vengono messi in ordine di nome.").pack(anchor="w")
    elenco = tk.Listbox(corpo, height=6)
    elenco.pack(fill="x", pady=(4, 4))
    pulsanti = ttk.Frame(corpo)
    pulsanti.pack(anchor="w")

    def aggiorna_elenco():
        elenco.delete(0, "end")
        for f in scelti:
            elenco.insert("end", Path(f).name)

    def aggiungi_file():
        nomi = filedialog.askopenfilenames(
            title="Scegli foto o PDF",
            filetypes=[("Foto e PDF", " ".join("*" + e for e in ESTENSIONI)), ("Tutti i file", "*")])
        scelti.extend(sorted((n for n in nomi if n not in scelti), key=ordine_naturale))
        aggiorna_elenco()

    def aggiungi_cartella():
        c = filedialog.askdirectory(title="Scegli la cartella con le foto")
        if c and c not in scelti:
            scelti.append(c)
            aggiorna_elenco()

    def svuota():
        scelti.clear()
        aggiorna_elenco()

    ttk.Button(pulsanti, text="Aggiungi file…", command=aggiungi_file).pack(side="left")
    ttk.Button(pulsanti, text="Aggiungi cartella…", command=aggiungi_cartella).pack(side="left", padx=6)
    ttk.Button(pulsanti, text="Svuota", command=svuota).pack(side="left")

    def tendina(etichetta, voci):
        ttk.Label(corpo, text=etichetta).pack(anchor="w", pady=(10, 0))
        var = tk.StringVar(value=voci[0][1])
        ttk.Combobox(corpo, textvariable=var, values=[v for _, v in voci], state="readonly",
                     width=60).pack(anchor="w")
        return lambda: next(k for k, v in voci if v == var.get())

    profilo = tendina("2. Profilo", PROFILI)
    rito = tendina("3. Rito (controlla il peso massimo del deposito)", RITI)
    modalita = tendina("4. Colore (solo per il profilo Deposito)", MODALITA)

    con_anteprima = tk.BooleanVar(value=True)
    senza_ritaglio = tk.BooleanVar(value=False)
    ttk.Checkbutton(corpo, text="Mostra l'anteprima prima/dopo", variable=con_anteprima).pack(anchor="w", pady=(10, 0))
    ttk.Checkbutton(corpo, text="Non ritagliare il foglio (tieni la foto intera)",
                    variable=senza_ritaglio).pack(anchor="w")
    cerca_bordi = tk.BooleanVar(value=False)
    ttk.Checkbutton(corpo, text="Il PDF contiene foto (es. scansioni di WhatsApp): cerca i bordi del foglio",
                    variable=cerca_bordi).pack(anchor="w")

    azioni = ttk.Frame(corpo)
    azioni.pack(anchor="w", pady=10)
    pulsante = ttk.Button(azioni, text="Ottimizza")
    pulsante.pack(side="left")
    apri = ttk.Button(azioni, text="Apri la cartella del risultato", state="disabled")
    apri.pack(side="left", padx=6)

    stato = ttk.Label(corpo, text="")
    stato.pack(anchor="w")
    barra = ttk.Progressbar(corpo, mode="indeterminate")
    barra.pack(fill="x", pady=(2, 6))

    uscita = tk.Text(corpo, height=12, wrap="word", state="disabled")
    uscita.pack(fill="both", expand=True)
    ttk.Label(corpo, text="Prima di depositare, confronta a vista ogni pagina con l'originale.").pack(anchor="w", pady=(6, 0))

    def scrivi(testo: str):
        uscita.configure(state="normal")
        uscita.insert("end", testo)
        uscita.see("end")
        uscita.configure(state="disabled")

    def lavora(argv):
        try:
            # stdin chiuso e nessuna console: con pythonw su Windows l'handle ereditato
            # può non essere valido, e una finestra nera spaventerebbe l'utente.
            extra = {"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {}
            p = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                 stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                                 errors="replace", cwd=str(QUI), **extra)
            for riga in p.stdout:
                righe.put(riga)
            righe.put(("fine", p.wait()))
        except OSError:
            righe.put(("fine", 1))

    def controlla_coda():
        try:
            while True:
                v = righe.get_nowait()
                if isinstance(v, tuple):
                    codice = v[1]
                    barra.stop()
                    stato.configure(text="Fatto." if codice == 0 else "Non completato: leggi il messaggio qui sotto.")
                    scrivi("\nCompletato.\n" if codice == 0 else f"\nNon completato (codice {codice}).\n")
                    pulsante.configure(state="normal", text="Ottimizza")
                    if codice == 0:
                        apri.configure(state="normal")
                    return
                scrivi(v)
                fine_pagine = re.match(r"pagina (\d+)/(\d+) elaborata", v)
                if fine_pagine and fine_pagine.group(1) == fine_pagine.group(2):
                    stato.configure(text="Pagine pronte. Ora riconoscimento del testo e controlli: "
                                         "può richiedere qualche minuto…")
        except queue.Empty:
            pass
        finestra.after(150, controlla_coda)

    def ottimizza():
        if not scelti:
            scrivi("Scegli prima almeno un file.\n")
            return
        argv = comando(list(scelti), profilo(), rito(), modalita(), con_anteprima.get(), senza_ritaglio.get(),
                       cerca_bordi=cerca_bordi.get())
        uscita.configure(state="normal")
        uscita.delete("1.0", "end")
        uscita.configure(state="disabled")
        if cerca_bordi.get() and (profilo() == "conserva" or senza_ritaglio.get()):
            scrivi("Nota: «cerca i bordi» non si usa con il profilo Conserva né con «Non ritagliare»: "
                   "non viene applicato.\n")
        pulsante.configure(state="disabled", text="In corso…")
        apri.configure(state="disabled")
        stato.configure(text="Elaborazione in corso: può richiedere qualche minuto…")
        barra.start(12)
        primo = Path(scelti[0])
        apri.configure(command=lambda: apri_cartella(primo if primo.is_dir() else primo.parent))
        threading.Thread(target=lavora, args=(argv,), daemon=True).start()
        finestra.after(150, controlla_coda)

    def chiudi():
        # Durante il lavoro la finestra non si chiude: interrompere a metà lascerebbe
        # file temporanei e un PDF incompleto. ottimizza.py pulisce da sé alla fine.
        if str(pulsante["state"]) == "disabled":
            scrivi("\nAttendi la fine dell'elaborazione prima di chiudere la finestra.\n")
            return
        finestra.destroy()

    pulsante.configure(command=ottimizza)
    finestra.protocol("WM_DELETE_WINDOW", chiudi)
    finestra.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(avvia())

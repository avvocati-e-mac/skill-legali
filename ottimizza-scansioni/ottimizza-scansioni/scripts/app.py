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
import time
from pathlib import Path

QUI = Path(__file__).resolve().parent
OTTIMIZZA = QUI / "ottimizza.py"
ANGOLI = QUI / "angoli.py"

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
            cerca_bordi: bool = False, analizza: bool = False,
            pagine_grigio: list[int] | None = None, pagine_colore: list[int] | None = None,
            python: str | None = None) -> list[str]:
    """La riga di comando di ottimizza.py che corrisponde alle scelte della finestra."""
    if not file:
        raise ValueError("nessun file scelto")
    if analizza:   # solo misure e consigli: nessun file, nessuna altra opzione
        return [python or sys.executable, str(OTTIMIZZA), *file, "--analizza"]
    argv = [python or sys.executable, str(OTTIMIZZA), *file, "--profilo", profilo, "--rito", rito]
    # «conserva» e i profili a modalità fissa non accettano una modalità forzata.
    if modalita != "auto" and profilo in ("deposito",):
        argv += ["--modalita", modalita]
    if profilo == "deposito":   # colore per pagina: solo dove il profilo lo consente
        for n in sorted(set(pagine_grigio or [])):
            argv += ["--modalita-pagina", f"{n}:grigio"]
        for n in sorted(set(pagine_colore or []) - set(pagine_grigio or [])):
            argv += ["--modalita-pagina", f"{n}:colore"]
    if senza_ritaglio and profilo != "conserva":
        argv.append("--senza-ritaglio")
    if cerca_bordi and profilo != "conserva" and not senza_ritaglio:
        argv.append("--cerca-bordi")
    if senza_ocr:
        argv.append("--senza-ocr")
    if anteprima:
        argv.append("--anteprima")
    return argv


def comando_angoli(file: list[str], python: str | None = None) -> list[str]:
    """angoli.py sui soli file (foto o PDF): le cartelle non si aprono una pagina alla volta."""
    scelti = [f for f in file if Path(f).is_file()]
    if not scelti:
        raise ValueError("nessun file: scegli le foto o il PDF, non una cartella")
    return [python or sys.executable, str(ANGOLI), *scelti]


def pagine_da_testo(testo: str) -> list[int]:
    """«1, 3-5» -> [1, 3, 4, 5]. ValueError se il testo non è un elenco di pagine."""
    pagine: set[int] = set()
    for pezzo in re.split(r"[,;\s]+", testo.strip()):
        if not pezzo:
            continue
        m = re.fullmatch(r"(\d{1,4})(?:[-–](\d{1,4}))?", pezzo)
        if not m:
            raise ValueError(f"«{pezzo}» non è un numero di pagina")
        a, b = int(m.group(1)), int(m.group(2) or m.group(1))
        if a < 1 or b < a or b - a > 2000:
            raise ValueError(f"«{pezzo}» non è un intervallo valido")
        pagine.update(range(a, b + 1))
    return sorted(pagine)


def pagine_da_testo_o_vuoto(testo: str) -> list[int]:
    try:
        return pagine_da_testo(testo)
    except ValueError:
        return []


def consigli_senza_pagine_a_colori(c: dict, testo_colore: str) -> dict:
    """Le pagine che l'utente ha già scelto a colori restano a colori: non si consigliano in grigio."""
    gia = set(pagine_da_testo_o_vuoto(testo_colore))
    return {**c, "grigio": [n for n in c.get("grigio", []) if n not in gia]} if c else c


def tempo_rimanente(trascorso: float, fatte: int, tutte: int) -> float:
    """Secondi stimati alla fine, dal ritmo tenuto finora."""
    return max(0.0, trascorso / max(1, fatte) * (tutte - fatte))


SECONDI_PER_PAGINA = 20.0   # stima iniziale dell'analisi; poi si usa il ritmo misurato


def conta_pagine_rapido(percorsi: list[str]) -> int | None:
    """Pagine dei file scelti, con gli stessi filtri dell'elaborazione (risultati già prodotti
    esclusi, TIFF a più pagine contati per pagina). None se non si riesce a contarle."""
    try:
        import ottimizza  # noqa: PLC0415
        m = ottimizza._importa_dipendenze()
        return ottimizza.conta_pagine(ottimizza.raccogli_ingressi(list(percorsi)), m)
    except Exception:  # noqa: BLE001 - file illeggibili, cartelle inaccessibili: niente previsione
        return None


def file_con_angoli(percorsi: list[str]) -> list[Path]:
    """I file scelti (non le cartelle) che hanno angoli indicati a mano salvati accanto."""
    return [p for p in map(Path, percorsi)
            if p.is_file() and p.with_name(p.name + ".angoli.json").is_file()]


def risultato_attuale(risultati: dict, richiesta: int) -> tuple[bool, int | None]:
    """Il conteggio dell'ultima richiesta, se è arrivato; i conteggi vecchi si scartano."""
    for vecchia in [k for k in list(risultati) if k < richiesta]:
        risultati.pop(vecchia, None)
    if richiesta in risultati:
        return True, risultati.pop(richiesta)
    return False, None


def testo_pulsante_analizza(pagine: int | None, secondi_per_pagina: float) -> str:
    """«Analizza (circa 2 min)»: quanto aspettarsi prima di premere."""
    if not pagine:
        return "Analizza (consiglia le opzioni)"
    s = int(round(pagine * secondi_per_pagina))
    durata = f"circa {max(s, 5)} s" if s < 60 else f"circa {round(s / 60)} min"
    return f"Analizza ({pagine} {'pagina' if pagine == 1 else 'pagine'}, {durata})"


def descrivi_passo(fase: str | None, pagina: str | None, totale: str | None) -> str:
    """«pagina 3 di 6 (controllo dei bordi) – »: dove è arrivata l'analisi."""
    if not fase:
        return ""
    cosa = "controllo dei bordi" if fase == "bordi" else "prova dei colori"
    return f"{cosa}, pagina {pagina} di {totale} – "


def testo_rimanente(secondi: float) -> str:
    s = int(round(secondi))
    if s <= 0:
        return "quasi finito…"
    if s < 60:
        return f"circa {s} s rimanenti"
    return f"circa {s // 60} min {s % 60:02d} s rimanenti"


def pagine_senza_foglio(testo: str) -> tuple[int, int] | None:
    """Dall'analisi: (pagine in cui il foglio non è stato trovato, pagine provate), o None."""
    m = re.search(r"Bordi del foglio trovati \(pagine senza angoli a mano\): (\d+) su (\d+)", testo)
    if not m:
        return None
    trovate, provate = int(m.group(1)), int(m.group(2))
    return provate - trovate, provate


def consigli_da_riepilogo(testo: str) -> dict:
    """Dalla riga «Opzioni consigliate: ...» dell'analisi, le scelte da precompilare."""
    for riga in testo.splitlines():
        if riga.startswith("Opzioni consigliate:"):
            return {"bn": "--modalita bn" in riga, "tutto_grigio": "--modalita grigio" in riga,
                    "cerca_bordi": "--cerca-bordi" in riga,
                    "grigio": [int(n) for n in re.findall(r"--modalita-pagina (\d+):grigio", riga)]}
    return {}


def scelte_da_consigli(c: dict, profilo: str, senza_ritaglio: bool) -> tuple[str | None, bool | None, str]:
    """Cosa precompilare dopo l'analisi: (colore o None, cerca bordi o None, messaggio).
    None = da non toccare, perché l'opzione non vale con le scelte attuali."""
    if not c:
        return None, None, "Analisi senza consigli: controlla il messaggio qui sotto."
    applicati, esclusi = [], []
    colore = None
    grigio_tutto = c.get("tutto_grigio", False)
    if profilo == "deposito":
        colore = "bn" if c["bn"] else "grigio" if grigio_tutto else "auto"
    elif c["bn"] or grigio_tutto:
        esclusi.append(("bianco e nero" if c["bn"] else "grigio") + " (solo con il profilo Deposito)")
    bordi = None
    if profilo != "conserva" and not senza_ritaglio:
        bordi = c["cerca_bordi"]
    elif c["cerca_bordi"]:
        esclusi.append("cerca i bordi (non con Conserva né con «Non ritagliare»)")
    if c["bn"] and colore == "bn":
        applicati.append("bianco e nero")
        if c.get("grigio"):
            applicati.append("in grigio le pagine " + ", ".join(map(str, c["grigio"])))
    if grigio_tutto and colore == "grigio":
        applicati.append("grigio per tutte le pagine")
    if c["cerca_bordi"] and bordi:
        applicati.append("cerca i bordi")
    msg = ("Impostato dall'analisi: " + ", ".join(applicati) + "." if applicati
           else "Nessuna modifica applicata." if esclusi else "L'analisi non consiglia modifiche.")
    if esclusi:
        msg += " Consigliato ma non applicabile qui: " + "; ".join(esclusi) + "."
    return colore, bordi, msg + " Controlla e premi Ottimizza."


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
        from tkinter import filedialog, messagebox, ttk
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

    ritmo = [SECONDI_PER_PAGINA]   # secondi a pagina misurati nell'ultima analisi
    previsione = {"richiesta": 0, "risultati": {}}

    def aggiorna_previsione():
        # Il conteggio apre i PDF: lo si fa in un thread, per non bloccare la finestra.
        previsione["richiesta"] += 1
        numero, elenco_file = previsione["richiesta"], list(scelti)
        analizza.configure(text=testo_pulsante_analizza(None, ritmo[0]))
        if not elenco_file:
            return

        def conta():
            # Ogni conteggio scrive sotto il proprio numero: uno vecchio che finisce dopo
            # non può coprire quello dell'elenco attuale.
            previsione["risultati"][numero] = conta_pagine_rapido(elenco_file)

        threading.Thread(target=conta, daemon=True).start()

    def controlla_previsione():
        trovato, pagine = risultato_attuale(previsione["risultati"], previsione["richiesta"])
        if trovato:
            analizza.configure(text=testo_pulsante_analizza(pagine, ritmo[0]))
        # Il file degli angoli può essere tolto anche dal Finder: il pulsante si aggiorna da sé.
        aggiorna_togli()
        finestra.after(1000, controlla_previsione)

    def aggiorna_elenco():
        elenco.delete(0, "end")
        for f in scelti:
            elenco.insert("end", Path(f).name)
        aggiorna_previsione()
        aggiorna_togli()

    def occupato() -> bool:
        # Durante il lavoro l'elenco non cambia: i consigli dell'analisi valgono per questi file.
        return str(pulsante["state"]) == "disabled"

    def aggiungi_file():
        if occupato():
            return
        nomi = filedialog.askopenfilenames(
            title="Scegli foto o PDF",
            filetypes=[("Foto e PDF", " ".join("*" + e for e in ESTENSIONI)), ("Tutti i file", "*")])
        scelti.extend(sorted((n for n in nomi if n not in scelti), key=ordine_naturale))
        aggiorna_elenco()

    def aggiungi_cartella():
        if occupato():
            return
        c = filedialog.askdirectory(title="Scegli la cartella con le foto")
        if c and c not in scelti:
            scelti.append(c)
            aggiorna_elenco()

    def svuota():
        if occupato():
            return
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
        leggi = lambda: next(k for k, v in voci if v == var.get())  # noqa: E731
        leggi.imposta = lambda chiave: var.set(next(v for k, v in voci if k == chiave))
        return leggi

    profilo = tendina("2. Profilo", PROFILI)
    rito = tendina("3. Rito (controlla il peso massimo del deposito)", RITI)
    modalita = tendina("4. Colore (solo per il profilo Deposito)", MODALITA)
    riga_pagine = ttk.Frame(corpo)
    riga_pagine.pack(anchor="w", pady=(4, 0))
    ttk.Label(riga_pagine, text="Pagine in grigio:").pack(side="left")
    campo_grigio = tk.StringVar()
    ttk.Entry(riga_pagine, textvariable=campo_grigio, width=14).pack(side="left", padx=(4, 12))
    ttk.Label(riga_pagine, text="Pagine a colori:").pack(side="left")
    campo_colore = tk.StringVar()
    ttk.Entry(riga_pagine, textvariable=campo_colore, width=14).pack(side="left", padx=4)
    ttk.Label(corpo, text="es. «1, 3-4»: valgono sulle altre scelte di colore (solo profilo Deposito)").pack(anchor="w")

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
    analizza = ttk.Button(azioni, text="Analizza (consiglia le opzioni)")
    analizza.pack(side="left")
    pulsante = ttk.Button(azioni, text="Ottimizza")
    pulsante.pack(side="left", padx=6)
    apri = ttk.Button(azioni, text="Apri la cartella del risultato", state="disabled")
    apri.pack(side="left")
    copia = ttk.Button(azioni, text="Copia il riepilogo")
    copia.pack(side="left", padx=6)
    angoli = ttk.Button(pulsanti, text="Indica gli angoli a mano…")
    angoli.pack(side="left", padx=6)
    togli = ttk.Button(pulsanti, text="Togli gli angoli salvati", state="disabled")
    togli.pack(side="left")
    in_analisi = [False]
    testo_lavoro: list[str] = []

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
                    conto[0] = None
                    barra.stop()
                    barra.configure(mode="determinate", value=100 if codice == 0 else 0)
                    pulsante.configure(state="normal", text="Ottimizza")
                    if codice == 0 and in_analisi[0] is True and conto[3]:
                        ritmo[0] = max(1.0, (time.monotonic() - conto[1]) / conto[3])
                    analizza.configure(state="normal")
                    aggiorna_previsione()
                    aggiorna_togli()
                    angoli.configure(state="normal")
                    if codice != 0 and in_analisi[0] == "angoli":
                        stato.configure(text="Nessun angolo salvato: leggi il messaggio qui sotto.")
                    elif codice != 0:
                        stato.configure(text="Non completato: leggi il messaggio qui sotto.")
                        scrivi(f"\nNon completato (codice {codice}).\n")
                    elif in_analisi[0] == "angoli":
                        stato.configure(text="Angoli registrati: ora premi Ottimizza (senza «Non ritagliare»).")
                    elif in_analisi[0]:
                        mancanti = pagine_senza_foglio("".join(testo_lavoro))
                        c = consigli_senza_pagine_a_colori(consigli_da_riepilogo("".join(testo_lavoro)),
                                                           campo_colore.get())
                        colore, bordi, msg = scelte_da_consigli(c, profilo(), senza_ritaglio.get())
                        if colore is not None:
                            modalita.imposta(colore)
                            campo_grigio.set(", ".join(map(str, c.get("grigio", []))) if colore == "bn" else "")
                        if bordi is not None:
                            cerca_bordi.set(bordi)
                        stato.configure(text=msg)
                        # Si chiede sempre: il programma non sa se il PDF contiene foto, e la
                        # casella «contiene foto» si dimentica facilmente (prova reale).
                        if mancanti and mancanti[0] > 0 \
                                and profilo() != "conserva" and not senza_ritaglio.get():
                            finestra.after(100, lambda n=mancanti: proponi_angoli(*n))
                    else:
                        stato.configure(text="Fatto.")
                        scrivi("\nCompletato.\n")
                        apri.configure(state="normal")
                    return
                testo_lavoro.append(v)
                passo = re.match(r"analisi (\d+)/(\d+)(?: (bordi|pesi) (\d+)/(\d+))?$", v.strip())
                if passo:   # conto alla rovescia: non va nel riepilogo
                    testo_lavoro.pop()
                    fatte, tutte = int(passo.group(1)), int(passo.group(2))
                    barra.stop()
                    barra.configure(mode="determinate", value=100 * fatte / max(1, tutte))
                    conto[0] = time.monotonic() + tempo_rimanente(time.monotonic() - conto[1], fatte, tutte)
                    conto[2] = descrivi_passo(passo.group(3), passo.group(4), passo.group(5))
                    conto[3] = int(passo.group(5) or 0)
                    continue
                scrivi(v)
                fine_pagine = re.match(r"pagina (\d+)/(\d+) elaborata", v)
                if fine_pagine and fine_pagine.group(1) == fine_pagine.group(2):
                    stato.configure(text="Pagine pronte. Ora riconoscimento del testo e controlli: "
                                         "può richiedere qualche minuto…")
        except queue.Empty:
            pass
        finestra.after(150, controlla_coda)

    conto: list = [None, 0.0, "", 0]   # [fine stimata, inizio, pagina, pagine totali]: conto alla rovescia dell'analisi

    def scandisci():
        if conto[0] is not None:
            stato.configure(text="Analisi in corso: " + conto[2] + testo_rimanente(conto[0] - time.monotonic()))
        finestra.after(1000, scandisci)

    finestra.after(1000, scandisci)
    finestra.after(300, controlla_previsione)

    def ottimizza(solo_analisi: bool = False):
        if not scelti:
            scrivi("Scegli prima almeno un file.\n")
            return
        try:
            grigio, colore = pagine_da_testo(campo_grigio.get()), pagine_da_testo(campo_colore.get())
        except ValueError as e:
            scrivi(f"Pagine indicate non valide: {e}.\n")
            return
        doppie = sorted(set(grigio) & set(colore))
        if doppie:
            scrivi("Le pagine " + ", ".join(map(str, doppie)) + " sono sia in «Pagine in grigio» sia in "
                   "«Pagine a colori»: tienile in uno solo dei due campi.\n")
            return
        argv = comando(list(scelti), profilo(), rito(), modalita(), con_anteprima.get(), senza_ritaglio.get(),
                       cerca_bordi=cerca_bordi.get(), analizza=solo_analisi,
                       pagine_grigio=grigio, pagine_colore=colore)
        in_analisi[0] = solo_analisi
        testo_lavoro.clear()
        uscita.configure(state="normal")
        uscita.delete("1.0", "end")
        uscita.configure(state="disabled")
        if (grigio or colore) and profilo() != "deposito" and not solo_analisi:
            scrivi("Nota: il colore per pagina vale solo con il profilo Deposito: non viene applicato.\n")
        if not solo_analisi and cerca_bordi.get() and (profilo() == "conserva" or senza_ritaglio.get()):
            scrivi("Nota: «cerca i bordi» non si usa con il profilo Conserva né con «Non ritagliare»: "
                   "non viene applicato.\n")
        pulsante.configure(state="disabled", text="In corso…")
        analizza.configure(state="disabled")
        angoli.configure(state="disabled")
        togli.configure(state="disabled")
        apri.configure(state="disabled")
        stato.configure(text="Analisi in corso: prova tutte le pagine, può richiedere qualche minuto…" if solo_analisi
                        else "Elaborazione in corso: può richiedere qualche minuto…")
        barra.configure(mode="indeterminate", value=0)
        barra.start(12)
        conto[0], conto[1], conto[2], conto[3] = None, time.monotonic(), "", 0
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

    def copia_riepilogo():
        finestra.clipboard_clear()
        finestra.clipboard_append(uscita.get("1.0", "end").strip())
        stato.configure(text="Riepilogo copiato: puoi incollarlo dove vuoi.")

    def indica_angoli():
        if not scelti or occupato():
            scrivi("Scegli prima le foto o il PDF.\n")
            return
        try:
            argv = comando_angoli(list(scelti))
        except ValueError as e:
            scrivi(f"{e}.\n")
            return
        in_analisi[0] = "angoli"
        testo_lavoro.clear()
        uscita.configure(state="normal")
        uscita.delete("1.0", "end")
        uscita.configure(state="disabled")
        pulsante.configure(state="disabled", text="In corso…")
        analizza.configure(state="disabled")
        angoli.configure(state="disabled")
        togli.configure(state="disabled")
        apri.configure(state="disabled")
        stato.configure(text="Si apre una finestra per ogni foto o pagina: trascina i 4 cerchi sugli angoli "
                             "del foglio, Invio salva, Esc salta.")
        barra.configure(mode="indeterminate", value=0)
        barra.start(12)
        threading.Thread(target=lavora, args=(argv,), daemon=True).start()
        finestra.after(150, controlla_coda)

    pulsante.configure(command=ottimizza)
    angoli.configure(command=indica_angoli)

    def proponi_angoli(non_trovate: int, totale: int):
        # Prova reale: il foglio non veniva trovato e l'utente non sapeva che fare.
        if occupato():
            return
        if messagebox.askyesno(
                "Foglio non trovato",
                f"Il foglio non è stato trovato in {non_trovate} pagine su {totale}.\n\nSe sono foto "
                "(telefono, WhatsApp) con il foglio storto o il tavolo ai bordi, puoi indicare gli "
                "angoli a mano. Se è una scansione normale, rispondi No.\n\nVuoi indicare gli angoli ora?",
                parent=finestra):
            indica_angoli()

    def aggiorna_togli():
        togli.configure(state="normal" if file_con_angoli(list(scelti)) and not occupato() else "disabled")

    def togli_angoli_salvati():
        con = file_con_angoli(list(scelti))
        if not con or occupato():
            return
        if not messagebox.askyesno("Togli gli angoli salvati",
                                   f"Togliere gli angoli indicati a mano per {len(con)} file? "
                                   "Le prossime elaborazioni cercheranno di nuovo il foglio da sole.",
                                   parent=finestra):
            return
        import angoli as modulo_angoli  # noqa: PLC0415
        try:
            n = modulo_angoli.togli_angoli(con)
            stato.configure(text=f"Angoli salvati tolti per {n} file.")
        except OSError:
            stato.configure(text="Non è stato possibile togliere gli angoli salvati.")
        aggiorna_togli()

    togli.configure(command=togli_angoli_salvati)
    analizza.configure(command=lambda: ottimizza(solo_analisi=True))
    copia.configure(command=copia_riepilogo)
    finestra.protocol("WM_DELETE_WINDOW", chiudi)
    finestra.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(avvia())

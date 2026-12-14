"""Indica a mano i 4 angoli del foglio, quando il programma non li trova da solo.

Uso:  python angoli.py FOTO_O_PDF [FOTO_O_PDF ...]

Per un PDF (per esempio una scansione di WhatsApp) le pagine si aprono una alla volta:
gli angoli di tutte le pagine finiscono in «<file>.pdf.angoli.json».

Si apre una finestra sul computer dell'avvocato, una foto alla volta:
- clic vicino a un angolo per spostarlo, oppure trascinalo;
- Invio salva e passa alla foto successiva;
- Esc salta la foto senza salvare.

Gli angoli vengono salvati in «<foto>.angoli.json», accanto alla foto, che non viene
modificata. ottimizza.py usa questo file da solo, se lo trova. La finestra è per
l'avvocato: l'assistente non vede l'immagine. Sul terminale vengono stampati solo
dei numeri. Tutto resta sul computer.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import sys
import tempfile
from pathlib import Path


def file_angoli(foto: Path) -> Path:
    return foto.with_name(foto.name + ".angoli.json")


def _impronta(foto: Path) -> str:
    h = hashlib.sha256()
    with open(foto, "rb") as f:
        for blocco in iter(lambda: f.read(1 << 20), b""):
            h.update(blocco)
    return h.hexdigest()


def leggi_angoli(foto: Path, larghezza: int | None = None, altezza: int | None = None):
    """(angoli, avviso). Angoli salvati per questa foto, oppure None con il motivo.

    Il file vale solo per la foto con cui è stato creato: impronta e dimensioni devono
    coincidere. Un file senza impronta non si usa."""
    f = file_angoli(foto)
    if not f.is_file():
        return None, None
    rifai = "rifalli con angoli.py"
    try:
        dati = json.loads(f.read_text(encoding="utf-8"))
        punti = [[float(x), float(y)] for x, y in dati["angoli"]]
        if len(punti) != 4:
            raise ValueError
    except (ValueError, KeyError, TypeError, OSError):
        return None, f"file degli angoli illeggibile: {rifai}"
    info = dati.get("foto")
    if not isinstance(info, dict) or not isinstance(info.get("sha256"), str):
        return None, f"file degli angoli senza l'impronta della foto: {rifai}"
    if info["sha256"] != _impronta(foto):
        return None, f"angoli salvati per una versione diversa della foto: {rifai}"
    if larghezza and (info.get("larghezza"), info.get("altezza")) != (larghezza, altezza):
        return None, f"angoli salvati per dimensioni diverse della foto: {rifai}"
    return punti, None


def leggi_angoli_pdf(pdf: Path, pagina: int, larghezza: int, altezza: int):
    """(angoli, avviso) per una pagina del PDF (da 1), riportati alle dimensioni attuali.

    Valgono solo per il PDF con cui sono stati creati (impronta). Le coordinate si
    riscalano se la pagina è stata resa con un'altra risoluzione."""
    f = file_angoli(pdf)
    if not f.is_file():
        return None, None
    rifai = "rifalli con angoli.py"
    try:
        dati = json.loads(f.read_text(encoding="utf-8"))
        impronta = dati["pdf"]["sha256"]
        voce = dati["pagine"].get(str(pagina))
    except (ValueError, KeyError, TypeError, AttributeError, OSError):
        return None, f"file degli angoli illeggibile: {rifai}"
    if not isinstance(impronta, str) or impronta != _impronta(pdf):
        return None, f"angoli salvati per una versione diversa del PDF: {rifai}"
    if voce is None:
        return None, None
    try:
        w0, h0 = float(voce["larghezza"]), float(voce["altezza"])
        if not (math.isfinite(w0) and math.isfinite(h0) and w0 > 0 and h0 > 0):
            raise ValueError
        punti = [[float(x) * larghezza / w0, float(y) * altezza / h0] for x, y in voce["angoli"]]
        if len(punti) != 4 or abs(w0 / h0 - larghezza / altezza) > 0.01 \
                or not all(math.isfinite(c) for p in punti for c in p):
            raise ValueError
    except (ValueError, KeyError, TypeError, ZeroDivisionError, OverflowError):
        return None, f"angoli di questa pagina non validi: {rifai}"
    return punti, None


def togli_angoli(percorsi) -> int:
    """Cancella i file degli angoli dei file indicati. Restituisce quanti ne ha tolti."""
    tolti = 0
    for p in map(Path, percorsi):
        f = file_angoli(p)
        if f.is_file() and not f.is_symlink():
            f.unlink()
            tolti += 1
    return tolti


def _scrivi_json(destinazione: Path, dati: dict) -> None:
    """Scrive in un file temporaneo e poi lo sostituisce: non segue collegamenti simbolici."""
    fd, tmp = tempfile.mkstemp(dir=destinazione.parent, prefix=".angoli-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as out:
            json.dump(dati, out, indent=1)
        os.replace(tmp, destinazione)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def salva_angoli_pdf(pdf: Path, pagine: dict[int, tuple[list, int, int]]) -> None:
    """Le pagine nuove sostituiscono le vecchie; quelle saltate questa volta restano, se il
    file precedente vale per lo stesso PDF."""
    impronta = _impronta(pdf)
    voci: dict = {}
    try:
        vecchio = json.loads(file_angoli(pdf).read_text(encoding="utf-8"))
        if vecchio["pdf"]["sha256"] == impronta and isinstance(vecchio["pagine"], dict):
            voci = dict(vecchio["pagine"])
    except (OSError, ValueError, KeyError, TypeError):
        pass
    voci.update({str(n): {"angoli": p, "larghezza": w, "altezza": h} for n, (p, w, h) in pagine.items()})
    _scrivi_json(file_angoli(pdf), {"pdf": {"sha256": impronta}, "pagine": voci})


def salva_angoli(foto: Path, punti, larghezza: int, altezza: int) -> None:
    """Scrive in un file temporaneo e poi lo sostituisce: non segue collegamenti simbolici."""
    dati = {"angoli": punti, "foto": {"sha256": _impronta(foto), "larghezza": larghezza, "altezza": altezza}}
    fd, tmp = tempfile.mkstemp(dir=foto.parent, prefix=".angoli-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as out:
            json.dump(dati, out, indent=1)
        os.replace(tmp, file_angoli(foto))
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def _proposta(rgb):
    """Angoli iniziali: quelli trovati dal programma, altrimenti la foto intera.

    Prova reale: con un riquadro rientrato del 10%, Invio senza spostare i cerchi tagliava
    titoli ed etichette ai margini. La foto intera, accettata così com'è, non taglia nulla."""
    h, w = rgb.shape[:2]
    try:
        import ottimizza  # noqa: PLC0415
        m = ottimizza._importa_dipendenze()
        bgr = m["cv2"].cvtColor(rgb, m["cv2"].COLOR_RGB2BGR)
        t = ottimizza.trova_pagina(bgr, m)
        if not t["trovata"]:
            t = ottimizza.trova_pagina_docaligner(bgr, m) or t
        if t["trovata"]:
            return [[float(x), float(y)] for x, y in t["angoli"]]
    except Exception:  # noqa: BLE001
        pass
    return [[0.0, 0.0], [float(w), 0.0], [float(w), float(h)], [0.0, float(h)]]


def scegli(foto: Path):
    import ottimizza  # noqa: PLC0415
    img = ottimizza.prima_pagina_rgb(foto)
    salvati, _ = leggi_angoli(foto, *img.size)
    return scegli_immagine(img, iniziali=salvati)


def scegli_immagine(img, titolo: str = "Angoli del foglio - Invio salva, Esc salta", iniziali=None):
    """Finestra sull'immagine (PIL, RGB): (angoli, larghezza, altezza) oppure None se saltata."""
    from app import prepara_tcl  # noqa: PLC0415  (Python di uv in un ambiente dedicato)
    prepara_tcl()
    import tkinter as tk  # noqa: PLC0415
    import numpy as np  # noqa: PLC0415
    from PIL import ImageTk  # noqa: PLC0415

    w, h = img.size
    radice = tk.Tk()
    radice.title(titolo)
    # Spazio per le istruzioni in alto e i pulsanti in basso.
    schermo_w, schermo_h = radice.winfo_screenwidth() * 0.9, radice.winfo_screenheight() * 0.72
    s = min(schermo_w / w, schermo_h / h, 1.0)
    # Cornice grigia intorno alla foto: gli angoli si possono portare anche fuori,
    # quando il foglio esce dall'inquadratura (la parte mancante diventerà bianca).
    import ottimizza  # noqa: PLC0415
    s = s / (1 + 2 * ottimizza.MARGINE_ANGOLI * 0.9)
    vista = img.resize((max(1, int(w * s)), max(1, int(h * s))))
    bordo = int(ottimizza.MARGINE_ANGOLI * 0.9 * max(vista.width, vista.height))
    foto_tk = ImageTk.PhotoImage(vista)
    # Prova reale: i comandi (Invio, Esc) scritti in piccolo in fondo non si notavano.
    tk.Label(radice, text="Trascina i 4 cerchi sugli angoli del foglio", font=("Helvetica", 18, "bold")
             ).pack(pady=(10, 0))
    tk.Label(radice, text="Se il foglio esce dalla foto, porta i cerchi nella cornice grigia: "
                          "la parte mancante diventerà bianca.", font=("Helvetica", 13)).pack(pady=(2, 8))
    tela = tk.Canvas(radice, width=vista.width + 2 * bordo, height=vista.height + 2 * bordo,
                     highlightthickness=0, background="#606060")
    tela.pack()
    tela.create_image(bordo, bordo, anchor="nw", image=foto_tk)
    comandi = tk.Frame(radice)
    comandi.pack(pady=10)
    # Si riparte dagli angoli già salvati, se ci sono: così si vede il ritaglio in uso.
    partenza = iniziali if iniziali is not None else _proposta(np.array(img))
    punti = [[x * s + bordo, y * s + bordo] for x, y in partenza]
    esito = {"salva": False}
    attivo = {"i": None}

    def disegna():
        tela.delete("segno")
        piatti = [c for p in punti for c in p]
        tela.create_polygon(*piatti, outline="#00c000", fill="", width=2, tags="segno")
        for x, y in punti:
            tela.create_oval(x - 14, y - 14, x + 14, y + 14, outline="red", fill="yellow", width=4,
                             tags="segno")

    def premi(ev):
        d = [((x - ev.x) ** 2 + (y - ev.y) ** 2) for x, y in punti]
        attivo["i"] = d.index(min(d))
        trascina(ev)

    def trascina(ev):
        if attivo["i"] is not None:
            punti[attivo["i"]] = [min(max(ev.x, 0), vista.width + 2 * bordo),
                                  min(max(ev.y, 0), vista.height + 2 * bordo)]
            disegna()

    def fine(salva):
        esito["salva"] = salva
        radice.destroy()

    tela.bind("<Button-1>", premi)
    tela.bind("<B1-Motion>", trascina)
    tela.bind("<ButtonRelease-1>", lambda ev: attivo.update(i=None))
    tk.Button(comandi, text="Salva gli angoli  (Invio)", font=("Helvetica", 15, "bold"),
              command=lambda: fine(True), padx=14, pady=6).pack(side="left", padx=10)
    tk.Button(comandi, text="Salta questa pagina  (Esc)", font=("Helvetica", 15),
              command=lambda: fine(False), padx=14, pady=6).pack(side="left", padx=10)
    radice.protocol("WM_DELETE_WINDOW", lambda: fine(False))   # chiudere la finestra = saltare
    radice.bind("<Return>", lambda ev: fine(True))
    radice.bind("<Escape>", lambda ev: fine(False))
    disegna()
    radice.mainloop()
    if not esito["salva"]:
        return None
    return [[(x - bordo) / s, (y - bordo) / s] for x, y in punti], w, h


def _angoli_pdf(pdf: Path, n: int) -> int:
    """Una finestra per pagina; salva le pagine confermate. 1 se ha salvato qualcosa."""
    import ottimizza  # noqa: PLC0415
    try:
        import cv2  # noqa: PLC0415
        from PIL import Image  # noqa: PLC0415
        import numpy as np  # noqa: PLC0415
        m = ottimizza._importa_dipendenze()
        with m["pikepdf"].open(pdf) as d:
            totale = len(d.pages)
        pagine: dict[int, tuple[list, int, int]] = {}
        for i, g in enumerate(ottimizza._leggi_pdf(pdf, n, m), start=1):
            img = Image.fromarray(cv2.cvtColor(g.bgr, cv2.COLOR_BGR2RGB))
            salvati = g.angoli_manuali
            del g
            scelta = scegli_immagine(img, f"Pagina {i} di {totale} - Invio salva, Esc salta la pagina",
                                     iniziali=salvati)
            if scelta is None:
                print(f"file {n}, pagina {i}: saltata")
                continue
            punti, w, h = scelta
            problema = ottimizza.problema_angoli(punti, w, h, np, cv2)
            if problema:
                print(f"file {n}, pagina {i}: angoli non salvati ({problema})")
                continue
            pagine[i] = (punti, w, h)
            print(f"file {n}, pagina {i}: angoli indicati")
    except ottimizza.ErroreUtente as e:
        print(f"file {n}: {e}")
        return 0
    except Exception:  # noqa: BLE001  nessun dettaglio: potrebbe contenere il percorso
        print(f"file {n}: non leggibile o finestra non disponibile")
        return 0
    if not pagine:
        return 0
    try:
        salva_angoli_pdf(pdf, pagine)
    except OSError:
        print(f"file {n}: impossibile salvare gli angoli nella cartella del PDF")
        return 0
    print(f"file {n}: angoli salvati per {len(pagine)} pagine su {totale}")
    return 1


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if not argv:
        print("Uso: python angoli.py FOTO [FOTO ...]")
        return 2
    try:
        import tkinter  # noqa: F401, PLC0415
    except ImportError:
        print("Questo Python non ha la finestra grafica (tkinter). Usa il Python installato con uv.")
        return 3
    salvate = 0
    for n, f in enumerate(argv, start=1):
        foto = Path(f)
        if not foto.is_file():
            print(f"file {n}: non trovato")
            continue
        if foto.suffix.lower() == ".pdf":
            salvate += _angoli_pdf(foto, n)
            continue
        # Nessun dettaglio dell'errore a video: potrebbe contenere il percorso della foto.
        try:
            scelta = scegli(foto)
        except Exception:  # noqa: BLE001
            print(f"file {n}: non leggibile o finestra non disponibile")
            continue
        if scelta is None:
            print(f"file {n}: saltato")
            continue
        punti, w, h = scelta
        try:
            import ottimizza  # noqa: PLC0415
            import cv2  # noqa: PLC0415
            import numpy as np  # noqa: PLC0415
            problema = ottimizza.problema_angoli(punti, w, h, np, cv2)
        except ImportError:
            problema = None
        if problema:
            print(f"file {n}: angoli non salvati ({problema}), riprova")
            continue
        try:
            salva_angoli(foto, punti, w, h)
        except OSError:
            print(f"file {n}: impossibile salvare gli angoli nella cartella della foto")
            continue
        salvate += 1
        print(f"file {n}: angoli salvati")
    if not salvate:
        print("Nessun angolo salvato.")
        return 4
    print(f"Fatto: angoli salvati per {salvate} file su {len(argv)}. Ora rilancia l'ottimizzazione.")
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("Interrotto.")
        sys.exit(1)

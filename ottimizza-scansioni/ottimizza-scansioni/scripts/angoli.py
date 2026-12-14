"""Indica a mano i 4 angoli del foglio, quando il programma non li trova da solo.

Uso:  python angoli.py FOTO [FOTO ...]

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
    """Angoli iniziali: quelli trovati dal programma, altrimenti un riquadro interno."""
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
    mx, my = 0.1 * w, 0.1 * h
    return [[mx, my], [w - mx, my], [w - mx, h - my], [mx, h - my]]


def scegli(foto: Path):
    from app import prepara_tcl  # noqa: PLC0415  (Python di uv in un ambiente dedicato)
    prepara_tcl()
    import tkinter as tk  # noqa: PLC0415
    import numpy as np  # noqa: PLC0415
    from PIL import ImageTk  # noqa: PLC0415
    import ottimizza  # noqa: PLC0415

    img = ottimizza.prima_pagina_rgb(foto)
    w, h = img.size
    radice = tk.Tk()
    radice.title("Angoli del foglio - Invio salva, Esc salta")
    schermo_w, schermo_h = radice.winfo_screenwidth() * 0.9, radice.winfo_screenheight() * 0.85
    s = min(schermo_w / w, schermo_h / h, 1.0)
    vista = img.resize((max(1, int(w * s)), max(1, int(h * s))))
    foto_tk = ImageTk.PhotoImage(vista)
    tela = tk.Canvas(radice, width=vista.width, height=vista.height, highlightthickness=0)
    tela.pack()
    tela.create_image(0, 0, anchor="nw", image=foto_tk)
    tk.Label(radice, text="Trascina i 4 cerchi sugli angoli del foglio. Invio = salva, Esc = salta.").pack()
    punti = [[x * s, y * s] for x, y in _proposta(np.array(img))]
    esito = {"salva": False}
    attivo = {"i": None}

    def disegna():
        tela.delete("segno")
        piatti = [c for p in punti for c in p]
        tela.create_polygon(*piatti, outline="#00c000", fill="", width=2, tags="segno")
        for x, y in punti:
            tela.create_oval(x - 9, y - 9, x + 9, y + 9, outline="red", width=3, tags="segno")

    def premi(ev):
        d = [((x - ev.x) ** 2 + (y - ev.y) ** 2) for x, y in punti]
        attivo["i"] = d.index(min(d))
        trascina(ev)

    def trascina(ev):
        if attivo["i"] is not None:
            punti[attivo["i"]] = [min(max(ev.x, 0), vista.width), min(max(ev.y, 0), vista.height)]
            disegna()

    def fine(salva):
        esito["salva"] = salva
        radice.destroy()

    tela.bind("<Button-1>", premi)
    tela.bind("<B1-Motion>", trascina)
    tela.bind("<ButtonRelease-1>", lambda ev: attivo.update(i=None))
    radice.bind("<Return>", lambda ev: fine(True))
    radice.bind("<Escape>", lambda ev: fine(False))
    disegna()
    radice.mainloop()
    if not esito["salva"]:
        return None
    return [[x / s, y / s] for x, y in punti], w, h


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
    print(f"Fatto: angoli salvati per {salvate} foto su {len(argv)}.")
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("Interrotto.")
        sys.exit(1)

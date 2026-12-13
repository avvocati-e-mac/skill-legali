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

import json
import sys
from pathlib import Path


def file_angoli(foto: Path) -> Path:
    return foto.with_name(foto.name + ".angoli.json")


def leggi_angoli(foto: Path):
    """Angoli salvati per questa foto (alto-sx, alto-dx, basso-dx, basso-sx), oppure None."""
    f = file_angoli(foto)
    if not f.is_file():
        return None
    try:
        dati = json.loads(f.read_text(encoding="utf-8"))
        punti = [[float(x), float(y)] for x, y in dati["angoli"]]
        return punti if len(punti) == 4 else None
    except (ValueError, KeyError, TypeError):
        return None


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
    import tkinter as tk  # noqa: PLC0415
    import numpy as np  # noqa: PLC0415
    from PIL import Image, ImageOps, ImageTk  # noqa: PLC0415

    with Image.open(foto) as im:
        img = ImageOps.exif_transpose(im).convert("RGB")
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
    return [[x / s, y / s] for x, y in punti]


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
        punti = scegli(foto)
        if punti is None:
            print(f"file {n}: saltato")
            continue
        file_angoli(foto).write_text(json.dumps({"angoli": punti}, indent=1), encoding="utf-8")
        salvate += 1
        print(f"file {n}: angoli salvati")
    print(f"Fatto: angoli salvati per {salvate} foto su {len(argv)}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

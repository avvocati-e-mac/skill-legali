#!/usr/bin/env python3
"""Crea un PDF di anteprima «prima | dopo» e lo apre nel visualizzatore del computer.

Serve all'avvocato per confrontare a vista ogni pagina con l'originale prima del
deposito. L'anteprima è un file locale accanto al PDF ottimizzato: l'assistente
non deve aprirla né leggerla.

Uso:
    python anteprima.py documento.ottimizzato.pdf foto1.jpg foto2.jpg
"""

from __future__ import annotations

import io
import math
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ottimizza  # noqa: E402

ALTEZZA = 1400   # pixel di ciascun pannello


def crea_anteprima(ingressi: list[Path], pdf: Path) -> Path:
    m = ottimizza._importa_dipendenze()
    np, cv2, Image, ImageDraw = m["numpy"], m["cv2"], m["PIL"].Image, __import__(
        "PIL.ImageDraw", fromlist=["ImageDraw"])
    from PIL import ImageFont
    # Una pagina alla volta: originali e risultato non stanno mai tutti in memoria.
    prima = ottimizza.itera_pagine([Path(p) for p in ingressi], m)
    doc = m["pypdfium2"].PdfDocument(str(pdf))
    try:
        carattere = ImageFont.load_default(size=36)
    except TypeError:
        carattere = ImageFont.load_default()
    fogli = []
    for i in range(len(doc)):
        w_pt, h_pt = doc[i].get_size()
        scala = min(150 / 72, math.sqrt(ottimizza.PIXEL_MASSIMI / max(1.0, w_pt * h_pt)))
        destra = doc[i].render(scale=scala).to_pil().convert("RGB")
        grezza = next(prima, None)
        sinistra = None
        if grezza is not None:
            sinistra = Image.fromarray(cv2.cvtColor(grezza.bgr, cv2.COLOR_BGR2RGB))
            del grezza
        pannelli = []
        for etichetta, im in (("PRIMA (originale)", sinistra), ("DOPO (ottimizzato)", destra)):
            if im is None:
                im = Image.new("RGB", (900, ALTEZZA), "white")
            scala = ALTEZZA / im.height
            im = im.resize((max(1, int(im.width * scala)), ALTEZZA))
            cornice = Image.new("RGB", (im.width + 20, ALTEZZA + 80), (230, 230, 230))
            cornice.paste(im, (10, 70))
            ImageDraw.Draw(cornice).text((14, 14), f"{etichetta} - pagina {i + 1}", fill=(0, 0, 0),
                                         font=carattere)
            pannelli.append(cornice)
        foglio = Image.new("RGB", (sum(p.width for p in pannelli), pannelli[0].height), "white")
        x = 0
        for p in pannelli:
            foglio.paste(p, (x, 0))
            x += p.width
        buf = io.BytesIO()
        foglio.save(buf, format="JPEG", quality=85, dpi=(150, 150))
        fogli.append(buf.getvalue())
    doc.close()
    destinazione = pdf.with_name(pdf.stem + ".anteprima.pdf")
    n = 2
    while os.path.lexists(destinazione):
        destinazione = pdf.with_name(f"{pdf.stem}.anteprima-{n}.pdf")
        n += 1
    with open(destinazione, "xb") as f:
        f.write(m["img2pdf"].convert(fogli, creator="ottimizza-scansioni anteprima"))
    return destinazione


def apri_nel_visualizzatore(percorso: Path) -> None:
    """Apre il file con il programma predefinito del sistema (Anteprima, Edge, ecc.)."""
    if sys.platform == "darwin":
        subprocess.run(["open", str(percorso)], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    elif os.name == "nt":
        os.startfile(str(percorso))  # type: ignore[attr-defined]
    else:
        subprocess.run(["xdg-open", str(percorso)], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) < 2:
        print("Uso: python anteprima.py <pdf ottimizzato> <originali...>")
        return 2
    try:
        foglio = crea_anteprima([Path(a) for a in argv[1:]], Path(argv[0]))
    except ottimizza.ErroreUtente as e:
        print(f"Errore: {e}.")
        return e.codice
    except Exception as e:  # noqa: BLE001  nessun percorso a video
        print(f"Errore interno ({type(e).__name__}).")
        return 1
    try:
        apri_nel_visualizzatore(foglio)
    except OSError:
        print("Anteprima creata, ma non è stato possibile aprirla: aprila dalla cartella del PDF.")
    print("Anteprima prima/dopo creata e aperta nel visualizzatore del computer.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

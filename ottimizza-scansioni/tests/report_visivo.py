"""Fogli di controllo visivo «prima | dopo | verita'» e INDICE.md per i test di accettazione.

Il test numerico non sostituisce lo sguardo: ogni foglio mostra le immagini con le metriche
sopra. Uso: scrivi_esiti(registrazioni, cartella) (chiamata da tearDownModule).
"""
from __future__ import annotations

import re
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ALTEZZA = 900
MARGINE = 12
DIMENSIONE_FONT = 22


def _font():
    try:
        return ImageFont.load_default(size=DIMENSIONE_FONT)
    except TypeError:       # Pillow vecchio: carattere fisso piccolo
        return ImageFont.load_default()


def _a_pil(x) -> Image.Image:
    a = np.asarray(x)
    if a.ndim == 2:
        return Image.fromarray(a).convert("RGB")
    return Image.fromarray(cv2.cvtColor(a, cv2.COLOR_BGR2RGB))


def _pannello(x) -> Image.Image:
    im = _a_pil(x)
    w = max(1, round(im.width * ALTEZZA / im.height))
    return im.resize((w, ALTEZZA), Image.LANCZOS)


def _etichetta(chiave: str) -> str:
    base = {"prima": "PRIMA (ingresso)", "dopo": "DOPO (uscita)", "verita": "VERITA'"}
    for k, v in base.items():
        if chiave == k:
            return v
    return chiave.upper() if chiave in base else chiave


def _righe_metriche(metriche: dict, larghezza: int, font) -> list[str]:
    elementi = [f"{k}={v}" for k, v in metriche.items()]
    righe, corr = [], ""
    disegno = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    for e in elementi:
        prova = (corr + "   " + e).strip()
        if disegno.textlength(prova, font=font) <= larghezza - 2 * MARGINE:
            corr = prova
        else:
            if corr:
                righe.append(corr)
            while disegno.textlength(e, font=font) > larghezza - 2 * MARGINE and len(e) > 12:
                taglio = len(e)
                while taglio > 12 and disegno.textlength(e[:taglio], font=font) > larghezza - 2 * MARGINE:
                    taglio -= 4
                righe.append(e[:taglio])
                e = e[taglio:]
            corr = e
    if corr:
        righe.append(corr)
    return righe


def _nome_file(numero, nome) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", f"{numero}-{nome}".lower()).strip("-")
    return f"foglio-{base}.jpg"


def _foglio(reg: dict, destinazione: Path):
    pannelli = [(k, _pannello(v)) for k, v in reg["immagini"].items() if v is not None]
    font = _font()
    esito = {True: "SUPERATO", False: "NON SUPERATO", None: "SALTATO"}[reg["superato"]]
    larghezza = max(1100, sum(p.width for _, p in pannelli) + MARGINE * (len(pannelli) + 1))
    titolo = f"#{reg['numero']}  {reg['nome']}  -  {esito}"
    righe = _righe_metriche(reg["metriche"], larghezza, font)
    riga_h = DIMENSIONE_FONT + 8
    testata = MARGINE + riga_h * (1 + len(righe)) + MARGINE
    altezza = testata + (ALTEZZA + riga_h + MARGINE if pannelli else 0)
    colore_esito = {True: (20, 110, 40), False: (170, 20, 20), None: (110, 110, 110)}[reg["superato"]]
    foglio = Image.new("RGB", (larghezza, altezza), (255, 255, 255))
    d = ImageDraw.Draw(foglio)
    d.rectangle([0, 0, larghezza, testata], fill=(240, 240, 240))
    d.text((MARGINE, MARGINE), titolo, font=font, fill=colore_esito)
    y = MARGINE + riga_h
    for r in righe:
        d.text((MARGINE, y), r, font=font, fill=(30, 30, 30))
        y += riga_h
    x = MARGINE
    for chiave, pan in pannelli:
        d.text((x, testata + 2), _etichetta(chiave), font=font, fill=(0, 0, 0))
        foglio.paste(pan, (x, testata + riga_h))
        d.rectangle([x - 1, testata + riga_h - 1, x + pan.width, testata + riga_h + pan.height], outline=(150, 150, 150))
        x += pan.width + MARGINE
    foglio.save(destinazione, "JPEG", quality=82)


def _sintesi(metriche: dict, massimo: int = 4) -> str:
    voci = [f"{k}={v}" for k, v in metriche.items() if k not in ("falliti", "motivo", "ERRORE")][:massimo]
    extra = [f"{k}: {v}" for k, v in metriche.items() if k in ("falliti", "motivo", "ERRORE")]
    testo = "; ".join(voci + extra).replace("|", "/").replace("\n", " ")
    return testo[:420]


def scrivi_esiti(registrazioni: list, cartella) -> Path:
    cartella = Path(cartella)
    cartella.mkdir(parents=True, exist_ok=True)
    righe = ["# Esiti dei test di accettazione", "",
             "| # | Funzione | Esito | Metriche principali | Foglio |", "|---|---|---|---|---|"]
    for reg in registrazioni:
        esito = {True: "SUPERATO", False: "NON SUPERATO", None: "SALTATO"}[reg["superato"]]
        link = ""
        if any(v is not None for v in reg["immagini"].values()):
            nome = _nome_file(reg["numero"], reg["nome"])
            try:
                _foglio(reg, cartella / nome)
                link = f"[{nome}]({nome})"
            except Exception as e:      # un foglio non riuscito non deve fermare il resto
                link = f"foglio non riuscito ({type(e).__name__})"
        righe.append(f"| {reg['numero']} | {reg['nome']} | {esito} | {_sintesi(reg['metriche'])} | {link} |")
    righe += ["", "Il controllo visivo dei fogli va annotato a mano in `TEST-REPORT.md`: "
              "un difetto evidente rende il test NON SUPERATO anche con le metriche in soglia."]
    indice = cartella / "INDICE.md"
    indice.write_text("\n".join(righe) + "\n", encoding="utf-8")
    return indice

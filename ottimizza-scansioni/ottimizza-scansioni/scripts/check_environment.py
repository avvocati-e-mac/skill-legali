#!/usr/bin/env python3
"""Controlla, in sola lettura, che cosa serve a ottimizza.py e che cosa manca.

Non installa nulla, non usa la rete, non legge documenti. Funziona con qualunque
Python 3 (solo libreria standard). Uso:

    python check_environment.py            # riepilogo leggibile
    python check_environment.py --json     # stesso contenuto in JSON

Codice d'uscita: 0 se la pulizia e la compressione sono possibili (l'OCR può
mancare), 5 se manca un componente indispensabile.
"""

from __future__ import annotations

import importlib.metadata
import importlib.util
import json
import platform
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ottimizza import lingue_tesseract, trova_tesseract  # noqa: E402  (solo libreria standard)

INDISPENSABILI = [
    ("cv2", "opencv-python-headless", "raddrizzare, togliere le ombre, decidere il colore"),
    ("numpy", "numpy", "calcoli sulle immagini"),
    ("PIL", "Pillow", "leggere e salvare le immagini"),
    ("img2pdf", "img2pdf", "creare il PDF senza ricomprimere le immagini"),
    ("pikepdf", "pikepdf", "controllare e dividere i PDF"),
    ("pypdfium2", "pypdfium2", "leggere i PDF di scansione"),
]
FACOLTATIVI = [
    ("ocrmypdf", "ocrmypdf", "aggiungere il testo ricercabile (OCR)"),
    ("pillow_heif", "pillow-heif", "leggere le foto HEIC dell'iPhone"),
    ("docaligner", "docaligner-docsaid", "trovare il foglio nelle foto difficili (modello locale)"),
    ("tkinter", "tkinter", "finestre del programma e per indicare a mano gli angoli del foglio"),
]


def _versione(pacchetto: str) -> str | None:
    try:
        return importlib.metadata.version(pacchetto)
    except importlib.metadata.PackageNotFoundError:
        return None


def controlla() -> dict:
    sistema = platform.system()
    risultato: dict = {
        "sistema": sistema,
        "python": platform.python_version(),
        "python_adatto_ocr": sys.version_info >= (3, 11),
        "interprete": "python in uso",
        "indispensabili": {},
        "facoltativi": {},
        "programmi": {},
    }
    for modulo, pacchetto, scopo in INDISPENSABILI:
        presente = _importabile(modulo)
        risultato["indispensabili"][pacchetto] = {"presente": presente, "versione": _versione(pacchetto),
                                                  "serve_per": scopo}
    for modulo, pacchetto, scopo in FACOLTATIVI:
        # DocAligner non si importa qui: l'import scaricherebbe file da internet.
        presente = (importlib.util.find_spec(modulo) is not None if modulo == "docaligner"
                    else _importabile(modulo))
        risultato["facoltativi"][pacchetto] = {"presente": presente, "versione": _versione(pacchetto),
                                               "serve_per": scopo}
    da = risultato["facoltativi"].get("docaligner-docsaid")
    if da and da["presente"]:
        from ottimizza import docaligner_pronto  # noqa: PLC0415
        da["file_del_modello_presenti"] = docaligner_pronto()
    # Pillow deve saper scrivere TIFF CCITT G4 (libtiff), usato per il bianco e nero
    if risultato["indispensabili"]["Pillow"]["presente"]:
        try:
            from PIL import features
            risultato["pillow_libtiff"] = bool(features.check("libtiff"))
        except Exception:
            risultato["pillow_libtiff"] = False
    tesseract = trova_tesseract()
    lingue = sorted(lingue_tesseract(tesseract)) if tesseract else []
    risultato["programmi"]["tesseract"] = {
        "presente": bool(tesseract),
        "nel_percorso_di_sistema": bool(shutil.which("tesseract")),
        "lingua_italiana": "ita" in lingue,
        "serve_per": "riconoscere il testo (OCR)",
    }
    if tesseract:
        try:
            uscita = subprocess.run([tesseract, "--version"], capture_output=True, text=True, timeout=30)
            risultato["programmi"]["tesseract"]["versione"] = (uscita.stdout or uscita.stderr).splitlines()[0]
        except (OSError, subprocess.SubprocessError, IndexError):
            pass
    risultato["programmi"]["jbig2"] = {"presente": bool(shutil.which("jbig2")),
                                       "serve_per": "bianco e nero ancora più leggero (facoltativo)"}
    if sistema == "Darwin":
        risultato["programmi"]["sips"] = {"presente": bool(shutil.which("sips")),
                                          "serve_per": "convertire le foto HEIC in JPG (già nel Mac)"}
    risultato["uv"] = bool(shutil.which("uv"))
    mancanti = [p for p, v in risultato["indispensabili"].items() if not v["presente"]]
    if risultato.get("pillow_libtiff") is False:
        mancanti.append("Pillow con libtiff")
    risultato["mancanti_indispensabili"] = mancanti
    risultato["ocr_in_italiano"] = risultato["programmi"]["tesseract"]["lingua_italiana"]
    risultato["ocr_possibile"] = (risultato["facoltativi"]["ocrmypdf"]["presente"]
                                  and risultato["programmi"]["tesseract"]["presente"]
                                  and risultato["python_adatto_ocr"])
    return risultato


def _importabile(modulo: str) -> bool:
    """Prova davvero a importare: un pacchetto presente ma rotto (es. DLL mancante) è assente."""
    try:
        mod = importlib.import_module(modulo)
        if modulo == "tkinter":
            # Importare non basta: servono anche i file di Tcl. Tcl() li cerca senza aprire finestre.
            sys.path.insert(0, str(Path(__file__).resolve().parent))
            from app import prepara_tcl  # noqa: PLC0415
            prepara_tcl()
            mod.Tcl()
        return True
    except Exception:  # noqa: BLE001
        return False


def _stampa(r: dict) -> None:
    def stato(v: bool) -> str:
        return "presente" if v else "MANCANTE"

    print(f"Sistema: {r['sistema']}, Python {r['python']}")
    print("Componenti indispensabili:")
    for nome, v in r["indispensabili"].items():
        print(f"  - {nome}: {stato(v['presente'])} ({v['serve_per']})")
    if "pillow_libtiff" in r:
        print(f"  - supporto TIFF G4 in Pillow: {stato(r['pillow_libtiff'])}")
    print("Facoltativi:")
    for nome, v in r["facoltativi"].items():
        print(f"  - {nome}: {stato(v['presente'])} ({v['serve_per']})")
        if v.get("file_del_modello_presenti") is False:
            print("    ma il modello non è ancora scaricato: non verrà usato (vedi installazione.md)")
    t = r["programmi"]["tesseract"]
    print(f"  - Tesseract: {stato(t['presente'])}"
          + (f", lingua italiana {stato(t['lingua_italiana'])}" if t["presente"] else ""))
    print(f"  - jbig2: {stato(r['programmi']['jbig2']['presente'])} (facoltativo)")
    if not r["python_adatto_ocr"]:
        print("  - Nota: per l'OCR serve Python 3.11 o successivo")
    print(f"uv: {stato(r['uv'])}")
    if r["mancanti_indispensabili"]:
        print("Esito: mancano componenti indispensabili -> vedi references/installazione.md")
    elif r["ocr_possibile"] and not r["ocr_in_italiano"]:
        print("Esito: pronto, ma l'OCR lavora solo in inglese: manca la lingua italiana di Tesseract.")
    elif r["ocr_possibile"]:
        print("Esito: tutto pronto, anche l'OCR.")
    else:
        print("Esito: pulizia e compressione possibili; OCR non disponibile.")


def main() -> int:
    r = controlla()
    if "--json" in sys.argv[1:]:
        print(json.dumps(r, ensure_ascii=False, indent=2))
    else:
        _stampa(r)
    return 5 if r["mancanti_indispensabili"] else 0


if __name__ == "__main__":
    sys.exit(main())

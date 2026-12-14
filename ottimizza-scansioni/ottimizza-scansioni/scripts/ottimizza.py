#!/usr/bin/env python3
"""Ottimizza foto e scansioni di documenti per l'OCR e il deposito telematico.

Tutto avviene sul computer: nessuna connessione di rete. L'originale non viene
mai modificato. Lo standard output contiene solo numeri e avvisi, mai il testo
dei documenti né i nomi dei file.

Uso tipico:
    python ottimizza.py foto1.jpg foto2.jpg --uscita documento.ottimizzato.pdf
    python ottimizza.py cartella_foto/ --rito civile
    python ottimizza.py scansione.pdf --profilo fedele

Codici d'uscita: 0 riuscito; 2 ingresso non valido; 3 PDF rifiutato (firmato o
nativo); 4 file d'uscita già esistente; 5 componenti mancanti; 1 errore interno.
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import io
import json
import logging
import math
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field, replace
from pathlib import Path

VERSIONE = "1.0.0"
# Scritto nei metadati (Creator) di ogni PDF prodotto: così, rilanciando su una
# cartella, i risultati precedenti si riconoscono qualunque nome abbiano.
MARCA = "ottimizza-scansioni"

ESTENSIONI_IMMAGINE = {".jpg", ".jpeg", ".png", ".tif", ".tiff", ".bmp", ".webp", ".heic", ".heif"}
MM_PER_POLLICE = 25.4
# Oltre questo numero di pixel per pagina (circa un A0 a 300 dpi) la memoria diventa un
# rischio: le immagini si rifiutano, le pagine dei PDF si leggono a risoluzione ridotta.
PIXEL_MASSIMI = 150_000_000
LATO_CORTO_A4_MM = 210.0

# Profili di elaborazione. I valori sono spiegati in references/profili-e-parametri.md.
PROFILI = {
    "deposito": {
        # Grigio a 300 dpi: lo si sceglie proprio per matita e tratti tenui, che a 200 dpi
        # perdevano metà del contrasto (prova del 14/12/2026); qualità 70 limita il peso.
        "dpi": {"bn": 300, "grigio": 300, "colore": 250},
        "qualita_jpeg": {"grigio": 70, "colore": 75},
        "correggi_luce": True,
        "modalita_fissa": None,
    },
    "fedele": {
        "dpi": {"bn": 300, "grigio": 300, "colore": 300},
        "qualita_jpeg": {"grigio": 90, "colore": 90},
        "correggi_luce": False,
        "modalita_fissa": "colore",
    },
    # Nessuna elaborazione dell'immagine: le foto entrano nel PDF così come sono
    # (JPEG senza ricompressione), si aggiunge solo l'OCR. Più pesante, ma nulla cambia.
    "conserva": {
        "dpi": {}, "qualita_jpeg": {}, "correggi_luce": False, "modalita_fissa": None,
    },
    "atto-della-parte-penale": {
        "dpi": {"bn": 200, "grigio": 200, "colore": 200},
        "qualita_jpeg": {"grigio": 80, "colore": 80},
        "correggi_luce": True,
        "modalita_fissa": "bn",
    },
}

# Limiti di deposito in megabyte decimali (prudenziali). Fonti e date in
# references/limiti-deposito.md. per_file=None: nessun limite per singolo file.
RITI = {
    "nessuno": {"per_file": None, "totale": None, "nota": ""},
    "civile": {"per_file": 60, "totale": 60,
               "nota": "il limite di 60 MB vale per l'intero deposito (atto, allegati e attestazioni)"},
    "penale": {"per_file": 60, "totale": 600, "nota": "60 MB per file, 600 MB per deposito"},
    "amministrativo": {"per_file": 300, "totale": 300, "max_file": 50,
                       "nota": "Formweb: 300 MB per file e per deposito, massimo 50 file"},
    "amministrativo-pec": {"per_file": 10, "totale": 30, "nota": "PEC: valori prudenziali 10 MB per file e 30 MB per messaggio"},
    "tributario": {"per_file": 50, "totale": 100, "max_file": 50,
                   "nota": "50 MB per file, 100 MB per invio, massimo 50 file"},
}

MB = 1_000_000
MARGINE_ANGOLI = 0.2   # quanto gli angoli indicati a mano possono uscire dalla foto
_IN_ANALISI = False   # con --analizza non si crea nessun file, nemmeno il .log

log = logging.getLogger("ottimizza")


class ErroreUtente(Exception):
    """Errore spiegabile all'utente, con codice d'uscita."""

    def __init__(self, messaggio: str, codice: int = 2):
        super().__init__(messaggio)
        self.codice = codice


# ---------------------------------------------------------------------------
# Dipendenze (importate solo quando servono, per dare un messaggio chiaro)
# ---------------------------------------------------------------------------

def _importa_dipendenze():
    mancanti = []
    moduli = {}
    for nome, pacchetto in (("cv2", "opencv-python-headless"), ("numpy", "numpy"),
                            ("PIL", "Pillow"), ("img2pdf", "img2pdf"),
                            ("pikepdf", "pikepdf"), ("pypdfium2", "pypdfium2")):
        try:
            moduli[nome] = __import__(nome)
        except ImportError:
            mancanti.append(pacchetto)
    if mancanti:
        raise ErroreUtente(
            "mancano componenti Python: " + ", ".join(mancanti)
            + ". Esegui check_environment.py e segui references/installazione.md", 5)
    # Il limite di Pillow (con un avviso a video sotto la soglia) è sostituito dal nostro,
    # controllato prima di decodificare ogni immagine.
    from PIL import Image  # noqa: PLC0415
    import warnings  # noqa: PLC0415
    Image.MAX_IMAGE_PIXELS = PIXEL_MASSIMI
    warnings.simplefilter("error", Image.DecompressionBombWarning)
    return moduli


# ---------------------------------------------------------------------------
# Lettura degli ingressi
# ---------------------------------------------------------------------------

def _ordine_naturale(p: Path):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", p.name)]


def e_un_risultato(p: Path) -> bool:
    """PDF prodotto da questa skill (marca nei metadati): non va rielaborato."""
    if p.suffix.lower() != ".pdf":
        return False
    try:
        import pikepdf  # noqa: PLC0415
        with pikepdf.open(p) as pdf:
            return str(pdf.docinfo.get("/Creator", "")).startswith(MARCA)
    except Exception:  # noqa: BLE001  un PDF illeggibile verrà segnalato dopo, alla lettura
        return False


def marca_pdf(pdf) -> None:
    pdf.docinfo["/Creator"] = f"{MARCA} {VERSIONE}"


def uscita_libera(primo: Path) -> Path:
    """<foto>.ottimizzato.pdf, oppure -2, -3...: un rilancio non trova il nome già occupato."""
    for n in range(1, 1000):
        nome = primo.stem + (".ottimizzato.pdf" if n == 1 else f".ottimizzato-{n}.pdf")
        candidato = primo.with_name(nome)
        if not any(os.path.lexists(x) for x in (candidato, candidato.with_suffix(".rapporto.json"),
                                                 candidato.with_suffix(".log"))):
            return candidato
    raise ErroreUtente("troppe versioni del risultato nella cartella: indica --uscita", 4)


def raccogli_ingressi(percorsi: list[str]) -> list[Path]:
    """Espande le cartelle (ordine naturale dei nomi) e controlla le estensioni."""
    file: list[Path] = []
    for testo in percorsi:
        p = Path(testo)
        if p.is_dir():
            trovati = sorted((q for q in p.iterdir()
                              if q.is_file() and q.suffix.lower() in ESTENSIONI_IMMAGINE | {".pdf"}
                              and not e_un_risultato(q)),
                             key=_ordine_naturale)
            if not trovati:
                raise ErroreUtente("la cartella indicata non contiene immagini o PDF")
            file.extend(trovati)
        elif p.is_file():
            if p.suffix.lower() not in ESTENSIONI_IMMAGINE | {".pdf"}:
                raise ErroreUtente("un file indicato ha un formato non supportato (servono immagini o PDF)")
            file.append(p)
        else:
            raise ErroreUtente("un percorso indicato non esiste")
    if not file:
        raise ErroreUtente("nessun file da elaborare")
    return file


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for blocco in iter(lambda: f.read(1 << 20), b""):
            h.update(blocco)
    return h.hexdigest()


@dataclass
class PaginaGrezza:
    bgr: object            # numpy array BGR uint8
    dpi_dichiarati: float | None
    origine: str           # "foto" | "scansione" | "pdf" | "pdf-foto" (PDF con --cerca-bordi)
    numero_file: int
    angoli_manuali: list | None = None   # indicati dall'avvocato con angoli.py
    avviso_angoli: str | None = None     # file degli angoli presente ma non utilizzabile


def _in_rgb(img, Image, np):
    """Converte in RGB senza cambiare ciò che si vede.

    - Trasparenza: composta su carta bianca (un pixel trasparente non deve comparire).
    - 16 bit: riportati a 8 bit dividendo per 257, invece di saturare a bianco."""
    if img.mode in ("I;16", "I;16B", "I;16L", "I;16N", "I"):
        a = np.asarray(img, dtype=np.float64)
        massimo = 65535.0 if img.mode.startswith("I;16") or a.max() > 255 else 255.0
        img = Image.fromarray(np.clip(a / massimo * 255.0 + 0.5, 0, 255).astype(np.uint8), "L")
    if img.mode == "P":
        img = img.convert("RGBA")
    if img.mode in ("RGBA", "LA", "PA") or "transparency" in img.info:
        img = img.convert("RGBA")
        sfondo = Image.new("RGBA", img.size, (255, 255, 255, 255))
        img = Image.alpha_composite(sfondo, img)
    return img.convert("RGB")


def _registra_heic(p: Path) -> None:
    if p.suffix.lower() in {".heic", ".heif"}:
        try:
            import pillow_heif  # type: ignore  # noqa: PLC0415
            pillow_heif.register_heif_opener()
        except ImportError:
            raise ErroreUtente(
                "le foto HEIC dell'iPhone non sono leggibili senza un componente aggiuntivo: "
                "esportale in JPG (su Mac: sips -s format jpeg) o imposta la fotocamera su "
                "'Più compatibile'")


def prima_pagina_rgb(p: Path):
    """Prima pagina di un'immagine, preparata come nella pipeline (EXIF, HEIC, trasparenza)."""
    from PIL import Image, ImageOps  # noqa: PLC0415
    import numpy as np  # noqa: PLC0415
    _registra_heic(p)
    with Image.open(p) as im:
        return _in_rgb(ImageOps.exif_transpose(im.copy()), Image, np)


def _leggi_immagine(p: Path, n: int, m, prendi=None):
    Image, ImageOps = m["PIL"].Image, __import__("PIL.ImageOps", fromlist=["ImageOps"])
    np, cv2 = m["numpy"], m["cv2"]
    _registra_heic(p)
    with Image.open(p) as im:
        indice = 0
        while True:
            if prendi is not None and not prendi():
                indice += 1
                try:
                    im.seek(indice)
                except EOFError:
                    break
                continue
            if im.size[0] * im.size[1] > PIXEL_MASSIMI:
                raise ErroreUtente("un'immagine è troppo grande da elaborare (oltre 150 milioni di pixel)")
            fotogramma = ImageOps.exif_transpose(im.copy())
            dpi = fotogramma.info.get("dpi") or im.info.get("dpi")
            dpi_val = float(dpi[0]) if dpi and dpi[0] and dpi[0] > 1 else None
            exif = im.getexif() if hasattr(im, "getexif") else {}
            # 271 = Make: le foto dei telefoni lo hanno, le scansioni di solito no
            origine = "foto" if exif and (271 in exif or 272 in exif) else "scansione"
            rgb = np.array(_in_rgb(fotogramma, Image, np))
            manuali, avviso = None, None
            if indice == 0:
                from angoli import leggi_angoli  # noqa: PLC0415
                manuali, avviso = leggi_angoli(p, rgb.shape[1], rgb.shape[0])
            yield PaginaGrezza(cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR), dpi_val, origine, n, manuali, avviso)
            del rgb, fotogramma
            indice += 1
            try:
                im.seek(indice)
            except EOFError:
                break


def controlla_pdf(p: Path, m) -> None:
    """Rifiuta PDF firmati e PDF nativi (testo vero, non scansione)."""
    pikepdf, pdfium = m["pikepdf"], m["pypdfium2"]
    try:
        with pikepdf.open(p) as pdf:
            radice = pdf.Root
            acro = radice.get("/AcroForm")
            if acro is not None and int(acro.get("/SigFlags", 0)) & 1:
                raise ErroreUtente("il PDF contiene una firma digitale: rielaborarlo la "
                                   "invaliderebbe. Elabora le foto o la scansione originale", 3)
            if "/Perms" in radice:
                raise ErroreUtente("il PDF contiene una firma o permessi protetti: non lo rielaboro", 3)
            for pagina in pdf.pages:
                for annot in pagina.get("/Annots", []) or []:
                    if annot.get("/FT") == "/Sig" and annot.get("/V") is not None:
                        raise ErroreUtente("il PDF contiene una firma digitale: non lo rielaboro", 3)
    except pikepdf.PasswordError:
        raise ErroreUtente("il PDF è protetto da password", 2)
    doc = pdfium.PdfDocument(str(p))
    try:
        for i in range(len(doc)):
            pagina = doc[i]
            testo = pagina.get_textpage().get_text_range()
            caratteri = len(re.sub(r"\s", "", testo))
            ha_immagine_grande = False
            larghezza, altezza = pagina.get_size()
            for obj in pagina.get_objects(filter=[pdfium.raw.FPDF_PAGEOBJ_IMAGE]):
                # pypdfium2 5 ha get_bounds; le versioni 4 avevano get_pos
                l, b, r, t = obj.get_bounds() if hasattr(obj, "get_bounds") else obj.get_pos()
                if (r - l) * (t - b) >= 0.6 * larghezza * altezza:
                    ha_immagine_grande = True
                    break
            if caratteri > 200 and not ha_immagine_grande:
                raise ErroreUtente(
                    "il PDF sembra nativo (testo vero, non una scansione): non va trasformato "
                    "in immagine. Allegalo così com'è", 3)
    finally:
        doc.close()


def _leggi_pdf(p: Path, n: int, m, prendi=None):
    controlla_pdf(p, m)
    pdfium, np, cv2 = m["pypdfium2"], m["numpy"], m["cv2"]
    doc = pdfium.PdfDocument(str(p))
    try:
        for i in range(len(doc)):
            if prendi is not None and not prendi():
                continue
            larghezza, altezza = doc[i].get_size()          # in punti
            dpi = 300.0
            pixel = larghezza * altezza * (dpi / 72) ** 2
            if pixel > PIXEL_MASSIMI:                       # pagina enorme: risoluzione ridotta
                dpi = 0.99 * 72 * math.sqrt(PIXEL_MASSIMI / (larghezza * altezza))
            if dpi < 50:
                raise ErroreUtente("una pagina del PDF è troppo grande da elaborare")
            immagine = doc[i].render(scale=dpi / 72).to_pil().convert("RGB")
            from angoli import leggi_angoli_pdf  # noqa: PLC0415
            manuali, avviso = leggi_angoli_pdf(p, i + 1, immagine.width, immagine.height)
            yield PaginaGrezza(cv2.cvtColor(np.array(immagine), cv2.COLOR_RGB2BGR), dpi, "pdf", n,
                               manuali, avviso)
            del immagine
    finally:
        doc.close()


def itera_pagine(file: list[Path], m, solo: set[int] | None = None):
    """Le pagine una alla volta: in memoria c'è sempre una sola pagina a piena risoluzione.
    Con «solo» (numeri da 1) le altre pagine non vengono nemmeno decodificate."""
    contatore = [0]

    def prendi() -> bool:
        contatore[0] += 1
        return contatore[0] in solo

    filtro = prendi if solo is not None else None
    for n, p in enumerate(file, start=1):
        if p.suffix.lower() == ".pdf":
            yield from _leggi_pdf(p, n, m, filtro)
        else:
            yield from _leggi_immagine(p, n, m, filtro)


def leggi_pagine(file: list[Path], m) -> list[PaginaGrezza]:
    return list(itera_pagine(file, m))


def conta_pagine(file: list[Path], m) -> int:
    """Numero di pagine senza decodificare le immagini (serve per i controlli iniziali)."""
    totale = 0
    for p in file:
        if p.suffix.lower() == ".pdf":
            controlla_pdf(p, m)
            with m["pikepdf"].open(p) as pdf:
                totale += len(pdf.pages)
        else:
            _registra_heic(p)
            with m["PIL"].Image.open(p) as im:
                totale += getattr(im, "n_frames", 1)
    return totale


# ---------------------------------------------------------------------------
# Geometria: pagina, prospettiva, raddrizzamento
# ---------------------------------------------------------------------------

def _ordina_angoli(pts, np):
    """Ordina 4 punti come alto-sinistra, alto-destra, basso-destra, basso-sinistra."""
    pts = np.asarray(pts, dtype=np.float32).reshape(4, 2)
    # Giro intorno al baricentro (senso orario sullo schermo), poi si parte dal punto
    # più in alto a sinistra: nessun punto può essere scelto due volte.
    c = pts.mean(axis=0)
    giro = pts[np.argsort(np.arctan2(pts[:, 1] - c[1], pts[:, 0] - c[0]))]
    inizio = int(np.argmin(giro.sum(axis=1)))
    return np.roll(giro, -inizio, axis=0).astype(np.float32)


def problema_angoli(q, w: int, h: int, np, cv2) -> str | None:
    """Controlla 4 angoli indicati a mano: None se vanno bene, altrimenti il motivo."""
    q = np.asarray(q, dtype=np.float64).reshape(4, 2)
    if not np.all(np.isfinite(q)):
        return "valori non numerici"
    # Gli angoli possono stare un po' fuori dalla foto: nelle scansioni del telefono il
    # foglio esce spesso dall'inquadratura; la parte mancante diventa bianca.
    margine = MARGINE_ANGOLI * max(w, h)
    if q[:, 0].min() < -margine or q[:, 1].min() < -margine \
            or q[:, 0].max() > w + margine or q[:, 1].max() > h + margine:
        return "angoli fuori dalla foto"
    o = _ordina_angoli(q, np).astype(np.float32)
    lati = [float(np.linalg.norm(o[i] - o[(i + 1) % 4])) for i in range(4)]
    if min(lati) < 0.05 * min(w, h):
        return "angoli troppo vicini fra loro"
    if not cv2.isContourConvex(o.reshape(-1, 1, 2)):
        return "il foglio indicato non è un quadrilatero convesso"
    if cv2.contourArea(o) < 0.02 * w * h:
        return "il foglio indicato è troppo piccolo"
    return None


def testo_fuori_dagli_angoli(bgr, q, np, cv2) -> float:
    """Densità di tratti scuri lungo il bordo interno del foglio indicato, rispetto alla
    densità media dentro. Prova reale: un riquadro rientrato tagliava titoli ed etichette
    in silenzio. Un foglio ritagliato bene ha i margini bianchi; se il testo arriva fino al
    bordo del ritaglio, probabilmente prosegue fuori. Il tavolo fuori non conta."""
    h, w = bgr.shape[:2]
    s = min(1.0, 1200.0 / max(h, w))
    piccola = cv2.resize(bgr, (max(1, int(w * s)), max(1, int(h * s))), interpolation=cv2.INTER_AREA)
    grigio = cv2.cvtColor(piccola, cv2.COLOR_BGR2GRAY)
    tratti = cv2.adaptiveThreshold(grigio, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY_INV, 31, 25)
    poligono = (np.asarray(q, dtype=np.float32).reshape(4, 2) * s).astype(np.int32)
    dentro = np.zeros(grigio.shape, np.uint8)
    cv2.fillConvexPoly(dentro, poligono, 255)
    lato = max(1, min(cv2.boundingRect(poligono)[2:]))
    # Fascia interna dallo 0,7% al 3% del lato: esclude la linea del bordo del foglio.
    # L'erosione avanza di metà nucleo, da qui il doppio; bordo dell'immagine a zero, così
    # anche i lati del foglio che coincidono con il bordo della foto vengono controllati.
    def erodi(frazione):
        k = max(3, 2 * int(frazione * lato) + 1)
        return cv2.erode(dentro, np.ones((k, k), np.uint8), borderType=cv2.BORDER_CONSTANT, borderValue=0)
    bordo, interno = erodi(0.007), erodi(0.03)
    fascia = (bordo > 0) & (interno == 0)
    d_fascia = np.count_nonzero(tratti[fascia]) / max(1, np.count_nonzero(fascia))
    d_dentro = np.count_nonzero(tratti[interno > 0]) / max(1, np.count_nonzero(interno))
    return float(d_fascia / max(d_dentro, 1e-6))


# Fixture: 0 con gli angoli giusti, 0,56–0,87 col testo tagliato. Limite noto: un modulo con
# righe a meno del 3% dal bordo del foglio dà un falso allarme (per questo l'avviso è dubitativo).
SOGLIA_TESTO_FUORI = 0.25


def _angoli_interni(q, np):
    angoli = []
    for i in range(4):
        a, b, c = q[i - 1], q[i], q[(i + 1) % 4]
        v1, v2 = a - b, c - b
        coseno = float(np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2) + 1e-9))
        angoli.append(math.degrees(math.acos(max(-1.0, min(1.0, coseno)))))
    return angoli


def _raffina_angoli(punti, q, np, cv2):
    """Ricalcola gli angoli come intersezioni di rette adattate ai punti di ciascun lato.

    I vertici di approxPolyDP possono «tagliare» un angolo; le rette sui lati sono più stabili.
    """
    punti = punti.reshape(-1, 2).astype(np.float32)
    rette = []
    for i in range(4):
        a, b = q[i], q[(i + 1) % 4]
        ab = b - a
        lung = float(np.linalg.norm(ab)) + 1e-9
        t = ((punti - a) @ ab) / (lung * lung)
        rel = punti - a
        dist = np.abs(ab[0] * rel[:, 1] - ab[1] * rel[:, 0]) / lung
        # Solo la parte centrale del lato, lontano dagli angoli, e vicino alla retta
        scelti = punti[(t > 0.1) & (t < 0.9) & (dist < 0.03 * lung)]
        if len(scelti) < 5:
            return q
        vx, vy, x0, y0 = cv2.fitLine(scelti, cv2.DIST_HUBER, 0, 0.01, 0.01).ravel()
        rette.append((np.array([x0, y0]), np.array([vx, vy])))
    nuovi = []
    for i in range(4):
        (p1, d1), (p2, d2) = rette[i - 1], rette[i]
        A = np.array([d1, -d2]).T
        if abs(np.linalg.det(A)) < 1e-6:
            return q
        s = np.linalg.solve(A, p2 - p1)
        nuovi.append(p1 + s[0] * d1)
    nuovi = np.array(nuovi, dtype=np.float32)
    # Prudenza: se il raffinamento sposta troppo un angolo, si tengono i vertici originali
    if np.max(np.linalg.norm(nuovi - q, axis=1)) > 0.15 * max(np.ptp(q[:, 0]), np.ptp(q[:, 1])):
        return q
    return nuovi


# Differenza minima di luminosità (0-255) fra carta e sfondo lungo un lato del foglio.
# Un quadrilatero è accettato solo se almeno 3 lati su 4 la superano: così il blocco
# di testo su carta bianca non viene scambiato per il foglio.
SOGLIA_CONTRASTO_BORDO = 20


def contrasto_bordi(grigio, q, np) -> int:
    """Quanti lati separano carta chiara da uno sfondo diverso.

    Per ogni lato confronta la mediana di una fascia appena dentro e di una appena
    fuori. Il bordo di un blocco di testo ha carta bianca da entrambe le parti."""
    ph, pw = grigio.shape
    lati = 0
    centro = q.mean(axis=0)
    spess = max(3, int(0.015 * max(ph, pw)))
    for i in range(4):
        a, b = q[i], q[(i + 1) % 4]
        t = np.linspace(0.15, 0.85, 40)[:, None]
        punti = a + t * (b - a)
        norm = np.array([-(b - a)[1], (b - a)[0]], dtype=np.float32)
        norm /= (np.linalg.norm(norm) + 1e-9)
        if np.dot(centro - (a + b) / 2, norm) < 0:
            norm = -norm              # norm punta verso l'interno
        dentro, fuori = [], []
        for k in range(2, 2 + spess):
            for lista, segno in ((dentro, 1), (fuori, -1)):
                pp = np.round(punti + segno * k * norm).astype(int)
                ok = (pp[:, 0] >= 0) & (pp[:, 0] < pw) & (pp[:, 1] >= 0) & (pp[:, 1] < ph)
                lista.extend(grigio[pp[ok, 1], pp[ok, 0]].tolist())
        if len(dentro) > 20 and len(fuori) > 20:
            if abs(float(np.median(dentro)) - float(np.median(fuori))) >= SOGLIA_CONTRASTO_BORDO:
                lati += 1
    return lati


_RILEVATORE = None


def docaligner_pronto() -> bool:
    """DocAligner è installato e ha già modello e carattere sul disco?

    Senza questo controllo il primo uso scaricherebbe i file da internet durante
    l'elaborazione di una pratica: il download si fa solo all'installazione, con consenso."""
    import importlib.util  # noqa: PLC0415
    try:
        da = importlib.util.find_spec("docaligner")
        cb = importlib.util.find_spec("capybara")
    except (ImportError, ValueError):
        return False
    if not da or not cb or not da.origin or not cb.origin:
        return False
    modello = Path(da.origin).parent / "heatmap_reg" / "ckpt" / "fastvit_sa24_h_e_bifpn_256_fp32.onnx"
    carattere = Path(cb.origin).parent / "vision" / "visualization" / "NotoSansMonoCJKtc-VF.ttf"
    return modello.is_file() and carattere.is_file()


def trova_pagina_docaligner(bgr, m) -> dict | None:
    """Angoli del foglio con il modello DocAligner (DocsaidLab, Apache-2.0), se installato.

    Restituisce None se il pacchetto o i suoi file non ci sono: non scarica mai nulla. Il quadrilatero è accettato solo se plausibile."""
    global _RILEVATORE
    np, cv2 = m["numpy"], m["cv2"]
    if not docaligner_pronto():
        return None
    try:
        if _RILEVATORE is None:
            from docaligner import DocAligner  # noqa: PLC0415
            _RILEVATORE = DocAligner(model_type="heatmap", model_cfg="fastvit_sa24")
    except Exception:  # noqa: BLE001
        return None
    h, w = bgr.shape[:2]
    q = _RILEVATORE(bgr)
    if q is None or len(q) != 4:
        return {"trovata": False, "angoli": None, "area": None, "metodo": "docaligner"}
    q = _ordina_angoli(np.array(q, dtype=np.float32).reshape(4, 1, 2), np)
    area = cv2.contourArea(q) / float(h * w)
    angoli = _angoli_interni(q, np)
    valido = 0.03 <= area <= 0.98 and all(45 <= a <= 135 for a in angoli) \
        and cv2.isContourConvex(q.reshape(-1, 1, 2).astype(np.float32))
    if valido:
        # Anche qui almeno 2 lati devono separare la carta dallo sfondo: se il foglio
        # riempie la foto il modello può proporre un riquadro interno al testo.
        sc = 1000.0 / max(h, w)
        g = cv2.GaussianBlur(cv2.cvtColor(cv2.resize(bgr, (max(1, int(w * sc)), max(1, int(h * sc))),
                                                     interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY), (5, 5), 0)
        valido = contrasto_bordi(g, q * sc, np) >= 2
    if not valido:
        return {"trovata": False, "angoli": None, "area": None, "metodo": "docaligner"}
    return {"trovata": True, "angoli": q, "area": area, "metodo": "docaligner"}


def trova_pagina(bgr, m) -> dict:
    """Cerca il quadrilatero del foglio. Restituisce angoli e una valutazione di fiducia.

    Accetta il quadrilatero solo se è convesso, con angoli fra 60° e 120°, area fra
    il 20% e il 97% dell'immagine e nessun vertice sul bordo dell'inquadratura
    (un vertice sul bordo indica un foglio tagliato o che riempie la foto).
    """
    np, cv2 = m["numpy"], m["cv2"]
    h, w = bgr.shape[:2]
    scala = 1000.0 / max(h, w)
    piccola = cv2.resize(bgr, (max(1, int(w * scala)), max(1, int(h * scala))), interpolation=cv2.INTER_AREA)
    grigio = cv2.GaussianBlur(cv2.cvtColor(piccola, cv2.COLOR_BGR2GRAY), (5, 5), 0)
    ph, pw = grigio.shape
    area_tot = float(ph * pw)
    nucleo = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))

    maschere = []
    _, otsu = cv2.threshold(grigio, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    maschere.append(cv2.morphologyEx(otsu, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_RECT, (25, 25))))
    for basso, alto in ((50, 150), (20, 80)):
        bordi = cv2.Canny(grigio, basso, alto)
        maschere.append(cv2.morphologyEx(bordi, cv2.MORPH_CLOSE, nucleo, iterations=2))

    migliore = None
    scartati = 0
    for maschera in maschere:
        contorni, _ = cv2.findContours(maschera, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        for c in sorted(contorni, key=cv2.contourArea, reverse=True)[:5]:
            involucro = cv2.convexHull(c)
            perimetro = cv2.arcLength(involucro, True)
            for eps in (0.02, 0.03, 0.05):
                approx = cv2.approxPolyDP(involucro, eps * perimetro, True)
                if len(approx) == 4:
                    break
            if len(approx) != 4 or not cv2.isContourConvex(approx):
                continue
            q = _raffina_angoli(c, _ordina_angoli(approx, np), np, cv2)
            area = cv2.contourArea(q) / area_tot
            angoli = _angoli_interni(q, np)
            margine = 0.01 * max(ph, pw)
            sul_bordo = any(x < margine or y < margine or x > pw - 1 - margine or y > ph - 1 - margine
                            for x, y in q)
            valido = (0.20 <= area <= 0.97 and all(60 <= a <= 120 for a in angoli) and not sul_bordo)
            if valido and contrasto_bordi(grigio, q, np) < 3:
                valido = False
                scartati += 1
            if valido and (migliore is None or area > migliore["area"]):
                migliore = {"angoli": q / scala, "area": area}
    if migliore is None:
        return {"trovata": False, "angoli": None, "area": None, "scartati_senza_bordo": scartati}
    return {"trovata": True, "angoli": migliore["angoli"], "area": migliore["area"]}


def _righe_parallele(inchiostro, candidati, np, cv2, tolleranza: float = 1.0) -> bool:
    stime = []
    ph, pw = inchiostro.shape
    for parte in (inchiostro[:, : pw // 2], inchiostro[:, pw // 2:]):
        if parte.mean() < 0.5:
            return True
        h2, w2 = parte.shape
        centro = (w2 / 2, h2 / 2)

        def punteggio(angolo):
            rot = cv2.getRotationMatrix2D(centro, angolo, 1.0)
            r = cv2.warpAffine(parte, rot, (w2, h2), flags=cv2.INTER_NEAREST, borderValue=0)
            return float(np.var(r.sum(axis=1).astype(np.float64)))
        stime.append(float(candidati[int(np.argmax([punteggio(a) for a in candidati]))]))
    return abs(stime[0] - stime[1]) <= tolleranza


def stima_inclinazione(grigio, m) -> float:
    """Stima l'inclinazione delle righe di testo (gradi, positivo = antiorario)."""
    np, cv2 = m["numpy"], m["cv2"]
    h, w = grigio.shape
    scala = 1000.0 / max(h, w)
    piccola = cv2.resize(grigio, (max(1, int(w * scala)), max(1, int(h * scala))), interpolation=cv2.INTER_AREA)
    inchiostro = cv2.adaptiveThreshold(piccola, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY_INV, 31, 15)
    if inchiostro.mean() < 0.5:   # pagina quasi vuota
        return 0.0
    ph, pw = inchiostro.shape
    centro = (pw / 2, ph / 2)

    def punteggio(angolo: float) -> float:
        rot = cv2.getRotationMatrix2D(centro, angolo, 1.0)
        ruotata = cv2.warpAffine(inchiostro, rot, (pw, ph), flags=cv2.INTER_NEAREST, borderValue=0)
        profilo = ruotata.sum(axis=1).astype(np.float64)
        return float(np.var(profilo))

    candidati = np.arange(-10.0, 10.01, 0.5)
    punteggi = [punteggio(a) for a in candidati]
    migliore = float(candidati[int(np.argmax(punteggi))])
    # Con il testo fotografato di sbieco le righe non sono parallele: la metà sinistra e
    # quella destra danno angoli diversi e una rotazione peggiorerebbe la pagina.
    if not _righe_parallele(inchiostro, candidati, np, cv2):
        return 0.0
    fini = np.arange(migliore - 0.5, migliore + 0.501, 0.05)
    punteggi = [punteggio(a) for a in fini]
    return float(fini[int(np.argmax(punteggi))])


# ---------------------------------------------------------------------------
# Luce, colore, binarizzazione
# ---------------------------------------------------------------------------

def _tinta_carta(lab, np):
    """Mediana di a e b sul 30% dei pixel più chiari: la tinta della carta."""
    L = lab[..., 0]
    soglia = np.percentile(L, 70)
    chiari = lab[L >= soglia]
    return float(np.median(chiari[:, 1])), float(np.median(chiari[:, 2]))


SOGLIA_BORDO_NETTO = 15.0   # salto di luminosità al bordo (L 0-255, immagine da 200 px)


def tinta_locale(lab, np, cv2):
    """Tinta della carta zona per zona (mappe di a* e b* grandi come la pagina).

    Prova reale: un'ombra calda (gialla) copre parte del foglio; con un'unica tinta per
    tutta la pagina la zona d'ombra risultava «colorata». Si stima la tinta sui soli
    pixel di carta (chiari rispetto allo sfondo vicino) con una mediana molto ampia:
    i segni colorati piccoli o sottili (timbri, firme, evidenziatore) restano minoranza
    nella finestra e non spostano la stima."""
    h, w = lab.shape[:2]
    s = 200.0 / max(1, min(h, w))
    pw, ph = max(1, int(w * s)), max(1, int(h * s))
    p = cv2.resize(lab, (pw, ph), interpolation=cv2.INTER_AREA)
    L = p[..., 0]
    k = max(5, (min(ph, pw) // 20) | 1)
    sfondo = cv2.morphologyEx(L, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    # Non è carta: il testo (più scuro dello sfondo vicino) e le zone molto scure, come una
    # cornice nera larga, che altrimenti trascinerebbero la stima verso il neutro (Astra).
    molto_scuro = L.astype(np.float32) < 0.45 * float(np.percentile(L, 95))
    testo = ((L.astype(np.int16) < sfondo.astype(np.int16) - 20) | molto_scuro).astype(np.uint8) * 255
    testo = cv2.dilate(testo, np.ones((3, 3), np.uint8))
    locali = []
    for c in (1, 2):
        canale = p[..., c].copy()
        if testo.any() and not testo.all():
            canale = cv2.inpaint(canale, testo, 3, cv2.INPAINT_TELEA)
        canale = cv2.medianBlur(canale, max(3, (min(ph, pw) // 5) | 1))
        locali.append(cv2.GaussianBlur(canale, (0, 0), max(1.0, min(ph, pw) / 30)).astype(np.float32))
    # La tinta locale vale solo dove sembra un'ombra (Astra: un riquadro colorato esteso,
    # come un'intestazione, veniva scambiato per tinta della carta e perdeva il colore):
    # - la carta lì è più scura del bianco della pagina;
    # - la tinta è da ombra: calda o neutra e poco satura (niente blu, rossi o verdi).
    a_g, b_g = _tinta_carta(p, np)
    sf = cv2.GaussianBlur(sfondo.astype(np.float32), (0, 0), max(1.0, min(ph, pw) / 30))
    bianco = float(np.percentile(sf, 95))
    scuro = np.clip((bianco - sf) / max(1.0, 0.12 * bianco), 0.0, 1.0)
    da, db = locali[0] - a_g, locali[1] - b_g
    da_ombra = ((np.abs(da) <= 12) & (db >= -8) & (db <= 40)).astype(np.float32)
    da_ombra = cv2.GaussianBlur(da_ombra, (0, 0), max(1.0, min(ph, pw) / 30))
    peso = scuro * da_ombra
    # Forma: un'ombra sfuma dolcemente, un riquadro stampato (intestazione giallo scuro,
    # fascia colorata) ha bordi netti. Le zone dal bordo netto non si toccano (Astra).
    grad = cv2.morphologyEx(sfondo, cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)).astype(np.float32)
    netti = (grad > SOGLIA_BORDO_NETTO).astype(np.uint8)
    # Il bordo della pagina non conta: un'ombra può uscire dalla foto.
    netti[:3, :] = netti[-3:, :] = 0
    netti[:, :3] = netti[:, -3:] = 0
    if netti.any():
        # Solo i riquadri racchiusi da bordi netti restano esclusi:
        # l'ombra intorno si corregge comunque (Astra: un riquadro nero bloccava tutta l'ombra).
        netti = cv2.dilate(netti, np.ones((3, 3), np.uint8))
        contorni, gerarchia = cv2.findContours(netti, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
        riquadri = np.zeros_like(netti)
        for i, c in enumerate(contorni):
            if gerarchia[0][i][3] == -1:
                cv2.drawContours(riquadri, [c], -1, 1, thickness=-1)
        # Un vuoto grande dentro un contorno (l'interno di una cornice) è carta, non un
        # riquadro stampato: si corregge (Astra). I riquadri veri sono piccoli.
        for i, c in enumerate(contorni):
            if gerarchia[0][i][3] != -1 and cv2.contourArea(c) > 0.25 * netti.size:
                cv2.drawContours(riquadri, [c], -1, 0, thickness=-1)
        # I riquadri piccoli dentro una cornice restano protetti (Astra: ocra in una cornice).
        for i, c in enumerate(contorni):
            if gerarchia[0][i][3] == -1 and cv2.contourArea(c) <= 0.25 * netti.size:
                cv2.drawContours(riquadri, [c], -1, 1, thickness=-1)
        # La fascia del bordo stesso non si esclude: lì può esserci ombra su carta.
        riquadri[netti > 0] = 0
        peso[riquadri > 0] = 0.0
    # L'ombra tinge in proporzione alla luce riflessa: molto la carta, poco i segni scuri.
    # Togliere la stessa tinta a tutti renderebbe bluastri i segni scuri in ombra (Astra).
    carta = cv2.resize(sf, (w, h), interpolation=cv2.INTER_LINEAR)
    quota = np.clip(lab[..., 0].astype(np.float32) / np.maximum(carta, 1.0), 0.0, 1.0)
    mappe = [g + cv2.resize(peso * (loc - g), (w, h), interpolation=cv2.INTER_LINEAR).astype(np.float32) * quota
             for g, loc in ((a_g, locali[0]), (b_g, locali[1]))]
    return mappe[0], mappe[1]


def maschera_colore(lab, np, cv2, soglia_croma: float = 15.0, area_minima: int = 0):
    """Pixel colorati (croma CIELAB oltre soglia), al netto della tinta della carta,
    stimata zona per zona (vedi tinta_locale)."""
    a0, b0 = tinta_locale(lab, np, cv2)
    a = lab[..., 1].astype(np.float32) - a0
    b = lab[..., 2].astype(np.float32) - b0
    croma = np.sqrt(a * a + b * b)
    L = lab[..., 0].astype(np.float32)
    valida = (L > 0.15 * 255)  # sul nero quasi puro il croma è rumore
    maschera = ((croma > soglia_croma) & valida).astype(np.uint8) * 255
    if area_minima:
        # Toglie i puntini isolati (rumore) ma non i tratti sottili e lunghi di una sigla,
        # che un'apertura morfologica cancellerebbe.
        n, etichette, stats, _ = cv2.connectedComponentsWithStats(maschera, connectivity=8)
        tenere = np.zeros(n, np.uint8)
        tenere[1:] = (stats[1:, cv2.CC_STAT_AREA] >= area_minima) * 255
        maschera = tenere[etichette]
    else:
        maschera = cv2.morphologyEx(maschera, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    return maschera, croma


def correggi_luce(bgr, m):
    """Toglie ombre e luce irregolare dividendo per lo sfondo stimato (solo canale L).

    I pixel colorati vengono esclusi dalla stima dello sfondo (inpainting), così un
    timbro o un evidenziatore non alterano la stima. Corregge anche la tinta della
    carta (bilanciamento del bianco) senza toccare il croma relativo dei segni.
    """
    np, cv2 = m["numpy"], m["cv2"]
    lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB)
    L = lab[..., 0]
    h, w = L.shape
    fattore = 4
    piccola = cv2.resize(L, (max(1, w // fattore), max(1, h // fattore)), interpolation=cv2.INTER_AREA)
    lab_p = cv2.resize(lab, (piccola.shape[1], piccola.shape[0]), interpolation=cv2.INTER_AREA)
    mask_col, _ = maschera_colore(lab_p, np, cv2)
    mask_col = cv2.dilate(mask_col, np.ones((5, 5), np.uint8))
    if mask_col.any():
        piccola = cv2.inpaint(piccola, mask_col, 5, cv2.INPAINT_TELEA)
    # La chiusura (massimo poi minimo) toglie il testo scuro e lascia lo sfondo.
    k = max(15, (min(piccola.shape) // 40) | 1)
    sfondo = cv2.morphologyEx(piccola, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    sfondo = cv2.medianBlur(sfondo, 7)
    sfondo = cv2.GaussianBlur(sfondo, (0, 0), 1)
    sfondo = cv2.resize(sfondo, (w, h), interpolation=cv2.INTER_CUBIC).astype(np.float32)
    Ln = L.astype(np.float32) / np.maximum(sfondo, 1.0) * 255.0
    # Punto di bianco «a ginocchio»: sotto 200 i toni restano invariati (inchiostri,
    # timbri, matita); fra 200 e 235 vengono stirati fino al bianco della carta.
    ginocchio, bianco = 200.0, 235.0
    stirata = ginocchio + (Ln - ginocchio) * (255.0 - ginocchio) / (bianco - ginocchio)
    # I segni colorati (scrittura a penna, carta intestata gialla, intestazioni) non
    # vengono stirati verso il bianco: conservano la luminosità corretta dalla divisione.
    colorati, _ = maschera_colore(lab, np, cv2)
    colorati = cv2.dilate(colorati, np.ones((3, 3), np.uint8)) > 0
    Ln = np.where((Ln < ginocchio) | colorati, Ln, stirata)
    Ln = np.clip(Ln, 0, 255).astype(np.uint8)
    a0, b0 = tinta_locale(lab, np, cv2)   # anche un'ombra gialla torna carta neutra
    # Nell'ombra anche i colori sono spenti: si restituisce loro la vivacità nella stessa
    # misura in cui si restituisce la luce alla carta (al massimo il doppio).
    guadagno = np.clip(255.0 / np.maximum(sfondo, 1.0), 1.0, 2.0)
    a = np.clip(128.0 + (lab[..., 1].astype(np.float32) - a0) * guadagno, 0, 255).astype(np.uint8)
    b = np.clip(128.0 + (lab[..., 2].astype(np.float32) - b0) * guadagno, 0, 255).astype(np.uint8)
    return cv2.cvtColor(cv2.merge([Ln, a, b]), cv2.COLOR_LAB2BGR)


SOGLIE_CLASSIFICA = {
    "quota_colore": 0.002,     # quota di pixel colorati oltre la quale la pagina è a colori
    "quota_timbro": 0.0002,    # quota minima per considerare un picco di croma (timbri piccoli)
    "picco_croma": 28.0,
    "grigio_basso": 110,       # fascia dei grigi intermedi, su L 0-255
    "grigio_alto": 230,
    "quota_grigi": 0.0001,     # quota di tratti grigi isolati oltre la quale la pagina è in grigio
}


def misure_pagina(bgr, m, cornice: float = 0.04) -> dict:
    """Misure usate dalla classificazione (anche per i test e la taratura)."""
    np, cv2 = m["numpy"], m["cv2"]
    s = SOGLIE_CLASSIFICA
    h, w = bgr.shape[:2]
    scala = 1240.0 / max(1, min(h, w))
    if scala < 1:
        bgr = cv2.resize(bgr, (int(w * scala), int(h * scala)), interpolation=cv2.INTER_AREA)
    # Esclude una cornice (4% se il foglio non è stato ritagliato): ai bordi restano
    # spesso lembi dello sfondo (tavolo, dita). Se il ritaglio c'è, basta l'1%.
    hh, ww = bgr.shape[:2]
    my, mx = int(hh * cornice), int(ww * cornice)
    bgr = bgr[my:hh - my, mx:ww - mx]
    lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB)
    maschera, croma = maschera_colore(lab, np, cv2, area_minima=12)
    quota = float((maschera > 0).mean())
    picco = float(np.percentile(croma[maschera > 0], 99)) if maschera.any() else 0.0
    L = lab[..., 0]
    scuri = (L < s["grigio_basso"]).astype(np.uint8)
    medi = ((L >= s["grigio_basso"]) & (L < s["grigio_alto"])).astype(np.uint8)
    vicino_scuro = cv2.dilate(scuri, np.ones((5, 5), np.uint8))
    isolati = medi & (1 - vicino_scuro)
    # Conta solo tratti grigi di una certa estensione (matita, foto): il rumore è puntiforme.
    n, _, stats, _ = cv2.connectedComponentsWithStats(isolati, connectivity=8)
    aree = stats[1:, cv2.CC_STAT_AREA] if n > 1 else np.array([], dtype=np.int64)
    estesi = float(aree[aree >= 25].sum()) / float(L.size)
    return {"quota_colore": quota, "picco_croma": picco, "quota_grigi": estesi}


def _colore_da_misure(mis: dict) -> bool:
    s = SOGLIE_CLASSIFICA
    return mis["quota_colore"] > s["quota_colore"] or (
        mis["quota_colore"] > s["quota_timbro"] and mis["picco_croma"] > s["picco_croma"])


def e_colorata(bgr, m, cornice: float = 0.04) -> bool:
    return _colore_da_misure(misure_pagina(bgr, m, cornice))


def classifica_pagina(bgr, m, cornice: float = 0.04) -> str:
    """Decide fra 'colore', 'grigio' e 'bn'. Nel dubbio sceglie il grigio.

    Colore: croma oltre soglia su una quota non trascurabile di pixel, oppure un
    picco di croma (timbri piccoli). Bianco e nero: nessun colore e nessun tratto
    grigio isolato, cioè lontano dal nucleo nero dei caratteri (matita, foto, retini).
    """
    s = SOGLIE_CLASSIFICA
    mis = misure_pagina(bgr, m, cornice)
    if _colore_da_misure(mis):
        return "colore"
    if mis["quota_grigi"] > s["quota_grigi"]:
        return "grigio"
    return "bn"


def binarizza_sauvola(grigio, dpi: int, m, k: float = 0.2):
    """Binarizzazione di Sauvola; finestra proporzionale alla risoluzione (dpi/6)."""
    np, cv2 = m["numpy"], m["cv2"]
    finestra = max(15, int(dpi / 6)) | 1
    g = grigio.astype(np.float64)
    media = cv2.boxFilter(g, -1, (finestra, finestra), borderType=cv2.BORDER_REFLECT)
    media2 = cv2.boxFilter(g * g, -1, (finestra, finestra), borderType=cv2.BORDER_REFLECT)
    dev = np.sqrt(np.maximum(media2 - media * media, 0))
    soglia = media * (1 + k * (dev / 128.0 - 1))
    return (g > soglia)   # True = bianco


# ---------------------------------------------------------------------------
# Elaborazione di una pagina
# ---------------------------------------------------------------------------

@dataclass
class PaginaElaborata:
    dati: bytes
    formato: str            # "tiff-g4" | "jpeg"
    modalita: str           # "bn" | "grigio" | "colore"
    dpi: int
    larghezza_px: int
    altezza_px: int
    prospettiva: str        # "corretta" | "manuale" | "non trovata" | "non richiesta"
    inclinazione_gradi: float
    altezza_caratteri_px: float | None   # nella foto d'origine, in pixel
    avvisi: list[str] = field(default_factory=list)
    violazione: str | None = None        # requisito del deposito non rispettato
    metodo_foglio: str = ""              # "a mano" | "automatico" | "docaligner" | "" (nessuno)


def _dpi_stimati(pagina: PaginaGrezza, larghezza_px: float, altezza_px: float, avvisi: list[str]) -> float:
    # Le pagine dei PDF hanno dpi certi (anche se ridotti per le pagine enormi)
    if pagina.dpi_dichiarati and (pagina.origine == "pdf"
                                  or (pagina.origine == "scansione" and pagina.dpi_dichiarati >= 100)):
        return pagina.dpi_dichiarati
    lato_corto = min(larghezza_px, altezza_px)
    avvisi.append("dimensione reale stimata come A4")
    return lato_corto / (LATO_CORTO_A4_MM / MM_PER_POLLICE)


def altezza_caratteri(grigio, m) -> float | None:
    """Mediana dell'altezza dei segni di testo, in pixel (stima della dimensione del carattere)."""
    np, cv2 = m["numpy"], m["cv2"]
    _, inch = cv2.threshold(grigio, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    n, _, stats, _ = cv2.connectedComponentsWithStats(inch, connectivity=8)
    if n <= 1:
        return None
    altezze = stats[1:, cv2.CC_STAT_HEIGHT]
    larghezze = stats[1:, cv2.CC_STAT_WIDTH]
    scelti = altezze[(altezze >= 4) & (altezze <= 200) & (larghezze <= 3 * altezze)]
    if len(scelti) < 20:
        return None
    return float(np.median(scelti))


def elabora_pagina(pagina: PaginaGrezza, profilo: dict, m, modalita_forzata: str | None = None,
                   ritaglio: bool = True) -> PaginaElaborata:
    np, cv2, Image = m["numpy"], m["cv2"], m["PIL"].Image
    avvisi: list[str] = []
    bgr = pagina.bgr
    h, w = bgr.shape[:2]

    # 1. Prospettiva (solo per le foto; le scansioni sono già piane)
    stato_prospettiva = "non richiesta"
    metodo_foglio = ""
    violazione = None
    M = np.eye(3, dtype=np.float64)
    larghezza, altezza = float(w), float(h)
    trovata = None
    manuali = pagina.angoli_manuali if ritaglio else None
    if manuali is not None:
        problema = problema_angoli(manuali, w, h, np, cv2)
        if problema:
            avvisi.append(f"angoli indicati a mano non usati ({problema}): rifalli con angoli.py")
            manuali = None
    if pagina.avviso_angoli and ritaglio:
        avvisi.append(pagina.avviso_angoli)
    if manuali is not None:
        trovata = {"trovata": True, "angoli": _ordina_angoli(np.array(manuali, dtype=np.float32), np)}
        if testo_fuori_dagli_angoli(bgr, trovata["angoli"], np, cv2) > SOGLIA_TESTO_FUORI:
            avvisi.append("il bordo degli angoli indicati a mano passa su segni scuri: potrebbe "
                          "tagliare del testo (o comprendere il tavolo, o seguire le righe di un "
                          "modulo). Controlla i margini nell'anteprima")
    elif ritaglio and (pagina.origine in ("foto", "pdf-foto") or pagina.dpi_dichiarati is None):
        # Prima il metodo geometrico, preciso quando i bordi sono netti; poi il modello.
        trovata = trova_pagina(bgr, m)
        if not trovata["trovata"]:
            trovata = trova_pagina_docaligner(bgr, m) or trovata
    if trovata is not None:
        if trovata["trovata"]:
            q = trovata["angoli"]
            larghezza = max(np.linalg.norm(q[1] - q[0]), np.linalg.norm(q[2] - q[3]))
            altezza = max(np.linalg.norm(q[3] - q[0]), np.linalg.norm(q[2] - q[1]))
            dest = np.array([[0, 0], [larghezza - 1, 0], [larghezza - 1, altezza - 1], [0, altezza - 1]],
                            dtype=np.float32)
            M = cv2.getPerspectiveTransform(q.astype(np.float32), dest).astype(np.float64)
            stato_prospettiva = "manuale" if manuali is not None else "corretta"
            metodo_foglio = "a mano" if manuali is not None else \
                ("docaligner" if trovata.get("metodo") == "docaligner" else "automatico")
        else:
            stato_prospettiva = "non trovata"
            if pagina.origine == "pdf-foto":
                avvisi.append("bordi del foglio non trovati con sicurezza: nessun ritaglio. Se il foglio "
                              "è storto o esce dalla foto, indica gli angoli a mano (angoli.py o il pulsante "
                              "nella finestra) e rilancia")
            else:
                avvisi.append("bordi del foglio non trovati con sicurezza: nessun ritaglio. Se la foto "
                              "contiene anche il tavolo, indica gli angoli con angoli.py e rilancia")

    # 2. Inclinazione, stimata sull'immagine già raddrizzata in prospettiva
    # Pagina di lavoro per inclinazione e colore: entro il limite di memoria anche quando
    # gli angoli (manuali o trovati) descrivono un foglio più grande della foto.
    sa = min(1.0, math.sqrt(PIXEL_MASSIMI / max(1.0, larghezza * altezza)) * 0.99)
    Ma = np.diag([sa, sa, 1.0]) @ M
    # Angoli fuori dalla foto (foglio che esce dall'inquadratura): la parte mancante è bianca,
    # non il bordo ripetuto, che allungherebbe in strisce i segni sul margine (falso colore).
    fuori = trovata is not None and trovata.get("trovata") and bool(
        (trovata["angoli"][:, 0].min() < 0) or (trovata["angoli"][:, 1].min() < 0)
        or (trovata["angoli"][:, 0].max() > w - 1) or (trovata["angoli"][:, 1].max() > h - 1))
    anteprima = cv2.warpPerspective(bgr, Ma, (max(1, int(larghezza * sa)), max(1, int(altezza * sa))),
                                    flags=cv2.INTER_LINEAR,
                                    borderMode=cv2.BORDER_CONSTANT if fuori else cv2.BORDER_REPLICATE,
                                    borderValue=(255, 255, 255))
    angolo = stima_inclinazione(cv2.cvtColor(anteprima, cv2.COLOR_BGR2GRAY), m)
    if abs(angolo) < 0.15:
        angolo = 0.0

    # 3. Risoluzione d'arrivo: dipende dalla modalità, che si decide sulla pagina raddrizzata
    dpi_origine = _dpi_stimati(pagina, larghezza, altezza, avvisi)
    luce = profilo["correggi_luce"]
    modalita = modalita_forzata or profilo["modalita_fissa"]
    if not modalita:
        # Cornice stretta solo per le scansioni: nelle foto, anche ritagliate, lungo i
        # bordi restano spesso strisce di tavolo che sembrerebbero colore (prova DocUNet).
        cornice = 0.01 if stato_prospettiva == "non richiesta" else 0.04
        modalita = classifica_pagina(correggi_luce(anteprima, m) if luce else anteprima, m, cornice)
        # Un segno colorato tenue (firma, timbro pallido) sbiancato dalla correzione della
        # luce si cerca anche sulla pagina originale. Solo il colore: sull'originale le
        # ombre sembrerebbero matita e manderebbero in grigio ogni foto. E solo se la pagina
        # contiene il solo foglio: un tavolo colorato rimasto nella foto farebbe scattare il colore.
        if modalita != "colore" and luce and stato_prospettiva != "non trovata" \
                and e_colorata(anteprima, m, cornice):
            modalita = "colore"
        # Nelle scansioni (niente ombre) anche un tratto grigio tenue, che la correzione
        # schiarisce, si cerca sull'originale: in quel caso niente bianco e nero.
        if modalita == "bn" and luce and stato_prospettiva == "non richiesta" \
                and classifica_pagina(anteprima, m, cornice) != "bn":
            modalita = "grigio"
    dpi = int(profilo["dpi"][modalita])
    scala = dpi / dpi_origine
    if scala > 3.0:
        avvisi.append("risoluzione molto bassa: ingrandimento limitato a 3x, conviene rifare la foto")
        scala = 3.0
        dpi = int(round(dpi_origine * 3.0))
        if profilo["modalita_fissa"] == "bn" and dpi < 200:
            violazione = f"{dpi} dpi, sotto i 200 richiesti per gli atti della parte nel penale"

    # Limite di memoria anche dopo l'ingrandimento: una pagina enorme letta a dpi ridotti
    # non deve tornare oltre PIXEL_MASSIMI quando la si porta ai dpi del profilo.
    # Area della tela dopo la rotazione (rettangolo che contiene la pagina ruotata), a scala 1.
    c, s_ = abs(math.cos(math.radians(angolo))), abs(math.sin(math.radians(angolo)))
    tela = (larghezza * c + altezza * s_) * (larghezza * s_ + altezza * c)
    if tela * scala * scala > PIXEL_MASSIMI:
        scala = math.sqrt(PIXEL_MASSIMI / tela) * 0.99
        dpi = max(1, int(dpi_origine * scala))
        avvisi.append(f"pagina molto grande: risoluzione ridotta a {dpi} dpi per non esaurire la memoria")
        if profilo["modalita_fissa"] == "bn" and dpi < 200:
            violazione = f"{dpi} dpi, sotto i 200 richiesti per gli atti della parte nel penale"

    # 4. Una sola ricampionatura: prospettiva + rotazione + scala composte
    lw, lh = larghezza * scala, altezza * scala
    rad = math.radians(angolo)
    nw = abs(lw * math.cos(rad)) + abs(lh * math.sin(rad))
    nh = abs(lw * math.sin(rad)) + abs(lh * math.cos(rad))
    S = np.diag([scala, scala, 1.0])
    R = np.vstack([cv2.getRotationMatrix2D((lw / 2, lh / 2), angolo, 1.0), [0, 0, 1]])
    R[0, 2] += (nw - lw) / 2
    R[1, 2] += (nh - lh) / 2
    sorgente = bgr
    T = R @ S @ M
    if scala < 0.7:
        # Riduzione preliminare con media d'area, per evitare l'aliasing
        pre = max(scala / 0.9, 0.05)
        sorgente = cv2.resize(bgr, (max(1, int(w * pre)), max(1, int(h * pre))), interpolation=cv2.INTER_AREA)
        T = T @ np.linalg.inv(np.diag([pre, pre, 1.0]))
    risultato = cv2.warpPerspective(sorgente, T, (int(round(nw)), int(round(nh))),
                                    flags=cv2.INTER_LANCZOS4 if scala > 1 else cv2.INTER_CUBIC,
                                    borderMode=cv2.BORDER_CONSTANT, borderValue=(255, 255, 255))
    if luce:
        risultato = correggi_luce(risultato, m)

    # 5. Codifica
    rh, rw = risultato.shape[:2]
    buffer = io.BytesIO()
    grigio = cv2.cvtColor(risultato, cv2.COLOR_BGR2GRAY)
    if modalita == "bn":
        bianco = binarizza_sauvola(grigio, dpi, m)
        Image.fromarray((bianco * 255).astype(np.uint8)).convert("1").save(
            buffer, format="TIFF", compression="group4", dpi=(dpi, dpi))
        formato = "tiff-g4"
    elif modalita == "grigio":
        Image.fromarray(grigio).save(buffer, format="JPEG", quality=profilo["qualita_jpeg"]["grigio"],
                                     dpi=(dpi, dpi), optimize=True)
        formato = "jpeg"
    else:
        rgb = cv2.cvtColor(risultato, cv2.COLOR_BGR2RGB)
        # Nessun sottocampionamento del colore (4:4:4): le linee sottili di timbri e
        # firme non perdono il loro colore.
        Image.fromarray(rgb).save(buffer, format="JPEG", quality=profilo["qualita_jpeg"]["colore"],
                                  dpi=(dpi, dpi), optimize=True, subsampling=0)
        formato = "jpeg"
    altezza = altezza_caratteri(grigio, m)
    # Dimensione dei caratteri nella foto d'origine, prima dell'ingrandimento: è quella
    # che limita davvero la leggibilità e l'OCR.
    altezza_origine = altezza / scala if altezza else None
    return PaginaElaborata(buffer.getvalue(), formato, modalita, dpi, rw, rh, stato_prospettiva,
                           round(angolo, 2), altezza_origine, avvisi, violazione, metodo_foglio)


# ---------------------------------------------------------------------------
# PDF, OCR, limiti
# ---------------------------------------------------------------------------

def _dpi_validi(dpi):
    """dpi utilizzabili (entrambi fra 50 e 2400), altrimenti None: la pagina andrà in un A4."""
    try:
        x, y = float(dpi[0]), float(dpi[1])
    except (TypeError, ValueError, IndexError):
        return None
    if not (50 <= x <= 2400 and 50 <= y <= 2400) or round(x) in (72, 96):
        return None
    return (x, y)


def assembla_conservativo(file: list[Path], destinazione: Path, m) -> tuple[list[PaginaElaborata], list[int]]:
    """Profilo conserva: immagini nel PDF senza ritagli, ritocchi né ricompressione.

    JPEG, PNG e TIFF compatibili entrano byte per byte (img2pdf). Gli altri (HEIC, WebP,
    trasparenze, foto specchiate, TIFF multipagina) diventano PNG senza perdita; 16 bit e
    CMYK diventano RGB a 8 bit, e il rapporto lo dice. Le pagine dei PDF di scansione sono
    copiate tali e quali (rifiutati i PDF con livelli). Senza dpi validi la pagina è un A4."""
    img2pdf, pikepdf, Image = m["img2pdf"], m["pikepdf"], m["PIL"].Image
    from PIL import ImageOps  # noqa: PLC0415
    a4 = img2pdf.get_layout_fun((img2pdf.mm_to_pt(LATO_CORTO_A4_MM), img2pdf.mm_to_pt(297)),
                                fit=img2pdf.FitMode.into, auto_orient=True)
    risultato = pikepdf.new()
    pagine: list[PaginaElaborata] = []
    numeri: list[int] = []
    for n, p in enumerate(file, start=1):
        if p.suffix.lower() == ".pdf":
            controlla_pdf(p, m)
            with pikepdf.open(p) as sorgente:
                # Livelli facoltativi e simili vivono nel catalogo: copiando le sole pagine
                # un contenuto nascosto diventerebbe visibile.
                if "/OCProperties" in sorgente.Root:
                    raise ErroreUtente("il PDF contiene livelli (contenuti visibili o nascosti): "
                                       "il profilo conserva non può copiarlo fedelmente, allegalo così com'è", 3)
                for pagina in sorgente.pages:
                    risultato.pages.append(pagina)
                    pagine.append(PaginaElaborata(b"", "pdf-originale", "originale", 0, 0, 0,
                                                  "non richiesta", 0.0, None))
                    numeri.append(n)
            continue
        _registra_heic(p)
        with Image.open(p) as im:
            fotogrammi = getattr(im, "n_frames", 1)
            orientamento = im.getexif().get(274, 1) if hasattr(im, "getexif") else 1
            grezzi = im.info.get("dpi")
            # dpi scritti male nel file (per esempio uno dei due a zero) mandano in errore img2pdf
            dpi_leggibili = grezzi is None or (
                len(grezzi) >= 2 and all(isinstance(v, (int, float)) and v >= 1 for v in grezzi[:2]))
            # Diretto: il file entra byte per byte. Le foto specchiate (EXIF 2, 4, 5, 7)
            # img2pdf non le sa raddrizzare: si convertono.
            diretto = (fotogrammi == 1 and im.format in ("JPEG", "PNG", "TIFF")
                       and im.mode in ("1", "L", "RGB", "CMYK", "P") and orientamento in (1, 3, 6, 8)
                       and dpi_leggibili)
            for i in range(fotogrammi):
                im.seek(i)
                # Ogni pagina ha le sue dimensioni: si controllano prima di decodificarla
                if im.size[0] * im.size[1] > PIXEL_MASSIMI:
                    raise ErroreUtente("un'immagine è troppo grande da elaborare (oltre 150 milioni di pixel)")
                dpi = _dpi_validi(im.info.get("dpi"))
                if diretto:
                    dati = p.read_bytes()
                    w, h = ImageOps.exif_transpose(im.copy()).size
                    avvisi: list[str] = []
                else:
                    originale_modo = im.mode
                    pagina_rgb = _in_rgb(ImageOps.exif_transpose(im.copy()), Image, m["numpy"])
                    buf = io.BytesIO()
                    # Il profilo colore si conserva solo se descrive ancora i dati (RGB)
                    icc = im.info.get("icc_profile") if originale_modo in ("RGB", "RGBA") else None
                    pagina_rgb.save(buf, format="PNG", dpi=dpi or (72, 72), icc_profile=icc)
                    dati = buf.getvalue()
                    w, h = pagina_rgb.size
                    if originale_modo in ("RGB", "RGBA", "L", "LA", "P", "1"):
                        avvisi = ["formato convertito in PNG, senza perdita"]
                    else:
                        avvisi = [f"immagine convertita in RGB a 8 bit (era {originale_modo}): "
                                  "colori e sfumature possono cambiare leggermente"]
                convertito = img2pdf.convert([dati], layout_fun=a4 if dpi is None else img2pdf.default_layout_fun,
                                             rotation=img2pdf.Rotation.ifvalid)
                with pikepdf.open(io.BytesIO(convertito)) as parziale:
                    risultato.pages.append(parziale.pages[0])
                pagine.append(PaginaElaborata(b"", "originale" if diretto else "png", "originale",
                                              int(dpi[0]) if dpi else 0, w, h, "non richiesta", 0.0, None, avvisi))
                numeri.append(n)
    risultato.save(destinazione)
    return pagine, numeri


def assembla_pdf(pagine: list[PaginaElaborata], destinazione: Path, m) -> None:
    img2pdf = m["img2pdf"]
    with open(destinazione, "wb") as f:
        f.write(img2pdf.convert([p.dati for p in pagine]))


def trova_tesseract() -> str | None:
    trovato = shutil.which("tesseract")
    if trovato:
        return trovato
    candidati = []
    if os.name == "nt":
        for base in (os.environ.get("ProgramFiles"), os.environ.get("ProgramFiles(x86)"),
                     os.environ.get("LOCALAPPDATA")):
            if base:
                candidati.append(Path(base) / "Tesseract-OCR" / "tesseract.exe")
                candidati.append(Path(base) / "Programs" / "Tesseract-OCR" / "tesseract.exe")
    else:
        candidati += [Path("/opt/homebrew/bin/tesseract"), Path("/usr/local/bin/tesseract"),
                      Path("/usr/bin/tesseract"), Path("/opt/local/bin/tesseract")]
    for c in candidati:
        if c.is_file():
            return str(c)
    return None


def lingue_tesseract(eseguibile: str) -> set[str]:
    try:
        uscita = subprocess.run([eseguibile, "--list-langs"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
    except (OSError, subprocess.SubprocessError):
        return set()
    righe = (uscita.stdout + uscita.stderr).splitlines()
    return {r.strip() for r in righe if r.strip() and " " not in r.strip() and not r.strip().endswith(":")}


def ocrmypdf_disponibile() -> bool:
    try:
        import ocrmypdf  # noqa: F401
        return True
    except ImportError:
        return False


def applica_ocr(ingresso: Path, uscita: Path) -> tuple[bool, str]:
    """Aggiunge il livello di testo invisibile con OCRmyPDF; l'immagine visibile non cambia."""
    tesseract = trova_tesseract()
    if not tesseract:
        return False, "Tesseract non trovato: nessun testo ricercabile aggiunto"
    if not ocrmypdf_disponibile():
        return False, "OCRmyPDF non installato: nessun testo ricercabile aggiunto"
    lingue = lingue_tesseract(tesseract)
    if "ita" in lingue:
        lingua = "ita+eng" if "eng" in lingue else "ita"
        avviso = ""
    else:
        lingua = "eng"
        avviso = "lingua italiana di Tesseract assente: OCR in inglese, meno accurato"
    # --skip-text: le pagine che hanno già testo (PDF uniti nel profilo conserva) restano
    # come sono e le altre ricevono l'OCR, invece di interrompere tutto.
    comando = [sys.executable, "-m", "ocrmypdf", "--language", lingua, "--rotate-pages", "--skip-text",
               "--output-type", "pdf", "--optimize", "1", "--quiet"]
    comando += [str(ingresso), str(uscita)]
    ambiente = dict(os.environ)
    ambiente["PATH"] = str(Path(tesseract).parent) + os.pathsep + ambiente.get("PATH", "")
    try:
        esito = subprocess.run(comando, capture_output=True, text=True, encoding="utf-8", errors="replace", env=ambiente, timeout=3600)
    except (OSError, subprocess.SubprocessError) as e:
        log.error("ocrmypdf non avviato: %s", e)
        return False, "OCR non riuscito: nessun testo ricercabile aggiunto"
    if esito.returncode != 0 or not uscita.exists():
        log.error("ocrmypdf codice %s: %s", esito.returncode, esito.stderr[-2000:])
        return False, "OCR non riuscito: nessun testo ricercabile aggiunto"
    return True, avviso


def caratteri_per_pagina(pdf: Path, m) -> list[int]:
    pdfium = m["pypdfium2"]
    doc = pdfium.PdfDocument(str(pdf))
    try:
        return [len(re.sub(r"\s", "", doc[i].get_textpage().get_text_range())) for i in range(len(doc))]
    finally:
        doc.close()


def suddividi(pdf: Path, limite_byte: int, m) -> list[Path]:
    """Divide il PDF in parti ciascuna sotto il limite, conservando ordine e pagine."""
    pikepdf = m["pikepdf"]
    parti: list[list[int]] = []
    with pikepdf.open(pdf) as sorgente:
        totale = len(sorgente.pages)

        def misura(indici: list[int]) -> int:
            nuovo = pikepdf.new()
            for i in indici:
                nuovo.pages.append(sorgente.pages[i])
            marca_pdf(nuovo)   # come nel salvataggio vero: stessa dimensione
            b = io.BytesIO()
            nuovo.save(b)
            return b.tell()

        corrente: list[int] = []
        for i in range(totale):
            if corrente and misura(corrente + [i]) > limite_byte:
                parti.append(corrente)
                corrente = [i]
            else:
                corrente.append(i)
        if corrente:
            parti.append(corrente)
        percorsi = []
        n = len(parti)
        for k, indici in enumerate(parti, start=1):
            destinazione = pdf.with_name(f"{pdf.stem}.parte-{k}-di-{n}.pdf")
            if os.path.lexists(destinazione):
                raise ErroreUtente("esiste già un file con il nome di una delle parti", 4)
            nuovo = pikepdf.new()
            for i in indici:
                nuovo.pages.append(sorgente.pages[i])
            marca_pdf(nuovo)
            nuovo.save(destinazione)
            percorsi.append(destinazione)
    return percorsi


class Pubblicazione:
    """I risultati si preparano in una cartella nascosta accanto all'uscita e si pubblicano
    solo alla fine, tutti insieme: niente file a metà se qualcosa va storto, mai una
    sovrascrittura, mai una scrittura che segue un collegamento simbolico."""

    def __init__(self, cartella: Path):
        self.tmp = Path(tempfile.mkdtemp(prefix=".ottimizza-in-corso-", dir=cartella))
        self.pubblicati: list[Path] = []

    def pubblica(self, coppie: list[tuple[Path, Path]]) -> None:
        if any(os.path.lexists(d) for _, d in coppie):
            raise ErroreUtente("nel frattempo è comparso un file con lo stesso nome di un risultato: "
                               "scegli un altro nome", 4)
        try:
            for sorgente, destinazione in coppie:
                dev, ino = _copia_esclusiva(sorgente, destinazione)
                self.pubblicati.append((destinazione, dev, ino))
        except FileExistsError:
            self.annulla()   # se restano file, l'errore lo dice
            raise ErroreUtente("un file con lo stesso nome di un risultato è comparso durante il "
                               "salvataggio: nulla è stato lasciato a metà, riprova", 4)
        except BaseException:
            self.annulla()
            raise

    def annulla(self) -> None:
        """Toglie solo i file creati da noi e ancora nostri; se uno non si può togliere lo dice."""
        rimasti = 0
        for p, dev, ino in self.pubblicati:
            try:
                st = os.stat(p, follow_symlinks=False)
            except FileNotFoundError:
                continue
            except OSError:
                rimasti += 1                # non si può nemmeno controllare: lo si segnala
                continue
            if (st.st_dev, st.st_ino) != (dev, ino):
                continue                    # nel frattempo è diventato un file di qualcun altro
            try:
                p.unlink()
            except OSError:
                rimasti += 1
        self.pubblicati.clear()
        if rimasti:
            raise ErroreUtente(f"salvataggio interrotto e {rimasti} file del risultato non si sono potuti "
                               "togliere: cancellali a mano prima di usare la cartella", 4)

    def chiudi(self) -> bool:
        """Cancella la cartella temporanea; False se qualcosa non si è potuto cancellare."""
        shutil.rmtree(self.tmp, ignore_errors=True)
        return not os.path.lexists(self.tmp)


def _copia_esclusiva(sorgente: Path, destinazione: Path) -> tuple[int, int]:
    """Crea la destinazione solo se non esiste (O_EXCL non segue i collegamenti simbolici).

    Restituisce l'identità (dispositivo, inode) del file creato, presa senza riaprirlo."""
    try:
        os.link(sorgente, destinazione)
        collegato = True
    except FileExistsError:
        raise
    except OSError:
        collegato = False   # file system senza collegamenti (FAT, alcune cartelle di rete): si copia
    if collegato:
        try:
            st = os.stat(sorgente)          # un collegamento fisico ha la stessa identità
        except OSError:
            try:
                os.unlink(destinazione)
            except OSError:
                raise ErroreUtente("salvataggio interrotto e un file del risultato non si è potuto "
                                   "togliere: cancellalo a mano prima di usare la cartella", 4) from None
            raise
        return st.st_dev, st.st_ino
    with open(sorgente, "rb") as s:
        d = open(destinazione, "xb")          # da qui in poi il file è nostro
        try:
            with d:
                st = os.fstat(d.fileno())
                shutil.copyfileobj(s, d)
            return st.st_dev, st.st_ino
        except BaseException:
            # Disco pieno, rete caduta...: la copia appena creata non deve restare a metà
            try:
                os.unlink(destinazione)
            except OSError:
                raise ErroreUtente("salvataggio interrotto e un file del risultato, incompleto, non si è "
                                   "potuto togliere: cancellalo a mano prima di usare la cartella", 4) from None
            raise


def _versioni(m) -> dict:
    v = {"ottimizza": VERSIONE, "python": platform.python_version(), "sistema": platform.system()}
    for nome in ("cv2", "numpy", "img2pdf", "pikepdf"):
        v[nome] = getattr(m[nome], "__version__", "?")
    v["Pillow"] = m["PIL"].__version__
    try:
        import ocrmypdf
        v["ocrmypdf"] = ocrmypdf.__version__
    except ImportError:
        v["ocrmypdf"] = None
    t = trova_tesseract()
    if t:
        try:
            uscita = subprocess.run([t, "--version"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
            v["tesseract"] = (uscita.stdout or uscita.stderr).splitlines()[0]
        except (OSError, subprocess.SubprocessError, IndexError):
            v["tesseract"] = "?"
    else:
        v["tesseract"] = None
    return v


def _elenco_pagine(pagine: list[int]) -> str:
    """[1, 2, 3, 5] -> «1–3, 5»."""
    gruppi: list[list[int]] = []
    for n in sorted(pagine):
        if gruppi and n == gruppi[-1][-1] + 1:
            gruppi[-1].append(n)
        else:
            gruppi.append([n])
    return ", ".join(str(g[0]) if len(g) == 1 else f"{g[0]}–{g[-1]}" for g in gruppi)


def _mb(n: int) -> str:
    return f"{n / MB:.2f}".replace(".", ",") + " MB"


# ---------------------------------------------------------------------------
# Programma principale
# ---------------------------------------------------------------------------

class _Parser(argparse.ArgumentParser):
    """argparse ristampa il valore sbagliato, che può essere un percorso: qui no."""

    def error(self, message):  # noqa: D401
        raise ErroreUtente("argomenti non validi: controlla le opzioni con --help", 2)


def _analizza_argomenti(argv):
    p = _Parser(description="Ottimizza foto e scansioni di documenti, in locale.")
    p.add_argument("ingressi", nargs="+", help="immagini, un PDF di scansione o una cartella")
    p.add_argument("--uscita", help="PDF da creare (predefinito: <primo file>.ottimizzato.pdf)")
    p.add_argument("--profilo", choices=sorted(PROFILI), default="deposito")
    p.add_argument("--rito", choices=sorted(RITI), default="nessuno")
    p.add_argument("--modalita", choices=["auto", "bn", "grigio", "colore"], default="auto",
                   help="forza la modalità per tutte le pagine")
    p.add_argument("--modalita-pagina", action="append", default=[], metavar="N:MODALITA",
                   help="forza la modalità di una pagina, es. 3:colore (ripetibile)")
    p.add_argument("--senza-ritaglio", action="store_true",
                   help="tiene la foto intera: nessun ritaglio né correzione della prospettiva")
    p.add_argument("--cerca-bordi", action="store_true",
                   help="nei PDF che contengono foto (es. scansioni di WhatsApp) cerca il foglio, "
                        "corregge la prospettiva e ritaglia, come per le foto")
    p.add_argument("--senza-ocr", action="store_true", help="non aggiunge il testo ricercabile")
    p.add_argument("--analizza", action="store_true",
                   help="non crea file: prova tutte le pagine e consiglia le opzioni, con il peso stimato")
    p.add_argument("--limite-mb", type=float, help="limite per file personalizzato, in MB")
    p.add_argument("--rapporto", help="file JSON del rapporto (predefinito: accanto al PDF)")
    p.add_argument("--anteprima", action="store_true",
                   help="crea il foglio prima/dopo e lo apre nel visualizzatore del computer")
    return p.parse_args(argv)


def _campione(totale: int) -> list[int]:
    """Pagine da provare (da 1): tutte. Un campione lasciava fuori proprio le pagine a rischio
    (prova reale: testo sotto un'ombra sparito in bianco e nero in una pagina non provata)."""
    return list(range(1, totale + 1))


def analizza(file: list[Path], m) -> dict:
    """Pre-scansione: elabora tutte le pagine in tutte le modalità, senza scrivere nulla.

    Due passate su tutte le pagine, una alla volta: prima si decide se i PDF contengono foto
    (bordi trovati nella maggioranza), poi si stimano i pesi con quella stessa scelta,
    così le stime corrispondono alle opzioni consigliate. Peso senza OCR, profilo deposito."""
    totale = conta_pagine(file, m)
    campione = _campione(totale)
    profilo = PROFILI["deposito"]
    provati = bordi = manuali = 0
    # Avanzamento a unità di lavoro: 1 per pagina nella prima passata, 4 nella seconda
    # (una elaborazione per modalità). La finestra ne ricava il tempo rimanente.
    unita, fatte, pagina_bordi = 5 * totale, 0, 0

    def avanza(n: int, fase: str, pagina: int) -> None:
        nonlocal fatte
        fatte += n
        print(f"analisi {fatte}/{unita} {fase} {pagina}/{totale}", file=sys.stderr, flush=True)

    for g in itera_pagine(file, m, set(campione)):
        h_, w_ = g.bgr.shape[:2]
        if g.angoli_manuali is not None and \
                problema_angoli(g.angoli_manuali, w_, h_, m["numpy"], m["cv2"]) is None:
            manuali += 1   # gli angoli indicati a mano valgono comunque, anche senza --cerca-bordi
        elif g.origine == "pdf":
            provati += 1
            if elabora_pagina(replace(g, origine="pdf-foto"), profilo, m, "bn").prospettiva == "corretta":
                bordi += 1
        del g
        pagina_bordi += 1
        avanza(1, "bordi", pagina_bordi)
    cerca = provati > 0 and bordi * 2 > provati
    pesi = {"auto": 0, "bn": 0, "grigio": 0, "colore": 0}
    scelte_auto: list[str] = []
    da_guardare: list[str] = []
    pagine_prudenti: list[int] = []
    misto = 0
    metodi: list[str] = []
    indice = 0
    for g in itera_pagine(file, m, set(campione)):
        # Indice a parte: zip ed enumerate tratterrebbero la pagina precedente nella loro tupla
        numero = campione[indice]
        indice += 1
        if cerca and g.origine == "pdf":
            g = replace(g, origine="pdf-foto")
        auto = elabora_pagina(g, profilo, m, None)
        scelte_auto.append(auto.modalita)
        metodi.append(auto.metodo_foglio)
        if auto.modalita != "bn":
            da_guardare.append(f"{numero} ({'colore' if auto.modalita == 'colore' else 'tratti grigi'})")
            pagine_prudenti.append(numero)
        pesi["auto"] += len(auto.dati)
        per_modalita = {}
        for modalita in ("bn", "grigio", "colore"):
            per_modalita[modalita] = len(auto.dati) if modalita == auto.modalita else \
                len(elabora_pagina(g, profilo, m, modalita).dati)
            pesi[modalita] += per_modalita[modalita]
        # Peso della scelta prudente: bianco e nero, ma in grigio le pagine a rischio
        misto += per_modalita["grigio"] if auto.modalita != "bn" else per_modalita["bn"]
        del g, auto
        avanza(4, "pesi", numero)
    stime = dict(pesi)   # tutte le pagine provate: pesi misurati, non proiettati
    consigli: list[str] = ["--cerca-bordi"] if cerca else []
    tutte_a_rischio = totale > 0 and len(pagine_prudenti) == totale
    consigliato = None
    if stime["bn"] * 3 <= stime["auto"]:
        if tutte_a_rischio:
            # «bianco e nero con tutte le pagine in grigio» è il grigio: lo si dice così
            # (prova reale: consiglio contorto e peso del bianco e nero che ingannava).
            if stime["grigio"] < stime["auto"]:
                consigli += ["--modalita", "grigio"]
                consigliato = stime["grigio"]
        else:
            consigli += ["--modalita", "bn"]
            # Le pagine con colore o tratti grigi restano in grigio: il bianco e nero
            # può cancellare i tratti deboli (prova reale: testo sotto un'ombra sparito).
            for n in pagine_prudenti:
                consigli += ["--modalita-pagina", f"{n}:grigio"]
            consigliato = misto
    return {"pagine": totale, "provate": len(campione), "stime": stime, "scelte_auto": scelte_auto,
            "da_guardare": da_guardare, "pdf_provati": provati, "pdf_con_bordi": bordi,
            "con_angoli_a_mano": manuali, "tutte_a_rischio": tutte_a_rischio,
            "peso_consigliato": consigliato, "metodi_foglio": metodi,
            "peso_originale": sum(f.stat().st_size for f in file), "consigli": consigli}


def riga_metodi(metodi: list[str]) -> str | None:
    """«Foglio raddrizzato con: angoli a mano 6 pagine; …»: quale metodo ha lavorato.
    Prova reale: si attribuiva a DocAligner un lavoro fatto dagli angoli a mano."""
    nomi = (("a mano", "angoli a mano"), ("automatico", "ricerca automatica"),
            ("docaligner", "DocAligner"), ("", "nessuna correzione"))
    parti = [f"{testo} {metodi.count(k)}" for k, testo in nomi if metodi.count(k)]
    return ("Foglio raddrizzato con (pagine): " + "; ".join(parti) + ".") if parti else None


def stampa_analisi(a: dict) -> None:
    print(f"Analisi: {a['pagine']} pagine, tutte provate (nessun file creato).")
    print(f"Peso dell'originale: {_mb(a['peso_originale'])}.")
    s = a["stime"]
    conteggio = {k: a["scelte_auto"].count(k) for k in ("bn", "grigio", "colore")}
    print(f"Scelta automatica: {conteggio['bn']} bianco e nero, "
          f"{conteggio['grigio']} grigio, {conteggio['colore']} colore.")
    print(f"Peso stimato: automatico {_mb(s['auto'])}; bianco e nero {_mb(s['bn'])}; "
          f"grigio {_mb(s['grigio'])}; colore {_mb(s['colore'])}.")
    if a["con_angoli_a_mano"]:
        print(f"Angoli indicati a mano: {a['con_angoli_a_mano']} su {a['provate']} pagine; "
              "verranno usati anche nell'ottimizzazione.")
    if a["pdf_provati"]:
        print(f"Bordi del foglio trovati (pagine senza angoli a mano): {a['pdf_con_bordi']} su {a['pdf_provati']} pagine"
              + (": il PDF sembra contenere foto." if "--cerca-bordi" in a["consigli"]
                 else ". Se il foglio è storto o esce dalla foto, indica gli angoli a mano."))
    if a.get("tutte_a_rischio") and "--modalita" in a["consigli"]:
        print("Tutte le pagine hanno colore o tratti deboli (anche ombre o carta ingiallita): il bianco "
              "e nero rischia di cancellare parti del testo. Consiglio il grigio per tutto il documento; "
              "il bianco e nero solo se hai controllato nell'anteprima che ogni pagina si legge.")
    elif "--modalita" in a["consigli"]:
        print("Il bianco e nero pesa molto meno: va bene se il documento è solo testo stampato. "
              "Con annotazioni a matita o timbri e firme da conservare in colore, resta su automatico.")
        if a["da_guardare"]:
            print("Consiglio queste pagine in grigio, perché in bianco e nero i tratti deboli possono "
                  "sparire (se conta il colore, sceglile a colori): " + ", ".join(a["da_guardare"])
                  + ".")
    if a.get("peso_consigliato") is not None:
        print(f"Peso stimato con le opzioni consigliate: {_mb(a['peso_consigliato'])}.")
        if a["peso_consigliato"] >= a["peso_originale"]:
            # Prova reale: si consigliavano 18 MB per un originale di 14,7 MB.
            print("Attenzione: con queste opzioni il file non pesa meno dell'originale. Se il peso conta, "
                  "tieni l'originale oppure usa il bianco e nero dopo averlo controllato nell'anteprima.")
    riga = riga_metodi(a.get("metodi_foglio", []))
    if riga:
        print(riga)
    print("Opzioni consigliate: " + (" ".join(a["consigli"]) if a["consigli"] else "nessuna (va bene così)"))
    print("Le stime valgono per il profilo deposito, senza il testo ricercabile, che aggiunge poco.")


def esegui(argv=None) -> int:
    global _IN_ANALISI
    args = _analizza_argomenti(argv)
    _IN_ANALISI = bool(args.analizza)
    m = _importa_dipendenze()
    file = raccogli_ingressi(args.ingressi)
    if args.analizza:
        stampa_analisi(analizza(file, m))
        return 0
    uscita = Path(args.uscita) if args.uscita else uscita_libera(file[0])
    if args.limite_mb is not None and not (math.isfinite(args.limite_mb) and args.limite_mb > 0):
        raise ErroreUtente("--limite-mb deve essere un numero maggiore di zero")
    if uscita.suffix.lower() != ".pdf":
        raise ErroreUtente("il file d'uscita deve avere estensione .pdf")
    if os.path.lexists(uscita):
        raise ErroreUtente("il file d'uscita esiste già: scegli un altro nome", 4)
    if any(uscita.resolve() == f.resolve() for f in file):
        raise ErroreUtente("il file d'uscita coincide con un originale", 4)
    rapporto_path = Path(args.rapporto) if args.rapporto else uscita.with_suffix(".rapporto.json")
    if rapporto_path.resolve() == uscita.resolve():
        raise ErroreUtente("il rapporto non può avere lo stesso nome del PDF d'uscita", 4)
    if os.path.lexists(rapporto_path):
        raise ErroreUtente("il file del rapporto esiste già: scegli un altro nome", 4)

    if not uscita.parent.is_dir():
        raise ErroreUtente("la cartella del file d'uscita non esiste")
    pub = Pubblicazione(uscita.parent)
    # Il log nasce nella cartella temporanea, solo se c'è qualcosa da scrivere (delay=True)
    gestore = logging.FileHandler(str(pub.tmp / "lavoro.log"), encoding="utf-8", delay=True)
    gestore.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    log.addHandler(gestore)
    log.setLevel(logging.INFO)
    try:
        return _esegui_lavoro(args, m, file, uscita, rapporto_path, pub)
    except ErroreUtente:
        raise
    except BaseException as e:
        if type(e).__name__ in ("DecompressionBombError", "DecompressionBombWarning"):
            raise ErroreUtente("un'immagine è troppo grande da elaborare (oltre 150 milioni di pixel)") from None
        with contextlib.suppress(Exception):
            log.exception("errore interno")
        raise
    finally:
        # Qualunque cosa accada qui, la cartella temporanea si cancella sempre.
        try:
            log.removeHandler(gestore)
            gestore.close()
            # Il log (solo dettagli tecnici, senza contenuti) resta accanto all'uscita se non è vuoto.
            registro = pub.tmp / "lavoro.log"
            if registro.exists() and registro.stat().st_size and not os.path.lexists(uscita.with_suffix(".log")):
                _copia_esclusiva(registro, uscita.with_suffix(".log"))
        except OSError:
            pass                            # il log è un aiuto, non deve cambiare l'esito
        except ErroreUtente:
            # Una copia del log rimasta a metà è un residuo: lo si dice, senza percorsi
            print("Avviso: accanto al PDF è rimasto un file .log incompleto: cancellalo a mano.")
        finally:
            if not pub.chiudi():
                print("Avviso: una cartella temporanea nascosta (.ottimizza-in-corso-...) accanto "
                      "al PDF non si è potuta cancellare: può contenere copie del lavoro, cancellala a mano.")


def _esegui_lavoro(args, m, file: list[Path], uscita: Path, rapporto_path: Path, pub: Pubblicazione) -> int:
    impronte_prima = {str(i): sha256_file(f) for i, f in enumerate(file, start=1)}
    peso_ingresso = sum(f.stat().st_size for f in file)

    forzate: dict[int, str] = {}
    for voce in args.modalita_pagina:
        try:
            n, mod = voce.split(":")
            if mod not in {"bn", "grigio", "colore"}:
                raise ValueError
            forzate[int(n)] = mod
        except ValueError:
            raise ErroreUtente("formato di --modalita-pagina non valido (usa N:bn, N:grigio o N:colore)")

    profilo = PROFILI[args.profilo]
    conserva = args.profilo == "conserva"
    if conserva and (forzate or args.modalita != "auto" or args.senza_ritaglio):
        raise ErroreUtente("il profilo conserva non modifica le immagini: togli --modalita, "
                           "--modalita-pagina e --senza-ritaglio")
    if args.cerca_bordi and (conserva or args.senza_ritaglio):
        raise ErroreUtente("--cerca-bordi serve a ritagliare: non si usa con il profilo conserva "
                           "né con --senza-ritaglio")
    if args.profilo == "fedele" and (args.modalita not in ("auto", "colore")
                                     or any(v != "colore" for v in forzate.values())):
        raise ErroreUtente("il profilo fedele è sempre a colori: togli --modalita o usa il profilo deposito")
    totale = 0 if conserva else conta_pagine(file, m)
    fuori = sorted(n for n in forzate if not 1 <= n <= totale)
    if fuori:
        raise ErroreUtente(f"--modalita-pagina indica pagine che non esistono (le pagine sono {totale})")
    elaborate: list[PaginaElaborata] = []
    numeri_file: list[int] = []
    for numero, g in enumerate([] if conserva else itera_pagine(file, m), start=1):
        forzata = forzate.get(numero) or (None if args.modalita == "auto" else args.modalita)
        if args.profilo == "atto-della-parte-penale" and forzata not in (None, "bn"):
            raise ErroreUtente("il profilo atto-della-parte-penale è sempre in bianco e nero: "
                               "togli --modalita o --modalita-pagina, oppure usa il profilo deposito")
        if args.cerca_bordi and g.origine == "pdf":
            # La pagina del PDF è una foto: si cerca il foglio e si stimano i dpi come per le foto.
            g.origine = "pdf-foto"
        elaborate.append(elabora_pagina(g, profilo, m, forzata, ritaglio=not args.senza_ritaglio))
        numeri_file.append(g.numero_file)
        del g
        print(f"pagina {numero}/{totale} elaborata", file=sys.stderr, flush=True)

    with tempfile.TemporaryDirectory(prefix="ottimizza-") as tmp:
        provvisorio = Path(tmp) / "senza-ocr.pdf"
        if conserva:
            elaborate, numeri_file = assembla_conservativo(file, provvisorio, m)
        else:
            assembla_pdf(elaborate, provvisorio, m)
        ocr_fatto, avviso_ocr = False, ""
        if not args.senza_ocr:
            # Nessun --oversample: nella prova del 13/12/2026 non ha migliorato in modo
            # costante l'OCR del testo piccolo e ha aumentato i codici letti male.
            con_ocr = Path(tmp) / "con-ocr.pdf"
            ocr_fatto, avviso_ocr = applica_ocr(provvisorio, con_ocr)
            if ocr_fatto:
                provvisorio = con_ocr
        pronto = pub.tmp / uscita.name
        with m["pikepdf"].open(provvisorio) as finale:
            marca_pdf(finale)
            finale.save(pronto)

    peso_uscita = pronto.stat().st_size
    # Testo effettivo pagina per pagina, anche quello già presente nei PDF conservati
    caratteri = caratteri_per_pagina(pronto, m)
    rito = RITI[args.rito]
    limite = args.limite_mb or rito["per_file"]
    parti: list[Path] = []
    avvisi_generali: list[str] = []
    violazioni: list[str] = []   # requisiti del deposito non rispettati
    if avviso_ocr:
        avvisi_generali.append(avviso_ocr)
    if peso_uscita > peso_ingresso:
        avvisi_generali.append("il PDF pesa più delle foto d'origine (foto piccole o già molto compresse): "
                               "se il peso conta, prova il profilo con meno dpi o la modalità bianco e nero")
    if limite and peso_uscita > limite * MB:
        parti = suddividi(pronto, int(limite * MB), m)
        avvisi_generali.append(f"il PDF supera il limite di {limite:g} MB: diviso in {len(parti)} parti")
    # Ogni file da depositare va controllato col limite scelto e con quello del rito.
    limiti = [x for x in (limite, rito["per_file"]) if x]
    for q in parti or [pronto]:
        for x in limiti:
            if q.stat().st_size > x * MB:
                violazioni.append(f"un file pesa {_mb(q.stat().st_size)}, oltre il limite di {x:g} MB per file")
                break
    if rito.get("max_file") and len(parti) > rito["max_file"]:
        violazioni.append(f"{len(parti)} parti, oltre il massimo di {rito['max_file']} file per deposito")
    peso_deposito = sum(q.stat().st_size for q in parti) if parti else peso_uscita
    if rito["totale"] and peso_deposito > rito["totale"] * MB:
        violazioni.append(f"{_mb(peso_deposito)} in tutto, oltre il limite complessivo di {rito['totale']} MB")
    if rito["totale"]:
        quota = peso_deposito / (rito["totale"] * MB) * 100
        avvisi_generali.append(f"occupa il {quota:.1f}% del limite complessivo del deposito ({rito['nota']})"
                               .replace(".", ",", 1))

    # Avvisi per pagina calcolati una volta sola: uguali nel rapporto e sul terminale.
    for i, e in enumerate(elaborate, start=1):
        if ocr_fatto and caratteri[i - 1] < 20:
            e.avvisi.append("poco o nessun testo riconosciuto")
        if e.altezza_caratteri_px and e.altezza_caratteri_px < 14:
            e.avvisi.append("caratteri molto piccoli: il testo ricercabile può contenere errori")
    violazioni += [f"pagina {i}: {e.violazione}" for i, e in enumerate(elaborate, start=1) if e.violazione]
    avvisi_generali += [f"REQUISITO NON RISPETTATO: {v}" for v in violazioni]
    requisiti_ok = not violazioni

    impronte_dopo = {str(i): sha256_file(f) for i, f in enumerate(file, start=1)}
    if impronte_dopo != impronte_prima:   # non dovrebbe mai accadere
        raise ErroreUtente("un originale risulta modificato durante l'elaborazione: controlla subito", 1)

    rapporto = {
        "versioni": _versioni(m),
        "profilo": args.profilo,
        "rito": args.rito,
        "ingressi": [{"file": i, "sha256": h} for i, h in impronte_prima.items()],
        "peso_ingresso_byte": peso_ingresso,
        "uscita": {"sha256": sha256_file(pronto), "peso_byte": peso_uscita,
                   "parti": [{"sha256": sha256_file(p), "peso_byte": p.stat().st_size} for p in parti]},
        "ocr": ocr_fatto,                 # OCR eseguito in questa elaborazione
        "pagine_con_testo": sum(1 for c in caratteri if c > 0),   # testo presente, anche già esistente
        "requisiti_rispettati": requisiti_ok,
        "requisiti_non_rispettati": violazioni,
        "pagine": [{
            "numero": i, "file": numero_file, "modalita": e.modalita, "dpi": e.dpi,
            "pixel": [e.larghezza_px, e.altezza_px], "formato": e.formato,
            "prospettiva": e.prospettiva, "metodo_foglio": e.metodo_foglio or None,
            "inclinazione_gradi": e.inclinazione_gradi,
            "byte_immagine": len(e.dati), "caratteri_riconosciuti": caratteri[i - 1] if i - 1 < len(caratteri) else 0,
            "avvisi": e.avvisi,
        } for i, (e, numero_file) in enumerate(zip(elaborate, numeri_file), start=1)],
        "avvisi": avvisi_generali,
    }
    rapporto_pronto = pub.tmp / "rapporto.json"
    with open(rapporto_pronto, "x", encoding="utf-8") as f:
        json.dump(rapporto, f, ensure_ascii=False, indent=2)
    # Tutto pronto: si pubblica insieme (PDF, parti, rapporto). Il rapporto per ultimo.
    pub.pubblica([(pronto, uscita)] + [(q, uscita.parent / q.name) for q in parti]
                 + [(rapporto_pronto, rapporto_path)])

    # Riepilogo: solo numeri e avvisi, nessun testo né nome di file.
    conteggio = {k: sum(1 for e in elaborate if e.modalita == k) for k in ("bn", "grigio", "colore")}
    riduzione = (1 - peso_uscita / peso_ingresso) * 100 if peso_ingresso else 0
    print(f"Fatto: {len(file)} file, {len(elaborate)} pagine.")
    print(f"Peso: {_mb(peso_ingresso)} -> {_mb(peso_uscita)} ({riduzione:+.0f}% di riduzione)".replace("+", ""))
    if conserva:
        print("Pagine: immagini originali, senza ritagli né ritocchi (profilo conserva).")
    else:
        print(f"Pagine: {conteggio['bn']} bianco e nero, {conteggio['grigio']} grigio, {conteggio['colore']} colore.")
        riga = riga_metodi([e.metodo_foglio for e in elaborate])
        if riga:
            print(riga)
        # Scelta automatica prudente: segni grigi isolati (matita, ma anche macchie di
        # fotocopia) mandano la pagina in grigio. Se è successo a tutte, si suggerisce la prova.
        if (args.modalita == "auto" and not args.modalita_pagina and not profilo["modalita_fissa"]
                and elaborate and conteggio["grigio"] == len(elaborate)):
            print("Suggerimento: tutte le pagine sono in grigio. Se il documento è solo testo stampato, "
                  "senza annotazioni a matita, prova --modalita bn: di solito pesa molto meno. "
                  "Poi controlla a vista timbri e firme.")
    con_testo = sum(1 for c in caratteri if c > 0)
    if con_testo == len(caratteri) and caratteri:
        print("Testo ricercabile: sì, in tutte le pagine.")
    elif con_testo:
        print(f"Testo ricercabile: in parte ({con_testo} su {len(caratteri)} pagine).")
    else:
        print("Testo ricercabile: no.")
    # Avvisi uguali su più pagine in una riga sola («Avviso pagine 1–6: ...»)
    per_avviso: dict[str, list[int]] = {}
    for i, e in enumerate(elaborate, start=1):
        for a in e.avvisi:
            if a != "dimensione reale stimata come A4":
                per_avviso.setdefault(a, []).append(i)
    for a, pagine in per_avviso.items():
        etichetta = "pagina" if len(pagine) == 1 else "pagine"
        print(f"Avviso {etichetta} {_elenco_pagine(pagine)}: {a}")
    for a in avvisi_generali:
        print("Avviso: " + a)
    if parti:
        print(f"Creati {len(parti)} file in parti, accanto al PDF completo.")
    if not requisiti_ok:
        print("ATTENZIONE: il risultato non rispetta un requisito del deposito (vedi avvisi sopra).")
    if args.cerca_bordi:
        print("Nota: con --cerca-bordi le pagine dei PDF sono impaginate come A4, come le foto.")
    print("Originali invariati (impronte SHA-256 controllate). Rapporto dettagliato salvato accanto al PDF.")
    print("Prima di depositare, confronta a vista ogni pagina con l'originale.")

    if args.anteprima:
        try:
            from anteprima import crea_anteprima, apri_nel_visualizzatore
            foglio = crea_anteprima(file, uscita)
            apri_nel_visualizzatore(foglio)
            print("Anteprima prima/dopo aperta nel visualizzatore del computer.")
        except Exception as e:  # l'anteprima non deve far fallire il lavoro già fatto
            log.error("anteprima non riuscita: %s", e)
            print("Avviso: anteprima non riuscita; apri il PDF e confrontalo con le foto.")
    return 0


log.addHandler(logging.NullHandler())
log.propagate = False
logging.raiseExceptions = False


def main(argv=None) -> int:
    try:
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass
    try:
        return esegui(argv)
    except ErroreUtente as e:
        print(f"Errore: {e}.")
        return e.codice
    except KeyboardInterrupt:
        print("Interrotto.")
        return 1
    except Exception as e:   # messaggio generico: i dettagli (senza contenuti) restano nel log locale
        try:
            log.exception("errore interno")
        except Exception:  # noqa: BLE001  il log non deve mai produrre traceback a video
            pass
        if _IN_ANALISI:
            print(f"Errore interno durante l'analisi ({type(e).__name__}). Nessun file è stato creato.")
        else:
            print(f"Errore interno ({type(e).__name__}). I dettagli tecnici sono nel file .log accanto all'uscita.")
        return 1
    finally:
        # Ogni esecuzione chiude i propri file di log: chiamate ripetute non li accumulano.
        for h in list(log.handlers):
            if isinstance(h, logging.FileHandler):
                log.removeHandler(h)
                h.close()


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    sys.exit(main())

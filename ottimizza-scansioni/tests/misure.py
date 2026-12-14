"""Strumenti di misura per i test di accettazione di ottimizza-scansioni.

Solo numpy e OpenCV per le metriche (niente scikit-image). Le dipendenze per i PDF
(pypdfium2, pikepdf, Pillow) servono soltanto alle funzioni che leggono PDF.
"""
from __future__ import annotations

import hashlib
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np

QUI = Path(__file__).resolve().parent
SCRIPT = QUI.parent / "ottimizza-scansioni" / "scripts" / "ottimizza.py"


# ---------------------------------------------------------------- testo: CER e token

def _normalizza(testo: str) -> str:
    """Spazi multipli ridotti a uno, a capo trattati come spazio, estremi tolti."""
    return re.sub(r"\s+", " ", testo.replace("\r", " ").replace("\n", " ")).strip()


def _distanza_levenshtein(a: str, b: str) -> int:
    """Distanza di edit globale (algoritmo di Myers/Hyyro a parallelismo di bit)."""
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    m = len(b)
    peq: dict[str, int] = {}
    for i, c in enumerate(b):
        peq[c] = peq.get(c, 0) | (1 << i)
    mask = (1 << m) - 1
    alto = 1 << (m - 1)
    pv, mv, punteggio = mask, 0, m
    for c in a:
        eq = peq.get(c, 0)
        xv = eq | mv
        xh = (((eq & pv) + pv) ^ pv) | eq
        ph = (mv | ~(xh | pv)) & mask
        mh = pv & xh
        if ph & alto:
            punteggio += 1
        elif mh & alto:
            punteggio -= 1
        ph = ((ph << 1) | 1) & mask
        mh = (mh << 1) & mask
        pv = (mh | ~(xv | ph)) & mask
        mv = ph & xv
    return punteggio


def cer(ocr: str, vero: str) -> float:
    """Tasso di errore sui caratteri: distanza di Levenshtein / lunghezza del testo vero."""
    o, v = _normalizza(ocr or ""), _normalizza(vero)
    if not v:
        return 0.0 if not o else 1.0
    return _distanza_levenshtein(o, v) / len(v)


def token_esatti(testo: str, token: list[str]) -> list[bool]:
    """Per ogni token critico: compare identico nel testo (spazi normalizzati)?"""
    # A confini di parola: «1234» non deve risultare presente dentro «912345».
    t = _normalizza(testo or "")
    return [re.search(r"(?<![\w])" + re.escape(_normalizza(x)) + r"(?![\w])", t) is not None
            for x in token]


# ---------------------------------------------------------------- SSIM

def ssim(a_gray, b_gray) -> float:
    """SSIM standard: finestra gaussiana 11x11, sigma 1,5, K1=0,01, K2=0,03, L=255."""
    a = np.asarray(a_gray, dtype=np.float64)
    b = np.asarray(b_gray, dtype=np.float64)
    if a.shape != b.shape:
        raise ValueError(f"forme diverse: {a.shape} e {b.shape}")
    c1, c2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2

    def g(x):
        return cv2.GaussianBlur(x, (11, 11), 1.5, borderType=cv2.BORDER_REFLECT)

    mu_a, mu_b = g(a), g(b)
    saa = g(a * a) - mu_a * mu_a
    sbb = g(b * b) - mu_b * mu_b
    sab = g(a * b) - mu_a * mu_b
    mappa = ((2 * mu_a * mu_b + c1) * (2 * sab + c2)) / ((mu_a ** 2 + mu_b ** 2 + c1) * (saa + sbb + c2))
    return float(mappa[5:-5, 5:-5].mean())


# ---------------------------------------------------------------- colore

def bgr_a_lab(bgr_uint8):
    """BGR uint8 -> CIELAB vero (L 0-100, a e b circa +-128) in float32."""
    return cv2.cvtColor(np.asarray(bgr_uint8).astype(np.float32) / 255.0, cv2.COLOR_BGR2LAB)


def delta_e00(lab1, lab2):
    """Differenza di colore CIEDE2000 (kL=kC=kH=1), per pixel. Ingressi: array (...,3)."""
    l1, a1, b1 = (np.asarray(lab1, dtype=np.float64)[..., i] for i in range(3))
    l2, a2, b2 = (np.asarray(lab2, dtype=np.float64)[..., i] for i in range(3))
    c1, c2 = np.hypot(a1, b1), np.hypot(a2, b2)
    cm = (c1 + c2) / 2
    g = 0.5 * (1 - np.sqrt(cm ** 7 / (cm ** 7 + 25.0 ** 7)))
    a1p, a2p = (1 + g) * a1, (1 + g) * a2
    c1p, c2p = np.hypot(a1p, b1), np.hypot(a2p, b2)
    h1p = np.degrees(np.arctan2(b1, a1p)) % 360
    h2p = np.degrees(np.arctan2(b2, a2p)) % 360
    dl = l2 - l1
    dc = c2p - c1p
    dh = h2p - h1p
    dh = np.where(dh > 180, dh - 360, dh)
    dh = np.where(dh < -180, dh + 360, dh)
    dh = np.where((c1p * c2p) == 0, 0.0, dh)
    dH = 2 * np.sqrt(c1p * c2p) * np.sin(np.radians(dh) / 2)
    lpm = (l1 + l2) / 2
    cpm = (c1p + c2p) / 2
    somma = h1p + h2p
    hpm = np.where(np.abs(h1p - h2p) <= 180, somma / 2,
                   np.where(somma < 360, (somma + 360) / 2, (somma - 360) / 2))
    hpm = np.where((c1p * c2p) == 0, somma, hpm)
    t = (1 - 0.17 * np.cos(np.radians(hpm - 30)) + 0.24 * np.cos(np.radians(2 * hpm))
         + 0.32 * np.cos(np.radians(3 * hpm + 6)) - 0.20 * np.cos(np.radians(4 * hpm - 63)))
    dtheta = 30 * np.exp(-(((hpm - 275) / 25) ** 2))
    rc = 2 * np.sqrt(cpm ** 7 / (cpm ** 7 + 25.0 ** 7))
    sl = 1 + 0.015 * (lpm - 50) ** 2 / np.sqrt(20 + (lpm - 50) ** 2)
    sc = 1 + 0.045 * cpm
    sh = 1 + 0.015 * cpm * t
    rt = -np.sin(np.radians(2 * dtheta)) * rc
    return np.sqrt((dl / sl) ** 2 + (dc / sc) ** 2 + (dH / sh) ** 2 + rt * (dc / sc) * (dH / sh))


# ---------------------------------------------------------------- allineamento

def _grigio(img):
    if img.ndim == 2:
        return img
    return cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)


def _bbox_inchiostro(g):
    """Riquadro dell'inchiostro (pixel scuri), robusto ai punti isolati: (x0, y0, x1, y1)."""
    ys, xs = np.where(g < 128)
    h, w = g.shape
    if len(xs) < 50:
        return 0.0, 0.0, float(w), float(h)
    return (float(np.percentile(xs, 0.3)), float(np.percentile(ys, 0.3)),
            float(np.percentile(xs, 99.7)), float(np.percentile(ys, 99.7)))


def allinea(img, rif, scala_ecc: float = 0.25, dettagli: bool = False):
    """Allinea `img` a `rif` con findTransformECC (omografia, ripiego affine).

    Il calcolo parte a 1/8 della scala e sale a 1/4 (scala_ecc, 25% come da
    preregistrazione) e, se scala_ecc < 0,5, un ultimo passo al 50% per precisione.
    Restituisce (immagine allineata alle dimensioni di `rif`, omografia H a piena
    scala, con la convenzione di cv2.WARP_INVERSE_MAP: coordinate di rif -> coordinate
    dell'immagine ridimensionata a rif). Con dettagli=True aggiunge un dizionario.
    """
    hr, wr = rif.shape[:2]
    base = cv2.resize(img, (wr, hr), interpolation=cv2.INTER_AREA if img.shape[1] > wr else cv2.INTER_CUBIC)
    g_img, g_rif = _grigio(base), _grigio(rif)
    livelli = [scala_ecc / 2, scala_ecc]
    if scala_ecc < 0.5:
        livelli.append(0.5)
    H = None
    info = {"cc": [], "errori": []}
    for k, s in enumerate(livelli):
        dim = (max(8, int(wr * s)), max(8, int(hr * s)))
        gi = cv2.resize(g_img, dim, interpolation=cv2.INTER_AREA)
        gr = cv2.resize(g_rif, dim, interpolation=cv2.INTER_AREA)
        if H is None:
            x0r, y0r, x1r, y1r = _bbox_inchiostro(gr)
            x0i, y0i, x1i, y1i = _bbox_inchiostro(gi)
            sx = (x1i - x0i) / max(x1r - x0r, 1.0)
            sy = (y1i - y0i) / max(y1r - y0r, 1.0)
            H = np.array([[sx, 0, x0i - x0r * sx], [0, sy, y0i - y0r * sy], [0, 0, 1]], dtype=np.float32)
        else:
            r = s / livelli[k - 1]
            S = np.diag([r, r, 1.0]).astype(np.float32)
            H = (S @ H @ np.linalg.inv(S)).astype(np.float32)
        t = np.float32(gr) / 255.0
        i = np.float32(gi) / 255.0
        criteri = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 150, 1e-6)
        fatto = False
        for tipo in (cv2.MOTION_HOMOGRAPHY, cv2.MOTION_AFFINE):
            try:
                if tipo == cv2.MOTION_HOMOGRAPHY:
                    w0 = H.copy()
                else:
                    w0 = H[:2].copy()
                cc, w1 = cv2.findTransformECC(t, i, w0, tipo, criteri, None, (15, 9, 5)[min(k, 2)])
                H = w1.astype(np.float32) if tipo == cv2.MOTION_HOMOGRAPHY else \
                    np.vstack([w1, [0, 0, 1]]).astype(np.float32)
                info["cc"].append(round(float(cc), 4))
                fatto = True
                break
            except cv2.error as e:
                info["errori"].append(f"livello {s:g} {'omografia' if tipo == cv2.MOTION_HOMOGRAPHY else 'affine'}: "
                                      f"{str(e).splitlines()[-1][:80]}")
        if not fatto:
            info["cc"].append(None)
    ultimo = livelli[-1]
    S = np.diag([1 / ultimo, 1 / ultimo, 1.0]).astype(np.float64)
    Hp = S @ H.astype(np.float64) @ np.linalg.inv(S)
    bordo = (255, 255, 255) if base.ndim == 3 else 255
    allineata = cv2.warpPerspective(base, Hp, (wr, hr), flags=cv2.INTER_LINEAR + cv2.WARP_INVERSE_MAP,
                                    borderMode=cv2.BORDER_CONSTANT, borderValue=bordo)
    info["angolo_gradi"] = math.degrees(math.atan2(Hp[1, 0], Hp[0, 0]))
    return (allineata, Hp, info) if dettagli else (allineata, Hp)


def allineamento_riuscito(info: dict, soglia: float = 0.5) -> bool:
    """L'ultimo livello dell'allineamento ECC è riuscito con correlazione sufficiente."""
    cc = info.get("cc") or []
    ultimo = cc[-1] if cc else None
    return isinstance(ultimo, (int, float)) and math.isfinite(ultimo) and ultimo >= soglia


def ridimensiona(img, forma_riferimento):
    """Solo ridimensionamento alle dimensioni della verita' (l'«ingresso allineato» del protocollo)."""
    h, w = forma_riferimento[:2]
    return cv2.resize(img, (w, h), interpolation=cv2.INTER_AREA if img.shape[1] > w else cv2.INTER_CUBIC)


def ingresso_corretto(meta, ingresso_bgr, verita_shape):
    """Porta l'ingresso nelle coordinate della verita' con la sola geometria (omografia dagli
    angoli noti della pagina). Senza angoli, semplice ridimensionamento."""
    h, w = verita_shape[:2]
    ang = meta.get("angoli_pagina_in_ingresso")
    if not ang:
        return ridimensiona(ingresso_bgr, verita_shape)
    src = np.array(ang, dtype=np.float32).reshape(4, 2)
    dst = np.array([[0, 0], [w - 1, 0], [w - 1, h - 1], [0, h - 1]], dtype=np.float32)
    M = cv2.getPerspectiveTransform(src, dst)
    return cv2.warpPerspective(ingresso_bgr, M, (w, h), flags=cv2.INTER_LINEAR,
                               borderMode=cv2.BORDER_CONSTANT, borderValue=(255, 255, 255))


# ---------------------------------------------------------------- PDF

def rendi_pdf(pdf, dpi: float) -> list:
    """Pagine del PDF come array BGR uint8 alla risoluzione richiesta."""
    import pypdfium2 as pdfium
    doc = pdfium.PdfDocument(str(pdf))
    try:
        pagine = []
        for i in range(len(doc)):
            pil = doc[i].render(scale=dpi / 72.0).to_pil().convert("RGB")
            pagine.append(cv2.cvtColor(np.array(pil), cv2.COLOR_RGB2BGR))
        return pagine
    finally:
        doc.close()


def testo_pdf(pdf) -> list[str]:
    """Testo di ciascuna pagina (livello di testo del PDF) con pypdfium2."""
    import pypdfium2 as pdfium
    doc = pdfium.PdfDocument(str(pdf))
    try:
        return [doc[i].get_textpage().get_text_range() for i in range(len(doc))]
    finally:
        doc.close()


def immagini_pdf(pdf) -> list[tuple]:
    """Per ogni immagine di ogni pagina: (filtro, bit per componente, immagine PIL o None,
    byte grezzi del flusso)."""
    import pikepdf
    from pikepdf import PdfImage
    risultato = []
    with pikepdf.open(pdf) as doc:
        for pagina in doc.pages:
            for _, oggetto in pagina.images.items():
                filtro = oggetto.get("/Filter")
                if filtro is None:
                    nome = ""
                elif isinstance(filtro, pikepdf.Array):
                    nome = "+".join(str(f) for f in filtro)
                else:
                    nome = str(filtro)
                pi = PdfImage(oggetto)
                try:
                    pil = pi.as_pil_image()
                    pil.load()
                except Exception:
                    pil = None
                risultato.append((nome, int(pi.bits_per_component), pil, bytes(oggetto.read_raw_bytes())))
    return risultato


# ---------------------------------------------------------------- OCR

_CACHE_OCR: dict[str, str] = {}


def _tesseract() -> str | None:
    t = shutil.which("tesseract")
    if t:
        return t
    for c in ("/opt/homebrew/bin/tesseract", "/usr/local/bin/tesseract", "/usr/bin/tesseract"):
        if os.path.isfile(c):
            return c
    if os.name == "nt":
        for base in (os.environ.get("ProgramFiles"), os.environ.get("LOCALAPPDATA")):
            if base:
                p = Path(base) / "Tesseract-OCR" / "tesseract.exe"
                if p.is_file():
                    return str(p)
    return None


def ocr_disponibile() -> bool:
    t = _tesseract()
    if not t:
        return False
    try:
        u = subprocess.run([t, "--list-langs"], capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return False
    return "ita" in (u.stdout + u.stderr).split()


def ocr_immagine(sorgente) -> str | None:
    """Testo riconosciuto da Tesseract (italiano, psm 3), o None se Tesseract manca."""
    t = _tesseract()
    if not t:
        return None
    if isinstance(sorgente, (str, Path)):
        chiave = "f:" + hashlib.sha1(Path(sorgente).read_bytes()).hexdigest()
        img = None
    else:
        img = np.ascontiguousarray(sorgente)
        chiave = f"a:{img.shape}:" + hashlib.sha1(img.tobytes()).hexdigest()
    if chiave in _CACHE_OCR:
        return _CACHE_OCR[chiave]
    with tempfile.TemporaryDirectory(prefix="ocr-") as tmp:
        if img is not None:
            percorso = str(Path(tmp) / "in.png")
            cv2.imwrite(percorso, img)
        else:
            percorso = str(sorgente)
        u = subprocess.run([t, percorso, "stdout", "-l", "ita", "--psm", "3"], capture_output=True,
                           encoding="utf-8", errors="replace", timeout=900)
    _CACHE_OCR[chiave] = u.stdout
    return u.stdout


# ---------------------------------------------------------------- riga di comando

def esegui_cli(args: list, env: dict | None = None) -> tuple[int, str, str]:
    """Esegue ottimizza.py in un processo separato. Restituisce (codice, stdout, stderr)."""
    ambiente = dict(os.environ if env is None else env)
    ambiente["PYTHONIOENCODING"] = "utf-8"
    u = subprocess.run([sys.executable, str(SCRIPT), *[str(a) for a in args]], capture_output=True,
                       encoding="utf-8", errors="replace", env=ambiente, timeout=3600)
    return u.returncode, u.stdout, u.stderr

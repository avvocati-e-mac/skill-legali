"""Pagine sintetiche con ombra calda (gialla), con verità nota. Vedi PREREGISTRAZIONE-ombre.md.

Nessun dato reale: la pagina pulita viene da make_fixture.pagina, l'ombra è disegnata qui.
"""
from __future__ import annotations

import cv2
import numpy as np

import make_fixture as F

TARATURA = list(range(1, 7))
VERIFICA = list(range(1001, 1013))


def pagina_con_ombra(seed: int, tipo: str) -> dict:
    """tipo: 'testo' (verità: non a colori) o 'timbro' (verità: a colori).

    Restituisce: ingresso (BGR con ombra), verita (BGR pulita), peso (0..1, dove c'è ombra),
    maschere (riquadri dei segni colorati della verità)."""
    elementi = frozenset({"timbro", "firma", "evidenziatore"}) if tipo == "timbro" else frozenset()
    # Astra: SCARTO_SEME è globale e altri test lo cambiano; qui le pagine devono essere
    # sempre le stesse, in qualunque ordine si eseguano i test.
    prima, F.SCARTO_SEME = F.SCARTO_SEME, 0
    try:
        pag, pm = F.pagina(seed, elementi=elementi)
    finally:
        F.SCARTO_SEME = prima
    verita = cv2.cvtColor(np.array(pag), cv2.COLOR_RGB2BGR)
    h, w = verita.shape[:2]
    rng = np.random.default_rng(50_000 + seed)
    # Ombra morbida e grande: ellisse con centro vicino a un bordo, sfumata.
    area = rng.uniform(0.15, 0.45)
    rx = np.sqrt(area * w * h / np.pi) * rng.uniform(0.8, 1.25)
    ry = area * w * h / (np.pi * rx)
    lato = rng.integers(4)
    cx = [rng.uniform(0, w), w, rng.uniform(0, w), 0][lato]
    cy = [0, rng.uniform(0, h), h, rng.uniform(0, h)][lato]
    peso = np.zeros((h, w), np.float32)
    cv2.ellipse(peso, (int(cx), int(cy)), (int(rx), int(ry)), float(rng.uniform(0, 180)), 0, 360, 1.0, -1)
    sigma = 0.08 * min(w, h)
    peso = cv2.GaussianBlur(peso, (0, 0), sigma)
    peso /= max(float(peso.max()), 1e-6)
    scurisci = rng.uniform(0.25, 0.45)
    db, da = rng.uniform(12, 28), rng.uniform(0, 6)
    lab = cv2.cvtColor(verita, cv2.COLOR_BGR2LAB).astype(np.float32)
    lab[..., 0] *= 1.0 - scurisci * peso
    lab[..., 1] += da * peso
    lab[..., 2] += db * peso
    ingresso = cv2.cvtColor(np.clip(lab, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR)
    # Un filo di rumore e la compressione di una foto
    ingresso = np.clip(ingresso.astype(np.int16) + rng.normal(0, 2, ingresso.shape), 0, 255).astype(np.uint8)
    ok, buf = cv2.imencode(".jpg", ingresso, [cv2.IMWRITE_JPEG_QUALITY, 88])
    ingresso = cv2.imdecode(buf, cv2.IMREAD_COLOR)
    return {"ingresso": ingresso, "verita": verita, "peso": peso, "maschere": pm.get("maschere", {})}


def croma(bgr) -> np.ndarray:
    lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB).astype(np.float32)
    return np.hypot(lab[..., 1] - 128.0, lab[..., 2] - 128.0)


def croma_ombra(bgr, caso: dict) -> float:
    """Mediana del croma sui pixel di carta (bianchi nella verità) dove l'ombra è forte."""
    carta = cv2.cvtColor(caso["verita"], cv2.COLOR_BGR2GRAY) > 240
    zona = carta & (caso["peso"] > 0.6)
    return float(np.median(croma(bgr)[zona])) if zona.any() else 0.0


def croma_timbro(bgr, caso: dict) -> float:
    """Mediana del croma sui pixel colorati del timbro nella verità."""
    x0, y0, x1, y1 = caso["maschere"]["timbro"]
    v = croma(caso["verita"])[y0:y1, x0:x1]
    sel = v > 20
    return float(np.median(croma(bgr)[y0:y1, x0:x1][sel])) if sel.any() else 0.0


def croma_zona(bgr, caso: dict, nome: str) -> float:
    """Mediana del croma sui pixel colorati di un segno della verità (es. evidenziatore)."""
    x0, y0, x1, y1 = caso["maschere"][nome]
    v = croma(caso["verita"])[y0:y1, x0:x1]
    sel = v > 20
    return float(np.median(croma(bgr)[y0:y1, x0:x1][sel])) if sel.any() else 0.0


def rumore_ombra(bgr, caso: dict) -> float:
    """95° percentile del croma sulla carta in ombra: il guadagno non deve amplificare il rumore."""
    carta = cv2.cvtColor(caso["verita"], cv2.COLOR_BGR2GRAY) > 240
    zona = carta & (caso["peso"] > 0.6)
    return float(np.percentile(croma(bgr)[zona], 95)) if zona.any() else 0.0

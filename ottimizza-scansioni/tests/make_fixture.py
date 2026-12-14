#!/usr/bin/env python3
"""Genera pagine sintetiche di prova con verita' nota per ottimizza-scansioni.

Uso:  python make_fixture.py --uscita <cartella> [--casi nome1,nome2]
Da codice:  genera(uscita: Path, casi: list[str] | None = None) -> dict[str, dict]

Solo Pillow, numpy, opencv. Tutto deterministico (un seed per caso).
Nessun dato reale: testo giuridico fittizio. Il font e' quello incorporato in Pillow
(PIL.ImageFont.load_default(size=N)), quindi uguale su macOS, Windows e Linux.

Convenzioni:
- verita.png: pagina A4 a 300 dpi (2480x3508), sfondo bianco, testo nero, con eventuali segni.
  Il colore della carta ingiallita e' applicato solo all'ingresso, non alla verita'.
- rotazione_gradi: positivo = la pagina appare ruotata in senso antiorario.
- maschere e zone_bianche sono in coordinate della verita' [x0, y0, x1, y1].
- Il testo dei segni (timbro, firma...) non fa parte di `testo`.
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

LARG, ALT = 2480, 3508          # A4 a 300 dpi
MARGINE = 250
POLLICI_LARG = 8.2677           # larghezza A4 in pollici

# ---------------------------------------------------------------- testo

TOKEN_FISSI = ["18/03/2026", "euro 6.868,08", "R.G. n. 1234/2026", "COD. 6B8O-1l0-rn"]

PARAGRAFI = [
    "TRIBUNALE DI ESEMPIO - SEZIONE CIVILE",
    "Procedimento R.G. n. 1234/2026 promosso da Tizio contro Caia e Sempronio.",
    "Il giorno 18/03/2026 il ricorrente ha depositato istanza per il pagamento della somma "
    "di euro 6.868,08 oltre interessi legali e spese di lite, come da prospetto allegato.",
    "Il convenuto Sempronio contesta il credito e deduce che la fattura n. 6/8 del 10/01/2026 "
    "non corrisponde alla merce consegnata, indicata con il codice COD. 6B8O-1l0-rn nel "
    "documento di trasporto.",
    "Riferimenti dell'archivio: pos. 0861-1001, scheda 1l0O/6B8, protocollo 80/06/1l0 "
    "del registro generale, rif. 0O0O-8B8B.",
    "Si chiede pertanto che il Giudice, ritenuta la propria competenza per valore e per "
    "territorio, voglia fissare l'udienza di comparizione delle parti e assegnare i termini "
    "per il deposito delle memorie istruttorie.",
    "La parte attrice produce il contratto del 05/11/2025, la corrispondenza intercorsa e "
    "tre ricevute di pagamento numerate 1, 2 e 3, chiedendo che ne sia disposta l'ammissione.",
    "La signora Caia dichiara di non avere mai ricevuto la merce e di avere versato un "
    "acconto di euro 1.100,60 in data 02/12/2025, come risulta dall'estratto conto.",
    "Il difensore del convenuto eccepisce la prescrizione parziale del credito e chiede, in "
    "subordine, la riduzione degli importi richiesti a titolo di interessi e di penale.",
    "Il Giudice, sentite le parti, si riserva di decidere sulle istanze istruttorie e rinvia "
    "la causa all'udienza del 22/09/2026 per la precisazione delle conclusioni.",
    "Letto, confermato e sottoscritto. Si allegano i documenti numerati da 1 a 12 e la "
    "procura alle liti rilasciata dalla parte, con firma autografa in calce al presente atto.",
]

CONFUSABILI = "6B8O0Il1rnm"


def _estra(rng: np.random.Generator) -> tuple[str, list[str]]:
    """Frase di riempimento con importi e codici confondibili; restituisce anche i token."""
    importo = f"{rng.integers(100, 99999):,}.{rng.integers(0, 100):02d}"
    importo = importo.replace(",", "X").replace(".", ",").replace("X", ".")
    codice = "".join(rng.choice(list(CONFUSABILI), size=3)) + "-" + \
        "".join(rng.choice(list(CONFUSABILI), size=3)) + "-" + \
        "".join(rng.choice(list(CONFUSABILI), size=2))
    pos = f"{rng.integers(1, 999):03d}/{rng.integers(2020, 2027)}"
    tok = [f"euro {importo}", f"COD. {codice}"]
    frase = (f"Pos. {pos}: fattura n. {rng.integers(1, 99)}/{rng.integers(1, 12)} per "
             f"euro {importo}, rif. COD. {codice}, verificata dal perito Sempronio il "
             f"{rng.integers(1, 28):02d}/{rng.integers(1, 12):02d}/2026 presso la sede di Tizio.")
    return frase, tok


def _a_capo(testo: str, font, larghezza: float) -> list[str]:
    """A capo per parole; i token con spazi interni restano uniti."""
    for tok in TOKEN_FISSI:
        testo = testo.replace(tok, tok.replace(" ", "§"))
    # anche i token di riempimento: "euro N" e "COD. X"
    import re
    testo = re.sub(r"(euro|COD\.) ", lambda m: m.group(1) + "§", testo)
    parole, righe, corr = testo.split(" "), [], ""
    for p in parole:
        prova = (corr + " " + p).strip()
        if font.getlength(prova.replace("§", " ")) <= larghezza:
            corr = prova
        else:
            righe.append(corr)
            corr = p
    if corr:
        righe.append(corr)
    return [r.replace("§", " ") for r in righe]


def costruisci_righe(rng, font, max_righe: int, intestazione: str | None = None):
    larghezza = LARG - 2 * MARGINE
    righe: list[str] = [intestazione] if intestazione else []
    extra_tok: list[str] = []
    for p in PARAGRAFI:
        righe += _a_capo(p, font, larghezza)
    while len(righe) < max_righe:
        frase, tok = _estra(rng)
        righe += _a_capo(frase, font, larghezza)
        extra_tok += tok
    righe = righe[:max_righe]
    return righe, extra_tok


# ---------------------------------------------------------------- pagina pulita

def _bbox_unione(bb: list[list[float]]) -> list[int]:
    a = np.array(bb)
    return [int(a[:, 0].min()), int(a[:, 1].min()), int(a[:, 2].max()), int(a[:, 3].max())]


def _vena(rng, passi: int, x0, x1, y0, ampiezza, jit=2.0):
    xs = np.linspace(x0, x1, passi)
    ys = y0 + rng.normal(0, jit, passi) + ampiezza * np.sin(xs / 90.0)
    return [(float(x), float(y)) for x, y in zip(xs, ys)]


# Spostamento di tutti i semi: con un valore diverso da 0 si generano pagine nuove
# (testo e difetti diversi), usate come prova finale mai vista durante la taratura.
SCARTO_SEME = 0


def pagina(seed: int, *, font_px: int = 42, passo: int = 94, max_righe: int = 28,
           elementi: frozenset = frozenset(), intestazione: str | None = None):
    """Disegna la pagina pulita. Restituisce (immagine PIL, meta parziale)."""
    rng = np.random.default_rng(seed + SCARTO_SEME)
    font = ImageFont.load_default(size=font_px)
    asc, desc = font.getmetrics()
    righe, extra = costruisci_righe(rng, font, max_righe,
                                    intestazione)
    img = Image.new("RGB", (LARG, ALT), (255, 255, 255))
    d = ImageDraw.Draw(img)
    y0 = MARGINE
    caselle = []
    if intestazione:
        fi = ImageFont.load_default(size=90)
        d.text((MARGINE, 80), intestazione, font=fi, fill=(0, 0, 0))
        righe_corpo = righe[1:]
    else:
        righe_corpo = righe
    ys = []
    for i, r in enumerate(righe_corpo):
        y = y0 + i * passo
        d.text((MARGINE, y), r, font=font, fill=(0, 0, 0))
        ys.append(y)
        caselle.append([MARGINE, y, MARGINE + int(font.getlength(r)), y + asc + desc])

    maschere: dict[str, list[int]] = {}
    if "evidenziatore" in elementi:
        i = 3
        x0, ya, x1, yb = caselle[i]
        x0, ya, x1, yb = x0 - 8, ya - 4, x1 + 8, yb + 6
        reg = np.asarray(img).astype(np.float32)
        col = np.array([250, 235, 60], np.float32) / 255.0
        a = 0.85
        sub = reg[ya:yb, x0:x1]
        reg[ya:yb, x0:x1] = sub * (1 - a) + sub * col * a   # come un pennarello: il nero resta
        img = Image.fromarray(reg.clip(0, 255).astype(np.uint8))
        d = ImageDraw.Draw(img)
        maschere["evidenziatore"] = [x0, ya, x1, yb]
    if "matita" in elementi:
        grigio, tutti = (150, 150, 150), []
        for i, (xa, xb) in ((8, (260, 1100)), (9, (260, 700)), (14, (260, 1500))):
            _, _, x1, yb = caselle[i]
            pts = _vena(rng, 30, xa, min(xb, x1), yb + 4, 1.5)
            d.line(pts, fill=grigio, width=2, joint="curve")
            tutti.append([min(p[0] for p in pts), min(p[1] for p in pts),
                          max(p[0] for p in pts), max(p[1] for p in pts)])
        ya, yb = caselle[11][1], caselle[13][3]          # parentesi nel margine sinistro
        pts = [(226 + 12 * math.sin((t - ya) / 70.0) + rng.normal(0, 1), float(t))
               for t in range(ya, yb, 12)]
        d.line(pts, fill=grigio, width=2, joint="curve")
        tutti.append([pts[0][0] - 14, ya, pts[0][0] + 14, yb])
        xc, yc = 120, caselle[11][1] + 20                 # una crocetta
        d.line([(xc, yc), (xc + 50, yc + 50)], fill=grigio, width=2)
        d.line([(xc + 50, yc), (xc, yc + 50)], fill=grigio, width=2)
        tutti.append([xc, yc, xc + 50, yc + 50])
        maschere["matita_tratti"] = [[int(t[0]) - 2, int(t[1]) - 2, int(t[2]) + 2, int(t[3]) + 2] for t in tutti]
        maschere["matita"] = _bbox_unione([[int(a) - 2 for a in t[:2]] + [int(a) + 2 for a in t[2:]]
                                           for t in tutti])
    if "timbro" in elementi:
        cx, cy, r, rosso = 1900, 3085, 150, (200, 30, 30)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=rosso, width=7)
        d.ellipse([cx - r + 24, cy - r + 24, cx + r - 24, cy + r - 24], outline=rosso, width=3)
        ft = ImageFont.load_default(size=32)
        for t, dy in (("TRIBUNALE", -40), ("DEPOSITATO", 0), ("ESEMPIO", 40)):
            d.text((cx, cy + dy), t, font=ft, fill=rosso, anchor="mm")
        maschere["timbro"] = [cx - r - 4, cy - r - 4, cx + r + 4, cy + r + 4]
    if "firma" in elementi:
        n = 36
        xs = np.linspace(400, 1250, n)
        base = 3090 + np.cumsum(rng.normal(0, 14, n)) * 0.6
        ys = base + 55 * np.sin(xs / 38.0 + rng.uniform(0, 3)) * np.exp(-((xs - 800) / 600) ** 2)
        pts = [(float(x), float(y)) for x, y in zip(xs, ys)]
        d.line(pts, fill=(30, 50, 170), width=4, joint="curve")
        maschere["firma"] = [int(xs.min()) - 4, int(ys.min()) - 4, int(xs.max()) + 4,
                             int(ys.max()) + 4]

    zone = [[30, 30, 220, 220], [2260, 30, 2450, 220], [30, 3290, 220, 3478],
            [2260, 3290, 2450, 3478], [30, 1500, 190, 1700], [2290, 1400, 2450, 1700]]

    def interseca(a, b):
        return not (a[2] < b[0] or b[2] < a[0] or a[3] < b[1] or b[3] < a[1])
    zone = [z for z in zone if not any(interseca(z, m) for k, m in maschere.items() if k != "matita_tratti")]
    assert len(zone) >= 4

    testo = "\n".join(righe)
    tokens = [t for t in TOKEN_FISSI + extra if t in testo]
    meta = dict(testo=testo, righe=righe, token_critici=tokens, maschere=maschere,
                zone_bianche=zone)
    return img, meta


# ---------------------------------------------------------------- degradazioni

def _sfondo(rng, tipo: str, W: int, H: int) -> np.ndarray:
    if tipo == "bianco":
        return np.full((H, W, 3), (248, 248, 246), np.float32) + \
            rng.standard_normal((H, W, 1), dtype=np.float32) * 0.8
    if tipo == "bianco_puro":
        return np.full((H, W, 3), 255, np.float32)
    basso = rng.standard_normal((max(H // 15, 2), 6), dtype=np.float32)
    fine = rng.standard_normal((H, max(W // 50, 2)), dtype=np.float32)
    v = 0.6 * cv2.resize(basso, (W, H), interpolation=cv2.INTER_CUBIC) + \
        0.4 * cv2.resize(fine, (W, H), interpolation=cv2.INTER_LINEAR)
    v += 0.1 * rng.standard_normal((H, W), dtype=np.float32)
    base = np.array((75, 52, 36) if tipo == "legno" else (118, 120, 124), np.float32)
    amp = 0.25 if tipo == "legno" else 0.05
    return base[None, None, :] * (1 + amp * v[..., None])


def rettangolo(rng, W, H, frac_altezza, rot_gradi=0.0, spost=(0.0, 0.0), ricentra=(0, 0)):
    """Quattro angoli (TL,TR,BR,BL) di una pagina messa nel quadro, con rotazione e
    spostamenti casuali degli angoli (frazione di larghezza/altezza pagina)."""
    h = frac_altezza * H
    w = h * LARG / ALT
    cx, cy = W / 2 + ricentra[0], H / 2 + ricentra[1]
    th = math.radians(rot_gradi)
    for _ in range(200):
        pts = []
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            dx, dy = sx * w / 2, sy * h / 2
            x = cx + dx * math.cos(th) + dy * math.sin(th)
            y = cy - dx * math.sin(th) + dy * math.cos(th)
            if spost[1] > 0:
                ang = rng.uniform(0, 2 * math.pi)
                f = rng.uniform(*spost)
                x += f * w * math.cos(ang)
                y += f * h * math.sin(ang)
            pts.append([x, y])
        pts = np.array(pts, np.float32)
        if spost[1] > 0:
            pts[:, 0] = pts[:, 0].clip(40, W - 40)
            pts[:, 1] = pts[:, 1].clip(40, H - 40)
        if cv2.isContourConvex(pts.reshape(-1, 1, 2)):
            return pts
    raise RuntimeError("prospettiva non convessa")


def foto(pagina_img: Image.Image, rng, W: int, H: int, dst: np.ndarray, *,
         sfondo: str = "legno", gradiente=None, macchia: bool = False, rumore: float = 0.0,
         qualita: int = 85, tinta=None, esposizione: float = 0.95, dest: pathlib.Path):
    """Mette la pagina nel quadro con l'omografia dst, applica luce e rumore, salva il JPEG.
    Restituisce (angoli in ingresso, dpi equivalente, info sulle ombre)."""
    pag = np.asarray(pagina_img).astype(np.float32)
    if tinta is not None:
        pag = pag * (np.array(tinta, np.float32) / 255.0)
    lato = float(np.mean([np.linalg.norm(dst[1] - dst[0]), np.linalg.norm(dst[2] - dst[3])]))
    s = lato / LARG
    src = np.array([[0, 0], [LARG, 0], [LARG, ALT], [0, ALT]], np.float32)
    if s < 0.9:                                   # riduzione preventiva, per non fare alias
        pag = cv2.resize(pag, (round(LARG * s), round(ALT * s)), interpolation=cv2.INTER_AREA)
        src = np.array([[0, 0], [pag.shape[1], 0], [pag.shape[1], pag.shape[0]],
                        [0, pag.shape[0]]], np.float32)
    M = cv2.getPerspectiveTransform(src, dst.astype(np.float32))
    w = cv2.warpPerspective(pag, M, (W, H), flags=cv2.INTER_LINEAR,
                            borderMode=cv2.BORDER_CONSTANT)
    m = cv2.warpPerspective(np.ones(pag.shape[:2], np.float32), M, (W, H),
                            flags=cv2.INTER_LINEAR)[..., None]
    out = w * m + _sfondo(rng, sfondo, W, H) * (1 - m)
    out *= esposizione
    info = {}
    if gradiente is not None:
        a, b = gradiente
        th = rng.uniform(0, 2 * math.pi)
        yy, xx = np.indices((H, W), dtype=np.float32)
        t = xx * math.cos(th) + yy * math.sin(th)
        t = (t - t.min()) / (t.max() - t.min())
        out *= (a + (b - a) * t)[..., None]
        info["gradiente"] = dict(da=a, a=b, angolo_gradi=round(math.degrees(th), 1))
    if macchia:
        cx = rng.uniform(0.3, 0.7) * W
        cy = rng.uniform(0.3, 0.7) * H
        ax, ay = rng.uniform(0.12, 0.2) * W, rng.uniform(0.08, 0.14) * H
        n = 40
        ang = np.linspace(0, 2 * np.pi, n, endpoint=False)
        rad = 1 + 0.15 * rng.standard_normal(n)
        pts = np.stack([cx + ax * rad * np.cos(ang), cy + ay * rad * np.sin(ang)], 1)
        mask = np.zeros((H, W), np.float32)
        cv2.fillPoly(mask, [pts.astype(np.int32)], 1.0)
        sig = max(8, 0.006 * W)
        mask = cv2.GaussianBlur(mask, (0, 0), sig)
        out *= (1 - 0.35 * mask)[..., None]
        info["macchia"] = dict(centro=[round(cx), round(cy)], scurimento=0.35)
    if rumore > 0:
        out += rng.standard_normal(out.shape, dtype=np.float32) * rumore
    out = out.clip(0, 255).astype(np.uint8)
    Image.fromarray(out).save(dest, quality=qualita)
    ang_in = (np.array(dst) ).round(1).tolist()
    dpi = lato / POLLICI_LARG
    return ang_in, round(float(dpi)), info


def _cornice(W, H):
    return np.array([[0, 0], [W - 1, 0], [W - 1, H - 1], [0, H - 1]], np.float32)


def _salva_base(cartella: pathlib.Path, img: Image.Image):
    img.save(cartella / "verita.png")


# ---------------------------------------------------------------- casi

def _meta(caso, descr, seed, pm, classe, angoli, rot, dpi, **extra):
    m = dict(caso=caso, descrizione=descr, seed=seed, testo=pm["testo"], righe=pm["righe"],
             token_critici=pm["token_critici"], maschere=pm["maschere"],
             zone_bianche=pm["zone_bianche"], angoli_pagina_in_ingresso=angoli,
             rotazione_gradi=rot, classe_attesa=classe, dpi_ingresso_equivalente=dpi)
    m.update(extra)
    return m


def _caso_standard(nome, descr, seed, cart, *, elementi=frozenset(), classe="bn",
                   modo="cornice", **kw):
    """Caso generico: pagina + foto. modo: cornice | legno | ruotata."""
    rng = np.random.default_rng(seed + SCARTO_SEME)
    pag, pm = pagina(seed, elementi=elementi)
    _salva_base(cart, pag)
    dest = cart / "ingresso.jpg"
    W, H, rot = LARG, ALT, 0.0
    if modo == "cornice":
        dst = _cornice(W, H)
    elif modo == "legno":
        W, H = 3000, 4000
        rot = kw.pop("rot", 0.0)
        dst = rettangolo(rng, W, H, 0.8, rot, kw.pop("spost", (0.05, 0.12)))
    elif modo == "ruotata":
        rot = kw.pop("rot")
        th = math.radians(rot)
        c, s = abs(math.cos(th)), abs(math.sin(th))
        W, H = math.ceil(LARG * c + ALT * s), math.ceil(LARG * s + ALT * c)
        pts = []
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            dx, dy = sx * LARG / 2, sy * ALT / 2
            pts.append([W / 2 + dx * math.cos(th) + dy * math.sin(th),
                        H / 2 - dx * math.sin(th) + dy * math.cos(th)])
        dst = np.array(pts, np.float32)
    elif modo == "overflow":
        W, H = 3000, 4000
        w = 3100.0
        h = w * ALT / LARG
        dst = np.array([[W / 2 - w / 2, H / 2 - h / 2], [W / 2 + w / 2, H / 2 - h / 2],
                        [W / 2 + w / 2, H / 2 + h / 2], [W / 2 - w / 2, H / 2 + h / 2]], np.float32)
        dst += (rng.uniform(-0.02, 0.02, (4, 2)) * np.array([w, h])).astype(np.float32)
    ang, dpi, info = foto(pag, rng, W, H, dst, dest=dest, **kw)
    return _meta(nome, descr, seed, pm, classe, ang, rot, dpi, **info)


def caso_prospettiva(c):
    return _caso_standard("prospettiva", "Pagina su sfondo di legno con prospettiva nota, "
                          "senza ombre.", 101, c, modo="legno", sfondo="legno")


def caso_senza_bordi(c):
    return _caso_standard("senza_bordi", "Bianco su bianco: la pagina riempie e supera il "
                          "quadro, prospettiva lieve. Alcuni angoli sono fuori dall'immagine.",
                          102, c, modo="overflow", sfondo="bianco")


def caso_storta(c):
    return _caso_standard("storta", "Pagina ruotata di +4,0 gradi (antiorario), sfondo bianco, "
                          "nessuna prospettiva.", 103, c, modo="ruotata", rot=4.0,
                          sfondo="bianco_puro", esposizione=1.0)


def caso_capovolta(c):
    return _caso_standard("capovolta", "Pagina ruotata di 180 gradi.", 104, c, modo="ruotata",
                          rot=180.0, sfondo="bianco_puro", esposizione=1.0)


def caso_ombra(c):
    return _caso_standard("ombra", "Gradiente di luce 100%-55% e una macchia d'ombra dura "
                          "(-35%).", 105, c, sfondo="bianco", gradiente=(1.0, 0.55),
                          macchia=True, esposizione=1.0)


def caso_matita(c):
    return _caso_standard("matita", "Testo con annotazioni a matita tenui e ombra lieve.", 106,
                          c, elementi=frozenset({"matita"}), classe="grigio", sfondo="bianco",
                          gradiente=(1.0, 0.8), esposizione=1.0)


def caso_timbro_firma(c):
    return _caso_standard("timbro_firma", "Timbro rosso, firma blu ed evidenziatore giallo, "
                          "ombra lieve.", 107, c,
                          elementi=frozenset({"timbro", "firma", "evidenziatore"}),
                          classe="colore", sfondo="bianco", gradiente=(1.0, 0.8),
                          esposizione=1.0)


def caso_carta_ingiallita(c):
    return _caso_standard("carta_ingiallita", "Carta ingiallita (245,235,210), testo nero, "
                          "nessun segno colorato: non conta come colore.", 108, c,
                          sfondo="bianco", tinta=(245, 235, 210), esposizione=1.0)


def caso_bassa_risoluzione(c):
    seed = 109
    pag, pm = pagina(seed)
    _salva_base(c, pag)
    pic = cv2.resize(np.asarray(pag), (992, 1403), interpolation=cv2.INTER_AREA)
    Image.fromarray(pic).save(c / "ingresso.jpg", quality=75)
    return _meta("bassa_risoluzione", "Pagina ridotta a circa 120 dpi (992x1403), JPEG q75.",
                 seed, pm, "bn", _cornice(992, 1403).tolist(), 0.0, 120)


def caso_testo_piccolo(c):
    seed = 110
    pag, pm = pagina(seed, font_px=22, passo=47, max_righe=62)
    _salva_base(c, pag)
    pic = cv2.resize(np.asarray(pag), (1240, 1754), interpolation=cv2.INTER_AREA)
    Image.fromarray(pic).save(c / "ingresso.jpg", quality=85)
    return _meta("testo_piccolo", "Testo piccolo (altezza della x circa 11 px a 300 dpi), "
                 "ridotto a 150 dpi; molti token confondibili.", seed, pm, "bn",
                 _cornice(1240, 1754).tolist(), 0.0, 150)


def caso_realistica_bn(c):
    return _caso_standard("realistica_bn", "Prospettiva, rotazione di 2 gradi, gradiente e "
                          "ombra dura, rumore, JPEG q80.", 111, c, modo="legno", rot=2.0,
                          sfondo="legno", gradiente=(1.0, 0.6), macchia=True, rumore=3.0,
                          qualita=80)


def caso_realistica_colore(c):
    return _caso_standard("realistica_colore", "Come realistica_bn, con timbro, firma ed "
                          "evidenziatore.", 112, c,
                          elementi=frozenset({"timbro", "firma", "evidenziatore"}),
                          classe="colore", modo="legno", rot=2.0, sfondo="legno",
                          gradiente=(1.0, 0.6), macchia=True, rumore=3.0, qualita=80)


def caso_pdf_ingenuo(c):
    seed = 113
    rng = np.random.default_rng(seed + SCARTO_SEME)
    pag, pm = pagina(seed)
    _salva_base(c, pag)
    W, H = 4032, 3024
    dst = rettangolo(rng, W, H, 0.85, 0.0, (0.01, 0.03))
    ang, dpi, info = foto(pag, rng, W, H, dst, sfondo="grigio", rumore=2.0, qualita=92,
                          dest=c / "ingresso.jpg")
    return _meta("pdf_ingenuo", "Foto da 12 megapixel (4032x3024), pagina alta l'85% del "
                 "quadro, JPEG q92 pesante.", seed, pm, "bn", ang, 0.0, dpi, **info)


def caso_limiti(c):
    n, pagine = 12, []
    for i in range(1, n + 1):
        seed = 5000 + i
        rng = np.random.default_rng(seed + SCARTO_SEME)
        etic = f"PAGINA {i:02d}"
        pag, pm = pagina(seed, elementi=frozenset({"timbro", "firma", "evidenziatore"}),
                         intestazione=etic)
        pag.save(c / f"verita_{i:02d}.png")
        W, H = 1800, 2400
        dst = rettangolo(rng, W, H, 0.8, 2.0, (0.04, 0.09))
        ang, dpi, info = foto(pag, rng, W, H, dst, sfondo="legno", gradiente=(1.0, 0.6),
                              macchia=True, rumore=3.0, qualita=80,
                              dest=c / f"ingresso_{i:02d}.jpg")
        pagine.append(dict(numero=i, etichetta=etic, seed=seed,
                           ingresso=f"ingresso_{i:02d}.jpg", verita=f"verita_{i:02d}.png",
                           testo=pm["testo"], righe=pm["righe"],
                           token_critici=pm["token_critici"], maschere=pm["maschere"],
                           zone_bianche=pm["zone_bianche"], angoli_pagina_in_ingresso=ang,
                           rotazione_gradi=2.0, dpi_ingresso_equivalente=dpi, **info))
    p0 = pagine[0]
    return dict(caso="limiti", descrizione="12 pagine come realistica_colore, con "
                "'PAGINA NN' in grande in alto (prima riga di `righe`), per il test di "
                "divisione e ordine.", seed=5000, testo=p0["testo"], righe=p0["righe"],
                token_critici=p0["token_critici"], maschere=p0["maschere"],
                zone_bianche=p0["zone_bianche"],
                angoli_pagina_in_ingresso=p0["angoli_pagina_in_ingresso"],
                rotazione_gradi=2.0, classe_attesa="colore",
                dpi_ingresso_equivalente=p0["dpi_ingresso_equivalente"],
                ordine=[p["ingresso"] for p in pagine], pagine=pagine)


CASI = {f.__name__[5:]: f for f in (
    caso_prospettiva, caso_senza_bordi, caso_storta, caso_capovolta, caso_ombra, caso_matita,
    caso_timbro_firma, caso_carta_ingiallita, caso_bassa_risoluzione, caso_testo_piccolo,
    caso_realistica_bn, caso_realistica_colore, caso_pdf_ingenuo, caso_limiti)}


def genera(uscita: pathlib.Path, casi: list[str] | None = None, scarto_seme: int = 0) -> dict[str, dict]:
    global SCARTO_SEME
    SCARTO_SEME = scarto_seme
    uscita = pathlib.Path(uscita)
    nomi = casi or list(CASI)
    ignoti = [n for n in nomi if n not in CASI]
    if ignoti:
        raise SystemExit(f"Casi sconosciuti: {', '.join(ignoti)}. Validi: {', '.join(CASI)}")
    risultato = {}
    for nome in nomi:
        cart = uscita / nome
        cart.mkdir(parents=True, exist_ok=True)
        meta = CASI[nome](cart)
        (cart / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1),
                                        encoding="utf-8")
        risultato[nome] = meta
    indice = [dict(caso=n, cartella=n, descrizione=m["descrizione"],
                   classe_attesa=m["classe_attesa"]) for n, m in risultato.items()]
    (uscita / "INDICE.json").write_text(json.dumps(dict(casi=indice), ensure_ascii=False,
                                                    indent=1), encoding="utf-8")
    return risultato


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--uscita", required=True, type=pathlib.Path)
    ap.add_argument("--casi", help="nomi separati da virgola (default: tutti)")
    ap.add_argument("--scarto-seme", type=int, default=0,
                    help="sposta tutti i semi (0 = pagine di taratura)")
    a = ap.parse_args()
    casi = [x.strip() for x in a.casi.split(",")] if a.casi else None
    r = genera(a.uscita, casi, a.scarto_seme)
    print(f"Generati {len(r)} casi in {a.uscita}")


if __name__ == "__main__":
    main()

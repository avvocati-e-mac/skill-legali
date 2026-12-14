"""Test di accettazione di ottimizza-scansioni: le soglie sono quelle di PREREGISTRAZIONE.md.

Le pagine sono sintetiche (make_fixture.py) e, per default, sono quelle di PROVA FINALE
(scarto dei semi 7919), mai usate per tarare la pipeline. Variabili d'ambiente:
  OTTIMIZZA_SCARTO_SEME  scarto dei semi (default 7919)
  OTTIMIZZA_ESITI        cartella dove scrivere fogli e INDICE.md (default: cartella temporanea)

Un test che fallisce e' un risultato valido: le soglie non si cambiano per farli passare.
Lancio:  python -B -m unittest discover -s tests -v   (dalla cartella ottimizza-scansioni)
"""
from __future__ import annotations

import ast
import contextlib
import hashlib
import io
import json
import math
import os
import re
import shutil
import sys
import tempfile
import traceback
import unittest
from collections import namedtuple
from pathlib import Path

import cv2
import numpy as np

QUI = Path(__file__).resolve().parent
SCRIPTS = QUI.parent / "ottimizza-scansioni" / "scripts"
sys.path.insert(0, str(QUI))
sys.path.insert(0, str(SCRIPTS))

import make_fixture  # noqa: E402
import misure as M  # noqa: E402
import ottimizza  # noqa: E402
import report_visivo  # noqa: E402

SCARTO_SEME = int(os.environ.get("OTTIMIZZA_SCARTO_SEME", "7919"))
Run = namedtuple("Run", "rc out err pdf rapporto dir")

TMP: Path | None = None
DIR: Path | None = None
META: dict = {}
DEP: dict = {}
SHA_INIZIALI: dict = {}
REGISTRAZIONI: list = []
_RUNS: dict = {}
_VER: dict = {}
_OCR_VER: dict = {}
_CONTATORE = [0]


# ---------------------------------------------------------------- registro dei risultati

def _miniatura(x, altezza_max: int = 1100):
    """Copia ridotta (per non tenere in memoria decine di pagine da 9 Mpixel)."""
    if x is None:
        return None
    if isinstance(x, (str, Path)):
        a = cv2.imread(str(x), cv2.IMREAD_COLOR)
    else:
        a = np.asarray(x)
    if a is None:
        return None
    h = a.shape[0]
    if h > altezza_max:
        f = altezza_max / h
        a = cv2.resize(a, None, fx=f, fy=f, interpolation=cv2.INTER_AREA)
    return a.copy()


def registra(numero, nome, superato, metriche: dict, immagini: dict):
    """superato: True, False oppure None (saltato)."""
    pulite = {}
    for k, v in metriche.items():
        if isinstance(v, (np.floating, float)):
            v = round(float(v), 4)
        elif isinstance(v, np.integer):
            v = int(v)
        elif isinstance(v, np.bool_):
            v = bool(v)
        pulite[k] = v
    REGISTRAZIONI.append(dict(numero=numero, nome=nome, superato=superato, metriche=pulite,
                              immagini={k: _miniatura(v) for k, v in (immagini or {}).items()}))


class Prova:
    def __init__(self, numero, nome):
        self.numero, self.nome = numero, nome
        self.metriche: dict = {}
        self.immagini: dict = {}
        self.falliti: list[str] = []

    def ok(self, condizione, messaggio) -> bool:
        if not condizione:
            self.falliti.append(messaggio)
        return bool(condizione)

    def m(self, **kw):
        self.metriche.update(kw)


# ---------------------------------------------------------------- preparazione

def setUpModule():
    global TMP, DIR, META, DEP
    TMP = Path(tempfile.mkdtemp(prefix="ottimizza-accettazione-"))
    DIR = TMP / "fixture"
    META = make_fixture.genera(DIR, None, SCARTO_SEME)
    DEP = ottimizza._importa_dipendenze()
    for p in DIR.rglob("ingresso*.jpg"):
        SHA_INIZIALI[str(p)] = hashlib.sha256(p.read_bytes()).hexdigest()
    print(f"\n[accettazione] pagine di prova generate in {DIR} (scarto semi {SCARTO_SEME})", file=sys.stderr)


def tearDownModule():
    cartella = os.environ.get("OTTIMIZZA_ESITI") or tempfile.mkdtemp(prefix="ottimizza-esiti-")
    Path(cartella).mkdir(parents=True, exist_ok=True)
    report_visivo.scrivi_esiti(REGISTRAZIONI, cartella)
    print(f"\n[accettazione] fogli di controllo visivo e INDICE.md in: {cartella}", file=sys.stderr)
    if os.environ.get("OTTIMIZZA_TIENI_TMP") != "1" and TMP:
        shutil.rmtree(TMP, ignore_errors=True)


# ---------------------------------------------------------------- aiuti

def ing(caso, nome="ingresso.jpg") -> Path:
    return DIR / caso / nome


def verita(caso, nome="verita.png"):
    k = (caso, nome)
    if k not in _VER:
        _VER[k] = cv2.imread(str(DIR / caso / nome), cv2.IMREAD_COLOR)
    return _VER[k]


def grigio(x):
    return x if x.ndim == 2 else cv2.cvtColor(x, cv2.COLOR_BGR2GRAY)


def meta_di(caso, i=None):
    if i is None:
        return META[caso]
    return META[caso]["pagine"][i]


def esegui(caso, extra=(), ocr=False, ingressi=None, etichetta="") -> Run:
    """Esegue la riga di comando (con cache). Con ocr=False aggiunge --senza-ocr."""
    chiave = (caso, tuple(extra), ocr, tuple(map(str, ingressi or ())), etichetta)
    if chiave in _RUNS:
        return _RUNS[chiave]
    _CONTATORE[0] += 1
    cart = TMP / "uscite" / f"{_CONTATORE[0]:03d}-{caso}"
    cart.mkdir(parents=True)
    pdf = cart / "doc.pdf"
    files = [str(x) for x in (ingressi or [ing(caso)])]
    args = [*files, "--uscita", str(pdf), *map(str, extra)]
    if not ocr:
        args.append("--senza-ocr")
    rc, out, err = M.esegui_cli(args)
    rap = None
    rp = pdf.with_suffix(".rapporto.json")
    if rp.exists():
        rap = json.loads(rp.read_text(encoding="utf-8"))
    r = Run(rc, out, err, pdf, rap, cart)
    _RUNS[chiave] = r
    return r


def pagine_uscita(run: Run):
    dpi = run.rapporto["pagine"][0]["dpi"]
    return M.rendi_pdf(run.pdf, dpi)


def ocr_verita(caso, nome="verita.png") -> str:
    k = (caso, nome)
    if k not in _OCR_VER:
        _OCR_VER[k] = M.ocr_immagine(DIR / caso / nome)
    return _OCR_VER[k]


def a_150(x):
    return cv2.resize(grigio(x), None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)


def cancello_g(p: Prova, caso, run: Run, soglia_abs=0.03, pagina=0, ingresso_nome="ingresso.jpg",
               verita_nome="verita.png", meta=None, rif=""):
    """Cancello G: nessuna perdita. Restituisce (uscita resa, uscita allineata, verita, ingresso corretto)."""
    meta = meta or META[caso]
    ver = verita(caso, verita_nome)
    ingr = cv2.imread(str(ing(caso, ingresso_nome)), cv2.IMREAD_COLOR)
    ingr_al = M.ridimensiona(ingr, ver.shape)                    # ingresso allineato = solo ridimensionamento
    out = pagine_uscita(run)[pagina]
    ali, H, info = M.allinea(out, ver, dettagli=True)
    p.ok(M.allineamento_riuscito(info), "G: allineamento non riuscito, SSIM non valutabile")
    testo = meta["testo"]
    cer_out = M.cer(M.ocr_immagine(out), testo)
    cer_in = M.cer(M.ocr_immagine(ingr_al), testo)
    p.ok(cer_out <= cer_in + 0.002, f"G: CER uscita {cer_out:.4f} > CER ingresso allineato {cer_in:.4f} + 0,002")
    p.ok(cer_out <= soglia_abs, f"G: CER uscita {cer_out:.4f} > soglia assoluta {soglia_abs}")
    ocr_v = ocr_verita(caso, verita_nome)
    tok = meta["token_critici"]
    esatti_v = M.token_esatti(ocr_v, tok)
    esatti_o = M.token_esatti(M.ocr_immagine(out), tok)
    persi = [t for t, ev, eo in zip(tok, esatti_v, esatti_o) if ev and not eo]
    p.ok(not persi, f"G: token critici non esatti nell'uscita ma esatti sulla verita': {persi}")
    s_out = s_in = None
    if M.allineamento_riuscito(info):          # senza allineamento la SSIM non significa nulla
        s_out = M.ssim(a_150(ali), a_150(ver))
        s_in = M.ssim(a_150(ingr_al), a_150(ver))
        p.ok(s_out >= s_in, f"G: SSIM uscita {s_out:.4f} < SSIM ingresso allineato {s_in:.4f}")
    p.m(**{f"CER_uscita{rif}": cer_out, f"CER_ingresso_allineato{rif}": cer_in,
           f"token_esatti{rif}": f"{sum(esatti_o)}/{len(tok)} (verita' {sum(esatti_v)})",
           f"SSIM_uscita{rif}": s_out, f"SSIM_ingresso{rif}": s_in,
           f"cc_ECC{rif}": (info['cc'][-1] if info['cc'] else None)})
    return out, ali, ver, ingr


class Base(unittest.TestCase):
    @contextlib.contextmanager
    def prova(self, numero, nome, ocr=False, ocrmypdf=False):
        p = Prova(numero, nome)
        motivo = None
        if ocr and not M.ocr_disponibile():
            motivo = "Tesseract con lingua italiana non disponibile: test OCR saltato"
        if ocrmypdf and not (ottimizza.trova_tesseract() and ottimizza.ocrmypdf_disponibile()):
            motivo = "Tesseract o OCRmyPDF non disponibili: test saltato"
        if motivo:
            registra(numero, nome, None, {"motivo": motivo}, {})
            self.skipTest(motivo)
        try:
            yield p
        except unittest.SkipTest as e:
            registra(numero, nome, None, {"motivo": str(e), **p.metriche}, p.immagini)
            raise
        except BaseException as e:
            registra(numero, nome, False, {"ERRORE": f"{type(e).__name__}: {str(e)[:200]}", **p.metriche,
                                           "falliti": "; ".join(p.falliti)}, p.immagini)
            if not isinstance(e, AssertionError):
                traceback.print_exc()
            raise
        registra(numero, nome, not p.falliti, {**p.metriche, **({"falliti": "; ".join(p.falliti)} if p.falliti else {})},
                 p.immagini)
        if p.falliti:
            self.fail(f"#{numero} {nome}: " + " | ".join(p.falliti) + f"  [{p.metriche}]")


def pagina_pdf_info(pdf):
    import pikepdf
    with pikepdf.open(pdf) as d:
        return [[float(x) for x in pg.MediaBox] for pg in d.pages]


# ---------------------------------------------------------------- i test

class TestAccettazione(Base):

    def test_01_prospettiva(self):
        with self.prova(1, "Prospettiva", ocr=True) as p:
            meta = META["prospettiva"]
            img = cv2.imread(str(ing("prospettiva")), cv2.IMREAD_COLOR)
            t = ottimizza.trova_pagina(img, DEP)
            if p.ok(t["trovata"], "trova_pagina non ha trovato il foglio"):
                q = np.asarray(t["angoli"], dtype=np.float64)
                v = np.asarray(meta["angoli_pagina_in_ingresso"], dtype=np.float64)
                err = float(np.linalg.norm(q - v, axis=1).mean())
                diag = math.hypot(img.shape[1], img.shape[0])
                perc = err / diag * 100
                p.m(errore_angoli_px=err, errore_angoli_perc_diagonale=perc)
                p.ok(perc <= 1.0, f"errore medio angoli {perc:.3f}% della diagonale > 1%")
            run = esegui("prospettiva")
            self.assertEqual(run.rc, 0, run.out)
            out, ali, ver, _ = cancello_g(p, "prospettiva", run)
            p.immagini.update({"prima": ing("prospettiva"), "dopo": out, "verita": ver})

    def test_01b_prospettiva_bordi_invisibili(self):
        with self.prova("1b", "Prospettiva, bordi invisibili", ocr=True) as p:
            run = esegui("senza_bordi")
            self.assertEqual(run.rc, 0, run.out)
            pg = run.rapporto["pagine"][0]
            p.m(prospettiva=pg["prospettiva"])
            p.ok(pg["prospettiva"] == "non trovata", f"prospettiva '{pg['prospettiva']}' invece di 'non trovata'")
            avviso = "non trovati con sicurezza" in run.out
            p.ok(avviso, "avviso di bassa fiducia sui bordi assente dallo stdout")
            img = cv2.imread(str(ing("senza_bordi")), cv2.IMREAD_COLOR)
            hi, wi = img.shape[:2]
            scala = pg["dpi"] / (min(wi, hi) / (ottimizza.LATO_CORTO_A4_MM / ottimizza.MM_PER_POLLICE))
            atteso = wi * hi * scala ** 2
            rapporto_area = pg["pixel"][0] * pg["pixel"][1] / atteso
            p.m(area_uscita_su_attesa=rapporto_area)
            p.ok(rapporto_area >= 0.95, f"area d'uscita {rapporto_area:.3f} dell'attesa senza ritaglio (< 0,95)")
            ver = verita("senza_bordi")
            out = pagine_uscita(run)[0]
            parole = META["senza_bordi"]["testo"].split()
            trovate_out = set(M._normalizza(M.ocr_immagine(out)).split())
            trovate_ver = set(M._normalizza(ocr_verita("senza_bordi")).split())
            f_out = sum(w in trovate_out for w in parole) / len(parole)
            f_ver = sum(w in trovate_ver for w in parole) / len(parole)
            p.m(parole_ritrovate_uscita=f_out, parole_ritrovate_su_verita_riferimento=f_ver)
            p.ok(f_out >= 0.95, f"solo il {f_out:.1%} delle parole del testo vero e' ritrovato nell'uscita (< 95%)")
            p.immagini.update({"prima": ing("senza_bordi"), "dopo": out, "verita": ver})

    def test_02_raddrizzamento(self):
        with self.prova(2, "Raddrizzamento") as p:
            run = esegui("storta")
            self.assertEqual(run.rc, 0, run.out)
            ver = verita("storta")
            out = pagine_uscita(run)[0]
            ali, H, info = M.allinea(out, ver, dettagli=True)
            ang = info["angolo_gradi"]
            p.m(angolo_residuo_gradi=ang, inclinazione_stimata_dalla_pipeline=run.rapporto["pagine"][0]["inclinazione_gradi"],
                cc_ECC=info["cc"][-1] if info["cc"] else None)
            p.ok(abs(ang) <= 0.3, f"angolo residuo {ang:.3f} gradi > 0,3")
            p.immagini.update({"prima": ing("storta"), "dopo": out, "verita": ver})

    def test_03_rotazione_90_180(self):
        with self.prova(3, "Rotazione 180 gradi", ocr=True, ocrmypdf=True) as p:
            run = esegui("capovolta", ocr=True)
            self.assertEqual(run.rc, 0, run.out)
            p.ok(run.rapporto["ocr"], "OCR non eseguito: la rotazione di 180 gradi e' affidata a OCRmyPDF")
            import pikepdf
            with pikepdf.open(run.pdf) as d:
                p.m(rotate_pagina=int(d.pages[0].get("/Rotate", 0)))
            out = pagine_uscita(run)[0]      # pdfium applica /Rotate
            c = M.cer(M.ocr_immagine(out), META["capovolta"]["testo"])
            p.m(CER_uscita=c)
            p.ok(c <= 0.03, f"CER {c:.4f} > 0,03 dopo la rotazione")
            p.immagini.update({"prima": ing("capovolta"), "dopo": out, "verita": verita("capovolta")})

    def test_04_ombra(self):
        with self.prova(4, "Ombre e luce", ocr=True) as p:
            run = esegui("ombra")
            self.assertEqual(run.rc, 0, run.out)
            out, ali, ver, ingr = cancello_g(p, "ombra", run)
            ic = grigio(M.ingresso_corretto(META["ombra"], ingr, ver.shape))
            zone = META["ombra"]["zone_bianche"]
            g_out = grigio(ali)
            def valori(g):
                return np.concatenate([g[y0:y1, x0:x1].ravel() for x0, y0, x1, y1 in zone]).astype(np.float64)
            s_in, s_out = float(valori(ic).std()), float(valori(g_out).std())
            rid = 1 - s_out / s_in if s_in > 0 else float("nan")
            p.m(std_sfondo_ingresso=s_in, std_sfondo_uscita=s_out, riduzione=rid)
            p.ok(s_in > 0 and rid >= 0.5, f"deviazione standard dello sfondo ridotta solo del {rid:.1%} (< 50%)")
            p.immagini.update({"prima": ing("ombra"), "dopo": out, "verita": ver})

    def test_04b_matita(self):
        with self.prova("4b", "Matita tenue") as p:
            run = esegui("matita")
            self.assertEqual(run.rc, 0, run.out)
            ver = verita("matita")
            out = pagine_uscita(run)[0]
            ali, _, info = M.allinea(out, ver, dettagli=True)
            if not p.ok(M.allineamento_riuscito(info), "allineamento non riuscito: misura non valutabile"):
                return
            gv_tutta = grigio(ver).astype(np.float64)
            # Tolleranza di 1 pixel sull'allineamento (minimo nell'intorno 3x3): su tratti di
            # 2 pixel un pixel di scarto dimezzerebbe la misura senza che il tratto sia perso.
            go_tutta = cv2.erode(grigio(ali), np.ones((3, 3), np.uint8)).astype(np.float64)
            # Ogni tratto per conto suo, esclusi i pixel vicini al testo nero: un tratto
            # cancellato non si nasconde più nella media degli altri.
            vicino_testo = cv2.dilate((gv_tutta < 100).astype(np.uint8), np.ones((7, 7), np.uint8)) > 0
            rapporti, carte = [], []
            for x0, y0, x1, y1 in META["matita"]["maschere"]["matita_tratti"]:
                gv, go = gv_tutta[y0:y1, x0:x1], go_tutta[y0:y1, x0:x1]
                matita = (gv >= 100) & (gv <= 200) & ~vicino_testo[y0:y1, x0:x1]
                if matita.sum() < 20:
                    continue
                rapporti.append(float((255 - go[matita]).mean()) / float((255 - gv[matita]).mean()))
                # Niente inchiostro aggiunto: la carta bianca intorno al tratto resta chiara
                carta = (gv > 240) & ~vicino_testo[y0:y1, x0:x1]
                if carta.sum() > 50:
                    carte.append(float(grigio(ali)[y0:y1, x0:x1][carta].mean()))
            if p.ok(len(rapporti) >= 4, f"tratti di matita misurabili: {len(rapporti)} (< 4)"):
                p.m(rapporti_per_tratto=[round(r, 2) for r in rapporti],
                    modalita=run.rapporto["pagine"][0]["modalita"])
                p.ok(min(rapporti) >= 0.6, f"un tratto di matita ha {min(rapporti):.0%} del contrasto vero (< 60%)")
                p.ok(max(rapporti) <= 1.8, f"un tratto di matita è {max(rapporti):.0%} più scuro del vero (> 180%)")
                p.m(carta_intorno_ai_tratti=[round(c) for c in carte])
                p.ok(carte and min(carte) >= 225, f"carta intorno a un tratto scurita: {min(carte or [0]):.0f} (< 225)")
            p.immagini.update({"prima": ing("matita"), "dopo": ali, "verita": ver})

    def test_05_colore_conservato(self):
        with self.prova(5, "Colore conservato") as p:
            run = esegui("timbro_firma", ocr=True)
            self.assertEqual(run.rc, 0, run.out)
            mod = run.rapporto["pagine"][0]["modalita"]
            p.m(modalita=mod)
            p.ok(mod == "colore", f"pagina classificata '{mod}' invece di 'colore'")
            ver = verita("timbro_firma")
            out = pagine_uscita(run)[0]
            ali, _ = M.allinea(out, ver)
            x0, y0, x1, y1 = META["timbro_firma"]["maschere"]["timbro"]
            lv = M.bgr_a_lab(ver[y0:y1, x0:x1])
            lo = M.bgr_a_lab(ali[y0:y1, x0:x1])
            croma = np.hypot(lv[..., 1], lv[..., 2])
            sel = croma > 20
            n = int(sel.sum())
            if p.ok(n > 0, "nessun pixel del timbro con croma > 20"):
                de = float(M.delta_e00(lo[sel], lv[sel]).mean())
                p.m(pixel_timbro=n, DeltaE00_medio=de)
                p.ok(de <= 12, f"DeltaE00 medio {de:.2f} > 12")
            p.immagini.update({"prima": ing("timbro_firma"), "dopo": ali, "verita": ver})

    def test_06_decisione_colore(self):
        with self.prova(6, "Decisione colore") as p:
            attese = {"prospettiva": "bn", "matita": "grigio", "timbro_firma": "colore",
                      "carta_ingiallita": "bn"}
            esiti, immagini = {}, {}
            for caso, atteso in attese.items():
                ocr = caso == "timbro_firma"
                run = esegui(caso, ocr=ocr)
                self.assertEqual(run.rc, 0, run.out)
                mod = run.rapporto["pagine"][0]["modalita"]
                esiti[caso] = f"{mod} (atteso {atteso})"
                p.ok(mod == atteso, f"{caso}: '{mod}' invece di '{atteso}'")
                immagini[f"{caso} -> {mod}"] = pagine_uscita(run)[0]
            p.m(**esiti)
            p.immagini.update(immagini)

    def test_07_bianco_e_nero(self):
        with self.prova(7, "Bianco e nero", ocr=True) as p:
            r_auto = esegui("ombra")
            r_gri = esegui("ombra", ["--modalita", "grigio"])
            self.assertEqual(r_auto.rc, 0, r_auto.out)
            self.assertEqual(r_gri.rc, 0, r_gri.out)
            imm = M.immagini_pdf(r_auto.pdf)
            bpc = [i[1] for i in imm]
            p.m(modalita_auto=r_auto.rapporto["pagine"][0]["modalita"], bit_per_componente=bpc,
                filtro=[i[0] for i in imm])
            p.ok(bool(imm) and all(b == 1 for b in bpc), f"immagine nel PDF non a 1 bit: {bpc}")
            testo = META["ombra"]["testo"]
            o_bn, o_gr = pagine_uscita(r_auto)[0], pagine_uscita(r_gri)[0]
            c_bn, c_gr = M.cer(M.ocr_immagine(o_bn), testo), M.cer(M.ocr_immagine(o_gr), testo)
            p.m(CER_bn=c_bn, CER_grigio=c_gr)
            p.ok(c_bn <= c_gr + 0.005, f"CER b/n {c_bn:.4f} > CER grigio {c_gr:.4f} + 0,005")
            tok = META["ombra"]["token_critici"]
            ev = M.token_esatti(ocr_verita("ombra"), tok)
            eo = M.token_esatti(M.ocr_immagine(o_bn), tok)
            persi = [t for t, a, b in zip(tok, ev, eo) if a and not b]
            p.m(token_esatti=f"{sum(eo)}/{len(tok)} (verita' {sum(ev)})")
            p.ok(not persi, f"token critici non esatti in b/n: {persi}")
            p.immagini.update({"prima": ing("ombra"), "dopo (b/n)": o_bn, "dopo (grigio)": o_gr})

    def test_08_risoluzione(self):
        with self.prova(8, "Risoluzione", ocr=True) as p:
            run = esegui("bassa_risoluzione")
            self.assertEqual(run.rc, 0, run.out)
            pg = run.rapporto["pagine"][0]
            mb = pagina_pdf_info(run.pdf)[0]
            w, h = mb[2] - mb[0], mb[3] - mb[1]
            p.m(mediabox_pt=f"{w:.1f} x {h:.1f}", dpi=pg["dpi"], modalita=pg["modalita"])
            diritta = abs(w - 595.3) <= 1 and abs(h - 841.9) <= 1
            ruotata = abs(w - 841.9) <= 1 and abs(h - 595.3) <= 1
            p.ok(diritta or ruotata, f"pagina {w:.1f} x {h:.1f} pt, attesa 595,3 x 841,9 +-1")
            atteso = ottimizza.PROFILI["deposito"]["dpi"][pg["modalita"]]
            p.ok(pg["dpi"] == atteso, f"dpi {pg['dpi']} invece di {atteso}")
            out = pagine_uscita(run)[0]
            testo = META["bassa_risoluzione"]["testo"]
            c_out = M.cer(M.ocr_immagine(out), testo)
            c_in = M.cer(M.ocr_immagine(ing("bassa_risoluzione")), testo)
            p.m(CER_uscita=c_out, CER_ingresso_grezzo=c_in)
            p.ok(c_out < c_in, f"CER uscita {c_out:.4f} non minore di quello dell'ingresso {c_in:.4f}")
            p.immagini.update({"prima": ing("bassa_risoluzione"), "dopo": out, "verita": verita("bassa_risoluzione")})

    def test_09_compressione(self):
        with self.prova(9, "Compressione", ocr=True) as p:
            import img2pdf
            ingenuo = len(img2pdf.convert(str(ing("pdf_ingenuo"))))
            run = esegui("pdf_ingenuo", ocr=True)
            self.assertEqual(run.rc, 0, run.out)
            peso = run.pdf.stat().st_size
            p.m(peso_ingenuo_byte=ingenuo, peso_uscita_byte=peso, rapporto=peso / ingenuo)
            p.ok(peso <= 0.5 * ingenuo, f"uscita {peso} byte > 50% del PDF ingenuo ({ingenuo})")
            out, ali, ver, _ = cancello_g(p, "pdf_ingenuo", run)
            p.immagini.update({"prima": ing("pdf_ingenuo"), "dopo": out, "verita": ver})

    def test_10_g4_jbig2_senza_perdita(self):
        with self.prova(10, "G4 e JBIG2 senza perdita", ocrmypdf=True) as p:
            from PIL import Image
            grezze = ottimizza.leggi_pagine([ing("ombra")], DEP)
            ep = ottimizza.elabora_pagina(grezze[0], ottimizza.PROFILI["deposito"], DEP, "bn")
            rif = np.array(Image.open(io.BytesIO(ep.dati)).convert("L")) > 127
            pre = TMP / "g4-prima.pdf"
            ottimizza.assembla_pdf([ep], pre, DEP)
            p.m(formato_pipeline=ep.formato)
            jb = shutil.which("jbig2") or (r"/opt/homebrew/opt/jbig2enc/bin/jbig2"
                                           if os.path.isfile("/opt/homebrew/opt/jbig2enc/bin/jbig2") else None)
            verificate = 0
            for etichetta, attesa, con in (("con_jbig2", "/JBIG2Decode", True), ("senza_jbig2", "/CCITTFaxDecode", False)):
                if con and not jb:
                    p.m(**{etichetta: "jbig2 assente: variante non eseguita (nessun esito)"})
                    continue
                with ambiente_jbig2(con, jb) as ok_amb:
                    if not ok_amb:
                        p.m(**{etichetta: "impossibile togliere jbig2 dal PATH su questo sistema: variante non eseguita"})
                        continue
                    dest = TMP / f"g4-{etichetta}.pdf"
                    if dest.exists():
                        dest.unlink()
                    fatto, avviso = ottimizza.applica_ocr(pre, dest)
                if not p.ok(fatto, f"{etichetta}: applica_ocr non riuscito ({avviso})"):
                    continue
                imm = M.immagini_pdf(dest)
                filtro = imm[0][0]
                pil = imm[0][2]
                p.m(**{f"filtro_{etichetta}": filtro})
                p.ok(filtro == attesa, f"{etichetta}: filtro {filtro} invece di {attesa}")
                if p.ok(pil is not None, f"{etichetta}: immagine non decodificabile"):
                    est = np.array(pil.convert("L")) > 127
                    uguale = est.shape == rif.shape and bool((est == rif).all())
                    diff = int((est != rif).sum()) if est.shape == rif.shape else -1
                    p.m(**{f"pixel_diversi_{etichetta}": diff})
                    p.ok(uguale, f"{etichetta}: immagine estratta diversa dall'1-bit originale ({diff} pixel)")
                    verificate += 1
            p.m(varianti_verificate=verificate)
            if verificate == 0 and not p.falliti:
                # Nessuna variante eseguibile qui (per esempio Windows senza jbig2): il test non
                # dimostra nulla e va registrato come saltato, mai come superato.
                raise unittest.SkipTest("nessuna variante G4/JBIG2 verificabile su questo sistema")
            p.immagini.update({"prima": ing("ombra"), "dopo": (rif * 255).astype(np.uint8),
                               "verita": verita("ombra")})

    def test_11_livello_ocr(self):
        with self.prova(11, "Livello OCR", ocrmypdf=True) as p:
            grezze = ottimizza.leggi_pagine([ing("timbro_firma")], DEP)
            ep = ottimizza.elabora_pagina(grezze[0], ottimizza.PROFILI["deposito"], DEP)
            pre = TMP / "ocr-prima.pdf"
            dopo = TMP / "ocr-dopo.pdf"
            ottimizza.assembla_pdf([ep], pre, DEP)
            fatto, avviso = ottimizza.applica_ocr(pre, dopo)
            self.assertTrue(fatto, avviso)
            a, b = M.immagini_pdf(pre), M.immagini_pdf(dopo)
            p.m(modalita=ep.modalita, filtro_prima=a[0][0], filtro_dopo=b[0][0],
                byte_identici=(a[0][3] == b[0][3]))
            if p.ok(a[0][2] is not None and b[0][2] is not None, "immagine non decodificabile"):
                xa, xb = np.array(a[0][2].convert("RGB")), np.array(b[0][2].convert("RGB"))
                uguale = xa.shape == xb.shape and bool((xa == xb).all())
                p.m(pixel_diversi=int((xa != xb).any(axis=-1).sum()) if xa.shape == xb.shape else -1)
                p.ok(uguale, "immagine visibile diversa prima e dopo ocrmypdf")
            if M.ocr_disponibile():
                c = M.cer(M.testo_pdf(dopo)[0], META["timbro_firma"]["testo"])
                p.m(CER_livello_testo=c)
                p.ok(c <= 0.03, f"CER del livello di testo {c:.4f} > 0,03")
            else:
                p.m(CER_livello_testo="non misurato: Tesseract/italiano mancante (la parte pixel e' valida)")
            p.immagini.update({"prima": ing("timbro_firma"), "dopo": M.rendi_pdf(dopo, ep.dpi)[0],
                               "verita": verita("timbro_firma")})

    def test_12_limiti_e_suddivisione(self):
        with self.prova(12, "Limiti e suddivisione", ocr=True, ocrmypdf=True) as p:
            meta = META["limiti"]
            files = [DIR / "limiti" / n for n in meta["ordine"]]
            r0 = esegui("limiti", ingressi=files, etichetta="misura")
            self.assertEqual(r0.rc, 0, r0.out)
            tot = r0.pdf.stat().st_size
            limite_mb = tot / 3 / 1_000_000
            p.m(peso_unico_senza_ocr_byte=tot, limite_mb=limite_mb)
            r1 = esegui("limiti", ["--limite-mb", f"{limite_mb:.6f}"], ocr=True, ingressi=files, etichetta="limite")
            self.assertEqual(r1.rc, 0, r1.out)
            parti = sorted(r1.dir.glob("doc.parte-*-di-*.pdf"),
                           key=lambda x: int(re.search(r"parte-(\d+)-di", x.name).group(1)))
            p.ok(len(parti) >= 2, "nessuna parte creata")
            pesi = [x.stat().st_size for x in parti]
            p.m(parti=len(parti), pesi_parti_byte=pesi)
            p.ok(all(s <= limite_mb * 1_000_000 for s in pesi), f"una parte supera il limite: {pesi}")
            numeri, pagine = [], 0
            primo_dopo = None
            for x in parti:
                if primo_dopo is None:
                    primo_dopo = M.rendi_pdf(x, 100)[0]
                for t in M.testo_pdf(x):
                    pagine += 1
                    mm = re.search(r"P[A4]GINA\s*([0-9OoIl]{1,2})", t)
                    if mm:
                        s = mm.group(1).replace("O", "0").replace("o", "0").replace("I", "1").replace("l", "1")
                        numeri.append(int(s))
                    else:
                        numeri.append(None)
            p.m(pagine_totali=pagine, numeri_letti=numeri)
            p.ok(pagine == 12, f"{pagine} pagine totali invece di 12")
            p.ok(numeri == list(range(1, 13)), f"ordine/etichette non conservati: {numeri}")
            p.immagini.update({"prima": DIR / "limiti" / "ingresso_01.jpg", "dopo": primo_dopo,
                               "verita": DIR / "limiti" / "verita_01.png"})

    def test_13_originale_intatto(self):
        with self.prova(13, "Originale intatto") as p:
            run = esegui("timbro_firma", ocr=True)
            self.assertEqual(run.rc, 0, run.out)
            sorgente = ing("timbro_firma")
            prima = hashlib.sha256(sorgente.read_bytes()).hexdigest()
            pdf_prima = hashlib.sha256(run.pdf.read_bytes()).hexdigest()
            rc, out, err = M.esegui_cli([sorgente, "--uscita", run.pdf, "--senza-ocr"])
            dopo = hashlib.sha256(sorgente.read_bytes()).hexdigest()
            pdf_dopo = hashlib.sha256(run.pdf.read_bytes()).hexdigest()
            p.m(codice_seconda_esecuzione=rc, sha_ingresso_invariato=(prima == dopo),
                sha_ingresso_uguale_alla_generazione=(prima == SHA_INIZIALI[str(sorgente)]),
                uscita_invariata=(pdf_prima == pdf_dopo),
                sha_nel_rapporto_uguale=(run.rapporto["ingressi"][0]["sha256"] == prima))
            p.ok(prima == dopo and prima == SHA_INIZIALI[str(sorgente)], "SHA-256 dell'originale cambiato")
            p.ok(rc == 4, f"sovrascrittura dell'uscita: codice {rc} invece di 4")
            p.ok(pdf_prima == pdf_dopo, "il PDF d'uscita e' stato modificato dalla seconda esecuzione")
            mancanti = [k for k, h in SHA_INIZIALI.items() if hashlib.sha256(Path(k).read_bytes()).hexdigest() != h]
            p.m(altri_originali_modificati=len(mancanti))
            p.ok(not mancanti, f"originali modificati durante la suite: {mancanti}")
            p.immagini.update({"prima": sorgente, "dopo": pagine_uscita(run)[0], "verita": verita("timbro_firma")})

    def test_14_pdf_firmato_o_nativo(self):
        with self.prova(14, "PDF firmato o nativo") as p:
            import img2pdf
            import pikepdf
            cart = TMP / "rifiuti"
            cart.mkdir(exist_ok=True)
            # (a) PDF con campo di firma (SigFlags 3) e una pagina immagine
            firmato = cart / "firmato.pdf"
            base = cart / "base.pdf"
            base.write_bytes(img2pdf.convert(str(ing("timbro_firma"))))
            with pikepdf.open(base) as d:
                d.Root.AcroForm = pikepdf.Dictionary(SigFlags=3, Fields=pikepdf.Array([]))
                d.save(firmato)
            # (b) PDF nativo: testo vero (oltre 300 caratteri), carattere Helvetica
            nativo = cart / "nativo.pdf"
            with pikepdf.new() as d:
                d.add_blank_page(page_size=(595, 842))
                font = d.make_indirect(pikepdf.Dictionary(Type=pikepdf.Name.Font, Subtype=pikepdf.Name.Type1,
                                                          BaseFont=pikepdf.Name.Helvetica))
                pg = d.pages[0]
                pg.Resources = pikepdf.Dictionary(Font=pikepdf.Dictionary(F1=font))
                righe = ["Il presente documento e' un atto redatto al computer, non una scansione."] * 8
                corpo = "BT /F1 11 Tf 50 780 Td 14 TL " + " ".join(f"({r}) Tj T*" for r in righe) + " ET"
                pg.Contents = d.make_stream(corpo.encode("latin-1"))
                d.save(nativo)
            for nome, f in (("firmato", firmato), ("nativo", nativo)):
                uscita = cart / f"{nome}.out.pdf"
                rc, out, err = M.esegui_cli([f, "--uscita", uscita, "--senza-ocr"])
                prodotti = [x.name for x in cart.glob(f"{nome}.out*") if x.suffix != ".log"]
                logs = [x.name for x in cart.glob(f"{nome}.out*.log")] or [x.name for x in cart.glob(f"{nome}.out.log")]
                p.m(**{f"codice_{nome}": rc, f"file_prodotti_{nome}": prodotti, f"file_log_{nome}": logs})
                p.ok(rc == 3, f"{nome}: codice d'uscita {rc} invece di 3")
                p.ok(not prodotti, f"{nome}: file prodotti nonostante il rifiuto: {prodotti}")
            p.immagini.update({})

    def test_15_riservatezza(self):
        with self.prova(15, "Riservatezza", ocrmypdf=True) as p:
            cart = TMP / "riservatezza"
            cart.mkdir(exist_ok=True)
            copia = cart / "Rossi_Mario_sfratto_2026.jpg"
            shutil.copyfile(ing("timbro_firma"), copia)
            rc, out, err = M.esegui_cli([copia])      # uscita e rapporto predefiniti, con OCR
            self.assertEqual(rc, 0, out)
            testo_ottimizza = SCRIPTS.joinpath("ottimizza.py").read_text(encoding="utf-8")
            letterali = set()
            for n in ast.walk(ast.parse(testo_ottimizza)):
                if isinstance(n, ast.Constant) and isinstance(n.value, str):
                    letterali.update(w.lower() for w in re.findall(r"[^\W\d_]{4,}", n.value))
            parole_vere = {w.lower() for w in re.findall(r"[^\W\d_]{4,}", META["timbro_firma"]["testo"])}
            parole_stdout = {w.lower() for w in re.findall(r"[^\W\d_]{4,}", out)}
            perdite = sorted((parole_stdout & parole_vere) - letterali)
            nomi = [n for n in ("rossi", "mario", "sfratto") if n in out.lower()]
            p.m(parole_stdout=len(parole_stdout), parole_del_testo_vero_non_letterali_trovate=perdite,
                nomi_trovati=nomi, righe_stdout=len(out.splitlines()))
            p.ok(not nomi, f"lo stdout contiene parti del nome del file: {nomi}")
            p.ok(not perdite, f"lo stdout contiene parole del testo vero: {perdite}")
            p.immagini.update({})

    def test_16_profilo_fedele(self):
        with self.prova(16, "Profilo fedele") as p:
            run = esegui("timbro_firma", ["--profilo", "fedele"])
            self.assertEqual(run.rc, 0, run.out)
            ver = verita("timbro_firma")
            ingr = cv2.imread(str(ing("timbro_firma")), cv2.IMREAD_COLOR)
            rif = M.ingresso_corretto(META["timbro_firma"], ingr, ver.shape)
            out = pagine_uscita(run)[0]
            ali, _, info = M.allinea(out, rif, dettagli=True)
            def riduci(x):
                return cv2.resize(x, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
            de = float(M.delta_e00(M.bgr_a_lab(riduci(ali)), M.bgr_a_lab(riduci(rif))).mean())
            p.m(DeltaE00_medio_pagina=de, modalita=run.rapporto["pagine"][0]["modalita"], dpi=run.rapporto["pagine"][0]["dpi"],
                cc_ECC=info["cc"][-1] if info["cc"] else None)
            p.ok(de <= 3, f"DeltaE00 medio {de:.2f} > 3")
            p.immagini.update({"prima (ingresso corretto)": rif, "dopo": ali, "verita": ver})

    def test_17_fine_a_fine(self):
        with self.prova(17, "Fine a fine", ocr=True) as p:
            limiti_kb = {"bn": 100, "grigio": 300, "colore": 500}
            for caso in ("realistica_bn", "realistica_colore"):
                run = esegui(caso, ocr=True)
                self.assertEqual(run.rc, 0, run.out)
                pg = run.rapporto["pagine"][0]
                out, ali, ver, _ = cancello_g(p, caso, run, soglia_abs=0.05, rif=f"[{caso}]")
                # Si controlla anche il prodotto consegnato: il testo nel PDF, non solo l'immagine.
                p.ok(run.rapporto["ocr"], f"{caso}: il PDF non ha il testo ricercabile")
                testo_pdf = "\n".join(M.testo_pdf(run.pdf))
                cer_pdf = M.cer(testo_pdf, META[caso]["testo"])
                p.m(**{f"CER_testo_nel_PDF[{caso}]": cer_pdf})
                p.ok(cer_pdf <= 0.08, f"{caso}: CER del testo nel PDF {cer_pdf:.3f} > 0,08")
                tok = META[caso]["token_critici"]
                persi_pdf = [t for t, ev, ep in zip(tok, M.token_esatti(ocr_verita(caso), tok),
                                                    M.token_esatti(testo_pdf, tok)) if ev and not ep]
                p.ok(not persi_pdf, f"{caso}: token critici sbagliati nel testo del PDF: {persi_pdf}")
                kb_imm = pg["byte_immagine"] / 1000
                kb_pdf = run.pdf.stat().st_size / len(run.rapporto["pagine"]) / 1000
                lim = limiti_kb[pg["modalita"]]
                p.m(**{f"modalita[{caso}]": pg["modalita"], f"KB_immagine[{caso}]": kb_imm, f"KB_pdf_per_pagina[{caso}]": kb_pdf})
                p.ok(kb_imm <= lim, f"{caso}: immagine {kb_imm:.0f} KB > {lim} KB ({pg['modalita']})")
                p.ok(kb_pdf <= lim, f"{caso}: PDF per pagina {kb_pdf:.0f} KB > {lim} KB ({pg['modalita']})")
                if caso == "realistica_colore":
                    p.immagini.update({"prima": ing(caso), "dopo": out, "verita": ver})
                else:
                    p.immagini["dopo (b/n realistica)"] = out

    def test_18_ingrandimento(self):
        """Emendamento 1 (PREREGISTRAZIONE.md): l'oversample automatico è stato tolto dopo
        l'esecuzione 1, in cui peggiorava l'OCR. Qui si verifica che la pipeline non lo usi,
        che avvisi sul testo piccolo e che l'ingrandimento Lanczos non inventi dettagli."""
        with self.prova(18, "Ingrandimento", ocr=True, ocrmypdf=True) as p:
            from unittest import mock
            chiamate = []
            originale = ottimizza.applica_ocr

            def spia(ingresso, uscita):
                chiamate.append("chiamata")
                return originale(ingresso, uscita)

            uscita = TMP / "piccolo-cli.pdf"
            buffer = io.StringIO()
            with mock.patch.object(ottimizza, "applica_ocr", spia), contextlib.redirect_stdout(buffer):
                codice = ottimizza.main([str(ing("testo_piccolo")), "--uscita", str(uscita)])
            stdout = buffer.getvalue()
            p.m(codice=codice, oversample_usati=str(chiamate))
            p.ok(codice == 0, f"codice d'uscita {codice}")
            p.ok(chiamate == ["chiamata"] and '"--oversample"' not in open(ottimizza.__file__, encoding="utf-8").read(),
                 f"oversample ancora presente: {chiamate}")
            p.ok("caratteri molto piccoli" in stdout, "manca l'avviso sul testo piccolo")
            # Lanczos: 150 dpi -> x2 -> di nuovo alla scala originale (nessun dettaglio inventato)
            g300 = grigio(verita("testo_piccolo"))
            g150 = cv2.resize(g300, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
            su = cv2.resize(g150, None, fx=2, fy=2, interpolation=cv2.INTER_LANCZOS4)
            giu = cv2.resize(su, (g150.shape[1], g150.shape[0]), interpolation=cv2.INTER_AREA)
            s = M.ssim(giu, g150)
            p.m(SSIM_lanczos_andata_e_ritorno=s)
            p.ok(s >= 0.98, f"SSIM Lanczos {s:.4f} < 0,98")
            if uscita.exists():
                p.immagini.update({"prima": ing("testo_piccolo"), "dopo": M.rendi_pdf(uscita, 200)[0],
                                   "verita": verita("testo_piccolo")})


@contextlib.contextmanager
def ambiente_jbig2(con_jbig2: bool, jbig2: str | None):
    """Imposta PATH in modo che jbig2 sia presente (o assente) per applica_ocr.

    Per l'assenza: PATH ridotto alle cartelle senza jbig2 piu' una cartella con i soli
    collegamenti agli strumenti che servono (tesseract, gs, qpdf, ...). Restituisce False
    se non si riesce (ad es. Windows senza collegamenti simbolici)."""
    vecchio = os.environ["PATH"]
    cartella = None
    try:
        if con_jbig2:
            d = str(Path(jbig2).parent)
            os.environ["PATH"] = d + os.pathsep + vecchio
            yield True
            return
        if os.name == "nt":
            yield False
            return
        cartella = Path(tempfile.mkdtemp(prefix="senza-jbig2-"))
        for nome in ("tesseract", "gs", "qpdf", "pngquant", "unpaper", "optipng"):
            t = shutil.which(nome)
            if t:
                os.symlink(t, cartella / nome)
        voci = [d for d in vecchio.split(os.pathsep) if d and not os.path.exists(os.path.join(d, "jbig2"))]
        os.environ["PATH"] = os.pathsep.join([str(cartella), *voci])
        if shutil.which("jbig2"):
            yield False
        else:
            yield True
    finally:
        os.environ["PATH"] = vecchio
        if cartella:
            shutil.rmtree(cartella, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()

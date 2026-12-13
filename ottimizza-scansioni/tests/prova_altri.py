"""Prove su dataset reali aggiuntivi (vedi FONTI-DATI.md). Le immagini non sono nel repository.

Uso: python tests/prova_altri.py <jung|sroie|staver|osr> <cartella dati> <cartella esiti> [--max N]

- jung:   foto con ombre e versione senza ombra. Parole ritrovate (OCR eng) rispetto all'OCR
          della versione senza ombra: foto grezza contro PDF prodotto.
- sroie:  scontrini con data e totale noti. Data e totale presenti nel testo: foto grezza
          (Tesseract) contro testo ricercabile del PDF prodotto.
- staver: fatture timbrate con maschera del timbro. Quota dei pixel del timbro ancora
          colorati (croma CIELAB > 15) dopo l'elaborazione, con allineamento ECC.
- osr:    solo fogli visivi (testo in gran parte cinese).
"""
from __future__ import annotations

import argparse, collections, concurrent.futures as cf, contextlib, io, json, re, statistics as st, subprocess, sys, tempfile
from pathlib import Path

QUI = Path(__file__).resolve().parent
sys.path.insert(0, str(QUI)); sys.path.insert(0, str(QUI.parent / "ottimizza-scansioni" / "scripts"))
import cv2  # noqa: E402
import numpy as np  # noqa: E402
import misure as M  # noqa: E402
import ottimizza  # noqa: E402


def esegui(foto: Path, lavoro: Path) -> tuple[int, Path, dict]:
    uscita = lavoro / f"{foto.stem}.pdf"
    with contextlib.redirect_stdout(io.StringIO()):
        try:
            codice = ottimizza.main([str(foto), "--uscita", str(uscita)])
        except SystemExit as e:
            codice = e.code
    rap = json.loads(uscita.with_suffix(".rapporto.json").read_text()) if codice == 0 else {}
    return codice, uscita, rap


def tess(img_path: Path, lingua="eng") -> str:
    return subprocess.run([ottimizza.trova_tesseract() or "tesseract", str(img_path), "stdout", "-l", lingua],
                          capture_output=True).stdout.decode("utf-8", "replace")


def parole(t):
    return collections.Counter(w for w in re.findall(r"[a-z0-9]+", t.lower()) if len(w) >= 4)


def rec(r, c):
    return sum(min(n, c[w]) for w, n in r.items()) / max(1, sum(r.values()))


def compatta(t):
    return re.sub(r"\s+", "", t.lower())


def pannello(lavoro, nome, sinistra, destra, testo):
    s = lambda x: cv2.resize(x, (int(x.shape[1] * 500 / x.shape[0]), 500))  # noqa: E731
    p = np.hstack([s(sinistra), np.full((500, 10, 3), 255, np.uint8), s(destra)])
    p = cv2.copyMakeBorder(p, 30, 0, 0, 0, cv2.BORDER_CONSTANT, value=(255, 255, 255))
    cv2.putText(p, testo, (5, 22), 0, 0.6, (0, 0, 170), 2)
    cv2.imwrite(str(lavoro / f"pannello-{nome}.jpg"), p, [cv2.IMWRITE_JPEG_QUALITY, 70])


def uno(tipo, voce, lavoro):
    foto = voce["foto"]
    codice, pdf, rap = esegui(foto, lavoro)
    r = {"foto": foto.name, "codice": codice}
    if codice != 0:
        return r
    pag = rap["pagine"][0]
    r.update(prospettiva=pag["prospettiva"], modalita=pag["modalita"], peso_foto=foto.stat().st_size,
             peso_pdf=pdf.stat().st_size)
    resa = M.rendi_pdf(pdf, pag["dpi"])[0]
    testo = "\n".join(M.testo_pdf(pdf))
    if tipo == "jung":
        rif = parole(tess(voce["gt"]))
        r["parole_foto"] = rec(rif, parole(tess(foto)))
        r["parole_pdf"] = rec(rif, parole(testo))
        pannello(lavoro, foto.stem, cv2.imread(str(foto)), resa, f"{foto.stem} {r['parole_foto']:.2f}->{r['parole_pdf']:.2f} {pag['prospettiva']}")
    elif tipo == "sroie":
        grezzo = compatta(tess(foto))
        pdf_t = compatta(testo)
        for k in ("date", "total"):
            v = compatta(voce["entita"].get(k, ""))
            if v:
                r[f"{k}_foto"] = v in grezzo
                r[f"{k}_pdf"] = v in pdf_t
        pannello(lavoro, foto.stem, cv2.imread(str(foto)), resa, f"{foto.stem} data {r.get('date_foto')}->{r.get('date_pdf')} totale {r.get('total_foto')}->{r.get('total_pdf')}")
    elif tipo == "staver":
        ing = cv2.imread(str(foto)); mask = cv2.imread(str(voce["maschera"]), 0) > 0
        al, cc = M.allinea(resa, ing)
        r["cc_ecc"] = cc
        lab_i = cv2.cvtColor(ing, cv2.COLOR_BGR2LAB).astype(np.float32); lab_o = cv2.cvtColor(al, cv2.COLOR_BGR2LAB).astype(np.float32)
        croma = lambda lab: np.hypot(lab[..., 1] - 128, lab[..., 2] - 128)  # noqa: E731
        timbro = mask & (croma(lab_i) > 15)
        r["pixel_timbro"] = int(timbro.sum())
        r["timbro_conservato"] = float((croma(lab_o)[timbro] > 15).mean()) if timbro.any() else None
        pannello(lavoro, foto.stem, ing, al, f"{foto.stem} timbro colorato conservato {r['timbro_conservato'] or 0:.0%} modalita {pag['modalita']}")
    else:
        pannello(lavoro, foto.stem, cv2.imread(str(foto)), resa, f"{foto.stem} {pag['prospettiva']} {pag['modalita']}")
    return r


def voci(tipo, d: Path, massimo):
    if tipo == "jung":
        o = d / "PSNR" / "Original"; g = d / "PSNR" / "GroundTruth"
        return [{"foto": p, "gt": next(g.glob(p.stem.replace("rect", "*") + ".*"), None) or next(g.glob(p.stem + ".*"))}
                for p in sorted(o.iterdir())][:massimo]
    if tipo == "sroie":
        meta = json.loads((d / "foto" / "meta.json").read_text())
        return [{"foto": d / "foto" / f"{k}.jpg", "entita": v["entities"]} for k, v in sorted(meta.items())][:massimo]
    if tipo == "staver":
        return [{"foto": p, "maschera": p.with_name(p.stem + "_maschera.png")}
                for p in sorted((d / "foto").glob("[0-9][0-9].jpg"))][:massimo]
    b = d / "DocumentShadowRemoval-master"
    return [{"foto": p} for p in sorted((b / "Natural_Original").iterdir())][:massimo]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tipo", choices=["jung", "sroie", "staver", "osr"]); ap.add_argument("dati"); ap.add_argument("esiti")
    ap.add_argument("--max", type=int, default=10 ** 6); ap.add_argument("--lavori", type=int, default=4)
    a = ap.parse_args()
    esiti = Path(a.esiti); esiti.mkdir(parents=True, exist_ok=True)
    lavoro = Path(tempfile.mkdtemp(prefix=f"prova-{a.tipo}-"))
    vv = voci(a.tipo, Path(a.dati), a.max)
    with cf.ProcessPoolExecutor(a.lavori) as ex:
        righe = list(ex.map(uno, [a.tipo] * len(vv), vv, [lavoro] * len(vv)))
    (esiti / "misure.json").write_text(json.dumps(righe, indent=1, default=str))
    ok = [r for r in righe if r["codice"] == 0]
    sint = {"foto": len(righe), "codice_0": len(ok),
            "foglio_ritagliato": sum(r.get("prospettiva") == "corretta" for r in ok),
            "peso_foto_MB": round(sum(r["peso_foto"] for r in ok) / 1e6, 1), "peso_pdf_MB": round(sum(r["peso_pdf"] for r in ok) / 1e6, 1),
            "modalita": dict(collections.Counter(r["modalita"] for r in ok))}
    if a.tipo == "jung":
        sint.update(parole_foto=round(st.mean(r["parole_foto"] for r in ok), 3), parole_pdf=round(st.mean(r["parole_pdf"] for r in ok), 3),
                    peggiorate_oltre_005=sum(r["parole_pdf"] < r["parole_foto"] - 0.05 for r in ok))
    if a.tipo == "sroie":
        for k in ("date", "total"):
            c = [r for r in ok if f"{k}_foto" in r]
            sint[k] = {"letto_foto": sum(r[f"{k}_foto"] for r in c), "letto_pdf": sum(r[f"{k}_pdf"] for r in c), "su": len(c),
                       "perso": sum(r[f"{k}_foto"] and not r[f"{k}_pdf"] for r in c), "guadagnato": sum(r[f"{k}_pdf"] and not r[f"{k}_foto"] for r in c)}
    if a.tipo == "staver":
        v = [r["timbro_conservato"] for r in ok if r.get("timbro_conservato") is not None]
        sint.update(timbro_conservato_medio=round(st.mean(v), 3), timbro_conservato_minimo=round(min(v), 3), sotto_90=sum(x < 0.9 for x in v))
    (esiti / "SINTESI.json").write_text(json.dumps(sint, indent=1))
    pann = sorted(lavoro.glob("pannello-*.jpg"))
    for k in range(0, len(pann), 6):
        ims = [cv2.imread(str(p)) for p in pann[k:k + 6]]; w = max(i.shape[1] for i in ims)
        ims = [cv2.copyMakeBorder(i, 0, 10, 0, w - i.shape[1], cv2.BORDER_CONSTANT, value=(255, 255, 255)) for i in ims]
        cv2.imwrite(str(esiti / f"contatto-{k // 6 + 1:02d}.jpg"), np.vstack(ims), [cv2.IMWRITE_JPEG_QUALITY, 70])
    print(json.dumps(sint, indent=1))


if __name__ == "__main__":
    main()

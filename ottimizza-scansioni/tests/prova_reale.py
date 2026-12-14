"""Prova su foto reali del dataset DocUNet (vedi PREREGISTRAZIONE-reali.md).

Uso:
    python tests/prova_reale.py --dataset <cartella con original/ e scan/> \
        --parte taratura|prova --esiti <cartella degli esiti> [--lavori 3]

Il dataset NON è nel repository: si scarica da
https://www3.cs.stonybrook.edu/~cvl/docunet.html (original.zip e scan.zip).

Produce nella cartella degli esiti:
- misure.csv     una riga per foto
- ESITO.md       criteri R1-R6 con l'esito
- contatto-NN.jpg fogli di contatto foto | uscita | scansione, per il controllo visivo
"""
from __future__ import annotations

import argparse
import collections
import concurrent.futures as cf
import contextlib
import csv
import io
import json
import math
import re
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

QUI = Path(__file__).resolve().parent
sys.path.insert(0, str(QUI))
sys.path.insert(0, str(QUI.parent / "ottimizza-scansioni" / "scripts"))

import cv2  # noqa: E402
import numpy as np  # noqa: E402

import misure as M  # noqa: E402
import ottimizza  # noqa: E402

PARTI = {"taratura": range(1, 33), "prova": range(33, 66)}


def tesseract(immagine: Path) -> str:
    exe = ottimizza.trova_tesseract() or "tesseract"
    r = subprocess.run([exe, str(immagine), "stdout", "-l", "eng", "--psm", "3"],
                       capture_output=True, timeout=600)
    return r.stdout.decode("utf-8", "replace")


def parole(testo: str) -> collections.Counter:
    return collections.Counter(w for w in re.findall(r"[a-z0-9]+", testo.lower()) if len(w) >= 4)


def numeri(testo: str) -> collections.Counter:
    # Importi e date interi (123,45 / 1.234,56 / 12/03/2026): una cifra sbagliata
    # dopo il separatore conta come errore. Solo token con almeno 3 cifre.
    token = re.findall(r"\d+(?:[.,/:-]\d+)*", testo)
    return collections.Counter(t for t in token if sum(c.isdigit() for c in t) >= 3)


def ritrovate(rif: collections.Counter, cand: collections.Counter) -> float | None:
    tot = sum(rif.values())
    if tot == 0:
        return None
    return sum(min(n, cand[w]) for w, n in rif.items()) / tot


def riduci(img, altezza=900):
    h, w = img.shape[:2]
    s = altezza / h
    return cv2.resize(img, (max(1, int(w * s)), altezza), interpolation=cv2.INTER_AREA)


def elabora(foto: Path, scansione: Path, rif_testo: str, lavoro: Path) -> dict:
    riga = {"foto": foto.stem}
    uscita = lavoro / f"{foto.stem}.pdf"
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        try:
            codice = ottimizza.main([str(foto), "--uscita", str(uscita)])
        except SystemExit as e:
            codice = e.code
        except Exception as e:  # noqa: BLE001
            codice = f"eccezione {type(e).__name__}"
    riga["codice"] = codice
    riga["peso_foto"] = foto.stat().st_size
    rif_p, rif_n = parole(rif_testo), numeri(rif_testo)
    base = tesseract(foto)
    riga["parole_foto"] = ritrovate(rif_p, parole(base))
    riga["numeri_foto"] = ritrovate(rif_n, numeri(base))
    riga["parole_rif"] = sum(rif_p.values())
    riga["numeri_rif"] = sum(rif_n.values())
    if codice == 0 and uscita.exists():
        testo = "\n".join(M.testo_pdf(uscita))
        riga["parole_uscita"] = ritrovate(rif_p, parole(testo))
        riga["numeri_uscita"] = ritrovate(rif_n, numeri(testo))
        riga["peso_uscita"] = uscita.stat().st_size
        rap = json.loads(uscita.with_suffix(".rapporto.json").read_text(encoding="utf-8")) \
            if uscita.with_suffix(".rapporto.json").exists() else \
            json.loads(Path(str(uscita) + ".rapporto.json").read_text(encoding="utf-8"))
        pag = rap["pagine"][0]
        riga["prospettiva"] = pag["prospettiva"]
        riga["modalita"] = pag["modalita"]
        riga["avvisi"] = "; ".join(pag["avvisi"])
        resa = M.rendi_pdf(uscita, 40)[0]
        scan = cv2.imread(str(scansione))
        riga["forma_uscita"] = resa.shape[1] / resa.shape[0]
        riga["forma_scansione"] = scan.shape[1] / scan.shape[0]
        riga["errore_forma"] = abs(math.log(riga["forma_uscita"] / riga["forma_scansione"]))
        # pannello per il foglio di contatto
        f = riduci(cv2.imread(str(foto)))
        u = riduci(M.rendi_pdf(uscita, 60)[0])
        s = riduci(scan)
        pannello = np.full((940, f.shape[1] + u.shape[1] + s.shape[1] + 40, 3), 255, np.uint8)
        x = 0
        for im in (f, u, s):
            pannello[40:40 + im.shape[0], x:x + im.shape[1]] = im
            x += im.shape[1] + 20
        stato = "trovato" if riga["prospettiva"] == "corretta" else riga["prospettiva"]
        cv2.putText(pannello, f"{foto.stem}  foglio {stato}  parole {riga['parole_foto'] or 0:.2f}->"
                    f"{riga['parole_uscita'] or 0:.2f}  {riga['modalita']}", (5, 28),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 160), 2)
        cv2.imwrite(str(lavoro / f"pannello-{foto.stem}.jpg"), pannello, [cv2.IMWRITE_JPEG_QUALITY, 70])
    return riga


def chiave(p: Path):
    a, b = p.stem.split("_")
    return int(a), int(b)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", required=True)
    ap.add_argument("--parte", choices=PARTI, required=True)
    ap.add_argument("--esiti", required=True)
    ap.add_argument("--lavori", type=int, default=3)
    a = ap.parse_args()
    ds, esiti = Path(a.dataset), Path(a.esiti)
    esiti.mkdir(parents=True, exist_ok=True)
    lavoro = Path(tempfile.mkdtemp(prefix="prova-reale-"))
    foto = sorted((p for p in (ds / "original").iterdir() if p.suffix.lower() == ".jpg" and "_" in p.stem and chiave(p)[0] in PARTI[a.parte]), key=chiave)
    scansioni = {int(p.stem): p for p in (ds / "scan").iterdir() if p.stem.isdigit()}
    print(f"{len(foto)} foto, parte {a.parte}; lavoro in {lavoro}", flush=True)

    rif = {}
    with cf.ThreadPoolExecutor(a.lavori) as ex:
        for n, t in zip(sorted({chiave(p)[0] for p in foto}),
                        ex.map(lambda n: tesseract(scansioni[n]), sorted({chiave(p)[0] for p in foto}))):
            rif[n] = t
    righe = []
    # processi separati: ottimizza.main usa logging e stdout, che non vanno condivisi
    with cf.ProcessPoolExecutor(a.lavori) as ex:
        futuri = {ex.submit(elabora, p, scansioni[chiave(p)[0]], rif[chiave(p)[0]], lavoro): p for p in foto}
        for fu in cf.as_completed(futuri):
            r = fu.result()
            righe.append(r)
            print(f"{r['foto']}: codice {r['codice']} parole {r.get('parole_foto')} -> {r.get('parole_uscita')}",
                  flush=True)
    righe.sort(key=lambda r: tuple(int(x) for x in r["foto"].split("_")))

    campi = sorted({k for r in righe for k in r}, key=lambda k: (k != "foto", k))
    with open(esiti / "misure.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=campi)
        w.writeheader()
        w.writerows(righe)

    # fogli di contatto, 6 foto per foglio
    pannelli = [lavoro / f"pannello-{r['foto']}.jpg" for r in righe if (lavoro / f"pannello-{r['foto']}.jpg").exists()]
    for k in range(0, len(pannelli), 6):
        ims = [cv2.imread(str(p)) for p in pannelli[k:k + 6]]
        larg = max(i.shape[1] for i in ims)
        ims = [cv2.copyMakeBorder(i, 0, 10, 0, larg - i.shape[1], cv2.BORDER_CONSTANT, value=(255, 255, 255)) for i in ims]
        foglio = np.vstack(ims)
        cv2.imwrite(str(esiti / f"contatto-{k // 6 + 1:02d}.jpg"), riduci(foglio, min(foglio.shape[0], 2400)),
                    [cv2.IMWRITE_JPEG_QUALITY, 72])

    # criteri
    ok = [r for r in righe if r["codice"] == 0]
    def quota(cond, insieme):
        insieme = list(insieme)
        return (sum(1 for r in insieme if cond(r)) / len(insieme)) if insieme else float("nan"), len(insieme)
    con_p = [r for r in ok if r.get("parole_foto") is not None and r.get("parole_uscita") is not None]
    r1, n1 = quota(lambda r: r["parole_uscita"] >= r["parole_foto"] - 0.05, con_p)
    diff = [r["parole_uscita"] - r["parole_foto"] for r in con_p]
    r2 = statistics.median(diff) if diff else float("nan")
    con_n = [r for r in ok if r.get("numeri_foto") is not None and r.get("numeri_uscita") is not None]
    r3, n3 = quota(lambda r: r["numeri_uscita"] >= r["numeri_foto"] - 0.05, con_n)
    r4, n4 = quota(lambda r: r["peso_uscita"] <= r["peso_foto"], ok)
    trovate = [r for r in ok if r.get("prospettiva") == "corretta"]
    r5, n5 = quota(lambda r: r["errore_forma"] <= math.log(1.10), trovate)
    r6 = len(ok) == len(righe)
    criteri = [
        ("R1 nessuna perdita di testo", f"{r1:.1%} di {n1}", r1 >= 0.90),
        ("R2 miglioramento (mediana)", f"{r2:+.3f}", r2 >= 0),
        ("R3 numeri", f"{r3:.1%} di {n3}", r3 >= 0.90),
        ("R4 peso", f"{r4:.1%} di {n4}", r4 >= 0.95),
        ("R5 forma", f"{r5:.1%} di {n5} fogli trovati", (r5 >= 0.90) if n5 else True),
        ("R6 robustezza", f"{len(ok)}/{len(righe)} con codice 0", r6),
    ]
    media = lambda k: statistics.mean(r[k] for r in con_p) if con_p else float("nan")  # noqa: E731
    with open(esiti / "ESITO.md", "w", encoding="utf-8") as f:
        f.write(f"# Prova su foto reali DocUNet — parte {a.parte}\n\n")
        f.write(f"Foto: {len(righe)}. Parole ritrovate in media: foto {media('parole_foto'):.3f}, "
                f"uscita {media('parole_uscita'):.3f}. Peso totale: foto "
                f"{sum(r['peso_foto'] for r in righe) / 1e6:.1f} MB, uscita "
                f"{sum(r.get('peso_uscita', 0) for r in ok) / 1e6:.1f} MB.\n\n")
        f.write("| Criterio | Valore | Esito |\n|---|---|---|\n")
        for nome, val, esito in criteri:
            f.write(f"| {nome} | {val} | {'SUPERATO' if esito else 'NON SUPERATO'} |\n")
        f.write("\nIl controllo visivo (criterio V) si annota a mano dopo aver guardato i fogli di contatto.\n")
    print((esiti / "ESITO.md").read_text(encoding="utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())

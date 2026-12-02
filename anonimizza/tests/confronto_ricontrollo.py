#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Confronto tra modelli locali nella RILETTURA (secondo passaggio) di pezzi già pseudonimizzati.

    python3 anonimizza/tests/confronto_ricontrollo.py prepara FILE.json [--pezzi 50]
    ANONIMIZZA_LLM_URL=... python3 anonimizza/tests/confronto_ricontrollo.py esegui FILE.json --pezzi 3 \
        --etichetta qwen [--timeout 1800]
    python3 anonimizza/tests/confronto_ricontrollo.py confronta FILE.json

«prepara» pseudonimizza documenti dell'insieme di sviluppo lasciando APPOSTA in chiaro una persona e i dati
che il classificatore non conosce (DATI senza «altri»), poi taglia il testo prodotto in pezzi come fa il
secondo passaggio. Per ogni pezzo registra le menzioni attese ancora presenti (la «verità»).
«esegui» manda i primi N pezzi al modello e salva le segnalazioni; «confronta» calcola, per modello,
residui trovati, falsi allarmi e tempo. Dati inventati, nessun documento reale.
"""
import argparse
import json
import os
import re
import sys
import tempfile
import time
from pathlib import Path

QUI = Path(__file__).resolve().parent
sys.path[:0] = [str(QUI), str(QUI / "corpus")]
import genera_corpus  # noqa: E402
import valutazione as V  # noqa: E402


def prepara(file_json, pezzi):
    M = V.carica_motore()
    out, seme = [], 0
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        while len(out) < pezzi and seme < 190:
            semi = list(range(seme + 1, seme + 20))
            seme += 19
            cart = d / ("c%d" % seme)
            genera_corpus.genera(cart, "sviluppo", semi)
            for g in sorted(cart.glob("*.gold.json")):
                gold = json.loads(g.read_text(encoding="utf-8"))
                pers = gold["dati_oracolo"]["persone"]
                tolta = pers[len(out) % len(pers)] if pers else None
                gold2 = json.loads(json.dumps(gold))
                gold2["dati_oracolo"]["persone"] = [p for p in pers if p is not tolta]
                gold2["dati_oracolo"]["altri"] = []
                src = cart / (g.name[:-len(".gold.json")] + ".md")
                prodotto, _, _ = V.anonimizza_oracolo(M, gold2, src, d / "o" / gold["id"])
                if not prodotto or not prodotto.exists():
                    continue
                testo = prodotto.read_text(encoding="utf-8")
                menzioni = sorted({m for e in gold["entita"] for m in V.menzioni_attese(e, "md") if len(m) >= 3},
                                  key=len, reverse=True)
                for b in M.blocchi_ricontrollo(testo):
                    attese = [m for m in menzioni if re.search(r"(?<!\w)" + re.escape(m) + r"(?!\w)", b)]
                    # tieni le più lunghe: «Mario Rossi» copre «Rossi»
                    tenute = [m for m in attese if not any(m != a and m in a for a in attese)]
                    if tenute:
                        out.append({"id": "%s#%d" % (gold["id"], len(out)), "testo": b, "attese": tenute})
                    if len(out) >= pezzi:
                        break
                if len(out) >= pezzi:
                    break
    Path(file_json).write_text(json.dumps({"pezzi": out, "risultati": {}}, ensure_ascii=False, indent=1),
                               encoding="utf-8")
    print("PREPARATI: %d pezzi con residui noti in %s" % (len(out), file_json))


def esegui(file_json, n, etichetta, timeout):
    M = V.carica_motore()
    url = os.environ.get("ANONIMIZZA_LLM_URL")
    dati = json.loads(Path(file_json).read_text(encoding="utf-8"))
    ris = dati["risultati"].setdefault(etichetta, {})
    for p in dati["pezzi"][:n]:
        if p["id"] in ris:
            continue
        t0 = time.time()
        try:
            trovati = M.ricontrolla_blocco(url, None, p["testo"], timeout)
            errore = None
        except M.ErroreClassifica as e:
            trovati, errore = [], str(e)
        ris[p["id"]] = {"trovati": [t for t, _ in trovati], "secondi": round(time.time() - t0, 1), "errore": errore}
        Path(file_json).write_text(json.dumps(dati, ensure_ascii=False, indent=1), encoding="utf-8")
        print("%-34s %2d segnalati %6.1f s %s" % (p["id"], len(trovati), ris[p["id"]]["secondi"], errore or ""))


def confronta(file_json):
    dati = json.loads(Path(file_json).read_text(encoding="utf-8"))
    pezzi = {p["id"]: p for p in dati["pezzi"]}
    comuni = set.intersection(*[set(r) for r in dati["risultati"].values()]) if dati["risultati"] else set()
    print("Pezzi valutati da tutti i modelli: %d" % len(comuni))
    print("| Modello | Residui trovati | Falsi allarmi | Errori | Secondi medi |\n|---|---|---|---|---|")
    for et, r in dati["risultati"].items():
        tot = presi = falsi = err = 0
        sec = []
        for pid in comuni:
            att = pezzi[pid]["attese"]
            tr = r[pid]["trovati"]
            tot += len(att)
            presi += sum(any(a in t or t in a for t in tr) for a in att)
            falsi += sum(not any(a in t or t in a for a in att) for t in tr)
            err += bool(r[pid]["errore"])
            sec.append(r[pid]["secondi"])
        print("| %s | %d/%d (%.0f%%) | %d | %d | %.1f |" % (et, presi, tot, 100 * presi / max(1, tot), falsi, err,
                                                          sum(sec) / max(1, len(sec))))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("comando", choices=["prepara", "esegui", "confronta"])
    ap.add_argument("file")
    ap.add_argument("--pezzi", type=int, default=50)
    ap.add_argument("--etichetta", default="modello")
    ap.add_argument("--timeout", type=int, default=300)
    ns = ap.parse_args()
    if ns.comando == "prepara":
        prepara(ns.file, ns.pezzi)
    elif ns.comando == "esegui":
        esegui(ns.file, ns.pezzi, ns.etichetta, ns.timeout)
    else:
        confronta(ns.file)


if __name__ == "__main__":
    main()

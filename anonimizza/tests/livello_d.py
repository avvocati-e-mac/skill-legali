#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Livello D: classificazione con un modello LOCALE vero, poi pseudonimizzazione e misura.

    ANONIMIZZA_LLM_URL=http://127.0.0.1:PORTA/v1 python3 anonimizza/tests/livello_d.py [--documenti 3]
        [--formato docx|md|pagine.md] [--insieme sviluppo] [--json FILE]

Un documento alla volta, nessun ritento: se il modello sbaglia formato o va in timeout, il documento conta
come «non prodotto». Corpus sintetico, dati inventati.
"""
import argparse
import json
import os
import sys
import tempfile
import time
from pathlib import Path

QUI = Path(__file__).resolve().parent
sys.path[:0] = [str(QUI), str(QUI / "corpus")]
import genera_corpus  # noqa: E402
import valutazione as V  # noqa: E402


def esegui(url, documenti=3, formato="docx", insieme="sviluppo", modello=None, timeout=300, semi=None):
    M = V.carica_motore()
    suff = {"docx": ".docx", "md": ".md", "pagine.md": ".pagine.md"}[formato]
    misure, righe = [], []
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        genera_corpus.genera(d / "c", insieme, semi)
        for g in sorted((d / "c").glob("*.gold.json"))[:documenti]:
            gold = json.loads(g.read_text(encoding="utf-8"))
            src = d / "c" / (g.name[:-len(".gold.json")] + suff)
            out = d / "o" / gold["id"]
            t0 = time.time()
            dati, rap_c = V.esegui_silenzioso(M.classifica, str(src), url, modello=modello, uscita=str(out),
                                              timeout=timeout)
            t_cl = time.time() - t0
            if not dati:
                righe.append((gold["id"], "classificazione fermata: " + rap_c.strip().splitlines()[-1], t_cl))
                misure.append({"id": gold["id"], "formato": formato, "negativi": [],
                               "entita": [{"id": e["id"], "categoria": e["categoria"],
                                           "classe": e.get("classe", "diretto"), "protetta": False,
                                           "rimaste": ["(non prodotto)"]} for e in gold["entita"]
                                          if not (formato != "docx" and e.get("solo_revisione_cancellata"))]})
                continue
            _, rap_a = V.esegui_silenzioso(M.anonimizza, str(src), dati, nome_file=src.name, uscita=str(out),
                                           riservato=True)
            esito = [r for r in rap_a.splitlines() if r.startswith("ESITO")]
            prodotto = next(iter(sorted(out.glob("*_ANON*"))), None)
            if not prodotto:
                righe.append((gold["id"], (esito or ["?"])[-1], t_cl))
                continue
            m = V.misura(gold, prodotto)
            misure.append(m)
            prot = sum(e["protetta"] for e in m["entita"])
            righe.append((gold["id"], "%d/%d entità protette, %s" % (prot, len(m["entita"]), (esito or ["?"])[-1]),
                          t_cl))
    return V.riassumi(misure), righe


def leggi_semi(testo):
    if not testo:
        return None
    out = []
    for parte in testo.split(","):
        a, _, b = parte.partition("-")
        out += list(range(int(a), int(b) + 1)) if b else [int(a)]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--documenti", type=int, default=3)
    ap.add_argument("--formato", default="docx")
    ap.add_argument("--insieme", default="sviluppo")
    ap.add_argument("--semi", help="es. 1-90 oppure 1,5,9: più documenti con identità diverse")
    ap.add_argument("--modello")
    ap.add_argument("--json")
    ap.add_argument("--timeout", type=int, default=300, help="secondi massimi per chiamata al modello")
    ns = ap.parse_args()
    url = os.environ.get("ANONIMIZZA_LLM_URL")
    if not url:
        print("Imposta ANONIMIZZA_LLM_URL (server locale compatibile OpenAI).")
        return 2
    agg, righe = esegui(url, ns.documenti, ns.formato, ns.insieme, ns.modello, timeout=ns.timeout,
                       semi=leggi_semi(ns.semi))
    for r in righe:
        print("%-28s %-60s %6.0f s" % r)
    cl = agg["per_classe"]
    print("RICHIAMO PER ENTITÀ: %.1f%%  diretti %s  indiretti %s  negativi %d/%d" % (
        100 * agg["richiamo_entita"], cl.get("diretto"), cl.get("indiretto"), *agg["negativi"]))
    for r in agg["residui"]:
        print("  residuo: " + r)
    if ns.json:
        Path(ns.json).write_text(json.dumps({"aggregato": agg, "documenti": righe}, ensure_ascii=False, indent=1),
                                 encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())

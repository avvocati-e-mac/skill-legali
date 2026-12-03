#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Prova esterna su frasi italiane della raccolta pubblica ai4privacy (open-pii-masking-500k).

    python3 anonimizza/tests/ai4privacy.py scarica CARTELLA [--righe 1000]
    python3 anonimizza/tests/ai4privacy.py misura CARTELLA [--errori 20]

I dati NON vanno nel repository: licenza CC-BY-4.0 più Llama Community License (generati con Llama).
Uso solo locale, per misurare. Frasi brevi e generiche, non atti: misurano le regole del motore su
testi scritti da altri, non il flusso completo.

La misura dà al motore le persone (GIVENNAME/SURNAME) come farebbe un classificatore perfetto e
controlla, per ciascuna etichetta della raccolta, quante volte il valore resta in chiaro nel testo prodotto.
"""
import argparse
import ast
import json
import re
import sys
import tempfile
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path

QUI = Path(__file__).resolve().parent
sys.path.insert(0, str(QUI))
import valutazione as V  # noqa: E402

URL = "https://datasets-server.huggingface.co/filter"
DATASET = "ai4privacy/open-pii-masking-500k-ai4privacy"
UA = "skill-legali-anonimizza-test/1.0 (+https://github.com/avvocati-e-mac/skill-legali)"
# etichette che non sono dati da togliere in un atto (o che il motore non deve toccare per scelta)
NON_DATI = {"SEX", "GENDER", "AGE"}


def scarica(cartella, righe):
    cartella = Path(cartella)
    cartella.mkdir(parents=True, exist_ok=True)
    out = cartella / "it_validation.jsonl"
    n = 0
    with out.open("w", encoding="utf-8") as fh:
        while n < righe:
            q = urllib.parse.urlencode({"dataset": DATASET, "config": "default", "split": "validation",
                                        "where": "\"language\"='it'", "offset": n, "length": min(100, righe - n)})
            req = urllib.request.Request(URL + "?" + q, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                dati = json.load(r)
            blocco = dati.get("rows", [])
            if not blocco:
                break
            for x in blocco:
                r = x["row"]
                fh.write(json.dumps({"uid": r["uid"], "testo": r["source_text"],
                                     "pii": (r["privacy_mask"] if isinstance(r["privacy_mask"], list)
                                            else ast.literal_eval(r["privacy_mask"]))}, ensure_ascii=False) + "\n")
            n += len(blocco)
    print("SCARICATE: %d frasi in %s (solo uso locale, non nel repository)" % (n, out))


def _dati(pii):
    nomi = [p["value"] for p in pii if p["label"] == "GIVENNAME"]
    cognomi = [p["value"] for p in pii if p["label"] == "SURNAME"]
    persone = []
    for i in range(max(len(nomi), len(cognomi))):
        persone.append({"nome": nomi[i] if i < len(nomi) else "", "cognome": cognomi[i] if i < len(cognomi) else "",
                        "genere": "M", "ruolo": "persona", "varianti": []})
    return {"persone": persone, "societa": [], "altri": [], "ignora": []}


def misura(cartella, mostra):
    M = V.carica_motore()
    righe = [json.loads(x) for x in (Path(cartella) / "it_validation.jsonl").read_text(encoding="utf-8").splitlines()]
    tot, presi, errori, fermati = Counter(), Counter(), [], 0
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        for r in righe:
            src = d / "frase.md"
            src.write_text(r["testo"] + "\n", encoding="utf-8")
            dati = _dati(r["pii"])
            for _ in range(4):
                _, out = V.esegui_silenzioso(M.anonimizza, str(src), dati, uscita=str(d / "o"))
                m = re.search(r"^NON CLASSIFICATE: (.+)$", out, flags=re.M)
                if not m:
                    break
                dati["ignora"] += [w.strip() for w in m.group(1).split(",") if w.strip()]
            prodotto = d / "o" / (M.nome_uscita(src) + "_ANON.md")
            if "ESITO: TUTTI I CONTROLLI SUPERATI" not in out or not prodotto.exists():
                fermati += 1
                continue
            t = prodotto.read_text(encoding="utf-8")
            prodotto.unlink()
            for p in r["pii"]:
                if p["label"] in NON_DATI:
                    continue
                tot[p["label"]] += 1
                if re.search(r"(?<!\w)" + re.escape(p["value"]) + r"(?!\w)", t):
                    if len(errori) < 2000:
                        errori.append((p["label"], p["value"], r["testo"]))
                else:
                    presi[p["label"]] += 1
    print("FRASI: %d (fermate o non prodotte: %d)" % (len(righe), fermati))
    print("| Etichetta | Tolti | Totale | % |\n|---|---|---|---|")
    for k, n in tot.most_common():
        print("| %s | %d | %d | %.1f%% |" % (k, presi[k], n, 100 * presi[k] / n))
    print("TOTALE: %.1f%% (%d/%d)" % (100 * sum(presi.values()) / max(1, sum(tot.values())), sum(presi.values()),
                                       sum(tot.values())))
    for lab, v, testo in errori[:mostra]:
        print("  resta [%s] «%s» in: %s" % (lab, v, testo[:140]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("comando", choices=["scarica", "misura"])
    ap.add_argument("cartella")
    ap.add_argument("--righe", type=int, default=1000)
    ap.add_argument("--errori", type=int, default=20)
    ns = ap.parse_args()
    if ns.comando == "scarica":
        scarica(ns.cartella, ns.righe)
    else:
        misura(ns.cartella, ns.errori)


if __name__ == "__main__":
    main()

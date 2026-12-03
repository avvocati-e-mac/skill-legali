#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Prova SEPARATA del rilevatore rizzo-pii-0.3B (MIT) come rilettura dei residui, accanto a Qwen e ds4.

Non fa parte della skill: richiede onnxruntime, tokenizers e numpy in un ambiente a parte, per esempio
    ~/.cache/anonimizza/rizzo-venv/bin/python anonimizza/tests/rizzo_pii.py pezzi FILE.json
        [--modello ~/.cache/anonimizza/rizzo-pii] [--soglia 0.5]
Poi:  python3 anonimizza/tests/confronto_ricontrollo.py confronta FILE.json

Le categorie che il motore conserva per scelta (date, ore, importi, genere, età) non vengono contate.
Alle segnalazioni si applica lo stesso filtro dei pseudonimi usato per Qwen e ds4.
"""
import argparse
import importlib.util
import json
import os
import re
import time
from pathlib import Path

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

QUI = Path(__file__).resolve().parent
ESCLUSE = {"DATE", "TIME", "AMOUNT", "GENDER", "AGE"}


def carica_motore():
    spec = importlib.util.spec_from_file_location("motore", QUI.parent / "anonimizza/scripts/anonimizza_motore.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


class Rizzo:
    def __init__(self, cartella, soglia=0.5):
        cartella = Path(os.path.expanduser(cartella))
        self.tok = Tokenizer.from_file(str(cartella / "tokenizer.json"))
        self.sess = ort.InferenceSession(str(cartella / "onnx/model.onnx"), providers=["CPUExecutionProvider"])
        self.id2 = {int(k): v for k, v in json.loads((cartella / "config.json").read_text())["id2label"].items()}
        self.nomi = [i.name for i in self.sess.get_inputs()]
        self.soglia = soglia

    def entita(self, testo):
        enc = self.tok.encode(testo)
        ids = np.array([enc.ids], dtype=np.int64)
        feed = {"input_ids": ids, "attention_mask": np.ones_like(ids)}
        feed = {k: v for k, v in feed.items() if k in self.nomi}
        logit = self.sess.run(None, feed)[0][0]
        p = np.exp(logit - logit.max(-1, keepdims=True))
        p /= p.sum(-1, keepdims=True)
        out, cur = [], None
        for (a, b), riga, spec in zip(enc.offsets, p, enc.special_tokens_mask):
            if spec or a == b:
                continue
            lab = self.id2[int(riga.argmax())]
            if lab == "O" or riga.max() < self.soglia:
                cur = None
                continue
            tipo = lab[2:]
            # unisce I- e i sotto-pezzi della stessa parola al gruppo aperto dello stesso tipo
            if cur and cur[2] == tipo and (lab.startswith("I-") or a == cur[1]):
                cur[1] = b
            else:
                cur = [a, b, tipo]
                out.append(cur)
        # parola intera: i sotto-pezzi («onio» di «Antonio») si estendono ai confini della parola
        risultato = []
        for a, b, t in out:
            while a > 0 and (testo[a - 1].isalnum() or testo[a - 1] in "'’") and not testo[a].isspace():
                a -= 1
            while b < len(testo) and testo[b].isalnum():
                b += 1
            if risultato and risultato[-1][2] == t and not testo[risultato[-1][1]:a].strip():
                risultato[-1][1] = b
            else:
                risultato.append([a, b, t])
        return [(testo[a:b].strip(), t) for a, b, t in risultato if testo[a:b].strip()]


def filtra(M, b, ents):
    noti = {x for coppia in M.RADICI for x in coppia} | set(M.SOCIETA)
    noti |= {x.upper() for x in noti}
    tenuti = []
    for t, tipo in ents:
        if tipo in ESCLUSE or len(t) < 2 or t in noti or re.search(r"\[[^\]]+\]", t) or "[" in t or "]" in t:
            continue
        parole = re.findall(r"[A-Za-zÀ-ÿ]+", t)
        if not parole or all(w in noti or w.lower() in M.CONTORNO_PSEUDONIMI or (len(w) == 1 and w.isupper())
                             for w in parole):
            continue
        if t in b and t not in tenuti:
            tenuti.append(t)
    return tenuti


def pezzi(file_json, modello, soglia, etichetta):
    M = carica_motore()
    R = Rizzo(modello, soglia)
    dati = json.loads(Path(file_json).read_text(encoding="utf-8"))
    ris = dati["risultati"].setdefault(etichetta, {})
    for p in dati["pezzi"]:
        t0 = time.time()
        grezze = R.entita(p["testo"])
        ris[p["id"]] = {"trovati": filtra(M, p["testo"], grezze), "secondi": round(time.time() - t0, 2),
                        "errore": None, "grezze": grezze}
    Path(file_json).write_text(json.dumps(dati, ensure_ascii=False, indent=1), encoding="utf-8")
    print("FATTO: %d pezzi con etichetta %s" % (len(dati["pezzi"]), etichetta))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("comando", choices=["pezzi"])
    ap.add_argument("file")
    ap.add_argument("--modello", default="~/.cache/anonimizza/rizzo-pii")
    ap.add_argument("--soglia", type=float, default=0.5)
    ap.add_argument("--etichetta", default="rizzo")
    ns = ap.parse_args()
    pezzi(ns.file, ns.modello, ns.soglia, ns.etichetta)


if __name__ == "__main__":
    main()

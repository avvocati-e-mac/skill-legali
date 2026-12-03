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
        return [(t, tipo) for t, tipo, _ in self.entita_punteggi(testo)]

    def entita_punteggi(self, testo):
        """[(testo, tipo, punteggio medio)] con il gruppo esteso alla parola intera."""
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
                cur[3].append(float(riga.max()))
            else:
                cur = [a, b, tipo, [float(riga.max())]]
                out.append(cur)
        # parola intera: i sotto-pezzi («onio» di «Antonio») si estendono ai confini della parola
        risultato = []
        for a, b, t, pp in out:
            while a > 0 and (testo[a - 1].isalnum() or testo[a - 1] in "'’") and not testo[a].isspace():
                a -= 1
            while b < len(testo) and testo[b].isalnum():
                b += 1
            if risultato and risultato[-1][2] == t and not testo[risultato[-1][1]:a].strip():
                risultato[-1][1] = b
                risultato[-1][3] += pp
            else:
                risultato.append([a, b, t, list(pp)])
        return [(testo[a:b].strip(), t, round(sum(pp) / len(pp), 3)) for a, b, t, pp in risultato
                if testo[a:b].strip()]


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


def combina(cartella, fonti, modello, soglia, formato="docx"):
    """Primo passaggio salvato da livello_d.py --cartella; unisce le segnalazioni dei rilettori indicati
    (file rilettura_<nome>.json; «rizzo» è calcolato qui), ripseudonimizza e misura."""
    import sys
    import tempfile
    sys.path[:0] = [str(QUI), str(QUI / "corpus")]
    import valutazione as V
    M = V.carica_motore()
    R = Rizzo(modello, soglia) if "rizzo" in fonti else None
    d = Path(cartella)
    misure, segnalati, fermati = [], 0, []
    for p in sorted((d / "primo").iterdir()):
        gold = json.loads((d / "c" / (p.name + ".gold.json")).read_text(encoding="utf-8"))
        an = next(p.glob("*_ANON*"))
        trov = []
        for f in fonti:
            if f == "rizzo":
                testo = "\n".join(t for _, t in M._Documento(str(an)).testi() if t.strip())
                nuove = [t for b in M.blocchi_ricontrollo(testo) for t in filtra(M, b, R.entita(b))]
            else:
                nuove = json.loads((p / ("rilettura_%s.json" % f)).read_text(encoding="utf-8"))
            trov += [t for t in nuove if t not in trov]
        segnalati += len(trov)
        dati = json.loads((p / "dati.json").read_text(encoding="utf-8"))
        dati.setdefault("altri", [])
        dati["altri"] += [{"testo": t, "segnaposto": "[dato riservato]"} for t in trov]
        src = d / "c" / (p.name + "." + formato)
        with tempfile.TemporaryDirectory() as o:
            V.esegui_silenzioso(M.anonimizza, str(src), dati, nome_file=src.name, uscita=o, riservato=True)
            prod = next(iter(sorted(Path(o).glob("*_ANON*"))), None)
            if not prod:
                fermati.append(p.name)
                continue
            misure.append(V.misura(gold, prod))
    a = V.riassumi(misure)
    print("| %s | %.1f%% | %s | %s | %d/%d | %d | %s |" % (
        " + ".join(fonti) or "nessuna", 100 * a["richiamo_entita"], "%d/%d" % tuple(a["per_classe"]["diretto"]),
        "%d/%d" % tuple(a["per_classe"]["indiretto"]), *a["negativi"], segnalati, ", ".join(fermati) or "-"))


def salva(cartella, modello, soglia):
    """Scrive primo/<id>/rilevazioni_rizzo_{anon,orig}.json: [testo, tipo, punteggio], grezze (senza filtri)."""
    import sys
    sys.path[:0] = [str(QUI), str(QUI / "corpus")]
    import valutazione as V
    M = V.carica_motore()
    R = Rizzo(modello, soglia)
    d = Path(cartella)
    for p in sorted((d / "primo").iterdir()):
        for sorgente, f in (("anon", next(p.glob("*_ANON*"))), ("orig", d / "c" / (p.name + ".docx"))):
            testo = "\n".join(t for _, t in M._Documento(str(f)).testi() if t.strip())
            t0, out = time.time(), []
            for b in M.blocchi_ricontrollo(testo):
                out += [list(x) for x in R.entita_punteggi(b)]
            (p / ("rilevazioni_rizzo_%s.json" % sorgente)).write_text(
                json.dumps({"voci": out, "secondi": round(time.time() - t0, 1)}, ensure_ascii=False),
                encoding="utf-8")
        print("salvato", p.name)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("comando", choices=["pezzi", "combina", "salva"])
    ap.add_argument("file")
    ap.add_argument("--modello", default="~/.cache/anonimizza/rizzo-pii")
    ap.add_argument("--soglia", type=float, default=0.5)
    ap.add_argument("--etichetta", default="rizzo")
    ap.add_argument("--fonti", default="rizzo", help="per «combina»: es. qwen,rizzo (file = cartella)")
    ns = ap.parse_args()
    if ns.comando == "salva":
        salva(ns.file, ns.modello, ns.soglia)
    elif ns.comando == "combina":
        combina(ns.file, [f for f in ns.fonti.split(",") if f], ns.modello, ns.soglia)
    else:
        pezzi(ns.file, ns.modello, ns.soglia, ns.etichetta)


if __name__ == "__main__":
    main()

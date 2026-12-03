#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Combina offline le rilevazioni già salvate di più rilettori e misura ogni regola di unione.

    python3 anonimizza/tests/combinazioni.py CARTELLA [--llm qwen,ds4] [--json FILE] [--formato docx]

CARTELLA è quella di `livello_d.py --cartella` (corpus in c/, primo passaggio e rilevazioni in primo/<id>/):
- rilettura_<nome>.json: segnalazioni di un modello linguistico sul file pseudonimizzato (già filtrate);
- rilevazioni_rizzo_anon.json / rilevazioni_rizzo_orig.json: voci grezze di rizzo-pii
  (`rizzo_pii.py salva CARTELLA`), sul file pseudonimizzato e sul file originale.

Nessun modello viene chiamato: si cambiano solo le regole. Un documento bloccato al primo passaggio, o dopo
l'aggiunta delle segnalazioni, conta come «nessuna entità protetta». Solo libreria standard.
"""
import argparse
import itertools
import json
import math
import re
import sys
import tempfile
from pathlib import Path

QUI = Path(__file__).resolve().parent
sys.path[:0] = [str(QUI), str(QUI / "corpus")]
import valutazione as V  # noqa: E402

M = V.carica_motore()
ESCLUSE = {"DATE", "TIME", "AMOUNT", "GENDER", "AGE"}
FORTI = {"FULLNAME", "CF", "PIVA", "IBAN", "EMAIL", "TELEPHONENUM", "STREET", "BUILDINGNUM", "ZIPCODE",
         "CREDITCARDNUMBER", "DOCID", "ID_DOC", "CATASTO", "TARGA"}
DEBOLI = {"CITY", "ORG", "PROVINCE"}
# abbreviazioni e riferimenti che non sono mai dati personali
GIURIDICO = re.compile(r"(?i)^(?:cass(?:\.\s*(?:civ|pen)\.?)?|civ\.?|pen\.?|sez\.?|art\.?|artt\.?|c\.\s?c\.?|"
                       r"c\.\s?p\.\s?c\.?|c\.\s?p\.?|d\.\s?lgs\.?|l\.|reg\.?|gdpr|ue|ccnl(?:\s+\w+)?)$")
NOTI = {x for coppia in M.RADICI for x in coppia} | set(M.SOCIETA)
NOTI |= {x.upper() for x in NOTI}


def _presente(t, testo):
    return re.search(r"(?<!\w)" + re.escape(t) + r"(?!\w)", testo) is not None


def _pseudonimo(t):
    if len(t) < 2 or t in NOTI or "[" in t or "]" in t:
        return True
    parole = re.findall(r"[A-Za-zÀ-ÿ]+", t)
    return not parole or all(w in NOTI or w.lower() in M.CONTORNO_PSEUDONIMI or (len(w) == 1 and w.isupper())
                             for w in parole)


def testo_di(percorso):
    return "\n".join(t for _, t in M._Documento(str(percorso)).testi() if t.strip())


class Documento:
    def __init__(self, cartella, gold_path, llm, formato):
        self.gold = json.loads(gold_path.read_text(encoding="utf-8"))
        self.id = self.gold["id"]
        self.src = cartella / "c" / (gold_path.name[:-len(".gold.json")] + "." + formato)
        p = cartella / "primo" / self.id
        self.bloccato = not (p / "dati.json").exists()
        self.fonti = {}
        if self.bloccato:
            return
        self.dati = json.loads((p / "dati.json").read_text(encoding="utf-8"))
        self.anon = testo_di(next(p.glob("*_ANON*")))
        for nome in llm:
            f = p / ("rilettura_%s.json" % nome)
            if f.exists():
                self.fonti[nome] = [(t, "LLM", 1.0) for t in json.loads(f.read_text(encoding="utf-8"))]
        for sorg in ("anon", "orig"):
            f = p / ("rilevazioni_rizzo_%s.json" % sorg)
            if f.exists():
                voci = json.loads(f.read_text(encoding="utf-8"))["voci"]
                # sull'originale contano solo le voci rimaste in chiaro nel file pseudonimizzato
                self.fonti["rizzo" if sorg == "anon" else "rizzo_orig"] = [
                    (t, tipo, pt) for t, tipo, pt in voci
                    if tipo not in ESCLUSE and not _pseudonimo(t) and _presente(t, self.anon)]

    def sede(self, t):
        """True se OGNI occorrenza di t nel file pseudonimizzato è una sede d'ufficio o un riferimento giuridico."""
        if GIURIDICO.match(t.strip()):
            return True
        occ = [m.span() for m in re.finditer(r"(?<!\w)" + re.escape(t) + r"(?!\w)", self.anon)]
        if not occ:
            return False
        sedi = [m.span(1) for m in M.SEDE_UFFICIO.finditer(self.anon)]
        return all(any(a <= s and e <= b for a, b in sedi) for s, e in occ)


def _accordo(t, voci):
    return any(t in x or x in t for x, _, _ in voci)


# ───────────── regole di combinazione: (documento, fonti) → testi da coprire ─────────────

def unione(doc, fonti):
    out = []
    for f in fonti:
        out += [t for t, _, _ in doc.fonti.get(f, []) if t not in out]
    return out


def voto(k):
    def regola(doc, fonti):
        out = []
        for f in fonti:
            for t, _, _ in doc.fonti.get(f, []):
                n = sum(_accordo(t, doc.fonti.get(g, [])) for g in fonti)
                if n >= k and t not in out:
                    out.append(t)
        return out
    regola.__name__ = "voto%d" % k
    return regola


def per_categoria(doc, fonti, soglia=0.8):
    """rizzo da solo per nomi e codici sicuri; città ed enti di rizzo solo se un modello linguistico concorda;
    i modelli linguistici da soli per tutto il resto (ruoli, descrizioni)."""
    llm = [v for f in fonti if not f.startswith("rizzo") for v in doc.fonti.get(f, [])]
    out = []
    for f in fonti:
        for t, tipo, pt in doc.fonti.get(f, []):
            if f.startswith("rizzo"):
                ok = (tipo in FORTI and pt >= soglia) or (tipo in DEBOLI and _accordo(t, llm))
            else:
                ok = True
            if ok and t not in out:
                out.append(t)
    return out


def con_filtro_sedi(regola):
    def r(doc, fonti):
        return [t for t in regola(doc, fonti) if not doc.sede(t)]
    r.__name__ = regola.__name__ + "+sedi"
    return r


# ───────────── misura ─────────────

def _fallito(doc, formato):
    return {"id": doc.id, "formato": formato, "negativi": [],
            "entita": [{"id": e["id"], "categoria": e["categoria"], "classe": e.get("classe", "diretto"),
                        "protetta": False, "rimaste": ["(non prodotto)"]} for e in doc.gold["entita"]
                       if not (formato != "docx" and e.get("solo_revisione_cancellata"))]}


def valuta(docs, regola, fonti, formato):
    misure, segn, falsi, bloccati = [], 0, 0, 0
    for doc in docs:
        if doc.bloccato:
            misure.append(_fallito(doc, formato))
            bloccati += 1
            continue
        agg = regola(doc, fonti) if regola else []
        menz = [x for e in doc.gold["entita"] for x in V.menzioni_attese(e, formato)]
        segn += len(agg)
        falsi += sum(not any(t in x or x in t for x in menz) for t in agg)
        dati = json.loads(json.dumps(doc.dati))
        dati.setdefault("altri", [])
        dati["altri"] += [{"testo": t, "segnaposto": "[dato riservato]"} for t in agg]
        with tempfile.TemporaryDirectory() as o:
            V.esegui_silenzioso(M.anonimizza, str(doc.src), dati, nome_file=doc.src.name, uscita=o, riservato=True)
            prod = next(iter(sorted(Path(o).glob("*_ANON*"))), None)
            if not prod:
                misure.append(_fallito(doc, formato))
                bloccati += 1
                continue
            misure.append(V.misura(doc.gold, prod))
    a = V.riassumi(misure)
    vettore = {(m["id"], e["id"]): e["protetta"] for m in misure for e in m["entita"]}
    return {"richiamo": a["richiamo_entita"], "per_classe": a["per_classe"], "negativi": a["negativi"],
            "segnalazioni": segn, "falsi": falsi, "bloccati": bloccati, "documenti": len(docs)}, vettore


def mcnemar(a, b):
    """p esatto bilaterale sulle entità discordanti tra due configurazioni."""
    solo_a = sum(a[k] and not b.get(k, False) for k in a)
    solo_b = sum(b[k] and not a.get(k, False) for k in b)
    n = solo_a + solo_b
    if n == 0:
        return solo_a, solo_b, 1.0
    k = min(solo_a, solo_b)
    p = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n * 2
    return solo_a, solo_b, min(1.0, p)


def configurazioni(llm):
    rz = ["rizzo", "rizzo_orig"]
    out = [("nessuna", None, [])]
    for f in rz + llm:
        out.append((f, unione, [f]))
    for r in rz:
        for n in range(1, len(llm) + 1):
            for comb in itertools.combinations(llm, n):
                fonti = [r] + list(comb)
                out.append((" + ".join(fonti), unione, fonti))
                out.append((" + ".join(fonti) + " [voto2]", voto(2), fonti))
                out.append((" + ".join(fonti) + " [categoria]", per_categoria, fonti))
    if len(llm) > 1:
        out.append((" + ".join(llm), unione, list(llm)))
    # stesse regole con il filtro delle sedi d'ufficio
    out += [(n + " [+sedi]", con_filtro_sedi(r), f) for n, r, f in out if r]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cartella")
    ap.add_argument("--llm", default="qwen,ds4")
    ap.add_argument("--formato", default="docx")
    ap.add_argument("--json")
    ap.add_argument("--solo", help="esegui solo le configurazioni il cui nome contiene questo testo")
    ap.add_argument("--nomi", help="esegui solo queste configurazioni (nomi esatti separati da «|»), più «nessuna»")
    ns = ap.parse_args()
    cart = Path(ns.cartella)
    llm = [x for x in ns.llm.split(",") if x]
    docs = [Documento(cart, g, llm, ns.formato) for g in sorted((cart / "c").glob("*.gold.json"))]
    llm = [f for f in llm if any(f in d.fonti for d in docs)]
    print("Documenti: %d (bloccati al primo passaggio: %d); rilettori presenti: %s" % (
        len(docs), sum(d.bloccato for d in docs), ", ".join(llm + [f for f in ("rizzo", "rizzo_orig")
                                                                    if any(f in d.fonti for d in docs)])))
    print("| Configurazione | Protetti | Diretti | Indiretti | Negativi | Segnalazioni/doc | Non attese | Bloccati |"
          " vs base (+/−, p) |\n|---|---|---|---|---|---|---|---|---|")
    risultati, base = {}, None
    for nome, regola, fonti in configurazioni(llm):
        if ns.solo and ns.solo not in nome and nome != "nessuna":
            continue
        if ns.nomi and nome not in ns.nomi.split("|") and nome != "nessuna":
            continue
        if regola and any(not any(f in d.fonti for d in docs) for f in fonti):
            continue
        r, vett = valuta(docs, regola, fonti, ns.formato)
        if base is None:
            base = vett
        pa, pb, p = mcnemar(vett, base)
        c = r["per_classe"]
        print("| %s | %.1f%% | %d/%d | %d/%d | %d/%d | %.1f | %d | %d | +%d/−%d, p=%.3f |" % (
            nome, 100 * r["richiamo"], *c.get("diretto", [0, 0]), *c.get("indiretto", [0, 0]), *r["negativi"],
            r["segnalazioni"] / max(1, len(docs)), r["falsi"], r["bloccati"], pa, pb, p))
        risultati[nome] = r
    if ns.json:
        Path(ns.json).write_text(json.dumps(risultati, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()

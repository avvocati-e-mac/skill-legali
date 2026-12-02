#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Misura il motore sul corpus sintetico (livelli B e C) e stampa una tabella per TEST-REPORT.md.

    python3 anonimizza/tests/misura.py [--motore PERCORSO] [--insieme sviluppo|verifica] [--json FILE]

Livello B: il motore riceve i DATI attesi (classificazione perfetta) → tetto del motore.
Livello C: quota di entità attese che l'analisi propone (segnaposto automatici, candidati o parole da
classificare), prima di qualsiasi modello.
"""
import argparse
import json
import sys
import tempfile
from pathlib import Path

QUI = Path(__file__).resolve().parent
sys.path.insert(0, str(QUI))
sys.path.insert(0, str(QUI / "corpus"))
import valutazione as V  # noqa: E402
import genera_corpus  # noqa: E402


def carica(percorso=None):
    if not percorso:
        return V.carica_motore()
    import importlib.util
    spec = importlib.util.spec_from_file_location("motore_misurato", percorso)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


GENERICHE = {"srl", "s.r.l", "spa", "s.p.a", "snc", "s.n.c", "sas", "s.a.s", "studio", "legale", "partners", "e",
              "r.g", "n", "di", "del", "della"}


def copertura(motore, gold, percorso):
    """Livello C: un'entità è proposta se ogni sua menzione è coperta da un segnaposto automatico, da un
    candidato o da una parola da classificare."""
    if hasattr(motore, "_Documento"):
        try:
            testi = motore._Documento(str(percorso)).testi()
        except Exception:
            return None
    else:
        if not str(percorso).endswith(".docx"):
            return None
        o, f = motore._leggi_zip(str(percorso))
        motore._pulisci(o, f)
        testi = motore._testi_documento(f)
    pers, soc, dubbi = motore._candidati_e_dubbi(testi)
    proposte = set()
    for _, t in testi:
        for _, _, _, orig in motore.rileva(t):
            proposte.add(V.normalizza(orig))
    if hasattr(motore, "campi_etichettati"):
        for v in motore.campi_etichettati(testi):
            proposte.add(V.normalizza(v))
    for x in list(pers) + list(soc) + list(dubbi):
        for w in x.split():
            proposte.add(V.normalizza(w))
    tutto_prop = " ".join(proposte)
    letto = V.normalizza(" ".join(t for _, t in testi))
    out = []
    formato = "docx" if str(percorso).endswith(".docx") else "md"

    def coperto(tok):
        n = V.normalizza(tok)
        # forme societarie, parole generiche e iniziali non identificano da sole
        if n.strip(".") in GENERICHE or (len(n) <= 2 and n.endswith(".")) or not any(c.isalnum() for c in n):
            return True
        return n in proposte or n in tutto_prop
    for e in gold["entita"]:
        if e.get("solo_revisione_cancellata"):
            continue
        # le menzioni che stanno solo in parti eliminate (commenti, metadati) non passano dall'analisi
        menz = [m for m in V.menzioni_attese(e, formato) if V.normalizza(m) in letto]
        if not menz:
            continue
        ok = all(all(coperto(tok) for tok in m.replace(",", " ").split()) for m in menz)
        out.append((e["categoria"], e.get("classe", "diretto"), ok))
    return out


def esegui(motore, insieme="sviluppo", semi=None):
    risultati = {}
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        genera_corpus.genera(d / "corpus", insieme, semi)
        golds = sorted((d / "corpus").glob("*.gold.json"))
        for formato, suffisso in (("docx", ".docx"), ("pagine.md", ".pagine.md"), ("md", ".md")):
            misure, cop, errori = [], [], []
            for g in golds:
                gold = json.loads(g.read_text(encoding="utf-8"))
                sorgente = d / "corpus" / (g.name[:-len(".gold.json")] + suffisso)
                uscita = d / ("out-" + formato) / gold["id"]
                try:
                    prodotto, out, _ = V.anonimizza_oracolo(motore, gold, sorgente, uscita)
                except Exception as exc:          # il motore v1.9 non accetta i .md
                    prodotto, out = None, "ERRORE: %s" % type(exc).__name__
                try:
                    c = copertura(motore, gold, sorgente)
                except Exception:
                    c = None
                if c is not None:
                    cop += c
                if not prodotto or not prodotto.exists():
                    errori.append("%s: %s" % (gold["id"], (out.strip().splitlines() or ["?"])[-1]))
                    # nessun file: nulla è protetto (fallimento chiuso, ma il documento non è utilizzabile)
                    misure.append({"id": gold["id"], "formato": formato, "negativi": [],
                                   "entita": [{"id": e["id"], "categoria": e["categoria"],
                                               "classe": e.get("classe", "diretto"), "protetta": False,
                                               "rimaste": ["(nessun file prodotto)"]} for e in gold["entita"]
                                              if not (formato != "docx" and e.get("solo_revisione_cancellata"))]})
                    continue
                misure.append(V.misura(gold, prodotto))
            agg = V.riassumi(misure)
            agg["errori"] = errori
            agg["copertura"] = (sum(1 for c in cop if c[2]) / len(cop)) if cop else None
            agg["copertura_mancante"] = sorted({c[0] for c in cop if not c[2]})
            risultati[formato] = agg
    return risultati


def stampa(ris, titolo):
    print("## " + titolo)
    print()
    print("| Formato | Richiamo per entità | Diretti | Indiretti | Negativi conservati | Copertura analisi | "
          "File non prodotti |")
    print("|---|---|---|---|---|---|---|")
    for f, a in ris.items():
        cl = a["per_classe"]

        def q(k):
            v = cl.get(k)
            return "%d/%d" % tuple(v) if v else "—"
        print("| %s | %.1f%% | %s | %s | %d/%d | %s | %d |" % (
            f, 100 * a["richiamo_entita"], q("diretto"), q("indiretto"), a["negativi"][0], a["negativi"][1],
            "—" if a["copertura"] is None else "%.1f%%" % (100 * a["copertura"]), len(a["errori"])))
    print()
    for f, a in ris.items():
        cats = ", ".join("%s %d/%d" % (k, v[0], v[1]) for k, v in sorted(a["per_categoria"].items()) if v[0] < v[1])
        if cats:
            print("- %s, categorie incomplete: %s" % (f, cats))
        if a["errori"]:
            print("- %s, file non prodotti: %s" % (f, "; ".join(a["errori"][:5])))
    print()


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
    ap.add_argument("--motore")
    ap.add_argument("--insieme", default="sviluppo")
    ap.add_argument("--semi", help="es. 1-90 oppure 1,5,9: più documenti con identità diverse")
    ap.add_argument("--json")
    ap.add_argument("--residui", action="store_true", help="elenca le menzioni rimaste (dati inventati)")
    ns = ap.parse_args()
    ris = esegui(carica(ns.motore), ns.insieme, leggi_semi(ns.semi))
    stampa(ris, "Motore %s — insieme %s" % (ns.motore or "attuale", ns.insieme))
    if ns.residui:
        for f, a in ris.items():
            for r in a["residui"]:
                print("  [%s] %s" % (f, r))
    if ns.json:
        Path(ns.json).write_text(json.dumps(ris, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()

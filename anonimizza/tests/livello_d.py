#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Livello D: classificazione con un modello LOCALE vero, poi pseudonimizzazione e misura.

    ANONIMIZZA_LLM_URL=http://127.0.0.1:PORTA/v1 python3 anonimizza/tests/livello_d.py [--documenti 3]
        [--formato docx|md|pagine.md] [--insieme sviluppo] [--json FILE]

Rilettura con un modello diverso (un modello alla volta in memoria):
    ANONIMIZZA_LLM_URL=<classificatore> python3 anonimizza/tests/livello_d.py ... --cartella DIR
    ANONIMIZZA_LLM_URL=<rilettore> python3 anonimizza/tests/livello_d.py ... --cartella DIR --solo-rilettura

Un documento alla volta, nessun ritento: se il modello sbaglia formato o va in timeout, il documento conta
come «non prodotto». Corpus sintetico, dati inventati.
"""
import argparse
import json
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

QUI = Path(__file__).resolve().parent
sys.path[:0] = [str(QUI), str(QUI / "corpus")]
import genera_corpus  # noqa: E402
import valutazione as V  # noqa: E402


def esegui(url, documenti=3, formato="docx", insieme="sviluppo", modello=None, timeout=300, semi=None,
           secondo=False, cartella=None, solo_rilettura=False, etichetta="modello"):
    M = V.carica_motore()
    suff = {"docx": ".docx", "md": ".md", "pagine.md": ".pagine.md"}[formato]
    misure, righe, misure1, allarmi = [], [], [], {"segnalati": 0, "falsi": 0, "esempi_falsi": []}
    secondo = secondo or solo_rilettura
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(cartella) if cartella else Path(tmp)
        if not solo_rilettura:
            genera_corpus.genera(d / "c", insieme, semi)
        for g in sorted((d / "c").glob("*.gold.json"))[:documenti]:
            gold = json.loads(g.read_text(encoding="utf-8"))
            src = d / "c" / (g.name[:-len(".gold.json")] + suff)
            out = d / "o" / gold["id"]
            salvati = d / "primo" / gold["id"]
            if solo_rilettura:   # classificazione e primo _ANON già fatti da un altro modello
                if not (salvati / "dati.json").exists():
                    righe.append((gold["id"], "primo passaggio assente", 0))
                    continue
                dati = str(salvati / "dati.json")
                prodotto = next(iter(sorted(salvati.glob("*_ANON*"))), None)
                m = V.misura(gold, prodotto)
                t_cl, esito = 0.0, ["ESITO: (primo passaggio salvato)"]
                out.mkdir(parents=True, exist_ok=True)
            else:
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
                if cartella:
                    if salvati.exists():
                        shutil.rmtree(salvati)
                    salvati.mkdir(parents=True)
                    shutil.copy(prodotto, salvati / prodotto.name)
                    for tab in out.glob("*_TABELLA.json"):   # resta in locale, serve al filtro della rilettura
                        shutil.copy(tab, salvati / tab.name)
                    (salvati / "dati.json").write_text(
                        Path(dati).read_text(encoding="utf-8") if isinstance(dati, (str, Path))
                        else json.dumps(dati, ensure_ascii=False), encoding="utf-8")
            if secondo:   # secondo passaggio: il modello rilegge l'_ANON; i residui segnalati diventano segnaposto
                misure1.append(m)
                t0 = time.time()
                try:
                    tab = next(iter(sorted(prodotto.parent.glob("*_TABELLA.json"))), None)
                    res = M.ricontrolla(str(prodotto), url, modello=modello, timeout=timeout, stampa=False,
                                        tabella=str(tab) if tab else None)
                except M.ErroreClassifica as e:
                    res = []
                    righe.append((gold["id"], "secondo passaggio fermato: %s" % e, 0))
                if cartella:   # per combinare in seguito le segnalazioni di più rilettori
                    (salvati / ("rilettura_%s.json" % etichetta)).write_text(
                        json.dumps([t for t, _ in res], ensure_ascii=False), encoding="utf-8")
                menzioni = [x for e in gold["entita"] for x in V.menzioni_attese(e, formato)]
                for t, _tipo in res:
                    allarmi["segnalati"] += 1
                    if not any(t in x or x in t for x in menzioni):
                        allarmi["falsi"] += 1
                        if len(allarmi["esempi_falsi"]) < 40:
                            allarmi["esempi_falsi"].append(t)
                dati2 = json.loads(Path(dati).read_text(encoding="utf-8")) if isinstance(dati, (str, Path)) \
                    else json.loads(json.dumps(dati))
                dati2.setdefault("altri", [])
                dati2["altri"] += [{"testo": t, "segnaposto": "[dato riservato]"} for t, _ in res]
                for f in out.glob("*"):
                    if f.is_file():
                        f.unlink()
                _, rap_a = V.esegui_silenzioso(M.anonimizza, str(src), dati2, nome_file=src.name, uscita=str(out),
                                               riservato=True)
                esito = [r for r in rap_a.splitlines() if r.startswith("ESITO")]
                prodotto = next(iter(sorted(out.glob("*_ANON*"))), None)
                t_cl += time.time() - t0
                if not prodotto:
                    righe.append((gold["id"], "dopo il secondo passaggio: " + (esito or ["?"])[-1], t_cl))
                    continue
                m = V.misura(gold, prodotto)
            misure.append(m)
            prot = sum(e["protetta"] for e in m["entita"])
            righe.append((gold["id"], "%d/%d entità protette, %s" % (prot, len(m["entita"]), (esito or ["?"])[-1]),
                          t_cl))
    if secondo:
        return V.riassumi(misure), righe, V.riassumi(misure1), allarmi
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
    ap.add_argument("--secondo-passaggio", action="store_true",
                    help="dopo la pseudonimizzazione il modello rilegge il file e segnala i residui")
    ap.add_argument("--cartella", help="cartella persistente: conserva corpus, DATI e primo _ANON")
    ap.add_argument("--solo-rilettura", action="store_true",
                    help="con --cartella: usa il primo passaggio salvato e fa solo la rilettura con questo modello")
    ap.add_argument("--etichetta", default="modello", help="nome del rilettore nei file salvati in --cartella")
    ns = ap.parse_args()
    if ns.solo_rilettura and not ns.cartella:
        ap.error("--solo-rilettura richiede --cartella")
    url = os.environ.get("ANONIMIZZA_LLM_URL")
    if not url:
        print("Imposta ANONIMIZZA_LLM_URL (server locale compatibile OpenAI).")
        return 2
    ris = esegui(url, ns.documenti, ns.formato, ns.insieme, ns.modello, timeout=ns.timeout,
                 semi=leggi_semi(ns.semi), secondo=ns.secondo_passaggio, cartella=ns.cartella,
                 solo_rilettura=ns.solo_rilettura, etichetta=ns.etichetta)
    ns.secondo_passaggio = ns.secondo_passaggio or ns.solo_rilettura
    agg, righe = ris[0], ris[1]
    if ns.secondo_passaggio:
        p1, allarmi = ris[2], ris[3]
        print("SENZA SECONDO PASSAGGIO: %.1f%%  diretti %s  indiretti %s  negativi %d/%d" % (
            100 * p1["richiamo_entita"], p1["per_classe"].get("diretto"), p1["per_classe"].get("indiretto"),
            *p1["negativi"]))
        print("SEGNALAZIONI DEL SECONDO PASSAGGIO: %d, di cui non corrispondenti a dati attesi: %d" % (
            allarmi["segnalati"], allarmi["falsi"]))
        for x in allarmi["esempi_falsi"]:
            print("  falso allarme: " + x)
    for r in righe:
        print("%-28s %-60s %6.0f s" % r)
    cl = agg["per_classe"]
    print("RICHIAMO PER ENTITÀ: %.1f%%  diretti %s  indiretti %s  negativi %d/%d" % (
        100 * agg["richiamo_entita"], cl.get("diretto"), cl.get("indiretto"), *agg["negativi"]))
    for r in agg["residui"]:
        print("  residuo: " + r)
    if ns.json:
        Path(ns.json).write_text(json.dumps({"aggregato": agg, "documenti": righe,
                                             "senza_secondo": ris[2] if ns.secondo_passaggio else None,
                                             "allarmi": ris[3] if ns.secondo_passaggio else None},
                                            ensure_ascii=False, indent=1),
                                 encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())

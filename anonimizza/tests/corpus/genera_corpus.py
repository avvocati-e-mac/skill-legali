#!/usr/bin/env python3
"""Genera il corpus sintetico (docx, pagine.md, md, gold.json). Dati interamente inventati."""
import argparse
import json
import sys
from pathlib import Path

QUI = Path(__file__).resolve().parent
if str(QUI) not in sys.path:
    sys.path.insert(0, str(QUI))

from docx_builder import costruisci_docx  # noqa: E402
from md_builder import render_md, render_pagine  # noqa: E402

PREFISSI = {"sviluppo": "sv", "verifica": "vf", "verifica2": "v2", "verifica3": "v3", "verifica4": "v4"}


def _modelli(insieme):
    if insieme == "sviluppo":
        import modelli_sviluppo as m
        return m.MODELLI, m.SEMI_PREDEFINITI
    if insieme == "verifica":
        import modelli_verifica as m
        return m.MODELLI, m.SEMI_PREDEFINITI
    if insieme == "verifica2":   # secondo insieme di verifica, scritto da un altro agente (Codex)
        import modelli_verifica2 as m
        return m.MODELLI, m.SEMI_PREDEFINITI
    if insieme == "verifica3":   # terzo insieme di verifica (Codex), per la misura finale delle riletture
        import modelli_verifica3 as m
        return m.MODELLI, m.SEMI_PREDEFINITI
    if insieme == "verifica4":   # quarto insieme di verifica (Codex), per misurare le correzioni nate da verifica3
        import modelli_verifica4 as m
        return m.MODELLI, m.SEMI_PREDEFINITI
    raise ValueError("insieme sconosciuto: %s" % insieme)


def genera(cartella_uscita, insieme="sviluppo", semi=None):
    """Scrive i file in cartella_uscita e restituisce la lista degli id generati."""
    modelli, predef = _modelli(insieme)
    semi = list(semi) if semi else predef
    out = Path(cartella_uscita)
    out.mkdir(parents=True, exist_ok=True)
    ids = []
    for n, seme in enumerate(semi, 1):
        d = modelli[(n - 1) % len(modelli)](seme)
        d.insieme = insieme
        d.id = "%s%02d_%s" % (PREFISSI[insieme], n, d.slug)
        (out / (d.id + ".docx")).write_bytes(costruisci_docx(d))
        (out / (d.id + ".pagine.md")).write_text(render_pagine(d), encoding="utf-8", newline="\n")
        (out / (d.id + ".md")).write_text(render_md(d), encoding="utf-8", newline="\n")
        (out / (d.id + ".gold.json")).write_text(
            json.dumps(d.gold(), ensure_ascii=False, indent=2, sort_keys=False) + "\n",
            encoding="utf-8", newline="\n")
        ids.append(d.id)
    return ids


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--uscita", required=True, help="cartella di destinazione")
    ap.add_argument("--insieme", choices=["sviluppo", "verifica", "verifica2", "verifica3", "verifica4", "tutti"], default="tutti")
    ap.add_argument("--semi", help="semi separati da virgola (predefiniti: dipende dall'insieme)")
    a = ap.parse_args(argv)
    semi = [int(x) for x in a.semi.split(",")] if a.semi else None
    for ins in (["sviluppo", "verifica"] if a.insieme == "tutti" else [a.insieme]):
        sotto = Path(a.uscita) / ins if a.insieme == "tutti" else Path(a.uscita)
        ids = genera(sotto, ins, semi)
        print("%s: %d documenti in %s" % (ins, len(ids), sotto))
    return 0


if __name__ == "__main__":
    sys.exit(main())

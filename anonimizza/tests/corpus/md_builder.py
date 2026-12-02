"""Rese markdown: `.pagine.md` (formato di export_page_references.py) e `.md` semplice."""
from modello_doc import testo_pezzi

LARGHEZZA = 72
ETICHETTE = {"h": "section_header", "p": "text", "li": "list_item", "t": "table",
             "img": "picture", "nota": "footnote"}


def a_capo(testo, larghezza=LARGHEZZA):
    """A capo avido sugli spazi; i token con \\n interno (sillabazione) restano interi."""
    righe, corr = [], ""
    for tok in testo.split(" "):
        if corr and len(corr.split("\n")[-1]) + 1 + len(tok) > larghezza:
            righe.append(corr)
            corr = tok
        else:
            corr = tok if not corr else corr + " " + tok
    righe.append(corr)
    return "\n".join(righe)


def _pagine(doc):
    pagine, corr = [], []
    for b in doc.blocchi:
        if b[0] == "salto":
            pagine.append(corr)
            corr = []
        else:
            corr.append(b)
    pagine.append(corr)
    pagine = [p for p in pagine if p]
    if len(pagine) < 2:  # almeno 2 pagine: divisione uniforme
        blocchi = [b for p in pagine for b in p]
        n = max(1, len(blocchi) // 3)
        pagine = [blocchi[i:i + n] for i in range(0, len(blocchi), n)]
        while len(pagine) > 4:
            pagine[-2].extend(pagine.pop())
    if doc.note:
        pagine[-1].extend(("nota", 0, "%d %s" % (i, t)) for i, t in enumerate(doc.note, 1))
    return pagine


def _testo_tabella(dati):
    righe = ["[Tabella: celle e coordinate nel JSON originale]"]
    for r, riga in enumerate(dati):
        for c, cella in enumerate(riga):
            righe.append("- Cella riga/colonna a base 0 [%d,%d] → [%d,%d), fine esclusa: %s"
                         % (r, c, r + 1, c + 1, testo_pezzi(cella, md=True)))
    return "\n".join(righe)


def render_pagine(doc):
    righe = ["# Documento con riferimenti alle pagine", "",
             "> Pagine indicate dai metadati Docling; non verificate sul PDF originale. "
             "La numerazione stampata non è stata accertata. Questa vista non riproduce il layout.", ""]
    idx = {"texts": 0, "tables": 0, "pictures": 0}
    n = 0
    for pag, blocchi in enumerate(_pagine(doc), 1):
        righe.extend(["## Pagina PDF %d — indicazione Docling" % pag, ""])
        for kind, _liv, dati in blocchi:
            n += 1
            if kind == "t":
                ref, testo = "#/tables/%d" % idx["tables"], _testo_tabella(dati)
                idx["tables"] += 1
            elif kind == "img":
                ref, testo = "#/pictures/%d" % idx["pictures"], \
                    "[Immagine: contenuto e riferimenti nel JSON originale]"
                idx["pictures"] += 1
            else:
                ref = "#/texts/%d" % idx["texts"]
                idx["texts"] += 1
                if kind == "nota":
                    testo = a_capo(dati)
                else:
                    testo = a_capo(testo_pezzi(dati, md=True))
            righe.extend(["<!-- docling-block-%d | %s -->" % (n, ref),
                          "**Blocco %d — %s**" % (n, ETICHETTE[kind]), "", testo, ""])
    return "\n".join(righe) + "\n"


def render_md(doc):
    """Markdown normale in stile Docling (titoli '#', tabelle a barre, grassetto)."""
    out = []
    for kind, liv, dati in doc.blocchi:
        if kind == "h":
            out.append("%s %s" % ("#" * (liv + 1), testo_pezzi(dati, md=True)))
        elif kind == "p":
            out.append(testo_pezzi(dati, md=True, grassetto=True))
        elif kind == "li":
            out.append("- " + testo_pezzi(dati, md=True, grassetto=True))
        elif kind == "img":
            out.append("<!-- image -->")
        elif kind == "t":
            rr = [["%s" % testo_pezzi(c, md=True, grassetto=True).replace("|", "/") for c in r]
                  for r in dati]
            tab = ["| " + " | ".join(rr[0]) + " |", "|" + "---|" * len(rr[0])]
            tab += ["| " + " | ".join(r) + " |" for r in rr[1:]]
            out.append("\n".join(tab))
    for i, t in enumerate(doc.note, 1):
        out.append("[^%d]: %s" % (i, t))
    return "\n\n".join(out) + "\n"

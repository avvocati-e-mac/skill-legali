# -*- coding: utf-8 -*-
"""Misuratore della skill anonimizza sul corpus sintetico.

Confronta i file prodotti dal motore con le risposte attese (<id>.gold.json):
- richiamo per ENTITÀ (un'entità è protetta solo se nessuna sua menzione resta),
  separato per categoria e per classe (diretto / indiretto);
- residui cercati in tutto il pacchetto (.docx: ogni parte XML e ogni attributo;
  .md: il testo), anche in forma normalizzata (maiuscole, accenti, caratteri
  invisibili, lettere sosia);
- conservazione dei controlli negativi (sostituzioni eccessive);
- copertura delle proposte dell'analisi (livello C).

Solo libreria standard. Nessun dato reale: il corpus è inventato.
"""
import contextlib
import importlib.util
import io
import json
import re
import unicodedata
import zipfile
from pathlib import Path

QUI = Path(__file__).resolve().parent
SKILL = QUI.parent / "anonimizza"

# lettere cirilliche e greche che sembrano latine
SOSIA = str.maketrans({
    "а": "a", "е": "e", "о": "o", "р": "p", "с": "c", "у": "y", "х": "x", "і": "i",
    "А": "A", "В": "B", "Е": "E", "К": "K", "М": "M", "Н": "H", "О": "O", "Р": "P",
    "С": "C", "Т": "T", "Х": "X", "ο": "o", "Ο": "O", "α": "a", "ν": "v",
})
INVISIBILI = re.compile("[­​-‏⁠-⁤﻿]")


def carica_motore():
    """Carica il motore dalla posizione attuale (scripts/ oppure radice della skill)."""
    for p in (SKILL / "scripts" / "anonimizza_motore.py", SKILL / "anonimizza_motore.py"):
        if p.exists():
            spec = importlib.util.spec_from_file_location("anonimizza_motore", p)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            return mod
    raise FileNotFoundError("motore non trovato")


def normalizza(s, maiuscole=False):
    """Forma confrontabile: senza caratteri invisibili, sosia, accenti e sillabe a capo.
    Con maiuscole=True conserva le maiuscole (così «il gallo» non conta come residuo di «Gallo»)."""
    s = INVISIBILI.sub("", s)
    s = unicodedata.normalize("NFKC", s).translate(SOSIA)
    s = "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")
    s = s.replace("’", "'").replace(" ", " ")
    s = re.sub(r"-\s*\n\s*", "", s)          # «Ros-\nsi» → «Rossi»
    s = re.sub(r"\s+", " ", s)
    return s if maiuscole else s.casefold()


def testo_uscita(percorso):
    """Tutto il testo leggibile di un file prodotto, comprese le parti nascoste del .docx."""
    percorso = Path(percorso)
    if percorso.suffix.lower() != ".docx":
        return percorso.read_text(encoding="utf-8")
    pezzi = []
    with zipfile.ZipFile(percorso) as z:
        for n in z.namelist():
            if not (n.endswith(".xml") or n.endswith(".rels")):
                continue
            x = z.read(n).decode("utf-8", "replace")
            pezzi.append(" ".join(re.findall(r">([^<>]+)<", x)))
            pezzi.append(" ".join(re.findall(r'="([^"]*)"', x)))
            # testo dei paragrafi ricomposto: i frammenti dei run si uniscono
            for par in re.findall(r"<w:p\b.*?</w:p>", x, flags=re.S):
                pezzi.append("".join(re.findall(r"<w:t(?:\s[^>]*)?>([^<]*)</w:t>", par)))
    import html
    return html.unescape("\n".join(pezzi))


def _presente(menzione, testo_norm):
    """Cerca la menzione come scritta, in MAIUSCOLO e con le Iniziali Maiuscole (non in minuscolo:
    una parola comune omografa non è un residuo)."""
    m = normalizza(menzione, maiuscole=True).strip()
    if not m:
        return False
    forme = {m, m.upper(), " ".join(w[:1].upper() + w[1:] for w in m.split())}
    return any(re.search(r"(?<!\w)" + re.escape(f) + r"(?!\w)", testo_norm) for f in forme)


def menzioni_attese(ent, formato):
    out = list(ent.get("menzioni", []))
    if formato == "md":
        out += ent.get("menzioni_md", [])
    return out


def misura(gold, percorso_uscita):
    """Restituisce un dizionario di metriche per un documento."""
    formato = "docx" if str(percorso_uscita).lower().endswith(".docx") else "md"
    grezzo = testo_uscita(percorso_uscita)
    norm = normalizza(grezzo, maiuscole=True)
    # le menzioni dentro un controllo negativo («Tribunale di Brescia») non sono residui
    norm_ent = norm
    for n in gold.get("negativi", []):
        norm_ent = norm_ent.replace(normalizza(n, maiuscole=True), " ")
    entita = []
    for e in gold["entita"]:
        if formato == "md" and e.get("solo_revisione_cancellata"):
            continue
        rimaste = [m for m in menzioni_attese(e, formato) if _presente(m, norm_ent)]
        entita.append({"id": e["id"], "categoria": e["categoria"], "classe": e.get("classe", "diretto"),
                       "protetta": not rimaste, "rimaste": rimaste})
    negativi = [{"testo": n, "conservato": n in grezzo or _presente(n, norm)} for n in gold.get("negativi", [])]
    return {"id": gold["id"], "formato": formato, "entita": entita, "negativi": negativi}


def riassumi(misure):
    """Aggrega più documenti: richiamo per entità per categoria/classe e conservazione dei negativi."""
    agg = {"per_categoria": {}, "per_classe": {}, "negativi": [0, 0], "residui": []}
    for m in misure:
        for e in m["entita"]:
            for chiave, val in (("per_categoria", e["categoria"]), ("per_classe", e["classe"])):
                c = agg[chiave].setdefault(val, [0, 0])
                c[0] += 1 if e["protetta"] else 0
                c[1] += 1
            if not e["protetta"]:
                agg["residui"].append("%s/%s %s: %s" % (m["id"], m["formato"], e["id"], "; ".join(e["rimaste"])))
        for n in m["negativi"]:
            agg["negativi"][0] += 1 if n["conservato"] else 0
            agg["negativi"][1] += 1
    tot = [sum(v[0] for v in agg["per_classe"].values()), sum(v[1] for v in agg["per_classe"].values())]
    agg["richiamo_entita"] = tot[0] / tot[1] if tot[1] else 1.0
    agg["conservazione_negativi"] = agg["negativi"][0] / agg["negativi"][1] if agg["negativi"][1] else 1.0
    return agg


# ───────────── esecuzione del motore con classificazione perfetta (livello B) ─────────────

def esegui_silenzioso(funzione, *args, **kw):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        ris = funzione(*args, **kw)
    return ris, buf.getvalue()


def anonimizza_oracolo(motore, gold, percorso, uscita):
    """Esegue il motore con i DATI attesi. Le parole che il motore chiede di classificare e che
    non sono entità attese vanno in «ignora», come farebbe un classificatore perfetto."""
    dati = json.loads(json.dumps(gold["dati_oracolo"]))
    dati.setdefault("ignora", [])
    uscite = []
    for _ in range(4):
        _, out = esegui_silenzioso(motore.anonimizza, str(percorso), dati, nome_file=Path(percorso).name,
                                   uscita=str(uscita))
        uscite.append(out)
        m = re.search(r"^NON CLASSIFICATE: (.+)$", out, flags=re.M)
        if not m:
            break
        dati["ignora"] += [w.strip() for w in m.group(1).split(",") if w.strip()]
    prodotto = None
    m = re.search(r"^FILE: (.+)$", uscite[-1], flags=re.M)
    if m:
        prodotto = Path(uscita) / m.group(1).strip()
    return prodotto, uscite[-1], dati

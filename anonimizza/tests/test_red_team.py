# -*- coding: utf-8 -*-
"""Regressione sui casi del red team alla cieca (tests/red_team/casi.py).
I casi chiusi devono passare; quelli `aperto=True` sono difetti noti: girano e, se iniziano a passare,
il test lo segnala perché vanno promossi a chiusi."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

QUI = Path(__file__).resolve().parent
sys.path[:0] = [str(QUI), str(QUI / "red_team")]
from casi import CASI, RIPRISTINO  # noqa: E402
from valutazione import carica_motore, esegui_silenzioso  # noqa: E402
import re  # noqa: E402

M = carica_motore()


def esegui_caso(c, cartella):
    """Anonimizza come un classificatore perfetto: le parole che il motore chiede e che non sono nei DATI
    finiscono in «ignora». Restituisce (testo prodotto o None, rapporto)."""
    src = Path(cartella) / (c["nome"] + ".md")
    src.write_text(c["testo"], encoding="utf-8")
    dati = json.loads(json.dumps(c["dati"]))
    for _ in range(4):
        _, out = esegui_silenzioso(M.anonimizza, str(src), dati, uscita=str(cartella))
        m = re.search(r"^NON CLASSIFICATE: (.+)$", out, flags=re.M)
        if not m:
            break
        dati["ignora"] += [w.strip() for w in m.group(1).split(",") if w.strip()]
    prodotto = Path(cartella) / (M.nome_uscita(src) + "_ANON.md")
    return (prodotto.read_text(encoding="utf-8") if prodotto.exists() else None), out


def difetti(c, testo, rapporto):
    if testo is None:
        return ["nessun file prodotto: " + (rapporto.strip().splitlines() or ["?"])[-1]]
    # confronto a confine di parola: «Rossi» non è un residuo dentro «Rossini»
    out = ["resta «%s»" % v for v in c.get("vietati", [])
           if re.search(r"(?<!\w)" + re.escape(v) + r"(?!\w)", testo)]
    out += ["perso «%s»" % k for k in c.get("conservare", []) if k not in testo]
    return out


class RedTeam(unittest.TestCase):
    def test_casi(self):
        promossi = []
        for c in CASI:
            with self.subTest(caso=c["nome"]), tempfile.TemporaryDirectory() as d:
                testo, rapporto = esegui_caso(c, d)
                err = difetti(c, testo, rapporto)
                if c.get("aperto"):
                    if not err:
                        promossi.append(c["nome"])
                    continue
                self.assertFalse(err, "%s: %s" % (c["nome"], "; ".join(err)))
        self.assertFalse(promossi, "casi ora superati: togli aperto=True a " + ", ".join(promossi))

    def test_ripristino(self):
        promossi = []
        for c in RIPRISTINO:
            with self.subTest(caso=c["nome"]), tempfile.TemporaryDirectory() as d:
                d = Path(d)
                (d / "atto.md").write_text(c["atto"], encoding="utf-8")
                esegui_silenzioso(M.anonimizza, str(d / "atto.md"), c["dati"], uscita=str(d))
                (d / "risposta.md").write_text(c["risposta"], encoding="utf-8")
                _, out = esegui_silenzioso(M.ripristina, str(d / "risposta.md"), str(d / (M.nome_uscita(d / "atto.md") + "_TABELLA.json")),
                                           uscita=str(d))
                t = (d / "risposta_RIPRISTINATO.md").read_text(encoding="utf-8")
                err = ["resta «%s»" % v for v in c["vietati"] if v in t]
                err += ["manca «%s»" % a for a in c["attesi"] if a not in t]
                err += ["rapporto senza «%s»" % r for r in c.get("rapporto", []) if r not in out]
                if c.get("aperto"):
                    if not err:
                        promossi.append(c["nome"])
                    continue
                self.assertFalse(err, "; ".join(err))
        self.assertFalse(promossi, "casi ora superati: togli aperto=True a " + ", ".join(promossi))


def riepilogo():
    """python3 anonimizza/tests/test_red_team.py --riepilogo: elenca lo stato di ogni caso."""
    for c in CASI:
        with tempfile.TemporaryDirectory() as d:
            err = difetti(c, *esegui_caso(c, d))
        print("%-36s %-7s %s" % (c["nome"], "aperto" if c.get("aperto") else "chiuso", "OK" if not err else
                                 "; ".join(err)[:150]))


if __name__ == "__main__":
    if "--riepilogo" in sys.argv:
        riepilogo()
    else:
        unittest.main()

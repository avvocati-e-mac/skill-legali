# -*- coding: utf-8 -*-
"""Catena Docling → anonimizza → risposta → ripristino: i segni di pagina restano identici
e il ripristino rimette i nomi. Corpus sintetico, dati inventati."""
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

QUI = Path(__file__).resolve().parent
sys.path[:0] = [str(QUI), str(QUI / "corpus")]
import genera_corpus  # noqa: E402
from valutazione import anonimizza_oracolo, carica_motore, esegui_silenzioso  # noqa: E402

M = carica_motore()
SEGNI = re.compile(r"^## Pagina PDF .*$|<!-- docling-block-\d+ \| [^>]*-->|^\*\*Blocco \d+ — [^*]+\*\*", re.M)


class CatenaDocling(unittest.TestCase):
    def test_pagine_conservate_e_ripristino(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            genera_corpus.genera(d / "c", "sviluppo")
            for g in sorted((d / "c").glob("*.gold.json")):
                gold = json.loads(g.read_text(encoding="utf-8"))
                src = d / "c" / (g.name[:-len(".gold.json")] + ".pagine.md")
                out = d / "o" / gold["id"]
                prodotto, rapporto, _ = anonimizza_oracolo(M, gold, src, out)
                self.assertTrue(prodotto and prodotto.exists(), rapporto)
                prima = SEGNI.findall(src.read_text(encoding="utf-8"))
                dopo = SEGNI.findall(prodotto.read_text(encoding="utf-8"))
                self.assertTrue(prima)
                self.assertEqual(prima, dopo, gold["id"])
                # la «risposta» in cloud cita la pagina e usa gli pseudonimi; il ripristino li riporta
                tab = next(out.glob("*_TABELLA.json"))
                t = json.loads(tab.read_text(encoding="utf-8"))
                if not t["persone"]:
                    continue
                p = t["persone"][0]
                risposta = out / "risposta.md"
                risposta.write_text("A p. 1 %s dichiara quanto segue.\n" % p["fittizio"], encoding="utf-8")
                esegui_silenzioso(M.ripristina, str(risposta), str(tab), uscita=str(out))
                rip = (out / "risposta_RIPRISTINATO.md").read_text(encoding="utf-8")
                self.assertIn(p["originale"], rip)
                self.assertIn("A p. 1", rip)


if __name__ == "__main__":
    unittest.main()

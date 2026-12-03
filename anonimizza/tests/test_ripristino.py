# -*- coding: utf-8 -*-
"""Ripristino dei nomi nella risposta e riuso della TABELLA per più file della stessa pratica.
Dati inventati."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from valutazione import carica_motore, esegui_silenzioso  # noqa: E402

M = carica_motore()

DATI = {"persone": [{"nome": "Ottavio", "cognome": "Brambilla", "genere": "M", "ruolo": "attore"},
                    {"nome": "Clelia", "cognome": "Rinaldoni", "genere": "F", "ruolo": "convenuta"}],
        "societa": [{"nome": "Edilnord Costruzioni"}], "altri": [], "ignora": []}
ATTO1 = ("Il sig. Ottavio Brambilla, residente in Castelfranco Emilia, cita la sig.ra Clelia Rinaldoni "
         "e la Edilnord Costruzioni S.r.l.\n")


class Ripristino(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.d = Path(self.dir.name)
        (self.d / "atto1.md").write_text(ATTO1, encoding="utf-8")
        _, out = esegui_silenzioso(M.anonimizza, str(self.d / "atto1.md"), DATI, uscita=str(self.d))
        self.assertIn("TUTTI I CONTROLLI SUPERATI", out, out)
        self.tab = self.d / (M.nome_uscita(self.d / "atto1.md") + "_TABELLA.json")

    def tearDown(self):
        self.dir.cleanup()

    def _ripristina(self, risposta, **kw):
        p = self.d / "risposta.md"
        p.write_text(risposta, encoding="utf-8")
        _, out = esegui_silenzioso(M.ripristina, str(p), str(self.tab), uscita=str(self.d), **kw)
        return out, (self.d / "risposta_RIPRISTINATO.md").read_text(encoding="utf-8")

    def test_pseudonimi_ritoccati_dal_modello(self):
        out, t = self._ripristina("Il Tizio, residente in comune 1, e la CAIA contro Alfa. "
                                  "Il Tizio vive in [Comune 1].")
        self.assertIn("Il Brambilla", t)
        self.assertIn("residente in Castelfranco Emilia", t)
        self.assertIn("RINALDONI", t.upper())
        self.assertIn("Edilnord Costruzioni", t)
        self.assertNotIn("comune 1", t.lower())

    def test_segnala_pseudonimi_estranei_e_uso_generico(self):
        out, t = self._ripristina("Ad esempio, se Tizio vende a Sempronio, il contratto è valido. "
                                  "Vedi anche [comune 7].")
        self.assertIn("Sempronio", out)          # mai assegnato: resta e viene segnalato
        self.assertIn("[comune 7]", out)
        self.assertIn("ATTENZIONE", out)
        self.assertIn("Sempronio", t)

    def test_riservato_non_stampa_nomi(self):
        out, _ = self._ripristina("Tizio e Caia.", riservato=True)
        for vietato in ("Brambilla", "Rinaldoni", "Ottavio", "Clelia"):
            self.assertNotIn(vietato, out)

    def test_evidenzia_in_markdown(self):
        _, t = self._ripristina("Tizio ha ragione.", evidenzia=True)
        self.assertIn("**Ottavio Brambilla**", t)

    def test_tabella_della_pratica_mantiene_gli_pseudonimi(self):
        tab1 = json.loads(self.tab.read_text(encoding="utf-8"))
        f1 = {p["originale"]: p["fittizio"] for p in tab1["persone"]}
        seg1 = {x["originale"]: x["segnaposto"] for x in tab1["segnaposto"]}
        (self.d / "atto2.md").write_text("Clelia Rinaldoni scrive a Ottavio Brambilla e al nuovo teste "
                                         "Gualtiero Pasinetti, residente in Castelfranco Emilia.\n", encoding="utf-8")
        dati2 = {"persone": [{"nome": "Clelia", "cognome": "Rinaldoni", "genere": "F"},
                             {"nome": "Ottavio", "cognome": "Brambilla", "genere": "M"},
                             {"nome": "Gualtiero", "cognome": "Pasinetti", "genere": "M"}],
                 "societa": [], "altri": [], "ignora": []}
        _, out = esegui_silenzioso(M.anonimizza, str(self.d / "atto2.md"), dati2, uscita=str(self.d),
                                   tabella=str(self.tab))
        self.assertIn("TUTTI I CONTROLLI SUPERATI", out, out)
        tab2 = json.loads((self.d / (M.nome_uscita(self.d / "atto2.md") + "_TABELLA.json")).read_text(encoding="utf-8"))
        f2 = {p["originale"]: p["fittizio"] for p in tab2["persone"]}
        self.assertEqual(f1["Ottavio Brambilla"], f2["Ottavio Brambilla"])
        self.assertEqual(f1["Clelia Rinaldoni"], f2["Clelia Rinaldoni"])
        self.assertNotIn(f2["Gualtiero Pasinetti"], set(f1.values()))
        seg2 = {x["originale"]: x["segnaposto"] for x in tab2["segnaposto"]}
        self.assertEqual(seg1["Castelfranco Emilia"], seg2["Castelfranco Emilia"])
        self.assertIn("atto1.md", tab2["file_della_pratica"])

    def test_stile_codici(self):
        (self.d / "atto3.md").write_text(ATTO1, encoding="utf-8")
        _, out = esegui_silenzioso(M.anonimizza, str(self.d / "atto3.md"), DATI, uscita=str(self.d), stile="codici")
        anon = (self.d / (M.nome_uscita(self.d / "atto3.md") + "_ANON.md")).read_text(encoding="utf-8")
        self.assertIn("Persona A", anon)
        self.assertNotIn("Tizio", anon)

    def test_esporta_dizionario_anonimator(self):
        _, out = esegui_silenzioso(M.esporta_anonimator, str(self.tab))
        d = json.loads(Path(str(self.tab).replace("_TABELLA.json", "_ANONIMATOR.json")).read_text(encoding="utf-8"))
        self.assertEqual(d["version"], 1)
        tipi = {(e["originalText"], e["type"]) for e in d["entries"]}
        self.assertIn(("Ottavio Brambilla", "PERSONA"), tipi)
        self.assertIn(("Edilnord Costruzioni", "ORGANIZZAZIONE"), tipi)
        self.assertIn(("Castelfranco Emilia", "LUOGO"), tipi)
        if os.name != "nt":
            self.assertEqual(Path(str(self.tab).replace("_TABELLA.json", "_ANONIMATOR.json")).stat().st_mode & 0o777, 0o600)


if __name__ == "__main__":
    unittest.main()

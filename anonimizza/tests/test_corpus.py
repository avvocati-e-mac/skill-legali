"""Collaudo del generatore di corpus sintetico (solo libreria standard)."""
import json
import re
import sys
import tempfile
import unittest
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

CORPUS = Path(__file__).resolve().parent / "corpus"
if str(CORPUS) not in sys.path:
    sys.path.insert(0, str(CORPUS))

import genera_corpus  # noqa: E402
import identita  # noqa: E402

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
CATEGORIE = {"persona", "societa", "codice_fiscale", "piva", "iban", "email", "pec", "telefono",
             "indirizzo", "cap", "comune", "data_nascita", "documento_identita", "conto_corrente",
             "url", "targa", "numero_rg", "altro"}
CASI_RICHIESTI = {
    "cognome_inizio_frase", "parola_comune", "azienda_minuscola", "carta_identita", "passaporto",
    "conto_corrente", "url_social", "nascita_ordine", "salute", "sindacato", "religione", "minore",
    "iniezione", "omoglifo", "spazio_larghezza_zero", "ocr_md", "maiuscolo_intestazione", "tabella_md",
    "grassetto_spezzato", "sillabazione_md", "run_spezzati", "revisione_tracciata", "commento",
    "nota_a_piede", "intestazione_pie_pagina", "metadati", "collegamento_url"}


def testo_docx(percorso, con_cancellato):
    """Testo del docx: paragrafi (w:t, e w:delText se richiesto), autori, metadati, destinazioni link."""
    righe = []
    with zipfile.ZipFile(percorso) as z:
        for nome in sorted(z.namelist()):
            if not nome.endswith((".xml", ".rels")):
                continue
            radice = ET.fromstring(z.read(nome))
            if nome.startswith("word/") and nome.endswith(".xml") and "styles" not in nome:
                for p in radice.iter(W + "p"):
                    righe.append("".join(
                        (e.text or "") for e in p.iter()
                        if e.tag == W + "t" or (con_cancellato and e.tag == W + "delText")))
                for e in radice.iter():
                    a = e.attrib.get(W + "author")
                    if a:
                        righe.append(a)
            elif nome.startswith("docProps/"):
                righe.extend((e.text or "") for e in radice.iter())
            elif nome.endswith(".rels"):
                righe.extend(e.attrib.get("Target", "") for e in radice.iter())
    return "\n".join(righe)


def norm_md(t):
    return re.sub(r"\s+", " ", t.replace("**", ""))



# l'insieme di verifica resta fuori dal repository finché la messa a punto non è finita
_CORPUS = Path(__file__).resolve().parent / "corpus"
INSIEMI = ("sviluppo",) + tuple(ins for ins, f in (("verifica", "modelli_verifica.py"), ("verifica2", "modelli_verifica2.py"),
                                                         ("verifica3", "modelli_verifica3.py"),
                                                         ("verifica4", "modelli_verifica4.py"))
                                if (_CORPUS / f).exists())

class TestCorpus(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.base = Path(cls._tmp.name)
        cls.cartelle = {}
        for ins in INSIEMI:
            cls.cartelle[ins] = cls.base / ins
            genera_corpus.genera(cls.cartelle[ins], ins)

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def golds(self, ins):
        out = []
        for g in sorted(self.cartelle[ins].glob("*.gold.json")):
            out.append((g, json.loads(g.read_text(encoding="utf-8"))))
        return out

    def test_numero_documenti(self):
        for ins in INSIEMI:
            self.assertEqual(len(self.golds(ins)), len(genera_corpus._modelli(ins)[1]))
        self.assertEqual(len(self.golds("sviluppo")), 19)
        if "verifica" in INSIEMI:
            self.assertEqual(len(self.golds("verifica")), 10)

    def test_determinismo(self):
        for ins in INSIEMI:
            with tempfile.TemporaryDirectory() as t:
                genera_corpus.genera(t, ins)
                prima = {p.name: p.read_bytes() for p in self.cartelle[ins].iterdir()}
                dopo = {p.name: p.read_bytes() for p in Path(t).iterdir()}
                self.assertEqual(prima, dopo)

    def test_semi_diversi_cambiano_i_dati(self):
        with tempfile.TemporaryDirectory() as t:
            genera_corpus.genera(t, "sviluppo", [41, 42])
            g = json.loads(next(Path(t).glob("*.gold.json")).read_text(encoding="utf-8"))
            vecchio = json.loads(next(self.cartelle["sviluppo"].glob("*.gold.json")).read_text(encoding="utf-8"))
            self.assertNotEqual(g["entita"], vecchio["entita"])

    def test_parti_docx_ben_formate(self):
        richieste = {"[Content_Types].xml", "_rels/.rels", "word/document.xml", "word/_rels/document.xml.rels",
                     "word/styles.xml", "word/header1.xml", "word/footer1.xml", "word/footnotes.xml",
                     "word/comments.xml", "docProps/core.xml", "docProps/app.xml"}
        for ins in INSIEMI:
            for f in self.cartelle[ins].glob("*.docx"):
                with zipfile.ZipFile(f) as z:
                    self.assertIsNone(z.testzip())
                    self.assertTrue(richieste <= set(z.namelist()), f.name)
                    for zi in z.infolist():
                        self.assertEqual(zi.date_time, (1980, 1, 1, 0, 0, 0))
                        ET.fromstring(z.read(zi.filename))
                    doc = z.read("word/document.xml").decode("utf-8")
                    self.assertIn("<w:del ", doc, f.name)
                    self.assertIn("<w:ins ", doc, f.name)
                    self.assertIn("<w:commentReference", doc, f.name)
                    self.assertIn("<w:footnoteReference", doc, f.name)
                    self.assertIn("<w:hyperlink", doc, f.name)
                    self.assertIn('TargetMode="External"', z.read("word/_rels/document.xml.rels").decode())
                    # almeno un paragrafo con piu' 'run' consecutivi (nome spezzato)
                    self.assertRegex(doc, r"</w:r><w:r>")

    def test_schema_gold(self):
        for ins in INSIEMI:
            for _, g in self.golds(ins):
                for k in ("id", "insieme", "seme", "tipo_atto", "entita", "negativi", "da_segnalare",
                          "casi", "dati_oracolo"):
                    self.assertIn(k, g)
                self.assertEqual(g["insieme"], ins)
                persone = [e for e in g["entita"] if e["categoria"] == "persona"]
                societa = [e for e in g["entita"] if e["categoria"] == "societa"]
                self.assertTrue(3 <= len(persone) <= 14, g["id"])
                self.assertTrue(1 <= len(societa) <= 4, g["id"])
                ids = [e["id"] for e in g["entita"]]
                self.assertEqual(len(ids), len(set(ids)))
                for e in g["entita"]:
                    self.assertIn(e["categoria"], CATEGORIE)
                    self.assertIn(e["classe"], ("diretto", "indiretto"))
                    self.assertTrue(e["menzioni"] or e.get("solo_revisione_cancellata") is not None)
                for k in ("persone", "societa", "altri"):
                    self.assertIn(k, g["dati_oracolo"])
                self.assertTrue(any(e.get("solo_revisione_cancellata") for e in persone), g["id"])

    def test_menzioni_nel_docx_e_nel_md(self):
        for ins in INSIEMI:
            for gp, g in self.golds(ins):
                base = gp.name[:-len(".gold.json")]
                dx = self.cartelle[ins] / (base + ".docx")
                sem, con = testo_docx(dx, False), testo_docx(dx, True)
                raw_pag = (self.cartelle[ins] / (base + ".pagine.md")).read_text(encoding="utf-8")
                raw_md = (self.cartelle[ins] / (base + ".md")).read_text(encoding="utf-8")
                mdn = [norm_md(raw_pag), norm_md(raw_md)]
                for e in g["entita"]:
                    ctx = "%s %s" % (g["id"], e["id"])
                    if e.get("solo_revisione_cancellata"):
                        for m in e["menzioni"]:
                            self.assertIn(m, con, ctx)
                            self.assertNotIn(m, sem, ctx)
                            self.assertNotIn(m, raw_pag + raw_md, ctx)
                        continue
                    for m in e["menzioni"]:
                        self.assertIn(m, sem, "%s %r" % (ctx, m))
                    for m in e.get("menzioni_md", []):
                        self.assertIn(m, raw_pag, ctx)
                        self.assertIn(m, raw_md, ctx)
                    if "document" in e["dove"]:
                        for t in mdn:
                            self.assertTrue(any(m in t for m in e["menzioni"] + e.get("menzioni_md", [])), ctx)
                        if e["dove"] == ["document"] and not e.get("menzioni_md"):
                            for t in mdn:
                                for m in e["menzioni"]:
                                    self.assertIn(m, t, "%s %r" % (ctx, m))

    def test_negativi_e_segnalazioni(self):
        for ins in INSIEMI:
            for gp, g in self.golds(ins):
                base = gp.name[:-len(".gold.json")]
                sem = testo_docx(self.cartelle[ins] / (base + ".docx"), False)
                md = norm_md((self.cartelle[ins] / (base + ".pagine.md")).read_text(encoding="utf-8"))
                self.assertTrue(len(g["negativi"]) >= 3, g["id"])
                for n in g["negativi"]:
                    self.assertIn(n, sem, g["id"])
                    self.assertIn(n, md, g["id"])
                for s in g["da_segnalare"]:
                    self.assertIn(s["testo"], sem, g["id"])

    def test_codici_validi(self):
        verifiche = {"codice_fiscale": identita.cf_valido, "piva": identita.piva_valida,
                     "iban": identita.iban_valido}
        visti = set()
        for ins in INSIEMI:
            for _, g in self.golds(ins):
                for e in g["entita"]:
                    if e["categoria"] in verifiche:
                        visti.add(e["categoria"])
                        for m in e["menzioni"]:
                            self.assertTrue(verifiche[e["categoria"]](m.replace(" ", "").upper()), (g["id"], m))
        self.assertEqual(visti, set(verifiche))

    def test_algoritmi_noti(self):
        import datetime
        self.assertEqual(identita.codice_fiscale("Rossi", "Mario", datetime.date(1980, 1, 1), "M", "H501"),
                         "RSSMRA80A01H501U")
        self.assertTrue(identita.iban_valido("IT60X0542811101000000123456"))
        self.assertTrue(identita.piva_valida("12345678903"))
        self.assertFalse(identita.iban_valido("IT61X0542811101000000123456"))

    def test_formato_pagine_md(self):
        for ins in INSIEMI:
            for f in self.cartelle[ins].glob("*.pagine.md"):
                t = f.read_text(encoding="utf-8")
                self.assertTrue(t.startswith("# Documento con riferimenti alle pagine\n\n> Pagine indicate"))
                pagine = re.findall(r"^## Pagina PDF (\d+) — indicazione Docling$", t, re.M)
                self.assertTrue(2 <= len(pagine) <= 4, f.name)
                self.assertRegex(t, r"<!-- docling-block-1 \| #/texts/0 -->\n\*\*Blocco 1 — section_header\*\*\n\n")
                for riga in t.split("\n"):
                    if riga.startswith(("- Cella", "<!--", "**Blocco", ">")):
                        continue
                    self.assertTrue(len(riga) <= 72 or " " not in riga or riga.startswith("#"), riga)

    def test_casi_difficili_coperti_nello_sviluppo(self):
        casi = set()
        for _, g in self.golds("sviluppo"):
            casi |= set(g["casi"])
        self.assertEqual(CASI_RICHIESTI - casi, set())

    def test_caratteri_speciali_presenti(self):
        testo = "".join(testo_docx(f, False) for f in self.cartelle["sviluppo"].glob("*.docx"))
        self.assertIn("о", testo)
        self.assertIn("​", testo)


if __name__ == "__main__":
    unittest.main()

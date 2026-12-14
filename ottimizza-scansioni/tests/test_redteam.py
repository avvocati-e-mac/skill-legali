"""Correzioni ai rilievi del red team di Astra (REDTEAM-astra.md, punti 7, 8, 12 e 13)."""
from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

QUI = Path(__file__).resolve().parent
sys.path.insert(0, str(QUI.parent / "ottimizza-scansioni" / "scripts"))

try:
    import numpy as np
    from PIL import Image
    import ottimizza
    MANCA = None
except ImportError as e:  # pragma: no cover
    MANCA = str(e)

NOME_SENSIBILE = "Rossi-Mario-separazione"


def _pagina(cartella: Path, nome=NOME_SENSIBILE) -> Path:
    img = np.full((1400, 1000, 3), 245, np.uint8)
    img[200:210, 100:900] = 20
    p = cartella / f"{nome}.png"
    Image.fromarray(img).save(p, dpi=(150, 150))
    return p


def _esegui(args):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        codice = ottimizza.main(args)
    return codice, out.getvalue(), err.getvalue()


@unittest.skipIf(MANCA, f"dipendenze mancanti: {MANCA}")
class TestRedTeam(unittest.TestCase):

    def test_trasparenza_composta_su_bianco(self):
        rgba = np.zeros((10, 10, 4), np.uint8)
        rgba[..., 0] = 255                      # rosso pieno...
        rgba[..., 3] = 0                        # ...ma del tutto trasparente
        rgb = np.asarray(ottimizza._in_rgb(Image.fromarray(rgba, "RGBA"), Image, np))
        self.assertTrue((rgb == 255).all(), "un pixel trasparente è diventato visibile")

    def test_16_bit_conserva_le_gradazioni(self):
        a = np.array([[256, 32768, 65535]], dtype=np.uint16)
        rgb = np.asarray(ottimizza._in_rgb(Image.frombytes("I;16", (3, 1), a.astype("<u2").tobytes()), Image, np))[0, :, 0]
        self.assertLess(rgb[0], 10)
        self.assertTrue(120 <= rgb[1] <= 135, rgb)
        self.assertEqual(rgb[2], 255)

    def test_argomento_sbagliato_non_ristampa_il_percorso(self):
        with tempfile.TemporaryDirectory() as t:
            foto = _pagina(Path(t))
            codice, out, err = _esegui([str(foto), "--profilo", NOME_SENSIBILE])
            self.assertNotEqual(codice, 0)
            self.assertNotIn(NOME_SENSIBILE, out + err)

    def test_errore_interno_senza_traceback_su_stderr(self):
        with tempfile.TemporaryDirectory() as t:
            foto = Path(t) / f"{NOME_SENSIBILE}.png"
            foto.write_bytes(b"non e' un'immagine")
            codice, out, err = _esegui([str(foto), "--senza-ocr"])
            self.assertNotEqual(codice, 0)
            self.assertNotIn(NOME_SENSIBILE, out + err)
            self.assertNotIn("Traceback", err)

    def test_rapporto_uguale_all_uscita_rifiutato_subito(self):
        with tempfile.TemporaryDirectory() as t:
            foto = _pagina(Path(t))
            u = Path(t) / "u.pdf"
            codice, _, _ = _esegui([str(foto), "--uscita", str(u), "--rapporto", str(u), "--senza-ocr"])
            self.assertEqual(codice, 4)
            self.assertFalse(u.exists(), "il PDF è stato creato prima del rifiuto")

    def test_pagina_inesistente_rifiutata(self):
        with tempfile.TemporaryDirectory() as t:
            foto = _pagina(Path(t))
            codice, out, _ = _esegui([str(foto), "--uscita", str(Path(t) / "u.pdf"),
                                      "--modalita-pagina", "5:colore", "--senza-ocr"])
            self.assertNotEqual(codice, 0)
            self.assertIn("non esistono", out)

    def test_penale_sempre_bianco_e_nero(self):
        with tempfile.TemporaryDirectory() as t:
            foto = _pagina(Path(t))
            codice, out, _ = _esegui([str(foto), "--uscita", str(Path(t) / "u.pdf"),
                                      "--profilo", "atto-della-parte-penale", "--modalita", "colore", "--senza-ocr"])
            self.assertNotEqual(codice, 0)
            self.assertIn("bianco e nero", out)
            u = Path(t) / "v.pdf"
            codice, _, _ = _esegui([str(foto), "--uscita", str(u), "--profilo", "atto-della-parte-penale",
                                    "--senza-ocr"])
            self.assertEqual(codice, 0)
            pag = json.loads(u.with_suffix(".rapporto.json").read_text(encoding="utf-8"))["pagine"][0]
            self.assertEqual((pag["modalita"], pag["dpi"]), ("bn", 200))


@unittest.skipIf(MANCA, f"dipendenze mancanti: {MANCA}")
class TestRedTeam2(unittest.TestCase):
    """Rilievi della seconda revisione di Astra (14/12/2026)."""

    def test_rilancio_crea_una_nuova_versione(self):
        with tempfile.TemporaryDirectory() as t:
            foto = _pagina(Path(t), "pagina")
            self.assertEqual(_esegui([str(foto), "--senza-ocr"])[0], 0)
            self.assertEqual(_esegui([str(foto), "--senza-ocr"])[0], 0)
            self.assertTrue((Path(t) / "pagina.ottimizzato.pdf").exists())
            self.assertTrue((Path(t) / "pagina.ottimizzato-2.pdf").exists())
            # Rilanciando sulla cartella i risultati non diventano ingressi
            codice, out, _ = _esegui([t, "--senza-ocr"])
            self.assertEqual(codice, 0)
            self.assertIn("1 file, 1 pagine", out)

    def test_risultato_con_nome_personalizzato_non_rientra(self):
        with tempfile.TemporaryDirectory() as t:
            _pagina(Path(t), "pagina")
            self.assertEqual(_esegui([t, "--uscita", str(Path(t) / "pratica.pdf"), "--senza-ocr"])[0], 0)
            codice, out, _ = _esegui([t, "--uscita", str(Path(t) / "di-nuovo.pdf"), "--senza-ocr"])
            self.assertEqual(codice, 0)
            self.assertIn("1 file, 1 pagine", out)

    def test_totale_oltre_il_limite_e_requisito_violato(self):
        with tempfile.TemporaryDirectory() as t:
            foto = _pagina(Path(t))
            u = Path(t) / "u.pdf"
            from unittest import mock
            with mock.patch.dict(ottimizza.RITI, {"civile": {"per_file": None, "totale": 0.000001, "nota": "prova"}}):
                codice, out, _ = _esegui([str(foto), "--uscita", str(u), "--rito", "civile", "--senza-ocr"])
            self.assertEqual(codice, 0)
            r = json.loads(u.with_suffix(".rapporto.json").read_text(encoding="utf-8"))
            self.assertFalse(r["requisiti_rispettati"])
            self.assertIn("ATTENZIONE", out)

    def test_pagina_oltre_il_limite_non_interrompe(self):
        with tempfile.TemporaryDirectory() as t:
            foto = _pagina(Path(t))
            u = Path(t) / "u.pdf"
            codice, out, _ = _esegui([str(foto), "--uscita", str(u), "--limite-mb", "0.0001", "--senza-ocr"])
            self.assertEqual(codice, 0)
            r = json.loads(u.with_suffix(".rapporto.json").read_text(encoding="utf-8"))
            self.assertFalse(r["requisiti_rispettati"])

    def test_limite_personalizzato_non_scavalca_il_rito(self):
        with tempfile.TemporaryDirectory() as t:
            foto = _pagina(Path(t))
            u = Path(t) / "u.pdf"
            from unittest import mock
            with mock.patch.dict(ottimizza.RITI, {"penale": {"per_file": 0.000001, "totale": None, "nota": ""}}):
                _esegui([str(foto), "--uscita", str(u), "--rito", "penale", "--limite-mb", "100", "--senza-ocr"])
            r = json.loads(u.with_suffix(".rapporto.json").read_text(encoding="utf-8"))
            self.assertFalse(r["requisiti_rispettati"])

    def test_sigla_tenue_al_margine_resta_a_colori(self):
        """R1: una sigla sottile vicino al bordo di una scansione non deve finire in bianco e nero."""
        import cv2
        with tempfile.TemporaryDirectory() as t:
            img = np.full((3508, 2480, 3), 250, np.uint8)
            for y in range(400, 3000, 60):
                cv2.putText(img, "Il Tribunale di Ravenna, letti gli atti", (250, y), 0, 1.6, (25, 25, 25), 3)
            # Sigla a biro blu, tratti di 2 pixel, a 2,5% dal bordo destro (RGB). Prima
            # l'apertura morfologica la cancellava e la pagina finiva in bianco e nero.
            for k in range(6):
                cv2.line(img, (2340, 1500 + 40 * k), (2410, 1530 + 40 * k), (60, 90, 200), 2)
            foto = Path(t) / "sigla.png"
            Image.fromarray(img).save(foto, dpi=(300, 300))
            u = Path(t) / "u.pdf"
            self.assertEqual(_esegui([str(foto), "--uscita", str(u), "--senza-ocr"])[0], 0)
            r = json.loads(u.with_suffix(".rapporto.json").read_text(encoding="utf-8"))
            self.assertEqual(r["pagine"][0]["modalita"], "colore")

    def test_conserva_jpeg_identico_nel_pdf(self):
        import zlib
        import pikepdf
        with tempfile.TemporaryDirectory() as t:
            img = np.full((1600, 1200, 3), 230, np.uint8)
            img[300:310, 100:1100] = 20
            foto = Path(t) / "foto.jpg"
            Image.fromarray(img).save(foto, quality=85)
            u = Path(t) / "u.pdf"
            codice, out, _ = _esegui([str(foto), "--uscita", str(u), "--profilo", "conserva", "--senza-ocr"])
            self.assertEqual(codice, 0, out)
            with pikepdf.open(u) as pdf:
                im = next(iter(pdf.pages[0].images.values()))
                filtri = im.get("/Filter")
                grezzi = im.read_raw_bytes()
                if isinstance(filtri, pikepdf.Array) and str(filtri[0]) == "/FlateDecode":
                    grezzi = zlib.decompress(grezzi)
                self.assertEqual(grezzi, foto.read_bytes(), "il JPEG è stato ricompresso")
                self.assertAlmostEqual(float(pdf.pages[0].mediabox[2]), 595.3, delta=1.5)

    def test_profili_e_opzioni_contraddittorie_rifiutati(self):
        with tempfile.TemporaryDirectory() as t:
            foto = _pagina(Path(t))
            for extra in (["--profilo", "conserva", "--modalita", "bn"],
                          ["--profilo", "conserva", "--senza-ritaglio"],
                          ["--profilo", "fedele", "--modalita", "bn"],
                          ["--profilo", "fedele", "--modalita-pagina", "1:grigio"]):
                codice, _, _ = _esegui([str(foto), "--uscita", str(Path(t) / "u.pdf"), "--senza-ocr"] + extra)
                self.assertEqual(codice, 2, extra)

    def test_senza_ritaglio_ignora_gli_angoli(self):
        import angoli
        with tempfile.TemporaryDirectory() as t:
            foto = _pagina(Path(t), "foto")
            angoli.salva_angoli(foto, [[100, 100], [900, 100], [900, 1300], [100, 1300]], 1000, 1400)
            u = Path(t) / "u.pdf"
            self.assertEqual(_esegui([str(foto), "--uscita", str(u), "--senza-ritaglio", "--senza-ocr"])[0], 0)
            r = json.loads(u.with_suffix(".rapporto.json").read_text(encoding="utf-8"))
            self.assertEqual(r["pagine"][0]["prospettiva"], "non richiesta")

    def _conserva(self, cartella: Path, ingresso: Path):
        u = cartella / f"{ingresso.stem}-conservato.pdf"
        codice, out, _ = _esegui([str(ingresso), "--uscita", str(u), "--profilo", "conserva", "--senza-ocr"])
        return codice, out, u

    def test_conserva_foto_specchiata_raddrizzata(self):
        import pypdfium2
        with tempfile.TemporaryDirectory() as t:
            img = np.full((400, 300, 3), 255, np.uint8)
            img[:, :40] = 0                                   # banda nera a sinistra
            foto = Path(t) / "specchio.jpg"
            exif = Image.Exif()
            exif[274] = 2                                     # specchiata in orizzontale
            Image.fromarray(img).save(foto, exif=exif, quality=95)
            codice, out, u = self._conserva(Path(t), foto)
            self.assertEqual(codice, 0, out)
            doc = pypdfium2.PdfDocument(str(u))
            g = np.asarray(doc[0].render(scale=1).to_pil().convert("L"))
            doc.close()
            colonne = g.mean(axis=0)
            self.assertLess(colonne[-5:].mean(), 128, "la banda nera doveva finire a destra")

    def test_conserva_dpi_anomali_e_tiff_multipagina(self):
        import pikepdf
        with tempfile.TemporaryDirectory() as t:
            png = Path(t) / "dpi.png"
            for i, dpi in enumerate(((300, 0), (0.1, 300), (300, 0.1))):
                png = Path(t) / f"dpi{i}.png"
                Image.fromarray(np.full((300, 200, 3), 200, np.uint8)).save(png, dpi=dpi)
                codice, out, _ = self._conserva(Path(t), png)
                self.assertEqual(codice, 0, (dpi, out))
            tif = Path(t) / "due.tif"
            a = Image.fromarray(np.full((600, 600), 200, np.uint8))
            a.save(tif, save_all=True, append_images=[a.copy()], dpi=(300, 300))
            codice, out, u = self._conserva(Path(t), tif)
            self.assertEqual(codice, 0, out)
            with pikepdf.open(u) as pdf:
                self.assertEqual(len(pdf.pages), 2)
                self.assertAlmostEqual(float(pdf.pages[0].mediabox[2]), 144, delta=1)

    def test_conserva_pdf_con_livelli_rifiutato(self):
        import pikepdf
        with tempfile.TemporaryDirectory() as t:
            pdf = pikepdf.new()
            pdf.add_blank_page()
            pdf.Root.OCProperties = pikepdf.Dictionary(OCGs=pikepdf.Array())
            f = Path(t) / "livelli.pdf"
            pdf.save(f)
            codice, out, u = self._conserva(Path(t), f)
            self.assertEqual(codice, 3, out)
            self.assertFalse(u.exists())

    def test_tratto_grigio_tenue_di_scansione_conservato(self):
        """R1: un tratto a matita chiaro (grigio 215) in una scansione resta visibile."""
        import pikepdf
        with tempfile.TemporaryDirectory() as t:
            img = np.full((3508, 2480), 250, np.uint8)
            img[400:3000:60, 250:2200] = 25                      # righe di testo nero
            img[1700:1703, 600:1800] = 215                       # tratto tenue
            f = Path(t) / "matita.png"
            Image.fromarray(img).save(f, dpi=(300, 300))
            u = Path(t) / "u.pdf"
            self.assertEqual(_esegui([str(f), "--uscita", str(u), "--senza-ocr"])[0], 0)
            r = json.loads(u.with_suffix(".rapporto.json").read_text(encoding="utf-8"))
            self.assertNotEqual(r["pagine"][0]["modalita"], "bn")
            with pikepdf.open(u) as pdf:
                im = next(iter(pdf.pages[0].images.values()))
                g = np.asarray(pikepdf.PdfImage(im).as_pil_image().convert("L"))
            scala = g.shape[0] / img.shape[0]
            y, x0, x1 = int(1701 * scala), int(700 * scala), int(1700 * scala)
            self.assertLess(g[y - 1:y + 2, x0:x1].min(axis=0).mean(), 240, "il tratto è sparito")

    def test_pdf_scansione_con_immagine_accettato(self):
        """Difetto preesistente: con pypdfium2 5 il controllo del PDF nativo si fermava (get_pos)."""
        with tempfile.TemporaryDirectory() as t:
            png = _pagina(Path(t), "p")
            import img2pdf
            f = Path(t) / "scansione.pdf"
            f.write_bytes(img2pdf.convert([str(png)]))
            u = Path(t) / "u.pdf"
            codice, out, _ = _esegui([str(f), "--uscita", str(u), "--senza-ocr"])
            self.assertEqual(codice, 0, out)

    def test_limite_non_numerico_rifiutato(self):
        with tempfile.TemporaryDirectory() as t:
            foto = _pagina(Path(t))
            for valore in ("nan", "0", "-5", "inf"):
                codice, out, _ = _esegui([str(foto), "--limite-mb", valore, "--senza-ocr"])
                self.assertEqual(codice, 2, valore)
            self.assertFalse(list(Path(t).glob("*.pdf")))

    def test_estensione_non_ristampata(self):
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "documento.Rossi"
            f.write_bytes(b"x")
            codice, out, err = _esegui([str(f)])
            self.assertNotEqual(codice, 0)
            self.assertNotIn("Rossi", out + err)

    def test_docaligner_senza_modello_non_usato(self):
        from unittest import mock
        with mock.patch.object(ottimizza, "docaligner_pronto", return_value=False):
            self.assertIsNone(ottimizza.trova_pagina_docaligner(np.zeros((50, 50, 3), np.uint8),
                                                                ottimizza._importa_dipendenze()))

    def test_requisito_penale_segnalato(self):
        with tempfile.TemporaryDirectory() as t:
            img = np.full((300, 210, 3), 245, np.uint8)       # A4 a circa 25 dpi
            img[100:104, 20:190] = 20
            foto = Path(t) / "piccola.png"
            Image.fromarray(img).save(foto, dpi=(25, 25))
            u = Path(t) / "u.pdf"
            codice, out, _ = _esegui([str(foto), "--uscita", str(u), "--profilo",
                                      "atto-della-parte-penale", "--senza-ocr"])
            self.assertEqual(codice, 0)
            self.assertIn("REQUISITO NON RISPETTATO", out)
            r = json.loads(u.with_suffix(".rapporto.json").read_text(encoding="utf-8"))
            self.assertFalse(r["requisiti_rispettati"])

    def test_angoli_file_illeggibile_nessun_percorso(self):
        import angoli
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / f"{NOME_SENSIBILE}.jpg"
            f.write_bytes(b"non e' un'immagine")
            out = io.StringIO()
            from unittest import mock
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out), \
                    mock.patch.dict(sys.modules, {}):
                codice = angoli.main([str(f)])
            self.assertEqual(codice, 0)
            self.assertNotIn(NOME_SENSIBILE, out.getvalue())
            self.assertIn("file 1", out.getvalue())


if __name__ == "__main__":
    unittest.main()

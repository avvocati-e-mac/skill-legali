"""Correzioni ai rilievi del red team di Astra (REDTEAM-astra.md, punti 7, 8, 12 e 13)."""
from __future__ import annotations

import contextlib
import io
import json
import os
import re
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

    def test_nessun_file_a_meta_se_un_nome_compare_durante_il_lavoro(self):
        from unittest import mock
        with tempfile.TemporaryDirectory() as t:
            foto = _pagina(Path(t))
            u = Path(t) / "u.pdf"
            rapporto = u.with_suffix(".rapporto.json")
            originale = ottimizza._versioni

            def intruso(*a, **k):
                rapporto.write_text("di un altro", encoding="utf-8")
                return originale(*a, **k)
            with mock.patch.object(ottimizza, "_versioni", intruso), \
                    mock.patch.object(ottimizza, "applica_ocr", lambda i, o: (False, "")):
                codice, out, _ = _esegui([str(foto), "--uscita", str(u)])
            self.assertEqual(codice, 4, out)
            self.assertFalse(u.exists(), "PDF lasciato senza rapporto")
            self.assertEqual(rapporto.read_text(encoding="utf-8"), "di un altro")
            self.assertFalse([q for q in Path(t).iterdir() if q.name.startswith(".ottimizza-in-corso")])

    def test_log_su_collegamento_simbolico_non_seguito(self):
        if not hasattr(os, "symlink"):
            self.skipTest("collegamenti simbolici non disponibili")
        with tempfile.TemporaryDirectory() as t:
            vittima = Path(t) / "vittima.txt"
            vittima.write_text("intatto", encoding="utf-8")
            f = Path(t) / "rotto.png"
            f.write_bytes(b"non e' un'immagine")
            u = Path(t) / "u.pdf"
            try:
                os.symlink(vittima, u.with_suffix(".log"))
            except OSError:
                self.skipTest("collegamenti simbolici non consentiti")
            codice, _, _ = _esegui([str(f), "--uscita", str(u), "--senza-ocr"])
            self.assertNotEqual(codice, 0)
            self.assertEqual(vittima.read_text(encoding="utf-8"), "intatto")

    def test_immagine_enorme_rifiutata_con_messaggio(self):
        from unittest import mock
        with tempfile.TemporaryDirectory() as t:
            foto = _pagina(Path(t))
            with mock.patch.object(ottimizza, "PIXEL_MASSIMI", 1000):
                codice, out, _ = _esegui([str(foto), "--uscita", str(Path(t) / "u.pdf"), "--senza-ocr"])
            self.assertEqual(codice, 2, out)
            self.assertIn("troppo grande", out)

    def test_pdf_con_pagina_enorme_letto_a_risoluzione_ridotta(self):
        import pikepdf
        from unittest import mock
        with tempfile.TemporaryDirectory() as t:
            pdf = pikepdf.new()
            pdf.add_blank_page(page_size=(595, 842))
            f = Path(t) / "grande.pdf"
            pdf.save(f)
            m = ottimizza._importa_dipendenze()
            with mock.patch.object(ottimizza, "PIXEL_MASSIMI", 2_000_000):
                g = next(ottimizza.itera_pagine([f], m))
            self.assertLessEqual(g.bgr.shape[0] * g.bgr.shape[1], 2_000_000)
            self.assertLess(g.dpi_dichiarati, 300)

    def test_annulla_non_tocca_file_altrui(self):
        with tempfile.TemporaryDirectory() as t:
            pub = ottimizza.Pubblicazione(Path(t))
            src = pub.tmp / "a.pdf"
            src.write_bytes(b"nostro")
            dest = Path(t) / "a.pdf"
            pub.pubblica([(src, dest)])
            dest.unlink()
            dest.write_bytes(b"di un altro")           # sostituito da qualcun altro
            pub.annulla()
            self.assertEqual(dest.read_bytes(), b"di un altro")
            pub.chiudi()

    def test_copia_di_riserva_non_lascia_file_a_meta(self):
        from unittest import mock
        with tempfile.TemporaryDirectory() as t:
            src = Path(t) / "s.bin"
            src.write_bytes(b"x" * 1000)
            dest = Path(t) / "d.bin"

            def guasto(*a, **k):
                raise OSError("disco pieno")
            with mock.patch.object(ottimizza.os, "link", side_effect=OSError("niente link")), \
                    mock.patch.object(ottimizza.shutil, "copyfileobj", guasto):
                with self.assertRaises(OSError):
                    ottimizza._copia_esclusiva(src, dest)
            self.assertFalse(dest.exists())

    def test_pagina_enorme_non_supera_il_limite_dopo_ingrandimento(self):
        from unittest import mock
        m = ottimizza._importa_dipendenze()
        import cv2
        pagina = np.full((3000, 500, 3), 245, np.uint8)        # striscia lunga, con righe inclinate di 3°
        for y in range(100, 2900, 40):
            cv2.line(pagina, (20, y), (480, y + 24), (20, 20, 20), 3)
        g = ottimizza.PaginaGrezza(pagina, 100.0, "pdf", 1)
        with mock.patch.object(ottimizza, "PIXEL_MASSIMI", 2_000_000):
            e = ottimizza.elabora_pagina(g, ottimizza.PROFILI["deposito"], m, "grigio")
        self.assertLessEqual(e.larghezza_px * e.altezza_px, 2_000_000)
        self.assertTrue(any("molto grande" in a for a in e.avvisi))

    def test_angoli_su_foto_stretta_entro_il_limite(self):
        """Astra: angoli che descrivono un foglio più grande della foto superavano il limite."""
        from unittest import mock
        m = ottimizza._importa_dipendenze()
        g = ottimizza.PaginaGrezza(np.full((3000, 500, 3), 240, np.uint8), None, "foto", 1,
                                   [[0, 0], [499, 0], [499, 2999], [0, 2999]])
        limite = 1_000_000
        originale = m["cv2"].warpPerspective
        dimensioni = []

        def spia(src, M, dsize, *a, **k):
            dimensioni.append(dsize[0] * dsize[1])
            return originale(src, M, dsize, *a, **k)
        with mock.patch.object(ottimizza, "PIXEL_MASSIMI", limite), mock.patch.object(m["cv2"], "warpPerspective", spia):
            ottimizza.elabora_pagina(g, ottimizza.PROFILI["deposito"], m, "grigio")
        self.assertTrue(dimensioni)
        self.assertLessEqual(max(dimensioni), limite)

    def test_conserva_tiff_con_seconda_pagina_enorme_rifiutato(self):
        from unittest import mock
        with tempfile.TemporaryDirectory() as t:
            tif = Path(t) / "misto.tif"
            piccola = Image.fromarray(np.full((100, 100), 200, np.uint8))
            grande = Image.fromarray(np.full((400, 400), 200, np.uint8))
            piccola.save(tif, save_all=True, append_images=[grande])
            with mock.patch.object(ottimizza, "PIXEL_MASSIMI", 50_000):
                codice, out, u = self._conserva(Path(t), tif)
            self.assertEqual(codice, 2, out)
            self.assertIn("troppo grande", out)

    def test_cartella_temporanea_non_cancellata_segnalata(self):
        from unittest import mock
        with tempfile.TemporaryDirectory() as t:
            foto = _pagina(Path(t))
            with mock.patch.object(ottimizza.Pubblicazione, "chiudi", lambda self: False):
                codice, out, _ = _esegui([str(foto), "--uscita", str(Path(t) / "u.pdf"), "--senza-ocr"])
            self.assertEqual(codice, 0)
            self.assertIn("cartella temporanea nascosta", out)
            self.assertNotIn(t, out)

    def test_conserva_pdf_con_testo_e_foto_insieme(self):
        """Astra: un PDF già con testo unito a foto nuove interrompeva l'OCR di tutto."""
        if not (ottimizza.trova_tesseract() and ottimizza.ocrmypdf_disponibile()):
            self.skipTest("OCR non disponibile")
        import img2pdf
        import subprocess
        with tempfile.TemporaryDirectory() as t:
            cartella = Path(t)
            scritta = np.full((1400, 1000, 3), 250, np.uint8)
            import cv2
            for y in range(150, 1300, 70):
                cv2.putText(scritta, "Tribunale di Ravenna 12/03/2026", (60, y), 0, 1.2, (20, 20, 20), 3)
            png = cartella / "a.png"
            Image.fromarray(scritta).save(png, dpi=(150, 150))
            grezzo = cartella / "grezzo.pdf"
            grezzo.write_bytes(img2pdf.convert([str(png)]))
            con_testo = cartella / "1-con-testo.pdf"
            subprocess.run([sys.executable, "-m", "ocrmypdf", "--quiet", "-l", "eng", "--output-type", "pdf",
                            str(grezzo), str(con_testo)], check=True, capture_output=True,
                           env={**os.environ, "PATH": str(Path(ottimizza.trova_tesseract()).parent)
                                + os.pathsep + os.environ.get("PATH", "")})
            foto = cartella / "2-foto.png"
            Image.fromarray(scritta).save(foto, dpi=(150, 150))
            u = cartella / "u.pdf"
            codice, out, _ = _esegui([str(con_testo), str(foto), "--uscita", str(u), "--profilo", "conserva"])
            self.assertEqual(codice, 0, out)
            r = json.loads(u.with_suffix(".rapporto.json").read_text(encoding="utf-8"))
            self.assertTrue(r["ocr"], out)
            self.assertTrue(all(pg["caratteri_riconosciuti"] > 20 for pg in r["pagine"]), r["pagine"])
            self.assertIn("in tutte le pagine", out)
            # Senza nuovo OCR il testo già presente si dichiara comunque, in parte
            u2 = cartella / "u2.pdf"
            codice, out, _ = _esegui([str(con_testo), str(foto), "--uscita", str(u2), "--profilo", "conserva",
                                      "--senza-ocr"])
            self.assertEqual(codice, 0, out)
            self.assertIn("in parte (1 su 2 pagine)", out)

    def test_cerca_bordi_nei_pdf_che_contengono_foto(self):
        """Prova reale: una scansione di WhatsApp (foto in un PDF) non veniva ritagliata."""
        import img2pdf
        sys.path.insert(0, str(QUI))
        import make_fixture as F
        with tempfile.TemporaryDirectory() as t:
            cartella = Path(t)
            F.genera(cartella / "fix", ["prospettiva"])
            foto = cartella / "fix" / "prospettiva" / "ingresso.jpg"
            pdf = cartella / "whatsapp.pdf"
            pdf.write_bytes(img2pdf.convert([str(foto)], layout_fun=img2pdf.get_fixed_dpi_layout_fun((150, 150))))
            esiti = {}
            for nome, extra in (("senza", []), ("con", ["--cerca-bordi"])):
                u = cartella / f"{nome}.pdf"
                codice, out, _ = _esegui([str(pdf), "--uscita", str(u), "--senza-ocr"] + extra)
                self.assertEqual(codice, 0, out)
                r = json.loads(u.with_suffix(".rapporto.json").read_text(encoding="utf-8"))
                esiti[nome] = r["pagine"][0]["prospettiva"]
            self.assertEqual(esiti, {"senza": "non richiesta", "con": "corretta"})
            for extra in (["--profilo", "conserva"], ["--senza-ritaglio"]):
                codice, out, _ = _esegui([str(pdf), "--uscita", str(cartella / "x.pdf"), "--cerca-bordi"] + extra)
                self.assertEqual(codice, 2, out)

    def test_analizza_consiglia_senza_creare_file(self):
        """Pre-scansione: misure e consigli, nessun file scritto o modificato, nessun nome a video."""
        import cv2
        import hashlib
        import img2pdf
        import pikepdf
        sys.path.insert(0, str(QUI))
        import make_fixture as F
        self.assertEqual(ottimizza._campione(1), [1])
        self.assertEqual(ottimizza._campione(9), list(range(1, 10)))   # tutte, non un campione

        def stato(cartella):
            return {str(p.relative_to(cartella)): hashlib.sha256(p.read_bytes()).hexdigest()
                    for p in cartella.rglob("*") if p.is_file()}

        with tempfile.TemporaryDirectory() as t:
            cartella = Path(t)
            F.genera(cartella / "fix", ["prospettiva", "ombra"])
            foto = cartella / "fix" / "prospettiva" / "ingresso.jpg"
            dpi = img2pdf.get_fixed_dpi_layout_fun((150, 150))
            pdf = cartella / f"{NOME_SENSIBILE}.pdf"
            pdf.write_bytes(img2pdf.convert([str(foto)], layout_fun=dpi))
            # PDF misto: una foto con bordi e una scansione già piana (pagina pulita)
            piana = cartella / "piana.png"
            img = np.full((1650, 1275, 3), 250, np.uint8)
            img[300:310, 100:1100] = 20
            Image.fromarray(img).save(piana, dpi=(150, 150))
            misto = cartella / "misto.pdf"
            misto.write_bytes(img2pdf.convert([str(foto), str(piana), str(piana)], layout_fun=dpi))
            firmato = cartella / "firmato.pdf"
            with pikepdf.open(pdf) as d:
                d.Root.AcroForm = pikepdf.Dictionary(SigFlags=3, Fields=pikepdf.Array([]))
                d.save(firmato)
            prima = stato(cartella)
            codice, out, err = _esegui([str(pdf), "--analizza", "--uscita", str(cartella / "x.pdf"),
                                        "--profilo", "conserva"])   # opzioni ignorate in analisi
            self.assertEqual(codice, 0, out)
            self.assertNotIn(NOME_SENSIBILE, out + err)
            self.assertIn("Peso stimato:", out)
            riga = next(r for r in out.splitlines() if r.startswith("Opzioni consigliate:"))
            self.assertIn("--cerca-bordi", riga)
            self.assertNotIn("--modalita", riga)   # in automatico è già bianco e nero
            codice, out, _ = _esegui([str(misto), "--analizza"])
            self.assertEqual(codice, 0, out)
            self.assertIn("Bordi del foglio trovati (pagine senza angoli a mano): 1 su 3", out)
            self.assertNotIn("--cerca-bordi", out.split("Opzioni consigliate:")[1])
            codice, out, _ = _esegui([str(firmato), "--analizza"])
            self.assertEqual(codice, 3, out)
            nativo = cartella / "nativo.pdf"
            with pikepdf.new() as d:
                d.add_blank_page(page_size=(595, 842))
                font = d.make_indirect(pikepdf.Dictionary(Type=pikepdf.Name.Font, Subtype=pikepdf.Name.Type1,
                                                          BaseFont=pikepdf.Name.Helvetica))
                d.pages[0].Resources = pikepdf.Dictionary(Font=pikepdf.Dictionary(F1=font))
                corpo = "BT /F1 11 Tf 50 780 Td 14 TL " + " ".join(
                    "(Atto redatto al computer, non una scansione del documento.) Tj T*" for _ in range(8)) + " ET"
                d.pages[0].Contents = d.make_stream(corpo.encode("latin-1"))
                d.save(nativo)
            prima[nativo.name] = hashlib.sha256(nativo.read_bytes()).hexdigest()
            codice, out, _ = _esegui([str(nativo), "--analizza"])
            self.assertEqual(codice, 3, out)
            # Stime: con una sola pagina in bianco e nero, automatico e bianco e nero coincidono
            m = ottimizza._importa_dipendenze()
            a = ottimizza.analizza([piana], m)
            self.assertEqual(a["scelte_auto"], ["bn"])
            self.assertEqual(a["stime"]["auto"], a["stime"]["bn"])
            self.assertLess(a["stime"]["bn"], a["stime"]["grigio"])
            # Errore interno in analisi: messaggio senza promettere un .log, nessun file
            from unittest import mock
            with mock.patch.object(ottimizza, "elabora_pagina", side_effect=RuntimeError("x")):
                codice, out, _ = _esegui([str(piana), "--analizza"])
            self.assertEqual(codice, 1)
            self.assertIn("durante l'analisi", out)
            self.assertNotIn(".log", out)
            self.assertEqual(stato(cartella), prima)   # nessun file creato o modificato
            self.assertEqual(list(cartella.glob(".ottimizza-in-corso-*")), [])
            # Testo con timbro rosso: consiglia bn ma la pagina col timbro in grigio (prova reale:
            # in bianco e nero i tratti deboli sotto un'ombra erano spariti)
            F.genera(cartella / "fix2", ["timbro_firma"])
            tim = cartella / "fix2" / "timbro_firma" / "ingresso.jpg"
            tpdf = cartella / "timbro.pdf"
            # Due pagine: col timbro e solo testo; se fossero tutte a rischio si consiglierebbe il grigio
            tpdf.write_bytes(img2pdf.convert([str(tim), str(piana)], layout_fun=dpi))
            codice, out, _ = _esegui([str(tpdf), "--analizza"])
            self.assertEqual(codice, 0, out)
            riga = next(r for r in out.splitlines() if r.startswith("Opzioni consigliate:"))
            self.assertIn("--modalita bn", riga, out)
            self.assertIn("--modalita-pagina 1:grigio", riga)
            self.assertIn("Consiglio queste pagine in grigio", out)
            self.assertIn("Peso stimato con le opzioni consigliate:", out)

    def test_analizza_prova_tutte_le_pagine(self):
        import img2pdf
        from unittest import mock
        with tempfile.TemporaryDirectory() as t:
            png = _pagina(Path(t), "p")
            pdf = Path(t) / "nove.pdf"
            pdf.write_bytes(img2pdf.convert([str(png)] * 9))
            m = ottimizza._importa_dipendenze()
            rese = []
            originale = m["pypdfium2"].PdfPage.render
            with mock.patch.object(m["pypdfium2"].PdfPage, "render",
                                   lambda self, *a, **k: (rese.append(1), originale(self, *a, **k))[1]):
                pagine = list(ottimizza.itera_pagine([pdf], m, {1, 5, 9}))
            self.assertEqual(len(pagine), 3)
            self.assertEqual(len(rese), 3)   # le altre 6 pagine non vengono nemmeno decodificate
            rese.clear()
            with mock.patch.object(m["pypdfium2"].PdfPage, "render",
                                   lambda self, *a, **k: (rese.append(1), originale(self, *a, **k))[1]):
                self.assertEqual(ottimizza.analizza([pdf], m)["provate"], 9)
            self.assertEqual(len(rese), 18)   # due passate, ciascuna su tutte le 9 pagine
            codice, out, err = _esegui([str(pdf), "--analizza"])
            passi = re.findall(r"analisi (\d+)/(\d+) (bordi|pesi) (\d+)/(\d+)", err)
            self.assertEqual(passi[-1], ("45", "45", "pesi", "9", "9"), err)
            self.assertEqual(passi[0], ("1", "45", "bordi", "1", "9"))   # avanzamento per il conto alla rovescia
            self.assertNotIn("analisi 1/", out)

    def test_avvisi_uguali_raggruppati(self):
        self.assertEqual(ottimizza._elenco_pagine([1, 2, 3, 5, 7, 8]), "1–3, 5, 7–8")
        self.assertEqual(ottimizza._elenco_pagine([4]), "4")

    def test_angoli_a_mano_nelle_pagine_dei_pdf(self):
        """Prova reale: nelle scansioni di WhatsApp il foglio esce dall'inquadratura e i bordi
        non si trovano; gli angoli indicati a mano devono valere anche per le pagine dei PDF."""
        import img2pdf
        import angoli as A
        sys.path.insert(0, str(QUI))
        import make_fixture as F
        with tempfile.TemporaryDirectory() as t:
            cartella = Path(t)
            F.genera(cartella / "fix", ["prospettiva"])
            caso = cartella / "fix" / "prospettiva"
            foto = caso / "ingresso.jpg"
            meta = json.loads((caso / "meta.json").read_text(encoding="utf-8"))
            vere = meta["angoli_pagina_in_ingresso"]
            w, h = Image.open(foto).size
            pdf = cartella / "wa.pdf"
            pdf.write_bytes(img2pdf.convert([str(_pagina(cartella, "piana")), str(foto)],
                                            layout_fun=img2pdf.get_fixed_dpi_layout_fun((150, 150))))
            A.salva_angoli_pdf(pdf, {2: (vere, w, h)})
            # Coordinate riscalate alla risoluzione con cui la pagina viene resa (300 dpi = 2x)
            punti, avviso = A.leggi_angoli_pdf(pdf, 2, w * 2, h * 2)
            self.assertIsNone(avviso)
            self.assertAlmostEqual(punti[0][0], vere[0][0] * 2, places=3)
            self.assertEqual(A.leggi_angoli_pdf(pdf, 1, w, h), (None, None))
            # Rifare una sola pagina non cancella le altre; dimensioni assurde rifiutate
            A.salva_angoli_pdf(pdf, {1: ([[1, 1], [9, 1], [9, 9], [1, 9]], 10, 10)})
            self.assertIsNotNone(A.leggi_angoli_pdf(pdf, 2, w, h)[0])
            dati = json.loads(A.file_angoli(pdf).read_text(encoding="utf-8"))
            for cattivo in (-10, 1e308, 0):
                dati["pagine"]["1"]["larghezza"] = cattivo
                A._scrivi_json(A.file_angoli(pdf), dati)
                punti, avviso = A.leggi_angoli_pdf(pdf, 1, 10, 10)
                self.assertIsNone(punti, cattivo)
                self.assertIn("non validi", avviso)
            del dati["pagine"]["1"]
            A._scrivi_json(A.file_angoli(pdf), dati)
            u = cartella / "u.pdf"
            codice, out, _ = _esegui([str(pdf), "--uscita", str(u), "--senza-ocr"])
            self.assertEqual(codice, 0, out)
            r = json.loads(u.with_suffix(".rapporto.json").read_text(encoding="utf-8"))
            self.assertEqual([p["prospettiva"] for p in r["pagine"]], ["non richiesta", "manuale"])
            codice, out, _ = _esegui([str(pdf), "--analizza"])   # prova reale: li ignorava nel messaggio
            self.assertEqual(codice, 0, out)
            self.assertIn("Angoli indicati a mano: 1 su 2", out)
            self.assertIn("(pagine senza angoli a mano): 0 su 1", out)
            # Angoli non validi (punti coincidenti): l'analisi non deve promettere di usarli
            A.salva_angoli_pdf(pdf, {2: ([[5, 5], [5, 5], [6, 6], [5, 6]], w, h)})
            codice, out, _ = _esegui([str(pdf), "--analizza"])
            self.assertNotIn("Angoli indicati a mano", out)
            self.assertIn("(pagine senza angoli a mano): 1 su 2", out)
            A.salva_angoli_pdf(pdf, {2: (vere, w, h)})
            # PDF cambiato: gli angoli non valgono più e il programma lo dice
            with open(pdf, "ab") as f:
                f.write(b"\n% modificato\n")
            punti, avviso = A.leggi_angoli_pdf(pdf, 2, w * 2, h * 2)
            self.assertIsNone(punti)
            self.assertIn("versione diversa", avviso)
            u2 = cartella / "u2.pdf"
            codice, out, _ = _esegui([str(pdf), "--uscita", str(u2), "--senza-ocr"])
            self.assertEqual(codice, 0, out)
            self.assertIn("versione diversa del PDF", out)

    def test_suggerimento_bianco_e_nero_se_tutto_grigio(self):
        """Prova reale: una fotocopia di sentenza andava tutta in grigio (10 volte più pesante)."""
        import cv2
        with tempfile.TemporaryDirectory() as t:
            cartella = Path(t)
            img = np.full((1400, 1000, 3), 250, np.uint8)
            for y in range(150, 1100, 70):
                cv2.putText(img, "Tribunale di Ravenna 12/03/2026", (60, y), 0, 1.2, (20, 20, 20), 3)
            cv2.line(img, (80, 1200), (900, 1210), (150, 150, 150), 3)   # tratto grigio isolato
            png = cartella / "a.png"
            Image.fromarray(img).save(png, dpi=(150, 150))
            u = cartella / "u.pdf"
            codice, out, _ = _esegui([str(png), "--uscita", str(u), "--senza-ocr", "--senza-ritaglio"])
            self.assertEqual(codice, 0, out)
            self.assertIn("1 grigio", out)
            self.assertIn("prova --modalita bn", out)
            u2 = cartella / "u2.pdf"
            codice, out, _ = _esegui([str(png), "--uscita", str(u2), "--senza-ocr", "--modalita", "grigio"])
            self.assertEqual(codice, 0, out)
            self.assertNotIn("prova --modalita bn", out)

    def test_terminale_senza_nomi_in_un_processo_separato(self):
        """Riservatezza sui descrittori veri (anche messaggi scritti da librerie native)."""
        import subprocess
        script = Path(ottimizza.__file__)
        with tempfile.TemporaryDirectory() as t:
            buona = _pagina(Path(t))
            rotta = Path(t) / f"{NOME_SENSIBILE}-rotta.jpg"
            rotta.write_bytes(b"\xff\xd8\xff non e' un jpeg")
            for ingresso, deve_riuscire in ((buona, True), (rotta, False)):
                r = subprocess.run([sys.executable, str(script), str(ingresso), "--senza-ocr"],
                                   capture_output=True, timeout=600)
                testo = (r.stdout + r.stderr).decode("utf-8", "replace")
                self.assertNotIn(NOME_SENSIBILE, testo)
                self.assertNotIn("Traceback", testo)
                if deve_riuscire:
                    self.assertEqual(r.returncode, 0, testo)
                    pdf = ingresso.with_name(ingresso.stem + ".ottimizzato.pdf")
                    self.assertTrue(pdf.exists() and pdf.with_suffix(".rapporto.json").exists())
                else:
                    self.assertNotEqual(r.returncode, 0)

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
            self.assertEqual(codice, 4)   # nulla salvato: la finestra non deve dire «registrati»
            self.assertNotIn(NOME_SENSIBILE, out.getvalue())
            self.assertIn("file 1", out.getvalue())


if __name__ == "__main__":
    unittest.main()


@unittest.skipIf(MANCA, f"dipendenze mancanti: {MANCA}")
class TestFinestra(unittest.TestCase):
    """La finestra (app.py) costruisce un comando valido di ottimizza.py e non altro."""

    def test_comando_per_ogni_profilo_e_rito_accettato(self):
        import app
        for profilo, _ in app.PROFILI:
            for modalita, _ in app.MODALITA:
                argv = app.comando(["a.png"], profilo, "civile", modalita, anteprima=False,
                                   senza_ritaglio=modalita == "bn", cerca_bordi=True)
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                    args = ottimizza._analizza_argomenti(argv[2:])
                self.assertEqual(args.profilo, profilo)
                if profilo != "deposito":
                    self.assertEqual(args.modalita, "auto", (profilo, modalita))
                if profilo == "conserva":
                    self.assertFalse(args.senza_ritaglio)
                self.assertEqual(args.cerca_bordi, profilo != "conserva" and modalita != "bn")
        self.assertEqual({k for k, _ in app.PROFILI}, set(ottimizza.PROFILI))
        self.assertEqual({k for k, _ in app.RITI}, set(ottimizza.RITI))
        with self.assertRaises(ValueError):
            app.comando([])

    def test_tcl_trovato_anche_da_un_ambiente_dedicato(self):
        """Prova reale: con il Python di uv in un ambiente dedicato la finestra non si apriva."""
        import subprocess
        codice = ("import os, sys; sys.path.insert(0, sys.argv[1]); import app; app.prepara_tcl(); "
                  "import tkinter; tkinter.Tcl(); print('tcl ok')")
        env = {k: v for k, v in os.environ.items() if k not in ("TCL_LIBRARY", "TK_LIBRARY")}
        r = subprocess.run([sys.executable, "-c", codice, str(QUI.parent / "ottimizza-scansioni" / "scripts")],
                           capture_output=True, text=True, timeout=60, env=env)
        if "No module named" in r.stderr and "tkinter" in r.stderr:
            self.skipTest("tkinter non presente in questo Python")
        self.assertIn("tcl ok", r.stdout, r.stderr[-500:])

    def test_analisi_dalla_finestra(self):
        import app
        argv = app.comando(["a.pdf"], "conserva", "civile", "bn", anteprima=True, analizza=True)
        self.assertEqual(argv[2:], ["a.pdf", "--analizza"])
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertTrue(ottimizza._analizza_argomenti(argv[2:]).analizza)
        self.assertEqual(app.consigli_da_riepilogo("Peso...\nOpzioni consigliate: --cerca-bordi --modalita bn"),
                         {"bn": True, "tutto_grigio": False, "cerca_bordi": True, "grigio": []})
        self.assertEqual(app.consigli_da_riepilogo("Opzioni consigliate: nessuna (va bene così)"),
                         {"bn": False, "tutto_grigio": False, "cerca_bordi": False, "grigio": []})
        self.assertEqual(app.consigli_da_riepilogo("Errore: qualcosa"), {})

    def test_colore_per_pagina(self):
        """Prova reale: in bianco e nero il testo sotto un'ombra è sparito a pagina 6.
        La finestra permette pagine in grigio o a colori, precompilate dall'analisi."""
        import app
        self.assertEqual(app.pagine_da_testo(" 6, 1;3-4 "), [1, 3, 4, 6])
        self.assertEqual(app.pagine_da_testo(""), [])
        for male in ("a", "0", "5-3", "1-99999"):
            with self.subTest(male), self.assertRaises(ValueError):
                app.pagine_da_testo(male)
        argv = app.comando(["a.pdf"], "deposito", "nessuno", "bn", False, False,
                           pagine_grigio=[6, 1], pagine_colore=[3, 6])
        self.assertEqual(argv[argv.index("--modalita") + 1], "bn")
        coppie = [argv[i + 1] for i, x in enumerate(argv) if x == "--modalita-pagina"]
        self.assertEqual(coppie, ["1:grigio", "6:grigio", "3:colore"])
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            ottimizza._analizza_argomenti(argv[2:])
        argv = app.comando(["a.pdf"], "fedele", "nessuno", "auto", False, False, pagine_grigio=[2])
        self.assertNotIn("--modalita-pagina", argv)
        c = app.consigli_da_riepilogo("Opzioni consigliate: --modalita bn --modalita-pagina 1:grigio "
                                      "--modalita-pagina 6:grigio")
        self.assertEqual(c["grigio"], [1, 6])
        # Pagina 6 già scelta a colori dall'utente: resta a colori, in grigio solo la 1
        c = app.consigli_senza_pagine_a_colori(c, "6")
        self.assertEqual(c["grigio"], [1])
        colore, _, msg = app.scelte_da_consigli(c, "deposito", False)
        self.assertEqual(colore, "bn")
        self.assertIn("in grigio le pagine 1", msg)
        self.assertNotIn("6", msg)
        self.assertEqual(app.consigli_senza_pagine_a_colori({}, "6"), {})

    def test_tutte_le_pagine_a_rischio_consiglia_grigio(self):
        """Prova reale: «bianco e nero con tutte le pagine in grigio» era il grigio detto male."""
        import app
        c = app.consigli_da_riepilogo("Opzioni consigliate: --modalita grigio")
        self.assertEqual(app.scelte_da_consigli(c, "deposito", False)[0], "grigio")
        self.assertIn("grigio per tutte le pagine", app.scelte_da_consigli(c, "deposito", False)[2])
        self.assertIn("non applicabile", app.scelte_da_consigli(c, "fedele", False)[2])
        a = {"pagine": 2, "provate": 2, "peso_originale": 9_000_000, "scelte_auto": ["colore", "grigio"],
             "stime": {"auto": 8_000_000, "bn": 500_000, "grigio": 6_000_000, "colore": 8_000_000},
             "da_guardare": ["1 (colore)", "2 (tratti grigi)"], "pdf_provati": 0, "pdf_con_bordi": 0,
             "con_angoli_a_mano": 0, "tutte_a_rischio": True, "peso_consigliato": 6_000_000,
             "consigli": ["--modalita", "grigio"]}
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            ottimizza.stampa_analisi(a)
        self.assertIn("Consiglio il grigio per tutto il documento", out.getvalue())
        self.assertIn("Peso stimato con le opzioni consigliate: 6,00 MB", out.getvalue())
        self.assertNotIn("--modalita-pagina", out.getvalue())

    def test_previsione_sul_pulsante_analizza(self):
        import app
        import img2pdf
        # Completamenti invertiti: il conteggio nuovo arriva prima, quello vecchio dopo
        risultati = {}
        risultati[2] = 6
        self.assertEqual(app.risultato_attuale(risultati, 2), (True, 6))
        risultati[1] = 99
        self.assertEqual(app.risultato_attuale(risultati, 2), (False, None))
        self.assertEqual(risultati, {})
        self.assertEqual(app.testo_pulsante_analizza(None, 20), "Analizza (consiglia le opzioni)")
        self.assertEqual(app.testo_pulsante_analizza(6, 20), "Analizza (6 pagine, circa 2 min)")
        self.assertEqual(app.testo_pulsante_analizza(1, 2), "Analizza (1 pagina, circa 5 s)")
        with tempfile.TemporaryDirectory() as t:
            png = _pagina(Path(t), "p")
            pdf = Path(t) / "tre.pdf"
            pdf.write_bytes(img2pdf.convert([str(png)] * 3))
            self.assertEqual(app.conta_pagine_rapido([str(pdf), str(png)]), 4)
            self.assertEqual(app.conta_pagine_rapido([t]), 4)   # cartella: PDF più immagine
            self.assertIsNone(app.conta_pagine_rapido([str(Path(t) / "manca.jpg")]))
            rotto = Path(t) / "rotto.pdf"
            rotto.write_bytes(b"non un pdf")
            self.assertIsNone(app.conta_pagine_rapido([str(rotto)]))

    def test_metodo_peso_e_domanda_angoli(self):
        """Prove reali: merito di DocAligner attribuito agli angoli a mano; 18 MB consigliati
        per un originale di 14,7; foglio non trovato senza proposta degli angoli a mano."""
        import app
        self.assertEqual(ottimizza.riga_metodi(["a mano"] * 5 + [""]),
                         "Foglio raddrizzato con (pagine): angoli a mano 5; nessuna correzione 1.")
        self.assertEqual(ottimizza.riga_metodi(["docaligner", "automatico"]),
                         "Foglio raddrizzato con (pagine): ricerca automatica 1; DocAligner 1.")
        self.assertIsNone(ottimizza.riga_metodi([]))
        self.assertEqual(app.pagine_senza_foglio(
            "Bordi del foglio trovati (pagine senza angoli a mano): 0 su 6 pagine. Se il foglio"), (6, 6))
        self.assertIsNone(app.pagine_senza_foglio("Angoli indicati a mano: 6 su 6 pagine"))
        a = {"pagine": 1, "provate": 1, "peso_originale": 1_000_000, "scelte_auto": ["colore"],
             "stime": {"auto": 3_000_000, "bn": 100_000, "grigio": 2_000_000, "colore": 3_000_000},
             "da_guardare": ["1 (colore)"], "pdf_provati": 1, "pdf_con_bordi": 0,
             "con_angoli_a_mano": 0, "tutte_a_rischio": True, "peso_consigliato": 2_000_000,
             "consigli": ["--modalita", "grigio"], "metodi_foglio": [""]}
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            ottimizza.stampa_analisi(a)
        self.assertIn("non pesa meno dell'originale", out.getvalue())
        self.assertIn("nessuna correzione 1", out.getvalue())

    def test_conto_alla_rovescia_dell_analisi(self):
        import app
        self.assertEqual(app.tempo_rimanente(20.0, 5, 30), 100.0)
        self.assertEqual(app.tempo_rimanente(5.0, 30, 30), 0.0)
        self.assertEqual(app.testo_rimanente(0.4), "quasi finito…")
        self.assertEqual(app.testo_rimanente(42), "circa 42 s rimanenti")
        self.assertEqual(app.testo_rimanente(125), "circa 2 min 05 s rimanenti")
        self.assertEqual(app.descrivi_passo("pesi", "3", "6"), "prova dei colori, pagina 3 di 6 – ")
        self.assertEqual(app.descrivi_passo("bordi", "1", "6"), "controllo dei bordi, pagina 1 di 6 – ")
        self.assertEqual(app.descrivi_passo(None, None, None), "")

    def test_scelte_dopo_l_analisi(self):
        import app
        tutto = {"bn": True, "cerca_bordi": True}
        niente = {"bn": False, "cerca_bordi": False}
        c, b, msg = app.scelte_da_consigli(tutto, "deposito", False)
        self.assertEqual((c, b), ("bn", True))
        self.assertIn("bianco e nero, cerca i bordi", msg)
        c, b, msg = app.scelte_da_consigli(niente, "deposito", False)   # annulla le scelte precedenti
        self.assertEqual((c, b), ("auto", False))
        self.assertIn("non consiglia modifiche", msg)
        c, b, msg = app.scelte_da_consigli(tutto, "conserva", False)
        self.assertEqual((c, b), (None, None))
        self.assertIn("non applicabile", msg)
        self.assertNotIn("non consiglia modifiche", msg)
        c, b, _ = app.scelte_da_consigli(tutto, "fedele", True)
        self.assertEqual((c, b), (None, None))
        self.assertEqual(app.scelte_da_consigli({}, "deposito", False)[:2], (None, None))

    def test_comando_angoli_solo_file(self):
        import app
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "a.pdf"
            f.write_bytes(b"x")
            self.assertEqual(app.comando_angoli([str(f), t])[1:], [str(app.ANGOLI), str(f)])
            with self.assertRaises(ValueError):
                app.comando_angoli([t])

    def test_ordine_naturale_dei_file_scelti(self):
        import app
        nomi = ["/x/pag10.jpg", "/x/pag2.jpg", "/x/Pag1.jpg"]
        self.assertEqual(sorted(nomi, key=app.ordine_naturale), ["/x/Pag1.jpg", "/x/pag2.jpg", "/x/pag10.jpg"])

    def test_comando_della_finestra_produce_il_pdf(self):
        import app
        import subprocess
        with tempfile.TemporaryDirectory() as t:
            png = _pagina(Path(t))
            argv = app.comando([str(png)], "deposito", "civile", "auto", anteprima=False, senza_ocr=True)
            r = subprocess.run(argv, capture_output=True, text=True, encoding="utf-8", timeout=300)
            self.assertEqual(r.returncode, 0, r.stdout)
            self.assertTrue(png.with_name(png.stem + ".ottimizzato.pdf").exists())
            self.assertNotIn(NOME_SENSIBILE, r.stdout + r.stderr)


class TestCollegamento(unittest.TestCase):
    """Il collegamento sul desktop avvia proprio quel Python e quell'app, anche con percorsi difficili."""

    def test_prepara_tcl_su_percorsi_simulati(self):
        import app
        from unittest import mock
        with tempfile.TemporaryDirectory() as t:
            base = Path(t)
            for d, f in (("lib/tcl8.6", "init.tcl"), ("lib/tk8.6", "tk.tcl"), ("lib/tcl9.0", "init.tcl"),
                         ("tcl/tk9.0", "tk.tcl")):
                (base / d).mkdir(parents=True)
                (base / d / f).write_text("", encoding="utf-8")
            pulito = {k: v for k, v in os.environ.items() if k not in ("TCL_LIBRARY", "TK_LIBRARY")}
            with mock.patch.dict(os.environ, pulito, clear=True):
                app.prepara_tcl(base, ("8.6", "8.6"))
                self.assertEqual(os.environ["TCL_LIBRARY"], str(base / "lib" / "tcl8.6"))
                self.assertEqual(os.environ["TK_LIBRARY"], str(base / "lib" / "tk8.6"))
            with mock.patch.dict(os.environ, pulito, clear=True):
                app.prepara_tcl(base, ("9.0", "9.0"))   # Windows: tk sotto base/tcl
                self.assertEqual(os.environ["TCL_LIBRARY"], str(base / "lib" / "tcl9.0"))
                self.assertEqual(os.environ["TK_LIBRARY"], str(base / "tcl" / "tk9.0"))
            with mock.patch.dict(os.environ, {**pulito, "TCL_LIBRARY": "/mia"}, clear=True):
                app.prepara_tcl(base, ("8.6", "8.6"))   # una scelta dell'utente non si tocca
                self.assertEqual(os.environ["TCL_LIBRARY"], "/mia")
            with mock.patch.dict(os.environ, pulito, clear=True):
                app.prepara_tcl(base, ("8.5", "8.5"))   # versione assente: nessuna variabile
                self.assertNotIn("TCL_LIBRARY", os.environ)

    def _app_finta(self, cartella: Path) -> Path:
        nome = "Studio legale à l'«test» $x"
        if os.name != "nt":
            nome += ' a"b\\c `d`'   # virgolette, barra rovesciata e apici inversi: leciti su macOS e Linux
        d = cartella / nome
        d.mkdir()
        app = d / "app.py"
        app.write_text("print('avviata')\n", encoding="utf-8")
        return app

    def test_macos_e_linux(self):
        import subprocess
        import crea_collegamento as C
        with tempfile.TemporaryDirectory() as t:
            app = self._app_finta(Path(t))
            dest = C.crea_macos(Path(t), sys.executable, app)
            script = dest / "Contents" / "MacOS" / "ottimizza-scansioni"
            self.assertTrue((dest / "Contents" / "Info.plist").exists())
            if os.name != "nt":
                r = subprocess.run([str(script)], capture_output=True, text=True, timeout=60)
                self.assertEqual(r.stdout.strip(), "avviata", r.stderr)
            with self.assertRaises(C.Errore):
                C.crea_macos(Path(t), sys.executable, app)
            C.crea_macos(Path(t), sys.executable, app, sostituisci=True)
            lanciatore = C.crea_linux(Path(t), sys.executable, app)
            riga = next(r for r in lanciatore.read_text(encoding="utf-8").splitlines() if r.startswith("Exec="))
            # Lettura secondo la specifica freedesktop, nei due livelli: prima il valore
            # stringa (\\ diventa \), poi gli argomenti tra "" con \\ \" \` \$ protetti.
            import re
            valore = re.sub(r"\\(.)", lambda m: {"s": " ", "n": "\n", "t": "\t", "r": "\r"}.get(
                m.group(1), m.group(1) if m.group(1) == "\\" else "\\" + m.group(1)), riga[5:])
            argomenti = [re.sub(r'\\([\\"`$])', r"\1", m).replace("%%", "%")
                         for m in re.findall(r'"((?:[^"\\]|\\.)*)"', valore)]
            self.assertEqual(argomenti, [sys.executable, str(app)])

    def test_comando_windows_protegge_gli_apici(self):
        import crea_collegamento as C
        argv = C.comando_windows(Path(r"C:\Users\a\Desktop\x.lnk"), r"C:\Py\pythonw.exe",
                                 Path(r"C:\Skill dell'avvocato\app.py"))
        self.assertEqual(argv[:4], ["powershell", "-NoProfile", "-NonInteractive", "-Command"])
        self.assertIn("'\"C:\\Skill dell''avvocato\\app.py\"'", argv[4])

    @unittest.skipUnless(os.name == "nt", "solo Windows")
    def test_windows_crea_il_collegamento(self):
        import crea_collegamento as C
        with tempfile.TemporaryDirectory() as t:
            app = self._app_finta(Path(t))
            dest = C.crea_windows(Path(t), sys.executable, app)
            self.assertTrue(dest.exists())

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

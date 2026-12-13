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


if __name__ == "__main__":
    unittest.main()

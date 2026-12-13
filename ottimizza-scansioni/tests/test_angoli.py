"""Angoli indicati a mano con angoli.py: file accanto alla foto, letto da ottimizza.py."""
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
    import cv2
    import numpy as np
    from PIL import Image
    import angoli
    import ottimizza
    MANCA = None
except ImportError as e:  # pragma: no cover
    MANCA = str(e)


@unittest.skipIf(MANCA, f"dipendenze mancanti: {MANCA}")
class TestAngoliManuali(unittest.TestCase):

    def _foto(self, cartella: Path) -> Path:
        # Tavolo grigio chiaro e foglio bianco con testo: contrasto basso ai bordi.
        img = np.full((1600, 1200, 3), 200, np.uint8)
        cv2.rectangle(img, (300, 250), (900, 1100), (235, 235, 235), -1)
        for y in range(320, 1050, 40):
            cv2.putText(img, "Tribunale di Ravenna 12/03/2026", (330, y), 0, 0.8, (30, 30, 30), 2)
        p = cartella / "foto.jpg"
        Image.fromarray(img[..., ::-1]).save(p, quality=92)
        return p

    def _esegui(self, foto: Path) -> dict:
        uscita = foto.with_name("uscita.pdf")
        with contextlib.redirect_stdout(io.StringIO()):
            codice = ottimizza.main([str(foto), "--uscita", str(uscita), "--senza-ocr"])
        self.assertEqual(codice, 0)
        return json.loads(uscita.with_suffix(".rapporto.json").read_text(encoding="utf-8"))

    def test_angoli_manuali_usati(self):
        with tempfile.TemporaryDirectory() as t:
            foto = self._foto(Path(t))
            # Ordine volutamente mescolato: il programma li riordina.
            angoli.file_angoli(foto).write_text(json.dumps(
                {"angoli": [[900, 1100], [300, 250], [300, 1100], [900, 250]]}), encoding="utf-8")
            prima = foto.read_bytes()
            pag = self._esegui(foto)["pagine"][0]
            self.assertEqual(pag["prospettiva"], "manuale")
            w, h = pag["pixel"]
            self.assertAlmostEqual(h / w, 850 / 600, delta=0.03)
            self.assertEqual(foto.read_bytes(), prima, "la foto originale è stata modificata")

    def test_file_angoli_rovinato_ignorato(self):
        with tempfile.TemporaryDirectory() as t:
            foto = self._foto(Path(t))
            angoli.file_angoli(foto).write_text("{non valido", encoding="utf-8")
            self.assertIsNone(angoli.leggi_angoli(foto))
            pag = self._esegui(foto)["pagine"][0]
            self.assertNotEqual(pag["prospettiva"], "manuale")

    def test_senza_argomenti_solo_uso(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(angoli.main([]), 2)
        self.assertIn("Uso", out.getvalue())


if __name__ == "__main__":
    unittest.main()

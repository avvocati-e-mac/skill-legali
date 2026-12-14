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
            angoli.salva_angoli(foto, [[900, 1100], [300, 250], [300, 1100], [900, 250]], 1200, 1600)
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
            punti, avviso = angoli.leggi_angoli(foto)
            self.assertIsNone(punti)
            self.assertIn("illeggibile", avviso)
            pag = self._esegui(foto)["pagine"][0]
            self.assertNotEqual(pag["prospettiva"], "manuale")

    def test_angoli_degeneri_rifiutati(self):
        """Punti coincidenti, fuori dalla foto, NaN o non convessi: non si usano, con avviso."""
        casi = {
            "coincidenti": [[300, 250], [300, 250], [900, 1100], [300, 1100]],
            "fuori": [[300, 250], [90000, 250], [900, 1100], [300, 1100]],
            "nan": [[300, 250], [float("nan"), 250], [900, 1100], [300, 1100]],
            "piccolo": [[300, 250], [320, 250], [320, 270], [300, 270]],
        }
        for nome, punti in casi.items():
            with self.subTest(nome), tempfile.TemporaryDirectory() as t:
                foto = self._foto(Path(t))
                angoli.salva_angoli(foto, punti, 1200, 1600)
                pag = self._esegui(foto)["pagine"][0]
                self.assertNotEqual(pag["prospettiva"], "manuale")
                self.assertTrue(any("angoli indicati a mano non usati" in a for a in pag["avvisi"]))

    def test_angoli_un_po_fuori_dalla_foto_accettati(self):
        """Prova reale: nelle scansioni del telefono il foglio esce dall'inquadratura.
        Angoli fino al 20% fuori dalla foto si usano; la parte mancante resta bianca."""
        with tempfile.TemporaryDirectory() as t:
            foto = self._foto(Path(t))
            angoli.salva_angoli(foto, [[-150, 250], [900, 250], [900, 1100], [-150, 1100]], 1200, 1600)
            pag = self._esegui(foto)["pagine"][0]
            self.assertEqual(pag["prospettiva"], "manuale", pag["avvisi"])

    def test_angoli_fuori_parte_mancante_bianca_niente_falso_colore(self):
        """Astra: col bordo ripetuto pochi pixel rossi sul margine diventavano una striscia
        e la pagina finiva a colori. La parte fuori dalla foto deve essere bianca."""
        with tempfile.TemporaryDirectory() as t:
            img = np.full((1600, 1200, 3), 245, np.uint8)
            for y in range(200, 1400, 60):
                cv2.putText(img, "Tribunale di Ravenna 12/03/2026", (60, y), 0, 1.2, (20, 20, 20), 3)
            img[800:810, 0:2] = (20, 20, 230)   # pochi pixel rossi proprio sul bordo
            foto = Path(t) / "bordo.jpg"
            Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB)).save(foto, quality=95)
            angoli.salva_angoli(foto, [[-200, 0], [1199, 0], [1199, 1599], [-200, 1599]], 1200, 1600)
            pag = self._esegui(foto)["pagine"][0]
            self.assertEqual(pag["prospettiva"], "manuale", pag["avvisi"])
            self.assertEqual(pag["modalita"], "bn")

    def test_proposta_senza_foglio_trovato_non_taglia(self):
        """Prova reale: Invio senza spostare i cerchi tagliava il 10% per lato.
        Se il foglio non si trova, la proposta è la foto intera ed è accettata."""
        rgb = np.full((1600, 1200, 3), 255, np.uint8)
        q = angoli._proposta(rgb)
        self.assertEqual(q, [[0.0, 0.0], [1200.0, 0.0], [1200.0, 1600.0], [0.0, 1600.0]])
        self.assertIsNone(ottimizza.problema_angoli(q, 1200, 1600, np, cv2))

    def test_avviso_se_gli_angoli_tagliano_il_testo(self):
        """Prova reale: un riquadro rientrato tagliava titoli ed etichette senza avvisi."""
        import json as _j
        sys.path.insert(0, str(QUI))
        import make_fixture as F
        with tempfile.TemporaryDirectory() as t:
            F.genera(Path(t), ["prospettiva"])
            foto = Path(t) / "prospettiva" / "ingresso.jpg"
            meta = _j.loads((Path(t) / "prospettiva" / "meta.json").read_text())
            q = np.array(meta["angoli_pagina_in_ingresso"], float)
            w, h = Image.open(foto).size
            angoli.salva_angoli(foto, q.tolist(), w, h)
            pag = self._esegui(foto)["pagine"][0]
            self.assertFalse(any("passa su segni scuri" in a for a in pag["avvisi"]), pag["avvisi"])
            stretti = (q.mean(0) + (q - q.mean(0)) * 0.8).tolist()
            angoli.file_angoli(foto).unlink()
            for f in foto.parent.glob("uscita*"):
                f.unlink()   # le uscite esistenti si rifiutano: si riparte puliti
            angoli.salva_angoli(foto, stretti, w, h)
            pag = self._esegui(foto)["pagine"][0]
            self.assertEqual(pag["prospettiva"], "manuale")
            self.assertTrue(any("passa su segni scuri" in a for a in pag["avvisi"]), pag["avvisi"])

    def test_modulo_con_margini_normali_nessun_falso_allarme(self):
        """Righe di un modulo fino al 6% dal bordo, angoli giusti: nessun avviso.
        Limite dichiarato: righe a meno del 3% dal bordo danno un falso allarme."""
        img = np.full((1600, 1200, 3), 245, np.uint8)
        for y in range(100, 1500, 60):
            cv2.line(img, (72, y), (1128, y), (30, 30, 30), 2)
        for x in (72, 600, 1128):
            cv2.line(img, (x, 100), (x, 1480), (30, 30, 30), 2)
        foglio = np.array([[0, 0], [1200, 0], [1200, 1600], [0, 1600]], float)
        self.assertLessEqual(ottimizza.testo_fuori_dagli_angoli(img, foglio, np, cv2),
                             ottimizza.SOGLIA_TESTO_FUORI)

    def test_angoli_salvati_visibili_e_togliibili(self):
        """Prova reale: l'utente non trovava il file degli angoli. La finestra riparte dagli
        angoli salvati e un pulsante li toglie."""
        import tkinter
        import app
        with tempfile.TemporaryDirectory() as t:
            foto = self._foto(Path(t))
            salvati = [[300.0, 250.0], [900.0, 250.0], [900.0, 1100.0], [300.0, 1100.0]]
            angoli.salva_angoli(foto, salvati, 1200, 1600)
            self.assertEqual(app.file_con_angoli([str(foto), t]), [foto])
            originale = tkinter.Tk.mainloop
            tkinter.Tk.mainloop = lambda self: (self.update(), self.focus_force(), self.update(),
                                                self.event_generate("<Return>", when="now"), self.update())
            try:
                punti, w, h = angoli.scegli(foto)
            except tkinter.TclError as e:   # pragma: no cover - senza schermo
                self.skipTest(f"finestra non disponibile: {e}")
            finally:
                tkinter.Tk.mainloop = originale
            for p, q in zip(punti, salvati):
                self.assertAlmostEqual(p[0], q[0], delta=3)
                self.assertAlmostEqual(p[1], q[1], delta=3)
            self.assertEqual(angoli.togli_angoli([foto]), 1)
            self.assertFalse(angoli.file_angoli(foto).exists())
            self.assertEqual(app.file_con_angoli([str(foto)]), [])
            self.assertTrue(foto.exists())   # la foto resta

    def test_file_senza_impronta_o_malformato_non_usato(self):
        for contenuto in ({"angoli": [[300, 250], [900, 250], [900, 1100], [300, 1100]]},
                          {"angoli": [[300, 250], [900, 250], [900, 1100], [300, 1100]], "foto": "errata"}):
            with self.subTest(contenuto), tempfile.TemporaryDirectory() as t:
                foto = self._foto(Path(t))
                angoli.file_angoli(foto).write_text(json.dumps(contenuto), encoding="utf-8")
                punti, avviso = angoli.leggi_angoli(foto)
                self.assertIsNone(punti)
                self.assertIn("impronta", avviso)
                self.assertNotEqual(self._esegui(foto)["pagine"][0]["prospettiva"], "manuale")

    def test_ordinamento_senza_doppioni(self):
        """Quadrato ruotato di 45 gradi: prima l'ordinamento poteva scegliere due volte un punto."""
        rombo = np.array([[500, 100], [900, 500], [500, 900], [100, 500]], np.float32)
        for giro in range(4):
            o = ottimizza._ordina_angoli(np.roll(rombo, giro, axis=0), np)
            self.assertEqual(len({tuple(x) for x in o.tolist()}), 4)

    def test_angoli_di_altra_foto_non_usati(self):
        with tempfile.TemporaryDirectory() as t:
            foto = self._foto(Path(t))
            img = np.asarray(Image.open(foto))
            angoli.salva_angoli(foto, [[300, 250], [900, 250], [900, 1100], [300, 1100]],
                                img.shape[1], img.shape[0])
            self.assertIsNotNone(angoli.leggi_angoli(foto)[0])
            Image.fromarray(img[::-1].copy()).save(foto, quality=92)   # foto sostituita
            punti, avviso = angoli.leggi_angoli(foto)
            self.assertIsNone(punti)
            self.assertIn("versione diversa", avviso)
            pag = self._esegui(foto)["pagine"][0]
            self.assertNotEqual(pag["prospettiva"], "manuale")

    def test_senza_argomenti_solo_uso(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(angoli.main([]), 2)
        self.assertIn("Uso", out.getvalue())


if __name__ == "__main__":
    unittest.main()

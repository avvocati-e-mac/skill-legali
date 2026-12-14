"""Ombre colorate (PREREGISTRAZIONE-ombre.md): criteri O1–O4 sulle pagine di verifica."""
import sys
import unittest
from pathlib import Path

QUI = Path(__file__).resolve().parent
sys.path.insert(0, str(QUI.parent / "ottimizza-scansioni" / "scripts"))
sys.path.insert(0, str(QUI))

try:
    import fixture_ombre as FO
    import numpy as np
    import ottimizza
    MANCA = None
except ImportError as e:  # pragma: no cover
    MANCA = str(e)


@unittest.skipIf(MANCA, f"dipendenze mancanti: {MANCA}")
class TestOmbreColorate(unittest.TestCase):
    """Prova reale: l'ombra gialla di una foto del telefono faceva risultare ogni pagina
    «a colori», con un file più pesante dell'originale."""

    @classmethod
    def setUpClass(cls):
        cls.m = ottimizza._importa_dipendenze()
        cls.esiti = {}
        for tipo in ("testo", "timbro"):
            for s in FO.VERIFICA:
                c = FO.pagina_con_ombra(s, tipo)
                corr = ottimizza.correggi_luce(c["ingresso"], cls.m)
                cls.esiti[tipo, s] = {
                    "classe": ottimizza.classifica_pagina(corr, cls.m, 0.01),
                    "croma_ombra": FO.croma_ombra(corr, c),
                    "timbro": (FO.croma_timbro(corr, c) / FO.croma_timbro(c["verita"], c)
                               if tipo == "timbro" else None),
                    "evidenziatore": (FO.croma_zona(corr, c, "evidenziatore")
                                      / FO.croma_zona(c["verita"], c, "evidenziatore")
                                      if tipo == "timbro" else None),
                    "rumore": FO.rumore_ombra(corr, c)}

    def _di(self, tipo):
        return [v for (t, _), v in self.esiti.items() if t == tipo]

    def test_o1_niente_falso_colore(self):
        self.assertGreaterEqual(sum(v["classe"] != "colore" for v in self._di("testo")), 11)

    def test_o2_il_colore_vero_resta(self):
        self.assertEqual(sum(v["classe"] == "colore" for v in self._di("timbro")), 12)

    def test_o3_ombra_neutralizzata(self):
        self.assertGreaterEqual(sum(v["croma_ombra"] <= 6 for v in self._di("testo")), 11)

    def test_riquadri_colorati_estesi_conservano_il_colore(self):
        """Astra (non preregistrato): un'intestazione gialla e una fascia blu venivano scambiate
        per tinta della carta e perdevano tutto il colore. Devono conservarne almeno l'80%."""
        import cv2
        import numpy as np
        img = np.full((1600, 1200, 3), 245, np.uint8)
        for y in range(500, 1500, 50):
            cv2.putText(img, "Tribunale di Ravenna 12/03/2026", (80, y), 0, 1.2, (25, 25, 25), 3)
        img[60:260, 60:1140] = (60, 220, 250)
        img[300:420, 60:1140] = (200, 90, 30)
        corr = ottimizza.correggi_luce(img, self.m)

        def croma(b, y0, y1):
            lab = cv2.cvtColor(b, cv2.COLOR_BGR2LAB).astype(float)
            return float(np.median(np.hypot(lab[y0:y1, 300:900, 1] - 128, lab[y0:y1, 300:900, 2] - 128)))
        for y0, y1 in ((100, 220), (320, 400)):
            self.assertGreaterEqual(croma(corr, y0, y1), 0.8 * croma(img, y0, y1))
        # Giallo scuro (ocra): per colore e luminosità sembra un'ombra, ma ha bordi netti
        for ocra in ((130, 180, 200), (150, 200, 220)):
            img[60:260, 60:1140] = ocra
            corr = ottimizza.correggi_luce(img, self.m)
            self.assertGreaterEqual(croma(corr, 100, 220), 0.8 * croma(img, 100, 220), ocra)
        # Ocra dentro una cornice nera larga: resta protetta anche lì
        img[60:260, 60:1140] = (130, 180, 200)
        img[:40, :] = img[-40:, :] = 15
        img[:, :40] = img[:, -40:] = 15
        corr = ottimizza.correggi_luce(img, self.m)
        self.assertGreaterEqual(croma(corr, 100, 220), 0.8 * croma(img, 100, 220), "ocra in cornice")

    def test_riquadro_nero_dentro_l_ombra_non_blocca_la_correzione(self):
        """Astra: un riquadro nero dentro un'ombra morbida bloccava la correzione di tutta l'ombra."""
        c = FO.pagina_con_ombra(FO.VERIFICA[0], "testo")
        img = c["ingresso"].copy()
        ys, xs = (c["peso"] > 0.9).nonzero()
        cy, cx = int(ys.mean()), int(xs.mean())
        # Riquadro nero «fotografato»: l'ombra lo tinge in proporzione alla sua luce
        img[cy - 60:cy + 60, cx - 150:cx + 150] = (img[cy - 60:cy + 60, cx - 150:cx + 150] * 0.12).astype(img.dtype)
        corr = ottimizza.correggi_luce(img, self.m)
        self.assertLessEqual(FO.croma_ombra(corr, c), 6)
        self.assertNotEqual(ottimizza.classifica_pagina(corr, self.m, 0.01), "colore")

    def test_cornice_nera_non_blocca_la_correzione(self):
        """Astra: una cornice nera larga intorno alla pagina escludeva anche la carta interna."""
        c = FO.pagina_con_ombra(FO.VERIFICA[0], "testo")
        img = c["ingresso"].copy()
        h, w = img.shape[:2]
        cornice = np.zeros((h, w), bool)
        cornice[:150, :] = cornice[-150:, :] = True
        cornice[:, :150] = cornice[:, -150:] = True
        img[cornice] = (img[cornice] * 0.12).astype(img.dtype)
        corr = ottimizza.correggi_luce(img, self.m)
        self.assertLessEqual(FO.croma_ombra(corr, c), 6)
        self.assertNotEqual(ottimizza.classifica_pagina(corr, self.m, 0.01), "colore")

    def test_evidenziatore_conserva_il_colore(self):
        """Non preregistrato (Astra): almeno l'80% del croma dell'evidenziatore."""
        self.assertEqual(sum(v["evidenziatore"] >= 0.8 for v in self._di("timbro")), 12)

    def test_rumore_non_amplificato(self):
        """Non preregistrato (Astra): carta in ombra quasi neutra anche nei punti peggiori."""
        self.assertTrue(all(v["rumore"] <= 8 for v in self.esiti.values()),
                        [round(v["rumore"], 1) for v in self.esiti.values()])

    def test_o4_il_timbro_conserva_il_colore(self):
        self.assertEqual(sum(v["timbro"] >= 0.8 for v in self._di("timbro")), 12)


if __name__ == "__main__":
    unittest.main()

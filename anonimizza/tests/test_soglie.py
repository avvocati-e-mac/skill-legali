# -*- coding: utf-8 -*-
"""Soglie minime del motore sul corpus sintetico di sviluppo (livelli B e C).
Se una modifica le abbassa, il test fallisce: i valori misurati sono in TEST-REPORT.md."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import misura  # noqa: E402

SOGLIE = {
    # formato: (richiamo per entità, copertura dell'analisi)
    "docx": (0.995, 0.90),
    "pagine.md": (0.995, 0.88),
    "md": (0.995, 0.88),
}


class Soglie(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # 90 documenti: i 9 modelli con dieci identità diverse ciascuno
        cls.ris = misura.esegui(misura.carica(), "sviluppo", list(range(1, 91)))

    def test_richiamo_e_copertura(self):
        for formato, (richiamo, copertura) in SOGLIE.items():
            a = self.ris[formato]
            with self.subTest(formato=formato):
                self.assertFalse(a["errori"], a["errori"])
                self.assertGreaterEqual(a["richiamo_entita"], richiamo, a["residui"])
                self.assertGreaterEqual(a["copertura"], copertura)

    def test_nessuna_sostituzione_eccessiva(self):
        for formato, a in self.ris.items():
            with self.subTest(formato=formato):
                self.assertGreaterEqual(a["negativi"][0], a["negativi"][1] - 5)  # 5 città-sede ambigue, vedi HANDOFF


if __name__ == "__main__":
    unittest.main()

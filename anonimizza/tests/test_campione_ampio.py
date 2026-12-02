# -*- coding: utf-8 -*-
"""Difetti emersi allargando il corpus a 90 documenti e con il modello locale (livello D).
Dati inventati."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from valutazione import carica_motore  # noqa: E402

M = carica_motore()


def trovati(t):
    return [(x[2], x[3]) for x in M.rileva(t)]


class CampioneAmpio(unittest.TestCase):
    def test_fisso_a_otto_cifre(self):
        self.assertIn(("[telefono]", "02 519974"), trovati("conduttore 02 519974, fine"))

    def test_iban_e_telefono_spezzati_dall_a_capo_di_docling(self):
        self.assertIn(("[IBAN]", "IT64 A653 7810\n3500 0009 5572 497"),
                      trovati("IBAN IT64 A653 7810\n3500 0009 5572 497, conto"))
        self.assertIn(("[telefono]", "006\n4081 091"), trovati("tel. 006\n4081 091 ok"))

    def test_numero_di_sentenza_non_e_un_telefono(self):
        self.assertEqual(trovati("Cass. pen., sez. VI, n. 34567/2021"), [])

    def test_nomi_in_maiuscolo_dal_modello(self):
        self.assertEqual(M._iniziali("CHIARA"), "Chiara")
        self.assertEqual(M._iniziali("D'ANGELO"), "D'Angelo")
        self.assertEqual(M._iniziali("E.C."), "E.C.")

    def test_cognome_dopo_etichetta_anche_se_e_una_citta(self):
        self.assertIn("Ferrara", M._candidati_e_dubbi([(0, "Cognome: Ferrara; Nome: Laura")])[0])

    def test_cognome_in_minuscolo_solo_dentro_email_resta_da_classificare(self):
        dubbi = M._candidati_e_dubbi([(0, "Si procede con il teste presente in aula oggi. Rinaldi risponde. "
                                          "Scrivere a g.rinaldi@studio.it")])[2]
        self.assertIn("Rinaldi", dubbi)

    def test_varianti_ocr_di_cognomi_composti(self):
        p = [{"cognome": "De Luca", "fittizio": "Mevio"}, {"cognome": "D'Angelo", "fittizio": "Caio"}]
        v = {w for w, _, _ in M.varianti_ocr("De Lucl e D'Angel0 firmano.", p)}
        self.assertEqual(v, {"De Lucl", "D'Angel0"})


if __name__ == "__main__":
    unittest.main()

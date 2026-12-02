# -*- coding: utf-8 -*-
"""Il file anonimizza.skill deve contenere esattamente i sorgenti della skill."""
import unittest
import zipfile
from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent
SKILL = RADICE / "anonimizza"
ARCHIVIO = RADICE / "anonimizza.skill"


class Archivio(unittest.TestCase):
    def test_archivio_allineato(self):
        attesi = {p.relative_to(RADICE).as_posix(): p.read_bytes() for p in SKILL.rglob("*")
                  if p.is_file() and "__pycache__" not in p.parts and p.name != ".DS_Store"}
        with zipfile.ZipFile(ARCHIVIO) as z:
            trovati = {n: z.read(n) for n in z.namelist() if not n.endswith("/")}
        self.assertEqual(sorted(trovati), sorted(attesi), "rigenera anonimizza.skill con zip -qrD")
        for n, b in attesi.items():
            self.assertEqual(trovati[n], b, n)

    def test_description_sotto_1024(self):
        testo = (SKILL / "SKILL.md").read_text(encoding="utf-8").split("---")[1]
        righe, dentro = [], False
        for r in testo.splitlines():
            if r.startswith("description:"):
                dentro = True
                continue
            if dentro and r.startswith("  "):
                righe.append(r.strip())
            elif dentro:
                break
        self.assertLessEqual(len(" ".join(x for x in righe if x)), 1024)


if __name__ == "__main__":
    unittest.main()

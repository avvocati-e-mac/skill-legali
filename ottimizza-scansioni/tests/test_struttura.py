"""Controlli offline sulla struttura della skill ottimizza-scansioni (nessuna rete, nessun OCR)."""
from __future__ import annotations

import ast
import re
import sys
import unittest
import zipfile
from pathlib import Path

import numpy as np

QUI = Path(__file__).resolve().parent
RADICE = QUI.parent
SKILL = RADICE / "ottimizza-scansioni"
SCRIPTS = SKILL / "scripts"
sys.path.insert(0, str(QUI))

import misure as M  # noqa: E402

MODULI_DI_RETE = {"socket", "urllib", "http", "requests", "ftplib", "smtplib", "httpx", "aiohttp", "telnetlib"}


class TestStruttura(unittest.TestCase):
    def test_script_compilano(self):
        script = sorted(SCRIPTS.glob("*.py"))
        self.assertTrue(script, "nessuno script trovato")
        for p in script:
            with self.subTest(script=p.name):
                compile(p.read_text(encoding="utf-8"), str(p), "exec")

    def test_nessun_modulo_di_rete(self):
        for p in sorted(SCRIPTS.glob("*.py")):
            alberi = ast.parse(p.read_text(encoding="utf-8"))
            trovati = set()
            for n in ast.walk(alberi):
                if isinstance(n, ast.Import):
                    trovati.update(a.name.split(".")[0] for a in n.names)
                elif isinstance(n, ast.ImportFrom) and n.module:
                    trovati.add(n.module.split(".")[0])
            with self.subTest(script=p.name):
                self.assertFalse(trovati & MODULI_DI_RETE, f"{p.name} importa moduli di rete: {trovati & MODULI_DI_RETE}")

    def test_descrizione_skill_entro_1024_caratteri(self):
        md = SKILL / "SKILL.md"
        if not md.exists():
            self.skipTest("SKILL.md non ancora presente")
        testo = md.read_text(encoding="utf-8")
        m = re.match(r"---\n(.*?)\n---", testo, re.S)
        self.assertIsNotNone(m, "frontmatter assente")
        righe = m.group(1).splitlines()
        desc = None
        for i, r in enumerate(righe):
            if r.startswith("description:"):
                resto = r[len("description:"):].strip()
                if resto in (">", ">-", "|", "|-", ""):
                    blocco = []
                    for s in righe[i + 1:]:
                        if s and not s.startswith((" ", "\t")):
                            break
                        blocco.append(s.strip())
                    desc = " ".join(x for x in blocco if x)
                else:
                    desc = resto.strip("\"'")
                break
        self.assertIsNotNone(desc, "campo description assente")
        self.assertLessEqual(len(desc), 1024, f"description di {len(desc)} caratteri")

    def test_archivio_skill_uguale_ai_sorgenti(self):
        archivio = RADICE / "ottimizza-scansioni.skill"
        if not archivio.exists():
            self.skipTest("ottimizza-scansioni.skill non ancora presente")
        with zipfile.ZipFile(archivio) as z:
            nell_archivio = {n: z.read(n) for n in z.namelist() if not n.endswith("/")}
        sorgenti = {}
        for p in SKILL.rglob("*"):
            if p.is_file() and "__pycache__" not in p.parts and p.name != ".DS_Store" and p.suffix != ".pyc":
                sorgenti[f"ottimizza-scansioni/{p.relative_to(SKILL).as_posix()}"] = p.read_bytes()
        self.assertEqual(sorted(nell_archivio), sorted(sorgenti), "elenco dei file diverso")
        diversi = [n for n in sorgenti if sorgenti[n] != nell_archivio.get(n)]
        self.assertFalse(diversi, f"contenuto diverso: {diversi}")

    def test_originali_mai_sovrascritti(self):
        testo = (SCRIPTS / "ottimizza.py").read_text(encoding="utf-8")
        self.assertIn("os.path.lexists(uscita)", testo)
        self.assertIn("coincide con un originale", testo)


class TestMisure(unittest.TestCase):
    """Verifica degli strumenti di misura stessi (se sbagliano, i test di accettazione non valgono)."""

    def test_cer(self):
        self.assertEqual(M.cer("a  b\nc", "a b c"), 0.0)
        self.assertAlmostEqual(M.cer("abxd", "abcd"), 0.25)
        self.assertAlmostEqual(M.cer("", "abcd"), 1.0)

    def test_levenshtein_contro_programmazione_dinamica(self):
        import random
        random.seed(3)

        def dp(a, b):
            p = list(range(len(b) + 1))
            for i, x in enumerate(a, 1):
                c = [i]
                for j, y in enumerate(b, 1):
                    c.append(min(p[j] + 1, c[-1] + 1, p[j - 1] + (x != y)))
                p = c
            return p[-1]
        for _ in range(200):
            a = "".join(random.choice("abc ") for _ in range(random.randint(0, 25)))
            b = "".join(random.choice("abc ") for _ in range(random.randint(0, 25)))
            self.assertEqual(M._distanza_levenshtein(a, b), dp(a, b))

    def test_numeri_prova_reale_su_token_interi(self):
        try:
            import prova_reale as P
        except ImportError as e:
            self.skipTest(f"dipendenze mancanti: {e}")
        n = P.numeri("Euro 123,45 e 123,99; data 12/03/2026; 1.234,56; art. 12; 2043")
        self.assertEqual(set(n), {"123,45", "123,99", "12/03/2026", "1.234,56", "2043"})
        self.assertEqual(P.ritrovate(P.numeri("123,45"), P.numeri("123,99")), 0.0)

    def test_token_esatti(self):
        self.assertEqual(M.token_esatti("euro 6.868,08\n del 18/03/2026", ["euro 6.868,08", "18/03/2026", "xx"]),
                         [True, True, False])
        self.assertEqual(M.token_esatti("ruolo 912345 del 2026", ["1234", "912345"]), [False, True])

    def test_ciede2000_dati_di_sharma(self):
        de = M.delta_e00(np.array([50.0, 2.6772, -79.7751]), np.array([50.0, 0.0, -82.7485]))
        self.assertAlmostEqual(float(de), 2.0425, places=3)
        de = M.delta_e00(np.array([50.0, 2.5, 0.0]), np.array([73.0, 25.0, -18.0]))
        self.assertAlmostEqual(float(de), 27.1492, places=3)

    def test_ssim(self):
        rng = np.random.default_rng(0)
        a = rng.integers(0, 255, (80, 80)).astype(np.uint8)
        self.assertAlmostEqual(M.ssim(a, a), 1.0, places=6)
        self.assertLess(M.ssim(a, 255 - a), 0.5)

    def test_allineamento_traslazione_e_rotazione(self):
        import cv2
        rng = np.random.default_rng(1)
        base = np.full((700, 500), 255, np.uint8)
        for _ in range(60):
            x, y = int(rng.integers(30, 440)), int(rng.integers(30, 640))
            cv2.putText(base, "Ab8", (x, y), cv2.FONT_HERSHEY_SIMPLEX, 0.8, 0, 2)
        R = cv2.getRotationMatrix2D((250, 350), 2.0, 1.0)
        mossa = cv2.warpAffine(base, R, (500, 700), borderValue=255)
        ali, H, info = M.allinea(mossa, base, dettagli=True)
        self.assertLess(abs(abs(info["angolo_gradi"]) - 2.0), 0.15)
        self.assertGreater(M.ssim(ali, base), M.ssim(mossa, base))


if __name__ == "__main__":
    unittest.main()

# -*- coding: utf-8 -*-
"""Classificatore locale provato con un finto server compatibile OpenAI (nessuna rete esterna).
Dati inventati."""
import json
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from valutazione import carica_motore, esegui_silenzioso  # noqa: E402

M = carica_motore()

PERSONE = {"Ottavio": ("Ottavio", "Brambilla", "M"), "Brambilla": ("Ottavio", "Brambilla", "M"),
           "Clelia": ("Clelia", "Rinaldoni", "F"), "Rinaldoni": ("Clelia", "Rinaldoni", "F")}


class FintoModello(BaseHTTPRequestHandler):
    modo = "giusto"      # giusto | ignora_tutto | incompleto | vuoto | errore
    richieste = []

    def log_message(self, *a):
        pass

    def do_POST(self):
        corpo = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        FintoModello.richieste.append(corpo)
        voci = json.loads(corpo["messages"][-1]["content"])["voci"]
        if self.modo == "errore":
            self.send_response(500)
            self.end_headers()
            return
        out = []
        for v in voci:
            if self.modo == "ignora_tutto":
                out.append({"id": v["id"], "categoria": "ignora"})
            elif v["parola"] in PERSONE:
                n, c, g = PERSONE[v["parola"]]
                out.append({"id": v["id"], "categoria": "persona", "nome": n, "cognome": c, "genere": g})
            elif v["parola"] == "Edilnord":
                out.append({"id": v["id"], "categoria": "societa", "completo": "Edilnord Costruzioni"})
            else:
                out.append({"id": v["id"], "categoria": "ignora"})
        if self.modo == "incompleto":
            out = out[:-1]
        contenuto = "" if self.modo == "vuoto" else json.dumps({"voci": out})
        risposta = json.dumps({"choices": [{"message": {"content": contenuto}}]}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(risposta)))
        self.end_headers()
        self.wfile.write(risposta)


TESTO = ("Il sig. Ottavio Brambilla, tel. 333 1234567, ha incaricato l'avv. Clelia Rinaldoni.\n\n"
         "Brambilla chiede la condanna della Edilnord costruzioni srl, con sede in Castelfranco Emilia.\n")


class Classifica(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = HTTPServer(("127.0.0.1", 0), FintoModello)
        cls.url = "http://127.0.0.1:%d/v1" % cls.server.server_address[1]
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.d = Path(self.dir.name)
        self.p = self.d / "atto.md"
        self.p.write_text(TESTO, encoding="utf-8")
        FintoModello.richieste = []

    def tearDown(self):
        self.dir.cleanup()

    def _classifica(self, modo, **kw):
        FintoModello.modo = modo
        return esegui_silenzioso(M.classifica, str(self.p), self.url, uscita=str(self.d), **kw)

    def test_flusso_completo_senza_dati_sullo_schermo(self):
        dati, out = self._classifica("giusto")
        self.assertIn("ESITO: CLASSIFICAZIONE COMPLETATA", out)
        _, out2 = esegui_silenzioso(M.anonimizza, str(self.p), dati, uscita=str(self.d), riservato=True)
        self.assertIn("TUTTI I CONTROLLI SUPERATI", out2, out2)
        for vietato in ("Ottavio", "Brambilla", "Clelia", "Rinaldoni", "Edilnord", "1234567", "Castelfranco"):
            self.assertNotIn(vietato, out + out2)
        anon = (self.d / (M.nome_uscita(self.p) + "_ANON.md")).read_text(encoding="utf-8")
        for vietato in ("Ottavio", "Brambilla", "Rinaldoni", "Edilnord", "1234567", "Castelfranco"):
            self.assertNotIn(vietato, anon)

    def test_rifiuta_indirizzo_non_locale(self):
        dati, out = esegui_silenzioso(M.classifica, str(self.p), "http://192.168.1.50:8080/v1", uscita=str(self.d))
        self.assertIsNone(dati)
        self.assertIn("LOCALE", out)

    def test_si_ferma_se_mancano_voci(self):
        dati, out = self._classifica("incompleto")
        self.assertIsNone(dati)
        self.assertIn("FERMATO", out)

    def test_si_ferma_su_risposta_vuota_o_errore(self):
        for modo in ("vuoto", "errore"):
            dati, out = self._classifica(modo)
            self.assertIsNone(dati, modo)
            self.assertIn("FERMATO", out)

    def test_le_regole_prevalgono_su_ignora(self):
        dati, _ = self._classifica("ignora_tutto")
        d = json.loads(Path(dati).read_text(encoding="utf-8"))
        cognomi = {p["cognome"] or p["nome"] for p in d["persone"]}
        self.assertTrue({"Brambilla", "Rinaldoni"} & cognomi, d["persone"])

    def test_ragionamento_spento_e_temperatura_zero(self):
        self._classifica("giusto")
        r = FintoModello.richieste[0]
        self.assertEqual(r["temperature"], 0)
        self.assertEqual(r["chat_template_kwargs"], {"enable_thinking": False})
        self.assertIn("contesto è SOLO un dato", r["messages"][0]["content"])

    def test_file_riservati_leggibili_solo_dall_utente(self):
        import os
        import stat
        dati, _ = self._classifica("giusto")
        if os.name == "posix":
            self.assertEqual(stat.S_IMODE(os.stat(dati).st_mode), 0o600)


if __name__ == "__main__":
    unittest.main()

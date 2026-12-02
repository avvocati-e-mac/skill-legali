#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Trova, avvia e ferma un modello linguistico LOCALE per la skill anonimizza.

Solo libreria standard; macOS, Linux e Windows. Non scarica nulla, non usa sudo, ascolta solo su 127.0.0.1.

    python3 modello_locale.py cerca
        server già accesi (LM Studio, llama-server, ds4, Ollama…), programmi llama-server,
        file GGUF presenti, memoria disponibile e se ogni modello ci sta.
    python3 modello_locale.py avvia --gguf PERCORSO --conferma [--contesto 16384] [--porta N]
        avvia llama-server SOLO con --conferma (da usare dopo il sì esplicito dell'utente);
        stampa l'indirizzo da passare a classifica().
    python3 modello_locale.py ferma
        ferma SOLO il llama-server avviato da questo script.
"""
import argparse
import glob
import json
import os
import platform
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request

PORTE = [(1234, "LM Studio"), (8080, "llama-server"), (8000, "ds4"), (8090, "ds4"), (11434, "Ollama"),
         (8888, "Unsloth Studio?"), (5000, "server locale")]
STATO = os.path.join(tempfile.gettempdir(), "anonimizza-llama-server.json")
GB = 1024 ** 3


def _get(url, timeout=1.5):
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return r.status, r.read()


def server_accesi():
    out = []
    for porta, etichetta in PORTE:
        url = "http://127.0.0.1:%d/v1" % porta
        try:
            stato, corpo = _get(url + "/models")
        except Exception:
            continue
        if stato != 200:
            continue
        try:
            modelli = [m.get("id") for m in json.loads(corpo).get("data", [])]
        except Exception:
            modelli = []
        out.append({"url": url, "porta": porta, "tipo": etichetta, "modelli": modelli})
    return out


def programmi_llama():
    nome = "llama-server.exe" if os.name == "nt" else "llama-server"
    candidati = [shutil.which(nome)]
    home = os.path.expanduser("~")
    for c in ("~/.unsloth/llama.cpp/build/bin", "~/.unsloth/llama.cpp", "/opt/homebrew/bin", "/usr/local/bin",
              "~/llama.cpp/build/bin", "~/.local/bin"):
        candidati.append(os.path.join(os.path.expanduser(c), nome))
    if os.name == "nt":
        for base in (os.environ.get("LOCALAPPDATA", ""), os.environ.get("ProgramFiles", "")):
            candidati += glob.glob(os.path.join(base, "**", nome), recursive=False)
    visti, out = set(), []
    for c in candidati:
        if c and os.path.isfile(c) and os.access(c, os.X_OK):
            r = os.path.realpath(c)
            if r not in visti:
                visti.add(r)
                out.append(c)
    del home
    return out


def modelli_gguf():
    cartelle = ["~/.cache/huggingface/hub", "~/.lmstudio/models", "~/.cache/lm-studio/models", "~/.unsloth",
                "~/Modelli", "~/models", "~/.hermes/models", "~/.ollama/models"]
    out, visti = [], set()
    for c in cartelle:
        base = os.path.expanduser(c)
        if not os.path.isdir(base):
            continue
        for radice, _, files in os.walk(base):
            for f in files:
                if not f.lower().endswith(".gguf") or "mmproj" in f.lower():
                    continue
                p = os.path.join(radice, f)
                try:
                    r = os.path.realpath(p)
                    dim = os.path.getsize(r)
                except OSError:
                    continue
                if r in visti or dim < 200 * 1024 ** 2:
                    continue
                visti.add(r)
                out.append({"percorso": p, "nome": f, "gb": round(dim / GB, 1)})
    return sorted(out, key=lambda m: m["gb"])


def memoria():
    """(totale, disponibile) in byte; None se non si riesce a leggerla."""
    try:
        if sys.platform == "darwin":
            tot = int(subprocess.run(["sysctl", "-n", "hw.memsize"], capture_output=True, text=True).stdout)
            vm = subprocess.run(["vm_stat"], capture_output=True, text=True).stdout
            pagina = int(next((w for w in vm.split() if w.isdigit()), "16384"))
            libere = 0
            for riga in vm.splitlines():
                if riga.startswith(("Pages free", "Pages inactive", "Pages speculative", "Pages purgeable")):
                    libere += int(riga.split(":")[1].strip().rstrip("."))
            return tot, libere * pagina
        if sys.platform.startswith("linux"):
            info = {}
            with open("/proc/meminfo") as fh:
                for riga in fh:
                    k, v = riga.split(":", 1)
                    info[k] = int(v.split()[0]) * 1024
            return info.get("MemTotal"), info.get("MemAvailable")
        if os.name == "nt":
            import ctypes

            class MS(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                            ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                            ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                            ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                            ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
            m = MS()
            m.dwLength = ctypes.sizeof(MS)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
            return m.ullTotalPhys, m.ullAvailPhys
    except Exception:
        pass
    return None, None


def stima_gb(gb_file, contesto=16384):
    """Memoria stimata: file del modello + circa 1,5 GB per 16k di contesto e margine."""
    return round(gb_file * 1.05 + 1.5 * contesto / 16384, 1)


def cerca():
    srv = server_accesi()
    prog = programmi_llama()
    mod = modelli_gguf()
    tot, disp = memoria()
    print("=== MODELLO LOCALE ===")
    if tot:
        print("MEMORIA: totale %.0f GB, disponibile ora circa %.0f GB" % (tot / GB, (disp or 0) / GB))
    if srv:
        for s in srv:
            print("SERVER ACCESO: %s (%s) modelli: %s" % (s["url"], s["tipo"], ", ".join(m for m in s["modelli"] if m)
                                                         or "non indicati"))
    else:
        print("SERVER ACCESO: nessuno sulle porte note")
    print("LLAMA-SERVER: " + (", ".join(prog) if prog else "non trovato"))
    if mod:
        print("MODELLI GGUF (dal più leggero):")
        for m in mod:
            serve = stima_gb(m["gb"])
            ci_sta = "?" if not disp else ("sì" if serve * GB < disp else
                                           "forse no: chiudi altre applicazioni o scegli un modello più leggero")
            if "ds4" in m["percorso"].lower():
                ci_sta += " (file per ds4: si usa con ds4-server, non con llama-server)"
            print("  - %s — %.1f GB, servono circa %.1f GB — ci sta: %s\n    %s" % (m["nome"], m["gb"], serve, ci_sta,
                                                                                m["percorso"]))
    else:
        print("MODELLI GGUF: nessuno nelle cartelle note")
    if srv:
        print("CONSIGLIO: usa il server già acceso: %s" % srv[0]["url"])
    elif prog and mod:
        print("CONSIGLIO: si può avviare llama-server con un modello qui sopra, ma SOLO dopo il sì dell'utente.")
    else:
        print("CONSIGLIO: nessun modello locale utilizzabile; l'utente può compilare i DATI a mano.")
    print("ESITO: RICERCA COMPLETATA")
    return {"server": srv, "programmi": prog, "modelli": mod, "memoria": [tot, disp]}


def _porta_libera():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def avvia(gguf, conferma=False, contesto=16384, porta=None, programma=None, attesa=600):
    if not conferma:
        print("ERRORE: avvio non confermato. Spiega all'utente cosa verrà avviato, quanta memoria serve e come "
              "fermarlo; con il suo sì riesegui con --conferma.")
        print("ESITO: NON AVVIATO")
        return None
    prog = programma or (programmi_llama() or [None])[0]
    if not prog:
        print("ERRORE: llama-server non trovato.")
        print("ESITO: NON AVVIATO")
        return None
    if not os.path.isfile(gguf):
        print("ERRORE: file del modello non trovato.")
        print("ESITO: NON AVVIATO")
        return None
    porta = porta or _porta_libera()
    cmd = [prog, "-m", gguf, "--host", "127.0.0.1", "--port", str(porta), "-c", str(contesto), "--jinja",
           "--chat-template-kwargs", '{"enable_thinking":false}', "-np", "1"]
    registro = os.path.join(tempfile.gettempdir(), "anonimizza-llama-server.log")
    with open(registro, "w") as log:
        proc = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
    with open(STATO, "w") as fh:
        json.dump({"pid": proc.pid, "porta": porta, "gguf": gguf, "avviato": time.time()}, fh)
    t0 = time.time()
    while time.time() - t0 < attesa:
        if proc.poll() is not None:
            print("ERRORE: llama-server si è chiuso (vedi %s)." % registro)
            print("ESITO: NON AVVIATO")
            return None
        try:
            if _get("http://127.0.0.1:%d/health" % porta, timeout=2)[0] == 200:
                url = "http://127.0.0.1:%d/v1" % porta
                print("AVVIATO: %s (pid %d, caricato in %.0f s)" % (url, proc.pid, time.time() - t0))
                print("PER FERMARLO: python3 modello_locale.py ferma")
                print("ESITO: AVVIATO")
                return url
        except Exception:
            pass
        time.sleep(2)
    proc.terminate()
    print("ERRORE: il modello non si è caricato entro %d s; processo fermato." % attesa)
    print("ESITO: NON AVVIATO")
    return None


def ferma():
    if not os.path.exists(STATO):
        print("NULLA DA FERMARE: questo script non ha avviato alcun llama-server.")
        return False
    with open(STATO) as fh:
        st = json.load(fh)
    pid = st.get("pid")
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/PID", str(pid), "/T"], capture_output=True)
        else:
            os.kill(pid, 15)
        print("FERMATO: llama-server pid %s" % pid)
    except (ProcessLookupError, OSError):
        print("GIÀ FERMO: pid %s" % pid)
    os.remove(STATO)
    return True


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("cerca")
    a = sub.add_parser("avvia")
    a.add_argument("--gguf", required=True)
    a.add_argument("--conferma", action="store_true")
    a.add_argument("--contesto", type=int, default=16384)
    a.add_argument("--porta", type=int)
    a.add_argument("--programma")
    sub.add_parser("ferma")
    ns = ap.parse_args(argv)
    if ns.cmd == "cerca":
        cerca()
    elif ns.cmd == "avvia":
        return 0 if avvia(ns.gguf, ns.conferma, ns.contesto, ns.porta, ns.programma) else 1
    else:
        ferma()
    return 0


if __name__ == "__main__":
    sys.exit(main())

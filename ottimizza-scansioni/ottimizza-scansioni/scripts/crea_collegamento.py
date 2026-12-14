"""Crea sulla Scrivania un collegamento che apre la finestra di «Ottimizza scansioni».

Uso:  python crea_collegamento.py [--cartella CARTELLA] [--sostituisci]

Va lanciato con il Python dell'ambiente dedicato (quello che ha OpenCV e OCRmyPDF):
il collegamento userà proprio quel Python e l'app.py che sta accanto a questo file.
Se l'ambiente o la skill vengono spostati, basta rilanciarlo con --sostituisci.

- macOS: una piccola app «Ottimizza scansioni.app» (si apre con doppio clic);
- Windows: un collegamento «Ottimizza scansioni.lnk» che usa pythonw (niente finestra nera);
- Linux: un lanciatore «ottimizza-scansioni.desktop».

Per toglierlo basta cestinare il collegamento: non tocca altro. Nessuna rete.
"""
from __future__ import annotations

import argparse
import os
import plistlib
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

QUI = Path(__file__).resolve().parent
APP = QUI / "app.py"
NOME = "Ottimizza scansioni"


class Errore(Exception):
    pass


def scrivania() -> Path:
    """La Scrivania vera, anche se spostata (OneDrive su Windows, nome tradotto su Linux)."""
    if os.name == "nt":
        # UTF-8 su entrambi i lati: Windows PowerShell 5.1 altrimenti storpia gli accenti.
        r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command",
                            "[Console]::OutputEncoding = [Text.Encoding]::UTF8; "
                            "[Environment]::GetFolderPath('Desktop')"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
        if r.returncode == 0 and r.stdout.strip():
            return Path(r.stdout.strip())
    elif sys.platform != "darwin" and shutil.which("xdg-user-dir"):
        r = subprocess.run(["xdg-user-dir", "DESKTOP"], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=30)
        if r.returncode == 0 and r.stdout.strip():
            return Path(r.stdout.strip())
    return Path.home() / "Desktop"


def _libero(p: Path, sostituisci: bool) -> None:
    if os.path.lexists(p):
        if not sostituisci:
            raise Errore("il collegamento esiste già: usa --sostituisci per rifarlo")
        if p.is_dir() and not p.is_symlink():
            shutil.rmtree(p)
        else:
            p.unlink()


def crea_macos(cartella: Path, python: str, app: Path = APP, sostituisci: bool = False) -> Path:
    dest = cartella / f"{NOME}.app"
    _libero(dest, sostituisci)
    eseguibile = dest / "Contents" / "MacOS" / "ottimizza-scansioni"
    eseguibile.parent.mkdir(parents=True)
    eseguibile.write_text("#!/bin/sh\nexec " + shlex.quote(python) + " " + shlex.quote(str(app)) + "\n",
                          encoding="utf-8")
    eseguibile.chmod(0o755)
    with open(dest / "Contents" / "Info.plist", "wb") as f:
        plistlib.dump({"CFBundleName": NOME, "CFBundleDisplayName": NOME,
                       "CFBundleIdentifier": "it.avvocati-e-mac.ottimizza-scansioni",
                       "CFBundleExecutable": eseguibile.name, "CFBundlePackageType": "APPL",
                       "CFBundleVersion": "1", "LSMinimumSystemVersion": "11.0"}, f)
    return dest


def _desktop_quote(testo: str) -> str:
    """Specifica dei file .desktop, due livelli: prima l'argomento tra virgolette, con
    \\ " ` $ protetti da una barra; poi il valore stringa, dove ogni barra va raddoppiata."""
    for c in ("\\", '"', "`", "$"):
        testo = testo.replace(c, "\\" + c)
    return ('"' + testo.replace("%", "%%") + '"').replace("\\", "\\\\")


def crea_linux(cartella: Path, python: str, app: Path = APP, sostituisci: bool = False) -> Path:
    dest = cartella / "ottimizza-scansioni.desktop"
    _libero(dest, sostituisci)
    dest.write_text("[Desktop Entry]\nType=Application\nName=" + NOME + "\n"
                    "Comment=Foto e scansioni in PDF leggeri e ricercabili, sul computer\n"
                    "Exec=" + _desktop_quote(python) + " " + _desktop_quote(str(app)) + "\n"
                    "Terminal=false\nCategories=Office;\n", encoding="utf-8")
    dest.chmod(0o755)
    # GNOME chiede che il lanciatore sia «fidato»: si prova a segnarlo, senza garanzie.
    if shutil.which("gio"):
        subprocess.run(["gio", "set", str(dest), "metadata::trusted", "true"],
                       capture_output=True, timeout=30)
    return dest


def comando_windows(dest: Path, pythonw: str, app: Path = APP) -> list[str]:
    def ps(s: str) -> str:   # stringa PowerShell tra apici singoli
        return "'" + s.replace("'", "''") + "'"
    script = ("$s = (New-Object -ComObject WScript.Shell).CreateShortcut(" + ps(str(dest)) + "); "
              "$s.TargetPath = " + ps(pythonw) + "; "
              "$s.Arguments = " + ps('"' + str(app) + '"') + "; "
              "$s.WorkingDirectory = " + ps(str(app.parent)) + "; "
              "$s.Description = " + ps(NOME) + "; $s.Save()")
    return ["powershell", "-NoProfile", "-NonInteractive", "-Command", script]


def crea_windows(cartella: Path, python: str, app: Path = APP, sostituisci: bool = False) -> Path:
    dest = cartella / f"{NOME}.lnk"
    _libero(dest, sostituisci)
    pythonw = Path(python).with_name("pythonw.exe")
    if not pythonw.exists():
        pythonw = Path(python)
    r = subprocess.run(comando_windows(dest, str(pythonw), app), capture_output=True, timeout=60)
    if r.returncode != 0 or not dest.exists():
        raise Errore("Windows non ha creato il collegamento")
    return dest


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Crea il collegamento alla finestra di Ottimizza scansioni.")
    p.add_argument("--cartella", help="dove crearlo (predefinito: la Scrivania)")
    p.add_argument("--sostituisci", action="store_true", help="rifà un collegamento già esistente")
    args = p.parse_args(argv)
    try:
        cartella = Path(args.cartella) if args.cartella else scrivania()
        if not cartella.is_dir():
            raise Errore("la cartella di destinazione non esiste")
        crea = crea_macos if sys.platform == "darwin" else crea_windows if os.name == "nt" else crea_linux
        dest = crea(cartella, sys.executable, APP, args.sostituisci)
    except Errore as e:
        print(f"Errore: {e}.")
        return 4
    except (OSError, subprocess.SubprocessError):
        print("Errore: impossibile creare il collegamento in quella cartella.")
        return 1
    print(f"Collegamento creato sulla Scrivania: «{dest.name}». Si apre con un doppio clic; "
          "per toglierlo basta cestinarlo.")
    if sys.platform != "darwin" and os.name != "nt":
        print("Su Linux: se al primo doppio clic compare un avviso, fai clic destro sull'icona e scegli "
              "«Consenti l'avvio». Se la Scrivania non mostra icone, apri il file dalla cartella Scrivania.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

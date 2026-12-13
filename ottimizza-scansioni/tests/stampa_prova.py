#!/usr/bin/env python3
"""Documenti italiani fittizi da stampare e fotografare (prova semi-reale).

Uso:
  python stampa_prova.py crea   <cartella>     crea prova-da-stampare.pdf e verita.json
  python stampa_prova.py misura <cartella foto> <verita.json> <cartella esiti>

Le foto vanno chiamate «pN-qualcosa.jpg», dove N è il numero della pagina fotografata
(es. p2-ombra-mano.jpg). Per ogni foto: OCR (ita) della foto grezza e del PDF prodotto,
confrontati con il testo vero: parole ritrovate (senza badare all'ordine),
CER (dipende dall'ordine di lettura, poco adatto alle tabelle) e token critici (date, importi, numeri di ruolo).

Tutto il contenuto è inventato: nomi, numeri e importi non corrispondono a persone o
pratiche reali. Le foto di questi fogli si possono quindi guardare e condividere.
"""
from __future__ import annotations

import contextlib
import io
import json
import re
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

LARG, ALT = 2480, 3508  # A4 a 300 dpi
MARG = 220


def _font(px):
    return ImageFont.load_default(size=px)


def _testo(d, xy, righe, px, passo=None, fill=(0, 0, 0), larghezza=None):
    f = _font(px)
    x, y = xy
    passo = passo or int(px * 1.45)
    usate = []
    for r in righe:
        parole, riga = r.split(" "), ""
        for p in parole:
            prova = (riga + " " + p).strip()
            if larghezza and f.getlength(prova) > larghezza and riga:
                d.text((x, y), riga, font=f, fill=fill); usate.append(riga); y += passo; riga = p
            else:
                riga = prova
        d.text((x, y), riga, font=f, fill=fill); usate.append(riga); y += passo
    return y, usate


def _timbro(img, centro, testo, colore=(200, 30, 40)):
    strato = Image.new("RGBA", (900, 420), (0, 0, 0, 0))
    d = ImageDraw.Draw(strato)
    d.rounded_rectangle((10, 10, 890, 410), 40, outline=colore + (210,), width=10)
    for i, r in enumerate(testo):
        d.text((60, 60 + i * 110), r, font=_font(78), fill=colore + (210,))
    strato = strato.rotate(12, expand=True)
    img.paste(strato, (centro[0] - strato.width // 2, centro[1] - strato.height // 2), strato)


def _firma(d, x, y, colore=(20, 40, 170)):
    import math
    pts = [(x + t * 3.2, y + 40 * math.sin(t / 9.0) + 18 * math.sin(t / 3.1)) for t in range(0, 240)]
    d.line(pts, fill=colore, width=7)


def pagine():
    """Restituisce [(immagine, verità)] con verità = {testo, token, descrizione}."""
    out = []

    # 1. Verbale d'udienza, corpo 10 pt circa
    img = Image.new("RGB", (LARG, ALT), "white"); d = ImageDraw.Draw(img)
    righe = ["TRIBUNALE ORDINARIO DI ESEMPIOPOLI - SEZIONE SECONDA CIVILE",
             "Verbale dell'udienza del 14/01/2027 nel procedimento R.G. n. 4821/2026",
             "Sono presenti l'avv. Bianchi Laura per la parte attrice Alfa S.r.l. e l'avv. Neri Paolo "
             "per la parte convenuta Beta S.p.A. Il Giudice, dott.ssa Verdi Anna, invita le parti a "
             "precisare le conclusioni.",
             "L'avv. Bianchi insiste per l'accoglimento della domanda e chiede la condanna della "
             "convenuta al pagamento di euro 23.417,85 oltre interessi dal 03/05/2025 al saldo.",
             "L'avv. Neri si oppone, eccepisce l'incompetenza per territorio e chiede il rigetto; in "
             "subordine la riduzione della somma a euro 9.806,10 come da perizia del 21/10/2026.",
             "Il Giudice concede i termini di cui all'art. 189 c.p.c. e rinvia all'udienza del "
             "16/06/2027 ore 10:30 per la rimessione della causa in decisione.",
             "Letto, confermato e sottoscritto."]
    _, usate = _testo(d, (MARG, MARG), righe, 42, larghezza=LARG - 2 * MARG)
    out.append((img, {"descrizione": "verbale d'udienza, corpo circa 10 pt",
                      "testo": " ".join(usate),
                      "token": ["14/01/2027", "R.G. n. 4821/2026", "euro 23.417,85", "03/05/2025",
                                "euro 9.806,10", "21/10/2026", "16/06/2027"]}))

    # 2. Fattura con tabella, timbro rosso e firma blu
    img = Image.new("RGB", (LARG, ALT), "white"); d = ImageDraw.Draw(img)
    y, usate = _testo(d, (MARG, MARG), ["GAMMA FORNITURE S.R.L. - P. IVA 01234560789",
                                         "FATTURA N. 318/2026 DEL 09/12/2026",
                                         "Cliente: Studio Delta, via dell'Esempio 12, 00100 Esempiopoli"], 50)
    voci = [("Consulenza tecnica", "1", "1.250,00"), ("Sopralluogo", "2", "380,00"),
            ("Relazione scritta", "1", "640,00"), ("Spese di trasferta", "1", "96,40")]
    y += 60
    d.rectangle((MARG, y, LARG - MARG, y + 90 * (len(voci) + 2)), outline="black", width=4)
    for i, (a, b, c) in enumerate([("Descrizione", "Q.tà", "Importo euro")] + voci + [("TOTALE", "", "2.746,40")]):
        yy = y + 20 + 90 * i
        d.text((MARG + 30, yy), a, font=_font(48), fill="black")
        d.text((LARG // 2 + 100, yy), b, font=_font(48), fill="black")
        d.text((LARG - MARG - 420, yy), c, font=_font(48), fill="black")
        usate += [a, b, c]
    _timbro(img, (LARG - 900, ALT - 900), ["GAMMA FORNITURE", "PAGATO 15/12/2026"])
    _firma(d, MARG + 100, ALT - 700)
    out.append((img, {"descrizione": "fattura con tabella, timbro rosso, firma blu",
                      "testo": " ".join(u for u in usate if u),
                      "token": ["318/2026", "09/12/2026", "1.250,00", "380,00", "640,00", "96,40", "2.746,40"]}))

    # 3. Contratto fitto, corpo circa 8 pt
    img = Image.new("RGB", (LARG, ALT), "white"); d = ImageDraw.Draw(img)
    clausole = [f"Art. {i}. " + t for i, t in enumerate([
        "Il locatore concede in locazione al conduttore l'immobile sito in Esempiopoli, foglio 18 particella 0861 sub 6.",
        "La durata è fissata in anni quattro dal 01/02/2027 al 31/01/2031, rinnovabile alle condizioni di legge.",
        "Il canone annuo è di euro 14.400,00, da pagare in rate mensili anticipate di euro 1.200,00 entro il giorno 5.",
        "Il deposito cauzionale è di euro 3.600,00, infruttifero fino alla riconsegna dell'immobile.",
        "Il conduttore non può sublocare senza il consenso scritto del locatore.",
        "Le spese condominiali ordinarie sono a carico del conduttore, quelle straordinarie del locatore.",
        "Per ogni controversia è competente in via esclusiva il foro di Esempiopoli.",
    ] * 3, start=1)]
    _, usate = _testo(d, (MARG, MARG), clausole, 34, larghezza=LARG - 2 * MARG)
    out.append((img, {"descrizione": "contratto fitto, corpo circa 8 pt",
                      "testo": " ".join(usate),
                      "token": ["01/02/2027", "31/01/2031", "euro 14.400,00", "euro 1.200,00", "euro 3.600,00"]}))

    # 4. Ricevuta stretta come uno scontrino
    img = Image.new("RGB", (LARG, ALT), "white"); d = ImageDraw.Draw(img)
    x0 = LARG // 2 - 450
    d.rectangle((x0 - 40, 150, x0 + 940, ALT - 150), outline=(190, 190, 190), width=3)
    righe = ["FARMACIA EPSILON", "Via Roma 1 Esempiopoli", "DOCUMENTO COMMERCIALE", "DATA 11/12/2026 ORE 17:42",
             "ANTIDOLORIFICO 12,90", "GARZE STERILI 4,35", "TOTALE COMPLESSIVO 17,25", "PAGAMENTO CARTA 17,25",
             "DOC. N. 0391-0007"]
    _, usate = _testo(d, (x0, 260), righe, 52)
    out.append((img, {"descrizione": "ricevuta stretta tipo scontrino",
                      "testo": " ".join(usate),
                      "token": ["11/12/2026", "17:42", "12,90", "4,35", "17,25", "0391-0007"]}))

    # 5. Lettera su carta intestata gialla, scritta blu
    img = Image.new("RGB", (LARG, ALT), "white"); d = ImageDraw.Draw(img)
    d.rectangle((0, 0, LARG, 330), fill=(250, 232, 120))
    d.text((MARG, 110), "STUDIO LEGALE ZETA - Corso Esempio 7 - Esempiopoli", font=_font(62), fill=(150, 110, 0))
    righe = ["Esempiopoli, 02/12/2026", "Gentile signor Rossi Marco,",
             "con la presente le comunichiamo che l'udienza fissata per il 20/01/2027 è stata rinviata "
             "al 24/03/2027. La invitiamo a far pervenire entro il 15/01/2027 la documentazione "
             "richiesta e il saldo di euro 732,00 indicato nella nota spese n. 57.",
             "Distinti saluti."]
    _, usate = _testo(d, (MARG, 520), righe, 46, fill=(20, 40, 150), larghezza=LARG - 2 * MARG)
    _firma(d, LARG - 1100, 1500)
    out.append((img, {"descrizione": "lettera su carta intestata gialla, testo blu",
                      "testo": "STUDIO LEGALE ZETA - Corso Esempio 7 - Esempiopoli " + " ".join(usate),
                      "token": ["02/12/2026", "20/01/2027", "24/03/2027", "15/01/2027", "euro 732,00"]}))

    # 6. Pagina con evidenziatore e annotazioni a matita
    img = Image.new("RGB", (LARG, ALT), "white"); d = ImageDraw.Draw(img, "RGBA")
    righe = ["Nota per il fascicolo n. 77/2026.",
             "Le ricevute di pagamento risultano datate 06/08/2026 e 18/09/2026 per complessivi euro 5.068,80.",
             "La controparte sostiene di aver versato anche euro 860,00 il 30/10/2026, ma non produce la quietanza.",
             "Verificare prima dell'udienza del 10/02/2027 se il pagamento è stato registrato."]
    y, usate = _testo(d, (MARG, MARG), righe, 50, larghezza=LARG - 2 * MARG)
    d.rectangle((MARG - 10, MARG + 72 - 8, LARG - MARG, MARG + 72 * 2 + 10), fill=(255, 240, 0, 110))
    d.text((MARG + 300, y + 200), "chiedere quietanza!", font=_font(70), fill=(150, 150, 150))
    d.line((MARG, y + 300, MARG + 1200, y + 290), fill=(160, 160, 160), width=4)
    out.append((img, {"descrizione": "evidenziatore giallo e annotazione a matita grigia",
                      "testo": " ".join(usate),
                      "token": ["77/2026", "06/08/2026", "18/09/2026", "euro 5.068,80", "euro 860,00",
                                "30/10/2026", "10/02/2027"]}))
    return out


def crea(cartella: Path):
    cartella.mkdir(parents=True, exist_ok=True)
    pp = pagine()
    for i, (img, _) in enumerate(pp, start=1):
        ImageDraw.Draw(img).text((LARG - 300, ALT - 140), f"p{i}", font=_font(50), fill=(120, 120, 120))
    pp[0][0].save(cartella / "prova-da-stampare.pdf", save_all=True, append_images=[p[0] for p in pp[1:]],
                  resolution=300)
    (cartella / "verita.json").write_text(json.dumps({f"p{i}": v for i, (_, v) in enumerate(pp, start=1)},
                                                     ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Creati prova-da-stampare.pdf ({len(pp)} pagine) e verita.json.")


def _parole(vero: str, letto: str) -> float:
    """Quota delle parole vere ritrovate, senza badare all'ordine (le tabelle si leggono per colonne)."""
    from collections import Counter  # noqa: PLC0415
    norm = lambda t: Counter(w for w in re.findall(r"[\w.,/:-]+", t.lower()) if len(w) >= 3)  # noqa: E731
    v, l = norm(vero), norm(letto)
    return sum(min(n, l[w]) for w, n in v.items()) / max(1, sum(v.values()))


def misura(cartella: Path, verita: Path, esiti: Path):
    qui = Path(__file__).resolve().parent
    sys.path[:0] = [str(qui), str(qui.parent / "ottimizza-scansioni" / "scripts")]
    import misure as M  # noqa: PLC0415
    import ottimizza  # noqa: PLC0415
    ver = json.loads(verita.read_text(encoding="utf-8"))
    esiti.mkdir(parents=True, exist_ok=True)
    compatta = lambda t: re.sub(r"\s+", "", t.lower())  # noqa: E731
    righe = []
    for foto in sorted(p for p in cartella.iterdir() if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".heic"}):
        chiave = foto.name.split("-")[0].lower()
        if chiave not in ver:
            continue
        v = ver[chiave]
        uscita = esiti / f"{foto.stem}.pdf"
        with contextlib.redirect_stdout(io.StringIO()):
            codice = ottimizza.main([str(foto), "--uscita", str(uscita)])
        grezzo = subprocess.run([ottimizza.trova_tesseract() or "tesseract", str(foto), "stdout", "-l", "ita"],
                                capture_output=True).stdout.decode("utf-8", "replace")
        pdf = "\n".join(M.testo_pdf(uscita)) if codice == 0 else ""
        r = {"foto": foto.name, "pagina": chiave, "codice": codice,
             "parole_foto": round(_parole(v["testo"], grezzo), 3), "parole_pdf": round(_parole(v["testo"], pdf), 3),
             "CER_foto": round(M.cer(grezzo, v["testo"]), 3), "CER_pdf": round(M.cer(pdf, v["testo"]), 3),
             "token_foto": sum(compatta(t) in compatta(grezzo) for t in v["token"]),
             "token_pdf": sum(compatta(t) in compatta(pdf) for t in v["token"]), "token_totali": len(v["token"])}
        righe.append(r)
        print(r)
    (esiti / "misure.json").write_text(json.dumps(righe, indent=1), encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "crea":
        crea(Path(sys.argv[2]))
    elif len(sys.argv) >= 5 and sys.argv[1] == "misura":
        misura(Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4]))
    else:
        print(__doc__)

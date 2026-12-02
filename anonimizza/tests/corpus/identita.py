"""Fabbrica di identita' INVENTATE e deterministiche (nessun dato reale).

Tutti i valori (codici fiscali, IBAN, partite IVA, telefoni, ...) sono sintetici:
hanno solo la forma e le cifre di controllo corrette, ma non appartengono a nessuno.
"""
import datetime
import random
import re
import unicodedata

NOMI_M = ["Mario", "Luca", "Giovanni", "Marco", "Paolo", "Andrea", "Stefano", "Roberto",
          "Alberto", "Carlo", "Giorgio", "Davide", "Enrico", "Fabio", "Gian Marco",
          "Pier Luigi", "Tommaso", "Riccardo", "Nicola", "Daniele"]
NOMI_F = ["Anna Maria", "Laura", "Giulia", "Francesca", "Chiara", "Elena", "Paola",
          "Serena", "Rosa", "Maria Grazia", "Silvia", "Valentina", "Marta", "Alessia",
          "Elisa", "Monica", "Sara", "Federica", "Lucia", "Ilaria"]
COGNOMI = ["Rossi", "Ferrari", "Esposito", "Romano", "Colombo", "Ricci", "Marino",
           "Greco", "Bruno", "Conti", "De Luca", "Dell'Acqua", "D'Angelo", "Lo Russo",
           "Moretti", "Barbieri", "Fontana", "Santoro", "Mariani", "Rinaldi", "Caruso",
           "Ferrara", "Galli", "Martini", "Longo", "Gentile", "Vitale", "Lombardi",
           "Serafini", "Pagani", "Zanetti", "Benedetti", "Bonomi", "Corsini", "Tessari",
           "Villa", "Brambilla", "Orlandi", "Sorrentino", "Piras"]
# cognomi che sono anche parole comuni
COGNOMI_PAROLA = ["Gallo", "Rosa", "Bianco", "Fiore", "Leone", "Costa", "Porta",
                  "Monti", "Testa", "Serra"]

# comune -> (codice Belfiore, sigla provincia, CAP di base)
COMUNI = {
    "Roma": ("H501", "RM", 100), "Milano": ("F205", "MI", 20121),
    "Bologna": ("A944", "BO", 40121), "Ravenna": ("H199", "RA", 48121),
    "Napoli": ("F839", "NA", 80121), "Torino": ("L219", "TO", 10121),
    "Firenze": ("D612", "FI", 50121), "Genova": ("D969", "GE", 16121),
    "Palermo": ("G273", "PA", 90121), "Bari": ("A662", "BA", 70121),
    "Verona": ("L781", "VR", 37121), "Padova": ("G224", "PD", 35121),
    "Venezia": ("L736", "VE", 30121), "Cagliari": ("B354", "CA", 9121),
    "Catania": ("C351", "CT", 95121), "Trieste": ("L424", "TS", 34121),
    "Parma": ("G337", "PR", 43121), "Modena": ("F257", "MO", 41121),
    "Brescia": ("B157", "BS", 25121), "Perugia": ("G478", "PG", 6121),
}
COMUNI_ESCLUSI = ("Roma", "Milano", "Bologna", "Ravenna", "Brescia", "Cagliari", "Genova", "Modena", "Padova",
                  "Parma", "Trieste", "Venezia", "Verona")  # sedi di uffici giudiziari nei modelli
VIE = ["Via dei Tigli", "Viale delle Querce", "Via Roma", "Via dei Mille Ulivi",
       "Corso Italia", "Via della Fonte", "Piazza del Mercato", "Via dei Mandorli",
       "Via Nuova", "Largo dei Pioppi", "Via del Lavoro", "Via San Giorgio Vecchio"]
MESI = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio",
        "agosto", "settembre", "ottobre", "novembre", "dicembre"]
DOMINI = ["gmail.com", "libero.it", "outlook.it", "mailbox.example.it", "posta.example.it"]

# (marchio, descrittore) inventati
SOCIETA_BASI = [("Edilnord", "Costruzioni"), ("Tecnomar", "Impianti"),
                ("Valdera", "Serramenti"), ("Metalcrest", "Lavorazioni"),
                ("Agrisole", "Forniture"), ("Planetia", "Servizi"),
                ("Brunelli Vetri", "Padana"), ("Novacasa", "Immobiliare"),
                ("Ortofrutta Delmare", "Logistica"), ("Cartiera", "Altomonte"),
                ("Lumina", "Energia"), ("Torrefazione", "Casanova")]
ALTRE_PAROLE = ["Alfaplast", "Mecaver", "Idrogest", "Zenit Trasporti", "Colorlab",
                "Siderfin", "Panificio Aurora", "Vetrerie Lunaris"]

_ODD = {}
for _i, _c in enumerate("0123456789"):
    _ODD[_c] = [1, 0, 5, 7, 9, 13, 15, 17, 19, 21][_i]
for _i, _c in enumerate("ABCDEFGHIJKLMNOPQRSTUVWXYZ"):
    _ODD[_c] = [1, 0, 5, 7, 9, 13, 15, 17, 19, 21, 2, 4, 18, 20, 11, 3, 6, 8, 12,
                14, 16, 10, 22, 25, 24, 23][_i]


def _even(c):
    return int(c) if c.isdigit() else ord(c) - 65


def carattere_controllo(s):
    """Carattere di controllo (alfabeto A-Z) usato da codice fiscale e CIN."""
    tot = sum(_ODD[c] if i % 2 == 0 else _even(c) for i, c in enumerate(s))
    return chr(65 + tot % 26)


def _lettere(s):
    s = unicodedata.normalize("NFKD", s).upper()
    return [c for c in s if "A" <= c <= "Z"]


def codice_fiscale(cognome, nome, nascita, sesso, belfiore):
    def cv(l):
        return [c for c in l if c not in "AEIOU"], [c for c in l if c in "AEIOU"]
    cc, cvv = cv(_lettere(cognome))
    cg = "".join((cc + cvv + ["X"] * 3)[:3])
    nc, nv = cv(_lettere(nome))
    nm = "".join((nc[0], nc[2], nc[3]) if len(nc) >= 4 else (nc + nv + ["X"] * 3)[:3])
    giorno = nascita.day + (40 if sesso == "F" else 0)
    base = "%s%s%02d%s%02d%s" % (cg, nm, nascita.year % 100, "ABCDEHLMPRST"[nascita.month - 1],
                                 giorno, belfiore)
    return base + carattere_controllo(base)


def cf_valido(cf):
    return bool(re.fullmatch(r"[A-Z]{6}\d{2}[A-Z]\d{2}[A-Z]\d{3}[A-Z]", cf)) and \
        carattere_controllo(cf[:15]) == cf[15]


def _iban_num(s):
    return "".join(str(int(c, 36)) for c in s)


def iban_italiano(abi, cab, conto):
    cin = carattere_controllo(abi + cab + conto)
    bban = cin + abi + cab + conto
    cd = "%02d" % (98 - int(_iban_num(bban + "IT00")) % 97)
    return "IT" + cd + bban


def iban_valido(iban):
    iban = iban.replace(" ", "")
    if not re.fullmatch(r"IT\d{2}[A-Z]\d{10}[0-9A-Z]{12}", iban):
        return False
    if int(_iban_num(iban[4:] + iban[:4])) % 97 != 1:
        return False
    return carattere_controllo(iban[5:27]) == iban[4]


def partita_iva(rng):
    cifre = [rng.randint(0, 9) for _ in range(7)] + \
        [int(x) for x in "%03d" % rng.randint(1, 100)]
    s = 0
    for i, c in enumerate(cifre):
        if i % 2 == 0:
            s += c
        else:
            s += c * 2 - 9 if c * 2 > 9 else c * 2
    cifre.append((10 - s % 10) % 10)
    return "".join(map(str, cifre))


def piva_valida(p):
    if not re.fullmatch(r"\d{11}", p):
        return False
    s = 0
    for i, ch in enumerate(p[:10]):
        c = int(ch)
        s += c if i % 2 == 0 else (c * 2 - 9 if c * 2 > 9 else c * 2)
    return (10 - s % 10) % 10 == int(p[10])


def _ascii(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z]", "", s.lower())


class Persona:
    pass


class Societa:
    pass


class Identita:
    """Genera persone, societa', indirizzi e codici; tutto deriva dal seme."""

    def __init__(self, seme):
        self.rng = random.Random(seme)
        self.seme = seme
        self._cognomi = set()
        self._nomi_soc = set()

    # --- elementi base -------------------------------------------------
    def _scegli_cognome(self, cognome):
        if cognome:
            self._cognomi.add(cognome)
            return cognome
        pool = [c for c in COGNOMI if c not in self._cognomi]
        c = self.rng.choice(pool)
        self._cognomi.add(c)
        return c

    def data(self, anno_min, anno_max):
        a = self.rng.randint(anno_min, anno_max)
        return datetime.date(a, self.rng.randint(1, 12), self.rng.randint(1, 28))

    def comune(self):
        nomi = sorted(n for n in COMUNI if n not in COMUNI_ESCLUSI)
        return self.rng.choice(nomi)

    def indirizzo(self, comune=None):
        comune = comune or self.comune()
        cod, prov, cap0 = COMUNI[comune]
        cap = "%05d" % (cap0 + self.rng.randint(0, 9))
        via = "%s %d" % (self.rng.choice(VIE), self.rng.randint(1, 140))
        return {"via": via, "cap": cap, "comune": comune, "prov": prov,
                "testo": "%s, %s %s (%s)" % (via, cap, comune, prov)}

    def telefono_mobile(self):
        r = self.rng
        n = "3%02d %07d" % (r.randint(20, 99), r.randint(0, 9999999))
        return r.choice([n, "+39 " + n, n.replace(" ", "")])

    def telefono_fisso(self):
        r = self.rng
        pre = r.choice(["02", "051", "06", "011", "055", "0544"])
        return "%s %06d" % (pre, r.randint(100000, 999999))

    def rg(self, anno=None):
        anno = anno or self.rng.randint(2022, 2025)
        return "R.G. n. %d/%d" % (self.rng.randint(120, 9800), anno)

    def targa(self):
        r = self.rng
        L = "ABCDEFGHJKLMNPRSTVWXYZ"
        return "%s%s%03d%s%s" % (r.choice(L), r.choice(L), r.randint(0, 999), r.choice(L), r.choice(L))

    def numero_documento(self):
        r = self.rng
        L = "ABCDEFGHJKLMNPRSTUVWXYZ"
        ci = "%s%s%05d%s%s" % (r.choice(L), r.choice(L), r.randint(0, 99999), r.choice(L), r.choice(L))
        pas = "%s%s%07d" % (r.choice(L), r.choice(L), r.randint(0, 9999999))
        pat = "%s%s%07d%s" % (r.choice(L), r.choice(L), r.randint(0, 9999999), r.choice(L))
        return ci, pas, pat

    # --- persone -------------------------------------------------------
    def persona(self, genere=None, cognome=None, nome=None, anni=(1950, 1995)):
        r = self.rng
        p = Persona()
        p.genere = genere or r.choice("MF")
        p.nome = nome or r.choice(NOMI_M if p.genere == "M" else NOMI_F)
        p.cognome = self._scegli_cognome(cognome)
        p.nascita = self.data(*anni)
        p.nascita_txt = "%d %s %d" % (p.nascita.day, MESI[p.nascita.month - 1], p.nascita.year)
        p.nascita_num = "%02d/%02d/%d" % (p.nascita.day, p.nascita.month, p.nascita.year)
        p.comune_nascita = self.comune()
        p.cf = codice_fiscale(p.cognome, p.nome, p.nascita, p.genere, COMUNI[p.comune_nascita][0])
        ind = self.indirizzo()
        p.via, p.cap, p.comune, p.prov, p.indirizzo = ind["via"], ind["cap"], ind["comune"], ind["prov"], ind["testo"]
        n1, c1 = _ascii(p.nome.split()[0]), _ascii(p.cognome)
        p.email = "%s.%s%d@%s" % (n1, c1, r.randint(1, 99), r.choice(DOMINI))
        p.pec = "%s.%s@pec.example.it" % (c1, n1)
        p.tel = self.telefono_mobile()
        p.tel_fisso = self.telefono_fisso()
        abi, cab = "%05d" % r.randint(1000, 99999), "%05d" % r.randint(1000, 99999)
        p.conto = "0000%08d" % r.randint(10000000, 99999999)
        p.iban_compatto = iban_italiano(abi, cab, p.conto)
        p.iban = " ".join(p.iban_compatto[i:i + 4] for i in range(0, 27, 4))
        p.ci, p.passaporto, p.patente = self.numero_documento()
        p.targa = self.targa()
        p.linkedin = "https://www.linkedin.com/in/%s-%s-%02x%s" % (n1, c1, r.randint(16, 255), r.choice("abcdef"))
        p.facebook = "https://www.facebook.com/%s.%s.%d" % (n1, c1, r.randint(10, 99))
        p.nome1 = p.nome.split()[0]
        p.nome_completo = "%s %s" % (p.nome, p.cognome)
        return p

    # --- societa' ------------------------------------------------------
    def societa(self, stile=None):
        r = self.rng
        pool = [b for b in SOCIETA_BASI if b[0] not in self._nomi_soc]
        marchio, desc = r.choice(pool)
        self._nomi_soc.add(marchio)
        s = Societa()
        stile = stile or r.choice(["minuscolo", "srl", "spa", "partners", "sigla"])
        s.stile = stile
        s.nome = "%s %s" % (marchio, desc)
        if stile == "minuscolo":
            s.forma, s.scritto, s.breve = "srl", "%s %s srl" % (marchio, desc.lower()), marchio
        elif stile == "srl":
            s.forma, s.scritto, s.breve = "srl", "%s S.r.l." % s.nome, marchio
        elif stile == "spa":
            s.forma, s.scritto, s.breve = "spa", "%s S.p.A." % s.nome, marchio
        elif stile == "partners":
            s.nome = "%s & Partners" % marchio
            s.forma, s.scritto, s.breve = "snc", s.nome, marchio
        else:
            sigla = "".join(w[0] for w in s.nome.split()[:3]).upper()
            s.nome = "%s %s" % (".".join(sigla) + ".", desc)
            s.forma, s.scritto, s.breve = "srl", "%s S.r.l." % s.nome, ".".join(sigla) + "."
        s.piva = partita_iva(r)
        s.sede = self.indirizzo()["testo"]
        s.pec = "%s@pec.example.it" % _ascii(marchio)
        s.rg = self.rg()
        s.iban_compatto = iban_italiano("%05d" % self.rng.randint(1000, 99999),
                                        "%05d" % self.rng.randint(1000, 99999),
                                        "%012d" % self.rng.randint(10 ** 6, 10 ** 11))
        return s

    def studio(self):
        """Studio legale inventato con due cognomi non usati dalle persone."""
        a = self._scegli_cognome(None)
        b = self._scegli_cognome(None)
        s = Societa()
        s.nome = "Studio Legale %s e %s" % (a, b)
        s.forma, s.scritto, s.breve, s.stile = "studio", s.nome, "Studio Legale %s" % a, "studio"
        s.piva = partita_iva(self.rng)
        s.sede = self.indirizzo()["testo"]
        s.pec = "studio.%s@pec.example.it" % _ascii(a)
        return s

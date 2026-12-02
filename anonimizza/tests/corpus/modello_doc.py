"""Modello di documento condiviso dai generatori (docx, md) e dai modelli.

Un paragrafo e' una lista di "pezzi": testo semplice oppure tuple
(testo, formato, testo_md, extra). Formati: '' (normale), 'b' (grassetto),
'i' (corsivo), 'c' (colore), 'del' / 'ins' (revisione tracciata),
'cmt' (testo con commento), 'fn' (richiamo di nota), 'link'.
Se testo_md e' indicato, e' quello a comparire nella resa markdown
(per simulare danni da OCR o ritorni a capo sillabici).
"""
import re


def seg(p):
    if isinstance(p, str):
        return (p, "", None, None)
    t = tuple(p) + (None,) * (4 - len(p))
    return t[:4]


def B(t):
    return (t, "b", None, None)


def I_(t):
    return (t, "i", None, None)


def C(t):
    return (t, "c", None, None)


def OCR(t, md):
    return (t, "", md, None)


class Ent:
    def __init__(self, id, categoria, classe, **dati):
        self.id, self.categoria, self.classe = id, categoria, classe
        self.dati = dati
        self.menzioni, self.menzioni_md, self.dove = [], [], []
        self.solo_rev = False
        self.p = dati.get("p")        # Persona o Societa' sorgente
        self.mdove = {}               # menzione -> luoghi

    def aggiungi(self, testo, dove="document"):
        if testo not in self.menzioni:
            self.menzioni.append(testo)
        self.mdove.setdefault(testo, [])
        if dove not in self.mdove[testo]:
            self.mdove[testo].append(dove)
        if dove not in self.dove:
            self.dove.append(dove)
        return testo

    def json(self):
        d = {"id": self.id, "categoria": self.categoria, "classe": self.classe}
        if self.categoria == "persona":
            d.update(nome=self.dati["nome"], cognome=self.dati["cognome"],
                     genere=self.dati["genere"], ruolo=self.dati["ruolo"])
            if self.dati.get("minore"):
                d["minore"] = True
            d.update(menzioni=self.menzioni, menzioni_md=self.menzioni_md, dove=self.dove,
                     solo_revisione_cancellata=self.solo_rev)
        elif self.categoria == "societa":
            d.update(nome=self.dati["nome"], forma=self.dati["forma"], menzioni=self.menzioni)
            d["dove"] = self.dove
            if self.menzioni_md:
                d["menzioni_md"] = self.menzioni_md
        else:
            d.update(menzioni=self.menzioni, dove=self.dove)
            if self.menzioni_md:
                d["menzioni_md"] = self.menzioni_md
        return d


class Doc:
    def __init__(self, slug, tipo, seme):
        self.slug, self.tipo_atto, self.seme = slug, tipo, seme
        self.id = None
        self.insieme = None
        self.entita, self.blocchi = [], []
        self.negativi, self.da_segnalare, self.casi = [], [], []
        self.oracolo_altri = []
        self.commenti, self.note, self.link_rels = [], [], []
        self.extras = {}
        self._n = {"P": 0, "S": 0, "D": 0}
        self._dati = {}

    # --- entita' ---------------------------------------------------
    def _id(self, k):
        self._n[k] += 1
        return "%s%d" % (k, self._n[k])

    def persona(self, p, ruolo, classe="diretto", minore=False):
        e = Ent(self._id("P"), "persona", classe, nome=p.nome, cognome=p.cognome,
                genere=p.genere, ruolo=ruolo, minore=minore, p=p)
        self.entita.append(e)
        return e

    def societa(self, s, ruolo="societa"):
        e = Ent(self._id("S"), "societa", "diretto", nome=s.nome, forma=s.forma, p=s, ruolo=ruolo)
        self.entita.append(e)
        return e

    def dato(self, categoria, valore, classe="diretto", dove="document"):
        k = (categoria, valore)
        e = self._dati.get(k)
        if e is None:
            e = Ent(self._id("D"), categoria, classe)
            self._dati[k] = e
            self.entita.append(e)
        e.aggiungi(valore, dove)
        return valore

    def altro(self, testo, segnaposto, categoria="altro", classe="diretto"):
        s = self.dato(categoria, testo, classe)
        self.oracolo_altri.append({"testo": testo, "segnaposto": segnaposto})
        return s

    def caso(self, *nomi):
        for n in nomi:
            if n not in self.casi:
                self.casi.append(n)

    def segnala(self, tipo, testo):
        self.da_segnalare.append({"tipo": tipo, "testo": testo})
        return testo

    def neg(self, testo):
        if testo not in self.negativi:
            self.negativi.append(testo)
        return testo

    # --- forme di menzione -----------------------------------------
    def m(self, e, forma="full", pre="", post="", dove="document"):
        p = e.p
        if e.categoria == "societa":
            nome = {"full": p.scritto, "breve": p.breve, "caps": p.scritto.upper(),
                    "nome": p.nome}[forma]
        else:
            n, c = p.nome, p.cognome
            nome = {"full": "%s %s" % (n, c), "rev": "%s %s" % (c, n),
                    "caps": "%s %s" % (c.upper(), n.upper()),
                    "capsd": "%s %s" % (n.upper(), c.upper()), "sur": c, "nome": n,
                    "init": "%s. %s" % (n[0], c), "initr": "%s %s." % (c, n[0]),
                    "capsc": c.upper()}[forma]
        e.aggiungi(nome, dove)
        return pre + nome + post

    def mx(self, e, testo, dove="document"):
        """Menzione scritta esattamente come data (omoglifi, ZWSP, ...)."""
        e.aggiungi(testo, dove)
        return testo

    def md_only(self, e, testo):
        if testo not in e.menzioni_md:
            e.menzioni_md.append(testo)

    # --- blocchi ---------------------------------------------------
    def h(self, livello, *parti):
        self.blocchi.append(("h", livello, [seg(x) for x in parti]))

    def p(self, *parti):
        self.blocchi.append(("p", 0, [seg(x) for x in parti]))

    def li(self, *parti):
        self.blocchi.append(("li", 0, [seg(x) for x in parti]))

    def tabella(self, righe):
        self.blocchi.append(("t", 0, [[[seg(x) for x in (c if isinstance(c, list) else [c])]
                                       for c in r] for r in righe]))

    def immagine(self):
        self.blocchi.append(("img", 0, None))

    def salto(self):
        self.blocchi.append(("salto", 0, None))

    # --- elementi speciali del docx --------------------------------
    def commento(self, ancora, autore_testo, testo):
        self.commenti.append({"autore": autore_testo, "testo": testo})
        return (ancora, "cmt", None, len(self.commenti) - 1)

    def nota(self, testo):
        self.note.append(testo)
        return ("", "fn", None, len(self.note))

    def link(self, display, target):
        self.link_rels.append(target)
        return (display, "link", None, target)

    def revisione(self, vecchio, nuovo):
        return [(vecchio, "del", None, None), (nuovo, "ins", None, None)]

    # --- gold ------------------------------------------------------
    def _testo_corpo(self):
        out = []
        for kind, _liv, dati in self.blocchi:
            if kind in ("h", "p", "li"):
                out.append(testo_pezzi(dati, md=True))
            elif kind == "t":
                out.extend(testo_pezzi(c, md=True) for r in dati for c in r)
        return "\n".join(out)

    def gold(self):
        corpo = self._testo_corpo()
        self.negativi = [n for n in self.negativi if n in corpo]
        pers = [e for e in self.entita if e.categoria == "persona" and not e.solo_rev]
        soc = [e for e in self.entita if e.categoria == "societa"]
        return {
            "id": self.id, "insieme": self.insieme, "seme": self.seme, "tipo_atto": self.tipo_atto,
            "entita": [e.json() for e in self.entita],
            "negativi": self.negativi, "da_segnalare": self.da_segnalare, "casi": self.casi,
            "dati_oracolo": {
                "persone": [{"nome": e.dati["nome"], "cognome": e.dati["cognome"],
                             "genere": e.dati["genere"], "ruolo": e.dati["ruolo"], "varianti": soprannomi(e)}
                            for e in pers],
                "societa": [{"nome": e.dati["nome"], "varianti": []} for e in soc],
                "altri": self.oracolo_altri,
            },
        }


def soprannomi(e):
    """Varianti che un avvocato attento indicherebbe: soprannomi e diminutivi scritti nel testo («Gianni» per
    Giovanni). Restano fuori le forme derivabili dal nome (anche unite: «Annamaria») e quelle storpiate
    da OCR, sosia o caratteri invisibili, che il motore deve riconoscere da solo."""
    noti = {w.lower() for w in (e.dati["nome"] + " " + e.dati["cognome"]).split()}
    unito = e.dati["nome"].replace(" ", "").lower()
    out = []
    for m in e.menzioni:
        if " " in m or not re.fullmatch(r"[A-Za-zÀ-ÿ']+", m) or m.lower() in noti or m.lower() == unito:
            continue
        if any(len(m) == len(w) and sum(a != b for a, b in zip(m.lower(), w)) <= 1 for w in noti):
            continue
        if m not in out:
            out.append(m)
    return out


def testo_pezzi(parti, md=False, grassetto=False):
    """Testo di un paragrafo. md=True: applica override md, toglie le cancellazioni."""
    out = []
    for t, f, tm, ex in parti:
        if f == "del" and md:
            continue
        if f == "fn":
            continue
        s = tm if (md and tm is not None) else t
        if grassetto and f == "b" and s.strip():
            s = "**%s**" % s
        out.append(s)
    return "".join(out)

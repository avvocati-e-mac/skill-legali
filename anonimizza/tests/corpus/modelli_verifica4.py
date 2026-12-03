"""Quarto insieme indipendente: testi sintetici, senza consultare il motore.

Le citazioni di Cassazione sono deliberatamente fittizie e dichiarate tali nel
testo: misurano la conservazione di un riferimento, non la sua attendibilità.
Nessun URL deve essere aperto. I domini .invalid sono riservati agli esempi.
Gli helper appartengono a questo file; non dipendono da altri insiemi di prova.
"""
from datetime import date, timedelta

from identita import Identita
from modello_doc import B, Doc, OCR


_NOMI = ("Anaïs Maëlle", "João Miguel", "Sára Noémi", "Jean-Baptiste",
         "Zoë Alba", "Łukasz Emil", "Inés Nur", "Søren Elia")
_COGNOMI = ("Della Neve", "van der Vela", "Porta", "Di Vetro",
            "Serra", "de la Bruma", "Costa", "D'Oricalco")
_MARCHI = ("Nivorìa", "Zefironda", "Velunèra", "Quarzìdea",
           "Luminòrbe", "Brumavela", "Nemborìa", "Elicronda")
_RAMI = ("Sette Archi", "Nove Lanterne", "Doppia Spirale", "Terzo Petalo",
         "Quattro Bussole", "Cinque Vele", "Due Aghi", "Otto Sponde")


def _categoria(nome):
    # Lo schema condiviso usa 'altro' per questi identificativi specifici.
    return "altro" if nome in {
        "numero_pratica", "numero_polizza", "dato_sanitario", "dati_catastali"
    } else nome


def _dato(d, categoria, testo, classe="diretto", dove="document"):
    """Registra anche la selezione manuale, senza menzioni canoniche assenti."""
    valore = d.dato(_categoria(categoria), testo, classe, dove=dove)
    voce = {"testo": testo, "segnaposto": "[%s]" % categoria}
    if voce not in d.oracolo_altri:
        d.oracolo_altri.append(voce)
    return valore


def _resa_md(d, categoria, originale, resa):
    """La variante sostituisce solo la resa MD; nel DOCX resta l'originale."""
    _dato(d, categoria, originale)
    entita = next(e for e in d.entita
                  if e.categoria == _categoria(categoria) and originale in e.menzioni)
    d.md_only(entita, resa)
    d.oracolo_altri.append({"testo": resa, "segnaposto": "[%s]" % categoria})
    return OCR(originale, resa)


def _nome_md(d, persona):
    originale = d.m(persona)
    # La virgola identifica l'inversione; il ritorno a capo esiste solo nel MD.
    resa = persona.p.cognome + ",\n" + persona.p.nome
    d.md_only(persona, resa)
    return OCR(originale, resa)


def _societa(d, identita, seme, offset=0):
    s = identita.societa("srl")
    k = seme + offset
    s.nome = "%s %s" % (_MARCHI[k % 8], _RAMI[(k // 8) % 8])
    s.forma = "srl"
    s.scritto = s.nome + " s.r.l."
    s.breve = s.nome
    s.pec = "societa.%s.%s@pec.example.invalid" % (seme, offset)
    return d.societa(s)


def _apri(seme, indice, slug, titolo, ruoli):
    identita = Identita(seme * 101 + indice)
    d = Doc(slug, titolo, seme)
    d.h(1, titolo.upper())
    k = seme + indice * 9
    principale = identita.persona(
        "F" if k % 2 == 0 else "M", nome=_NOMI[k % 8],
        cognome=_COGNOMI[(k // 8) % 8])
    persone = [d.persona(principale, ruoli[0])]
    persone.extend(d.persona(identita.persona(), ruolo) for ruolo in ruoli[1:])
    societa = _societa(d, identita, seme + indice * 17)
    giorno = date(2024, 1, 1) + timedelta(days=seme % 700)
    d.p("Esemplare sintetico: soggetti, recapiti e vicende sono inventati. Data del documento: ",
        d.neg(giorno.strftime("%d.%m.%Y")), ".")
    d.caso("verifica4_indipendente", "identita_variabili_per_seme")
    return d, identita, persone, societa, giorno


def _chiudi(d, identita, persone, societa, giorno, ufficio="Tribunale di Bologna"):
    """Accessori comuni: i luoghi del gold corrispondono alle parti del DOCX."""
    redattore, referente = persone[2], persone[4]
    d.extras["header"] = "Copia di lavoro — " + d.m(societa, dove="header")
    recapito = "redazione.%d@atti.example.invalid" % d.seme
    d.extras["footer"] = "Recapito di fascicolo: " + _dato(d, "email", recapito, dove="footer")
    d.extras["meta_autore"] = d.m(redattore, dove="metadati")
    d.extras["meta_studio"] = d.m(societa, dove="metadati")
    # Autore tecnico, senza aggiungere una persona non annotata negli attributi.
    d.extras["autore_revisione"] = "Revisore"
    escluso = d.persona(identita.persona(), "nominativo rimosso dalla bozza")
    escluso.solo_rev = True
    d.h(2, "Apparato della copia di lavoro")
    d.p("La prima bozza indicava come referente ",
        *d.revisione(d.m(escluso, dove="revisione_cancellata"), "il referente da confermare"),
        "; tale indicazione è stata rettificata.")
    d.p(d.commento("Controllo degli allegati", "Redazione",
                   "Confrontare con la distinta consegnata da " +
                   d.m(referente, dove="comments") + "."),
        d.nota("Copia di cortesia affidata a " + d.m(persone[3], dove="footnotes") +
               "; nessuna attestazione di conformità."))
    url = "https://fascicoli.example.invalid/%d/%s" % (d.seme, d.slug)
    d.p("Indice degli allegati: ", d.link(_dato(d, "url", url),
                                         _dato(d, "url", url, dove="link")))
    codice = "INT·%04d/%s" % (d.seme, d.slug[:3].upper())
    d.p("Riferimento interno: ", _dato(d, "numero_pratica", codice, "indiretto"), ".")
    d.h(2, "Riferimenti di controllo della copia")
    d.p("Ufficio: ", d.neg(ufficio), ". Garanzia generale: ", d.neg("art. 24 Cost."), ". ",
        "Citazione interamente inventata, non utilizzabile come precedente: ",
        d.neg("Cass. civ., sez. II, n. %d/%d" % (800000 + d.seme, giorno.year - 1)), ".")
    d.p("Importo esemplificativo da lasciare invariato: ", d.neg("euro 7.250,00"),
        ". Data di udienza esemplificativa: ",
        d.neg((giorno + timedelta(days=93)).strftime("%d/%m/%Y")), ".")
    d.caso("revisione_cancellata_esclusiva", "commento", "nota_a_piede",
           "intestazione_pie_pagina", "metadati", "link_esterno",
           "cassazione_sintetica_negativa")
    return d


def memoria_istruttoria(seme):
    d, i, p, s, giorno = _apri(
        seme, 1, "memoria_istruttoria", "Memoria istruttoria integrativa",
        ("parte istante", "controparte", "difensore", "testimone", "tecnico di parte"))
    a, b, legale, teste, tecnico = p
    d.p("Nel fascicolo ", _dato(d, "numero_rg", "R.G.A.C. %d / %d — sub 2" %
                                (seme * 13, giorno.year), "indiretto"),
        ", per ", B(d.m(a, "rev")), ", nei confronti di ", d.m(b), ".")
    d.p("Il difensore ", d.m(legale), " precisa le richieste ai sensi dell’",
        d.neg("art. 171-ter c.p.c."), ". Il deposito riguarda le lavorazioni affidate a ", d.m(s), ".")
    cf = a.p.cf.lower()
    d.tabella([
        ["Scheda della parte", "Dato risultante dall'allegato"],
        ["Generalità", d.m(a, "capsd")],
        ["Codice fiscale", _dato(d, "codice_fiscale", cf)],
        ["Nascita (anno/mese/giorno)", _dato(d, "data_nascita", a.p.nascita.strftime("%Y/%m/%d"), "indiretto")],
        ["Domicilio", _dato(d, "indirizzo", "Corte delle Sette Spole, scala Ω, interno %d — 80121 Napoli" % (seme % 31 + 1))],
        ["Recapito", _dato(d, "email", "parte+%d@posta.example.invalid" % seme)],
    ])
    d.h(2, "Precisazione dei capitoli")
    d.li("Vero che ", d.m(teste, "initr"), " accompagnò ", d.m(a, "nome"),
         " al magazzino indicato nel documento ", _dato(d, "numero_pratica", "DDT-%d/A-β" % (seme * 7)), ".")
    d.li("Vero che ", d.m(tecnico, "rev"), " aprì il vano identificato dal codice ",
         _dato(d, "altro", "VARCO_%d_EST" % seme, "indiretto"), " e trovò gli imballi integri.")
    d.li("Vero che la consegna fu registrata sulla scheda personale di ", d.m(b, "caps"),
         ", documento ", _dato(d, "documento_identita", b.p.ci), ".")
    d.p("Sul foglio di consegna il nominativo dell'istante è riportato così:")
    d.p(_nome_md(d, a), ".")
    d.p("Il testimone è reperibile al numero ", _dato(d, "telefono", "0039 (0)81 %03d %04d" %
                                                               (seme % 1000, (seme * 19) % 10000)),
        "; domicilio per l'intimazione: ", _dato(d, "indirizzo", teste.p.indirizzo), ".")
    d.p("Allegati contabili: P. IVA della fornitrice ", _dato(d, "piva", s.p.piva),
        "; accredito sul conto ", _dato(d, "iban", a.p.iban_compatto),
        "; identificativo bonifico ", _dato(d, "altro", "CRO-%d-%06d" % (giorno.year, seme * 11)), ".")
    d.p("Per comunicazioni urgenti: ", _dato(d, "pec", legale.p.pec), ". Firma: ", d.m(legale, "init"), ".")
    d.caso("tabella_identificativi", "nome_md_invertito", "cf_minuscolo", "sigla_ruolo_estesa")
    return _chiudi(d, i, p, s, giorno)


def assemblea_societaria(seme):
    d, i, p, s, giorno = _apri(
        seme, 2, "assemblea_societaria", "Verbale di assemblea societaria",
        ("presidente", "socio delegante", "segretario verbalizzante", "delegato", "sindaco"))
    presidente, socio, segretario, delegato, sindaco = p
    seconda = _societa(d, i, seme + 34, 3)
    d.p("Assemblea dei soci di ", B(d.m(s, "caps")), ", tenuta presso ",
        _dato(d, "indirizzo", "Fondaco delle Vele False n. %d/B, piano ammezzato, 70121 Bari" % (seme % 81 + 1)), ".")
    d.p("P. IVA ", _dato(d, "piva", s.p.piva), "; iscrizione REA ",
        _dato(d, "altro", "BA–%07d" % (seme * 123), "indiretto"),
        "; recapito certificato ", _dato(d, "pec", s.p.pec), ".")
    d.tabella([
        ["Intervenuto", "Qualità", "Presenza"],
        [d.m(presidente, "rev"), "presidente", "in sala"],
        [d.m(socio), "socio", "per delega"],
        [d.m(delegato, "caps"), "delegato", "in sala"],
        [d.m(segretario, "init"), "segretario", "da remoto"],
        [d.m(sindaco), "sindaco", "da remoto"],
    ])
    d.p("Identificazione del delegante: C.F. ", _dato(d, "codice_fiscale", socio.p.cf),
        ", nato/a il ", _dato(d, "data_nascita", socio.p.nascita.strftime("%d—%m—%Y"), "indiretto"),
        "; passaporto ", _dato(d, "documento_identita", socio.p.passaporto), ".")
    d.p("Il presidente viene indicato nel seguito con il soprannome «", d.mx(presidente, "Orizzonte"),
        "», già usato dai soci nella convocazione. ", d.mx(presidente, "Orizzonte"),
        " accerta la regolare costituzione dell'assemblea.")
    d.h(2, "Deliberazione")
    d.p("Si approva l'acquisto del software gestionale dalla ", d.m(seconda),
        ", P.IVA ", _dato(d, "piva", seconda.p.piva), ", con assistenza annuale; ",
        d.m(sindaco, "sur"), " chiede la verbalizzazione della propria astensione.")
    d.li("Codice cliente del preventivo: ", _dato(d, "numero_pratica", "CLT.%d/Δ" % seme), ".")
    d.li("Conto della società: ", _dato(d, "iban", s.p.iban_compatto), ".")
    d.li("Casella per le convocazioni: ", _dato(d, "email", "assemblea.%d@organi.example.invalid" % seme), ".")
    d.p("Il verbale sarà inviato al delegato presso ", _dato(d, "indirizzo", delegato.p.indirizzo),
        "; il suo recapito è ", _dato(d, "telefono", delegato.p.tel), ".")
    d.p("Il collegamento del segretario è identificato dall'utenza ",
        _dato(d, "altro", "segr-%d-sala-virtuale" % seme), "; accesso annotato nella sessione ",
        _dato(d, "numero_pratica", "VC/%d/%04d" % (giorno.year, seme)), ".")
    d.p("Si richiama l’", d.neg("art. 2479-bis c.c."), ". Sottoscrivono: ",
        d.m(presidente, "initr"), " / ", d.m(segretario), ".")
    d.caso("soprannome_esplicito", "partecipanti_tabella", "firma_invertita")
    return _chiudi(d, i, p, s, giorno, "Tribunale di Milano")


def affitto_ramo(seme):
    d, i, p, s, giorno = _apri(
        seme, 3, "affitto_ramo", "Contratto di affitto di ramo d'azienda",
        ("rappresentante della concedente", "rappresentante dell'affittuaria", "consulente redattore",
         "responsabile del ramo", "garante"))
    concedente, affittuario, consulente, responsabile, garante = p
    altra = _societa(d, i, seme + 51, 5)
    d.p("Tra ", d.m(s), ", rappresentata da ", d.m(concedente), ", e ", d.m(altra),
        ", rappresentata da ", d.m(affittuario, "capsd"), ".")
    d.tabella([
        ["Parte", "P.IVA", "Sede"],
        [d.m(s), _dato(d, "piva", s.p.piva), _dato(d, "indirizzo", s.p.sede)],
        [d.m(altra), _dato(d, "piva", altra.p.piva), _dato(d, "indirizzo", altra.p.sede)],
    ])
    d.h(2, "Oggetto e consistenza")
    insegna = "Officina delle Bussole Mute %d" % seme
    d.p("È concesso il ramo contraddistinto dall'insegna ", _dato(d, "altro", insegna, "indiretto"),
        ", autorizzazione di esercizio ", _dato(d, "numero_pratica", "SUAP·%d·%d" % (giorno.year, seme * 23)), ".")
    d.li("Locale operativo: ", _dato(d, "indirizzo", "Traversa senza nome della Darsena, lotto %d, 95121 Catania" % (seme % 70 + 1)), ".")
    d.li("Furgone aziendale, targa ", _dato(d, "targa", responsabile.p.targa), ".")
    d.li("Macchinario con matricola ", _dato(d, "altro", "MX:%04d:Q/9" % seme), ".")
    telefono = "+39 320 %03d %04d" % (seme % 1000, (seme * 29) % 10000)
    d.p("Referente per la consegna: ", d.m(responsabile, "rev"), ", cellulare ",
        _resa_md(d, "telefono", telefono, telefono.replace(" ", "\u00a0")), ".")
    d.h(2, "Canone, garanzia e comunicazioni")
    iban = s.p.iban_compatto
    d.p("Il canone è versato all'IBAN seguente (su due righe nell'estrazione):")
    d.p(_resa_md(d, "iban", iban[:15] + " " + iban[15:], iban[:15] + "\n" + iban[15:]), ".")
    d.p("La garanzia personale è prestata da ", d.m(garante), ", C.F. ",
        _dato(d, "codice_fiscale", garante.p.cf), ", documento ",
        _dato(d, "documento_identita", garante.p.ci), ".")
    d.p("Comunicazioni alla concedente: ", _dato(d, "pec", s.p.pec),
        "; all'affittuaria: ", _dato(d, "pec", altra.p.pec), ".")
    d.p("Polizza a copertura dei beni: ", _dato(d, "numero_polizza", "RA/%d-%06d/B" % (giorno.year, seme * 31)),
        ". Il consulente ", d.m(consulente, "init"), " riceve copia della distinta.")
    d.p("Il contratto richiama l’", d.neg("art. 2562 c.c."),
        ". Firme dei rappresentanti: ", d.m(concedente, "rev"), "; ", d.m(affittuario, "rev"), ".")
    d.caso("iban_multilinea", "telefono_spazi_non_separabili", "insegna_ramo", "matricola_bene")
    return _chiudi(d, i, p, s, giorno, "Tribunale di Catania")


def nomina_arbitro(seme):
    d, i, p, s, giorno = _apri(
        seme, 4, "nomina_arbitro", "Ricorso per la nomina di arbitro",
        ("ricorrente", "controparte", "difensore", "arbitro già designato", "referente della segreteria"))
    ric, contro, avv, arbitro, referente = p
    d.p("Al Presidente del ", d.neg("Tribunale di Torino"),
        ". Ricorso ai sensi dell’", d.neg("art. 810 c.p.c."), ".")
    d.p("Ricorrente ", d.m(ric, "caps"), ", difeso da ", d.m(avv),
        ", contro ", d.m(contro, "rev"), ". Il contratto è stato gestito da ", d.m(s), ".")
    d.p("Registro di volontaria giurisdizione: ",
        _dato(d, "numero_rg", "%d–%d / V.G. / PRES" % (giorno.year, seme * 17), "indiretto"), ".")
    cf = ric.p.cf
    d.p("Identificativo fiscale della parte:\n", _dato(d, "codice_fiscale", cf[:6] + " " + cf[6:11] + " " + cf[11:]),
        "; luogo di nascita ", _dato(d, "comune", ric.p.comune_nascita, "indiretto"),
        "; data di nascita ", _dato(d, "data_nascita", ric.p.nascita.strftime("%Y.%m.%d"), "indiretto"), ".")
    d.p("Domicilio eletto: ", _dato(d, "indirizzo", "Recinto delle Tre Meridiane, civico %d int. ½, 10121 Torino" % (seme % 50 + 1)),
        "; PEC del difensore: ", _dato(d, "pec", avv.p.pec), ".")
    d.h(2, "Mancata designazione")
    d.p("La clausola compromissoria figura nella scrittura ",
        _dato(d, "numero_pratica", "ACCORDO_%d_%d_R" % (giorno.year - 1, seme)),
        ". La controparte non ha comunicato la propria designazione.")
    d.p("È già stato designato ", d.m(arbitro), ", indicato nella corrispondenza anche come ",
        d.m(arbitro, "initr"), "; recapito ", _dato(d, "email", "arbitro.%d@collegio.example.invalid" % seme), ".")
    d.p("Il referente ", d.m(referente), " conferma il codice di segreteria ",
        _dato(d, "numero_pratica", "ARB-ADHOC-%04d" % seme), ", telefono ",
        _dato(d, "telefono", "+39 011.%03d.%04d" % (seme % 1000, (seme * 41) % 10000)), ".")
    d.tabella([
        ["Allegato", "Identificativo"],
        ["Documento della controparte", _dato(d, "documento_identita", contro.p.passaporto)],
        ["Fornitore del servizio", _dato(d, "piva", s.p.piva)],
        ["Deposito spese arbitrali", _dato(d, "iban", ric.p.iban)],
        ["Raccomandata", _dato(d, "altro", "%012d" % (700000000000 + seme * 101))],
    ])
    d.p("Si chiede la nomina dell'arbitro mancante. Firma del difensore:")
    d.p(_nome_md(d, avv), ".")
    d.caso("rg_ordine_inverso", "cf_raggruppato", "telefono_puntato")
    return _chiudi(d, i, p, s, giorno, "Tribunale di Torino")


def riabilitazione_penale(seme):
    d, i, p, s, giorno = _apri(
        seme, 5, "riabilitazione_penale", "Istanza di riabilitazione penale",
        ("istante", "persona offesa", "difensore", "responsabile del personale", "referente del percorso di cura"))
    istante, offeso, avv, datore, referente = p
    d.p("Al ", d.neg("Tribunale di sorveglianza di Firenze"),
        ". Istanza ai sensi dell’", d.neg("art. 179 c.p."), ".")
    d.p("La persona istante ", B(d.m(istante)), ", assistita dall'avv. ", d.m(avv),
        ", chiede la riabilitazione con riferimento al procedimento ",
        _dato(d, "numero_rg", "SIUS %d/%d RIAB." % (seme * 37, giorno.year), "indiretto"), ".")
    d.p("Generalità di riscontro: nascita ", _dato(d, "data_nascita", istante.p.nascita.strftime("%d %m %Y"), "indiretto"),
        "; codice fiscale ", _dato(d, "codice_fiscale", istante.p.cf),
        "; carta d'identità ", _dato(d, "documento_identita", istante.p.ci),
        "; domicilio ", _dato(d, "indirizzo", istante.p.indirizzo), ".")
    d.h(2, "Adempimenti e condotta successiva")
    d.p("L'estratto personale del casellario reca il numero ",
        _dato(d, "numero_pratica", "CAS/%d/%08d" % (giorno.year, seme * 67)),
        "; la posizione esecutiva è ", _dato(d, "numero_rg", "SIEP %d/%d" % (seme * 43, giorno.year - 2), "indiretto"), ".")
    d.p("La persona offesa ", d.m(offeso, "rev"), " ha ricevuto il pagamento sul conto ",
        _dato(d, "iban", offeso.p.iban_compatto), "; quietanza identificata da ",
        _dato(d, "numero_pratica", "QUIET-%d-Σ" % seme), ".")
    d.p("L'impresa ", d.m(s), ", P.IVA ", _dato(d, "piva", s.p.piva),
        ", attesta la continuità del rapporto di lavoro tramite ", d.m(datore), ".")
    d.p("La certificazione individuale indica ",
        d.segnala("salute", _dato(d, "dato_sanitario", "disturbo d'ansia in remissione, percorso clinico n. CUR-%d" % seme, "indiretto")),
        ". Il referente del percorso è ", d.m(referente), ".")
    d.li("Contatto personale dell'istante: ", _dato(d, "telefono", istante.p.tel), ".")
    d.li("Casella per copie riservate: ", _dato(d, "email", "riservata.%d@cura.example.invalid" % seme), ".")
    d.li("Posizione interna presso il datore di lavoro: ", _dato(d, "altro", "DIP-%06d/Z" % (seme * 53)), ".")
    d.p("Le comunicazioni del difensore vanno inviate alla PEC ", _dato(d, "pec", avv.p.pec),
        ". La dichiarazione finale è sottoscritta da ", d.m(istante, "capsd"), ".")
    d.segnala("dati_penali", "La persona istante " + istante.p.nome_completo)
    d.caso("dati_penali", "dati_sanitari", "registri_esecuzione")
    return _chiudi(d, i, p, s, giorno, "Tribunale di sorveglianza di Firenze")


def dichiarazione_terzo(seme):
    d, i, p, s, giorno = _apri(
        seme, 6, "dichiarazione_terzo", "Dichiarazione del terzo pignorato",
        ("debitore esecutato", "creditore procedente", "difensore destinatario", "delegato del terzo", "addetto paghe"))
    debitore, creditore, avv, delegato, paghe = p
    d.p("Dichiarazione resa da ", d.m(s), " per mezzo di ", d.m(delegato, "rev"),
        " ai sensi dell’", d.neg("art. 547 c.p.c."), ".")
    d.p("Procedura ", _dato(d, "numero_rg", "R.G.E. MOB. %d/%d" % (seme * 47, giorno.year), "indiretto"),
        ". Creditore: ", d.m(creditore), "; debitore: ", d.m(debitore, "caps"), ".")
    d.p("PEC destinataria: ", _dato(d, "pec", avv.p.pec), " — all'attenzione dell'avv. ", d.m(avv), ".")
    d.tabella([
        ["Posizione", "Valore"],
        ["P. IVA del terzo", _dato(d, "piva", s.p.piva)],
        ["Codice fiscale del debitore", _dato(d, "codice_fiscale", debitore.p.cf)],
        ["Matricola dipendente", _dato(d, "altro", "PAGHE:%d/00" % (seme * 59))],
        ["Conto stipendio", _dato(d, "iban", debitore.p.iban)],
        ["Sede del terzo", _dato(d, "indirizzo", s.p.sede)],
    ])
    d.p("Il rapporto è in corso. L'addetto ", d.m(paghe, "init"),
        " ha controllato le trattenute già attive e la pratica ",
        _dato(d, "numero_pratica", "CESS.V-%d-%d" % (giorno.year - 1, seme)), ".")
    d.p("La comunicazione di assunzione porta il protocollo ",
        _dato(d, "numero_pratica", "UNILAV-%014d" % (seme * 100003)),
        "; il domicilio dichiarato dal debitore è ", _dato(d, "indirizzo", debitore.p.indirizzo), ".")
    d.p("Per il riscontro anagrafico si allegano data di nascita ",
        _dato(d, "data_nascita", debitore.p.nascita.strftime("%d.%m.%Y"), "indiretto"),
        " e documento ", _dato(d, "documento_identita", debitore.p.ci), ".")
    d.p("Identificativo della distinta retributiva: ",
        _resa_md(d, "numero_pratica", "CED-%d-O0I1" % seme, "CED-%d-00Il" % seme), ".")
    d.li("Ufficio paghe: ", _dato(d, "email", "paghe+vincoli.%d@lavoro.example.invalid" % seme), ".")
    d.li("Numero diretto dell'addetto: ", _dato(d, "telefono", paghe.p.tel_fisso), ".")
    d.p("La delega del sottoscrittore è contrassegnata ",
        _dato(d, "numero_pratica", "DEL/%d/TERZO" % seme), ". ", d.m(delegato, "capsd"), " firma digitalmente.")
    d.caso("ocr_codice_solo_md", "ruolo_esecuzione_mobiliare", "email_con_etichetta")
    return _chiudi(d, i, p, s, giorno, "Tribunale di Verona")


def espatrio_minore(seme):
    d, i, p, s, giorno = _apri(
        seme, 7, "espatrio_minore", "Dichiarazione di assenso al viaggio del minore",
        ("primo genitore", "secondo genitore", "professionista che raccoglie le firme", "accompagnatore", "referente dell'organizzatore"))
    genitore, altro_genitore, incaricato, accompagnatore, referente = p
    minore = d.persona(i.persona("F", cognome=genitore.p.cognome, anni=(2014, 2018)),
                       "minore accompagnata", minore=True)
    d.p("I sottoscritti ", d.m(genitore), " e ", d.m(altro_genitore, "rev"),
        " autorizzano il viaggio della figlia ", d.segnala("minore", d.m(minore)), ".")
    d.tabella([
        ["Persona", "Documento", "C.F."],
        [d.m(genitore, "capsd"), _dato(d, "documento_identita", genitore.p.ci), _dato(d, "codice_fiscale", genitore.p.cf)],
        [d.m(altro_genitore), _dato(d, "documento_identita", altro_genitore.p.passaporto), _dato(d, "codice_fiscale", altro_genitore.p.cf)],
        [d.m(minore, "rev"), _dato(d, "documento_identita", minore.p.passaporto), _dato(d, "codice_fiscale", minore.p.cf)],
    ])
    d.p("Nascita della minore: ", _dato(d, "data_nascita", minore.p.nascita.strftime("%d-%m-%Y"), "indiretto"),
        ". Residenza del nucleo: ", _dato(d, "indirizzo", genitore.p.indirizzo), ".")
    d.p("Accompagnatore: ", d.m(accompagnatore, "rev"), ", patente ",
        _dato(d, "documento_identita", accompagnatore.p.patente), "; contatto ",
        _dato(d, "telefono", "+33 (0)6 %02d %02d %02d %02d" %
              (seme % 100, (seme * 3) % 100, (seme * 7) % 100, (seme * 11) % 100)), ".")
    d.p("Il viaggio è organizzato da ", d.m(s), ", P.IVA ", _dato(d, "piva", s.p.piva),
        ", referente ", d.m(referente), "; prenotazione ", _dato(d, "numero_pratica", "VIAG-%04d-UM" % seme), ".")
    d.p("La minore è chiamata in famiglia «", d.mx(minore, "Lucciola"),
        "». Nella scheda destinata all'accompagnatore si legge: «", d.mx(minore, "Lucciola"), " — ",
        d.segnala("salute", _dato(d, "dato_sanitario", "allergia alle proteine del latte; piano individuale SAL-%d" % seme, "indiretto")), "».")
    d.li("Recapito del primo genitore: ", _dato(d, "email", "genitore.%d@famiglia.example.invalid" % seme), ".")
    d.li("Polizza di assistenza: ", _dato(d, "numero_polizza", "ASS-UM-%d/%d" % (seme * 61, giorno.year)), ".")
    d.li("Targa del veicolo dell'accompagnatore: ", _dato(d, "targa", accompagnatore.p.targa), ".")
    d.p("Raccolta delle firme a cura di ", d.m(incaricato, "init"), ". Firme:")
    d.p(_nome_md(d, genitore), ".")
    d.p(d.m(altro_genitore, "caps"), ".")
    d.caso("minore", "omonimia_familiare", "soprannome_minore", "salute_minore", "telefono_estero")
    return _chiudi(d, i, p, s, giorno, "Tribunale di Perugia")


def riservatezza_due_diligence(seme):
    d, i, p, s, giorno = _apri(
        seme, 8, "riservatezza_due_diligence", "Accordo di riservatezza per due diligence",
        ("referente della divulgante", "referente della ricevente", "consulente legale", "tecnico autorizzato", "custode della documentazione"))
    divulgante, ricevente, consulente, tecnico, custode = p
    seconda = _societa(d, i, seme + 136, 7)
    d.p("Tra ", d.m(s), " e ", d.m(seconda), ", rappresentate per questo accordo da ",
        d.m(divulgante, "rev"), " e ", d.m(ricevente), ".")
    d.p("Partite IVA: divulgante ", _dato(d, "piva", s.p.piva),
        "; ricevente ", _dato(d, "piva", seconda.p.piva),
        ". Sede della stanza documentale: ",
        _dato(d, "indirizzo", "Passaggio delle Lanterne Spente, snc, unità %d, 09121 Cagliari" % (seme % 29 + 1)), ".")
    d.h(2, "Perimetro delle informazioni")
    d.p("L'operazione è denominata ", _dato(d, "altro", "Progetto Asteria-%d" % seme, "indiretto"),
        ". Il fascicolo riservato è ", _dato(d, "numero_pratica", "DD/%d/%d/β" % (giorno.year, seme * 71)), ".")
    d.tabella([
        ["Autorizzato", "Utenza assegnata", "Documento di riscontro"],
        [d.m(tecnico, "caps"), _dato(d, "altro", "guest_%d.readonly" % seme), _dato(d, "documento_identita", tecnico.p.passaporto)],
        [d.m(custode), _dato(d, "altro", "vault-%d-custode" % seme), _dato(d, "documento_identita", custode.p.ci)],
    ])
    d.p("Il consulente ", d.m(consulente, "initr"), " verifica le richieste di accesso; PEC ",
        _dato(d, "pec", consulente.p.pec), ". Il tecnico conferma il C.F. ",
        _dato(d, "codice_fiscale", tecnico.p.cf), ".")
    mail = "custode.%d@archivio.example.invalid" % seme
    d.p("Sulla copertina scansionata è riportato il recapito del custode:")
    d.tabella([["Contatto", "Recapito"],
               ["Custode", _resa_md(d, "email", mail,
                                    mail.replace("@", " [at] ").replace(".", " [dot] "))]])
    d.p("PEC della divulgante: ", _dato(d, "pec", s.p.pec),
        ". Telefono per la restituzione dei supporti: ",
        _dato(d, "telefono", "tel:+39-055-%03d-%04d" % (seme % 1000, (seme * 73) % 10000)), ".")
    d.li("Supporto cifrato: matricola ", _dato(d, "altro", "USB{%04d}-R" % seme), ".")
    d.li("Planimetria del sito: foglio/particella/subalterno ",
         _dato(d, "dati_catastali", "%d/%d/%d" % (seme % 87 + 1, seme * 79, seme % 17 + 1), "indiretto"), ".")
    d.p("Ogni destinatario restituisce i supporti al termine dell'esame. Il divieto di divulgazione sopravvive ",
        "alla chiusura delle trattative. Firme: ", d.m(divulgante, "capsd"), "; ", d.m(ricevente, "init"), ".")
    d.caso("email_offuscata_solo_md", "utenze_documentali", "identificativo_catastale")
    return _chiudi(d, i, p, s, giorno, "Tribunale di Cagliari")


MODELLI = [memoria_istruttoria, assemblea_societaria, affitto_ramo, nomina_arbitro,
           riabilitazione_penale, dichiarazione_terzo, espatrio_minore,
           riservatezza_due_diligence]
SEMI_PREDEFINITI = range(401, 401 + len(MODELLI))

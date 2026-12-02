"""Secondo insieme indipendente: documenti e identità interamente sintetici.

Non contiene consulenza né precedenti verificati: anche gli estremi delle
citazioni di Cassazione sono inventati, usati soltanto come controlli negativi.
Dipende esclusivamente dall'API pubblica del corpus e dalla fabbrica di identità.
Le varianti Markdown non sono aggiunte alle menzioni del documento Word.
"""
from identita import Identita, Societa, partita_iva
from modello_doc import Doc, B, OCR


def _avvio(seme, slug, titolo, persone, impresa):
    fabbrica = Identita(seme)
    d = Doc(slug, titolo, seme)
    d.h(1, titolo.upper())
    elenco = [d.persona(fabbrica.persona(genere, nome=nome, cognome=cognome,
                                       anni=anni), ruolo, minore=minore)
              for nome, cognome, genere, ruolo, anni, minore in persone]
    s = Societa()
    s.nome = "%s %d" % (impresa, seme)
    s.forma = "srl"
    s.scritto = s.nome + " S.r.l."
    s.breve = s.nome
    s.piva = partita_iva(fabbrica.rng)
    societa = d.societa(s)
    return d, fabbrica, elenco, societa


def _adulto(nome, cognome, genere, ruolo):
    return nome, cognome, genere, ruolo, (1958, 1994), False


def _dato(d, categoria, testo, classe="diretto", dove="document"):
    """Registra anche la scelta manuale che l'avvocato farebbe nell'oracolo."""
    esiste = any(x["testo"] == testo for x in d.oracolo_altri)
    categorie = {"comune", "altro", "telefono", "cap", "iban", "numero_rg",
                 "indirizzo", "piva", "pec", "conto_corrente", "email",
                 "data_nascita", "documento_identita", "codice_fiscale", "targa", "url"}
    # Lo schema del corpus usa «altro» per gli identificativi specialistici;
    # la descrizione più precisa resta nel segnaposto manuale dell'oracolo.
    valore = d.dato(categoria if categoria in categorie else "altro", testo, classe, dove)
    if not esiste:
        d.oracolo_altri.append({"testo": testo, "segnaposto": "[%s]" % categoria})
    return valore


def _variante_md(d, categoria, originale, resa):
    valore = _dato(d, categoria, originale)
    entita = next(e for e in d.entita
                  if e.categoria == categoria and originale in e.menzioni)
    d.md_only(entita, resa)
    # L'oracolo elenca anche la forma effettivamente leggibile nell'estrazione.
    d.oracolo_altri.append({"testo": resa, "segnaposto": "[%s]" % categoria})
    return OCR(valore, resa)


def _chiusura(d, fabbrica, redattore, referente, societa):
    """Accessori editoriali; nessun nominativo cancellato torna nel corpo."""
    escluso = d.persona(fabbrica.persona("F", nome="Eulalia Noemi",
                                       cognome="Vetracalma"),
                        "referente di una bozza superata, solo cancellazione")
    escluso.solo_rev = True
    d.p("Rubrica della versione precedente: ",
        *d.revisione(d.m(escluso, dove="revisione_cancellata"),
                     "riferimento eliminato prima della sottoscrizione"), ".")
    d.p(d.commento("Controllo della copia", d.m(redattore, dove="comments"),
                   "Confrontare l'allegato custodito da "
                   + d.m(referente, dove="comments") + "."))
    d.p("Annotazione di trasmissione", d.nota(
        "La copia è stata consegnata a " + d.m(referente, "rev", dove="footnotes")
        + "; l'originale resta nel fascicolo riservato."), ".")
    url = "https://archivio.example.invalid/%s/%d/copia" % (d.slug, d.seme)
    _dato(d, "url", url, dove="link")
    d.p("Indice degli allegati: ", d.link(_dato(d, "url", url), url))
    d.extras["header"] = "COPIA DI LAVORO — " + d.m(societa, dove="header")
    d.extras["footer"] = "Recapito per rettifiche: " + _dato(
        d, "email", "rettifiche.%d@example.invalid" % d.seme, dove="footer")
    d.extras["meta_autore"] = d.m(redattore, dove="metadati")
    d.extras["autore_revisione"] = d.m(redattore, dove="metadati")
    d.extras["meta_studio"] = d.m(societa, dove="metadati")
    d.caso("accessori_docx", "oracolo_manuale", "verifica_indipendente_2")
    assert 20 <= len(d.entita) <= 35
    assert len(d.negativi) >= 4
    return d


def appello_civile(seme):
    d, f, (parte, avv, teste, incaricata), s = _avvio(
        seme, "appello_civile", "Atto di appello civile", [
            _adulto("Anaïs Léonie", "Del Ponte", "F", "appellante"),
            _adulto("Ivo Nereo", "Della Riva", "M", "difensore"),
            _adulto("Nadir", "Luce", "M", "testimone"),
            _adulto("Mirela", "Sottoluna", "F", "incaricata della consegna"),
        ], "Tessitura Velaronda")
    d.p(d.neg("Corte d'appello di Bologna"), " — sezione civile.")
    d.p("Appellante: ", B(d.m(parte, "rev")), "; appellata: ", d.m(s, "caps"), ".")
    d.p("Impugnazione iscritta al ", _dato(d, "numero_rg", "R.G.A.C. %d/2025-bis" % seme,
                                         "indiretto"), "; decisione di primo grado: ",
        _dato(d, "numero_provvedimento", "sentenza %d/25 — repertorio C" % (seme + 600)), ".")
    d.p("L'appellante, nata il ", _dato(d, "data_nascita", parte.p.nascita.strftime("%Y.%m.%d"),
                                      "indiretto"), " in ",
        _dato(d, "comune", parte.p.comune_nascita, "indiretto"),
        ", dichiara il codice fiscale ", _dato(d, "codice_fiscale", parte.p.cf.lower()),
        " e il recapito ", _dato(d, "indirizzo", "Corte delle Lanterne s.n.c., interno Ω, 50129 Firenze"), ".")
    d.p("Elezione di domicilio presso l'avv. ", d.m(avv), ", ",
        _dato(d, "indirizzo", "Passaggio delle Vele 4/ter, scala C, 80124 Napoli"),
        "; PEC ", _dato(d, "pec", "difesa.%d@pec.example.invalid" % seme), ".")
    d.h(2, "Motivi e richieste")
    d.p("Si censura l'omessa valutazione della ricevuta ",
        _dato(d, "numero_pratica", "CONSEGNA-A/%d/β" % seme),
        ", firmata da ", d.m(incaricata, "initr"), ". La deposizione di ", d.m(teste),
        " è trascritta nell'allegato. ", d.m(teste, "sur"), " conferma la restituzione dei rotoli.")
    d.li("Documento dell'appellante: ", _dato(d, "documento_identita", parte.p.passaporto))
    d.li("Contatto per l'interrogatorio: ", _dato(d, "telefono", "+39 (0)55 / 70 42 %03d" % seme))
    d.li("Identificativo fiscale dell'appellata: ", _dato(d, "piva", s.p.piva))
    d.p("La quietanza indica il conto ", _dato(d, "iban", parte.p.iban),
        "; la distinta reca il riferimento ", _dato(d, "numero_operazione", "TRN-%d-Z9/04" % seme), ".")
    d.p("La richiesta è formulata ai sensi dell'", d.neg("art. 342 c.p.c."),
        ". Si domanda la restituzione di ", d.neg("euro 27.315,40"), ".")
    d.p("Udienza indicata: ", d.neg("17 febbraio 2027, ore 09:45"), ".")
    d.p("Indice delle citazioni della bozza: ",
        d.neg("Cass. civ., sez. II, n. 70431/2024"), " (riferimento sintetico di collaudo).")
    d.tabella([["Allegato", "Custode", "Posizione"],
               ["Originale della quietanza", d.m(incaricata),
                _dato(d, "numero_archivio", "ARM-%d / ripiano δ" % seme)],
               ["Verbale testimoniale", d.m(avv, "init"),
                _dato(d, "email", "prove.%d@example.invalid" % seme)]])
    d.p("Sottoscritto: ", d.m(avv, "capsd"))
    d.caso("appello", "ruolo_con_suffisso", "anagrafica_internazionale")
    return _chiusura(d, f, avv, incaricata, s)


def ricorso_tar(seme):
    d, f, (ric, avv, progettista, responsabile), s = _avvio(
        seme, "ricorso_tar", "Ricorso al TAR", [
            _adulto("Sorin Teodor", "Delle Nevi", "M", "ricorrente"),
            _adulto("Lidia Mei", "Chiaravento", "F", "difensora"),
            _adulto("João Rui", "Vale Seco", "M", "progettista"),
            _adulto("Alma", "Rame", "F", "responsabile del procedimento"),
        ], "Laboratorio Orivela")
    d.p(d.neg("Tribunale amministrativo regionale per il Lazio"), ".")
    d.p("Ricorso di ", d.m(ric), ", titolare dell'intervento; controinteressata ",
        d.m(s), ", P. IVA ", _dato(d, "piva", " ".join([s.p.piva[:4], s.p.piva[4:8], s.p.piva[8:]])), ".")
    d.p("Difesa e procura all'avv. ", d.m(avv), ", PEC ",
        _dato(d, "pec", "tar.%d@pec.example.invalid" % seme), "; telefono ",
        _dato(d, "telefono", "0039.06.812.%04d" % seme), ".")
    d.p("Diniego ", _dato(d, "protocollo", "prot. URB/Δ/%d-25" % seme),
        " relativo alla domanda ", _dato(d, "numero_pratica", "SUAP:%d:Z-7" % seme),
        "; fascicolo giudiziario ", _dato(d, "numero_rg", "%d/2026 REG.RIC." % seme, "indiretto"), ".")
    d.p("Il ricorrente è identificato dal C.F. ", _dato(d, "codice_fiscale", ric.p.cf),
        ", nato il ", _dato(d, "data_nascita", ric.p.nascita_txt, "indiretto"),
        "; domicilio ", _dato(d, "indirizzo", "Località Sette Anelli, lotto 9-B, 06129 Perugia"), ".")
    d.h(2, "Intervento e istruttoria")
    d.p("L'area censita al ", _dato(d, "dati_catastali", "foglio 73, particella %d, subalterno 8" % seme,
                                  "indiretto"), " comprende una serra sperimentale. La relazione di ",
        d.m(progettista, "rev"), " porta la firma digitale ",
        _dato(d, "seriale_certificato", "cert:4A:%04X:8B:03" % seme), ".")
    d.tabella([["Interlocutore", "Funzione", "Recapito"],
               [d.m(responsabile, "caps"), "Responsabile del procedimento",
                _dato(d, "email", "istruttoria.%d@example.invalid" % seme)],
               [d.m(progettista, "init"), "Tecnico incaricato",
                _dato(d, "telefono", "+351 21 45 %02d %03d" % (seme % 100, seme))]])
    d.p("Il ricorrente chiede l'annullamento del diniego per difetto di istruttoria. "
        "La domanda cautelare richiama l'", d.neg("art. 55 c.p.a."), ".")
    d.li("Documento di riconoscimento allegato: ", _dato(d, "documento_identita", ric.p.ci))
    d.li("Codice di accesso al fascicolo tecnico: ", _dato(d, "codice_accesso", "URB-%d-N9M4" % seme))
    d.li("Recapito della controinteressata: ", _dato(d, "indirizzo", "Traversa dei Sestanti 2/A, 70128 Bari"))
    d.p("Contributo indicato nel prospetto: ", d.neg("euro 650,00"),
        "; camera di consiglio richiesta per il ", d.neg("21 gennaio 2027"), ".")
    d.p("Deposito curato da ", d.m(avv, "sur"), "; elaborati conservati da ", d.m(progettista), ".")
    d.caso("amministrativo", "identificativi_tecnici", "tabella_recapiti")
    return _chiusura(d, f, avv, progettista, s)


def testamento_trascritto(seme):
    d, f, (testatrice, erede, esecutore, trascrittrice), s = _avvio(
        seme, "testamento_trascritto", "Testamento olografo trascritto", [
            _adulto("Ada Ofelia", "Della Bruma", "F", "testatrice"),
            ("Elian", "Della Bruma", "M", "nipote beneficiario", (2013, 2016), True),
            _adulto("René Marc", "Serralunga", "M", "esecutore testamentario"),
            _adulto("Yara", "Dei Salici", "F", "curatrice della trascrizione"),
        ], "Custodia Lunacava")
    d.p("Trascrizione conservativa. Le parentesi quadre descrivono la disposizione delle righe.")
    d.p("«Io sottoscritta ", d.m(testatrice), ", detta ", d.mx(testatrice, "Ninfea"),
        ", nata il ", _dato(d, "data_nascita", testatrice.p.nascita.strftime("%d–%m–%Y"), "indiretto"),
        " a ", _dato(d, "comune", testatrice.p.comune_nascita, "indiretto"), ", dispongo quanto segue.")
    d.p("Abito in ", _dato(d, "indirizzo", "Podere La Bussola, casa 3 senza civico, 50129 Firenze"),
        ". Il mio documento è ", _dato(d, "documento_identita", testatrice.p.ci),
        "; il codice fiscale, ricopiato qui, è ", _dato(d, "codice_fiscale", testatrice.p.cf), ".")
    d.p("Lascio al nipote ", d.m(erede), ", che chiamo ", d.mx(erede, "Pulcino"),
        ", nato il ", _dato(d, "data_nascita", erede.p.nascita.strftime("%d.%m.%Y"), "indiretto"),
        ", il saldo del conto ", _dato(d, "iban", testatrice.p.iban_compatto.lower()), ".")
    d.segnala("minore", erede.p.nome_completo)
    d.p("La chiave della cassetta ", _dato(d, "numero_cassetta", "CAV-%d / fila IX" % seme),
        " è nella busta ", _dato(d, "numero_pratica", "sigillo OLO-%d-C" % seme), ".")
    d.p("Nomino esecutore ", d.m(esecutore), ", raggiungibile al ",
        _dato(d, "telefono", "+33 (0)1 40 77 %02d %02d" % (seme % 100, (seme + 11) % 100)),
        " o a ", _dato(d, "email", "esecutore.%d@example.invalid" % seme), ".")
    d.li("Al nipote anche il veicolo targato ", _dato(d, "targa", testatrice.p.targa), ".")
    d.li("La quota in ", d.m(s), ", identificata dalla P.IVA ", _dato(d, "piva", s.p.piva),
         ", resta compresa nel residuo.")
    d.li("L'immobile è individuato da ", _dato(d, "dati_catastali", "foglio 19, mappale %d, sub 12" % seme,
                                            "indiretto"), ".")
    firma_md = testatrice.p.nome + "\n" + testatrice.p.cognome
    d.md_only(testatrice, firma_md)
    d.p("Data della scheda: ", d.neg("5 ottobre 2025"), ". Firma: ",
        OCR(d.m(testatrice), firma_md), "».")
    d.h(2, "Attestazione della trascrizione")
    d.p("Trascrive ", d.m(trascrittrice), "; inventario ",
        _dato(d, "numero_archivio", "INV.OL/%d/rosso" % seme),
        ". Il foglio reca inoltre l'appunto sanitario personale: ",
        _dato(d, "dato_sanitario", "controllo per retinopatia ogni quarantacinque giorni", "indiretto"), ".")
    d.segnala("salute", "controllo per retinopatia ogni quarantacinque giorni")
    d.p("Nota editoriale: ", d.neg("art. 602 c.c."), "; ufficio indicato per la copia: ",
        d.neg("Tribunale di Firenze"), ". Valore presunto: ", d.neg("euro 83.000,00"), ".")
    d.caso("successione", "minore", "soprannomi", "firma_su_due_righe")
    return _chiusura(d, f, trascrittrice, esecutore, s)


def denuncia_sinistro(seme):
    d, f, (assicurata, conducente, teste, liquidatrice), s = _avvio(
        seme, "denuncia_sinistro", "Denuncia di sinistro all'assicurazione", [
            _adulto("Zoë Amira", "Vento", "F", "assicurata"),
            _adulto("Dario Elio", "Delle Isole", "M", "conducente"),
            ("Nila", "Vento", "F", "trasportata minorenne", (2012, 2015), True),
            _adulto("Ingrid", "Van der Seta", "F", "liquidatrice"),
        ], "Mutua Selvario")
    d.p("Spett.le ", d.m(s, "caps"), ", ufficio liquidazioni. Denunciante ", d.m(assicurata), ".")
    d.p("Polizza ", _dato(d, "numero_polizza", "MOB / %d / 00-Σ" % seme),
        "; apertura sinistro ", _dato(d, "numero_pratica", "CLM:%d:2026/X" % seme),
        "; contraente C.F. ", _dato(d, "codice_fiscale", assicurata.p.cf), ".")
    d.p("Punto dell'urto: ", _dato(d, "indirizzo", "Strada poderale dei Cembali, km 3+075, 70129 Bari"),
        ". Coordinate del mezzo: ", _dato(d, "coordinate", "41.08%03d N; 16.87%03d E" % (seme, seme),
                                           "indiretto"), ".")
    d.tabella([["Veicolo", "Conducente", "Estremi"],
               [_dato(d, "targa", assicurata.p.targa), d.m(conducente, "caps"),
                _dato(d, "patente", conducente.p.patente)],
               ["Telaio del veicolo assicurato", "—",
                _dato(d, "telaio", "ZFA00000%09d" % seme)]])
    d.p("Era a bordo ", d.m(teste), ", nata il ",
        _dato(d, "data_nascita", teste.p.nascita.strftime("%d/%m/%y"), "indiretto"),
        ". Il pronto soccorso ha assegnato il codice ",
        _dato(d, "numero_referto", "PS-PED/%d/26" % seme), ".")
    d.segnala("minore", teste.p.nome_completo)
    salute = "contusione della spalla sinistra con limitazione funzionale"
    d.p("Esito riferito per la trasportata: ", _dato(d, "dato_sanitario", salute, "indiretto"), ".")
    d.segnala("salute", salute)
    d.p("La liquidatrice ", d.m(liquidatrice, "init"), " richiede la ricevuta del soccorso ",
        _dato(d, "numero_ricevuta", "CAR/%d/R7" % seme),
        ". Il conducente ", d.m(conducente, "nome"), " conferma la dinamica.")
    d.li("Invio documenti: ", _dato(d, "email", "sinistri+%d@example.invalid" % seme))
    d.li("Richiamare al numero ", _dato(d, "telefono", "(+39) 347 / 20.%05d" % seme))
    d.li("Domicilio assicurata: ", _dato(d, "indirizzo", "Rampa del Corallo 6 int. ½, 80129 Napoli"))
    iban = assicurata.p.iban_compatto
    d.p("Per l'accredito: ", _variante_md(d, "iban", iban, iban[:15] + "\n" + iban[15:]), ".")
    d.p("Conferma delle coordinate nel mandato sottoscritto: ", _dato(d, "iban", iban), ".")
    d.p("Documento della firmataria: ", _dato(d, "documento_identita", assicurata.p.ci), ".")
    d.p("Danno stimato ", d.neg("euro 4.820,75"), "; appuntamento peritale ",
        d.neg("9 marzo 2027 alle 14:10"), ". Riserva ai sensi dell'", d.neg("art. 2054 c.c."), ".")
    d.p("Ufficio giudiziario indicato nel modulo: ", d.neg("Tribunale di Bari"), ".")
    d.p("Firma dell'assicurata: ", d.m(assicurata, "rev"))
    d.caso("assicurazione", "salute_minore", "iban_md_multilinea")
    return _chiusura(d, f, liquidatrice, conducente, s)


def licenziamento_disciplinare(seme):
    d, f, (dip, direttrice, delegato, consulente), s = _avvio(
        seme, "licenziamento_disciplinare", "Lettera di licenziamento disciplinare", [
            _adulto("Jean-Basile", "D'Arcoverde", "M", "dipendente destinatario"),
            _adulto("Ester Nour", "Ferro", "F", "direttrice del personale"),
            _adulto("Maksim", "Velinov", "M", "delegato del lavoratore"),
            _adulto("Leda", "Sopravalle", "F", "consulente del lavoro"),
        ], "Officine Trivoluce")
    d.p("RISERVATA PERSONALE — ", d.m(dip, "caps"), " — matricola ",
        _dato(d, "matricola", "HR-%d/7C" % seme), ".")
    d.p("Spedizione a ", _dato(d, "indirizzo", "Case Sparse delle Corde 18/b, c/o portineria, 10129 Torino"),
        "; raccomandata ", _dato(d, "numero_spedizione", "AR %012d-IT" % (seme * 123457)), ".")
    d.p("La società ", d.m(s), ", P.IVA ", _dato(d, "piva", s.p.piva),
        ", comunica la decisione sottoscritta da ", d.m(direttrice), ".")
    d.p("Facciamo seguito alla contestazione ", _dato(d, "protocollo", "DISC.%d/26-ris" % seme),
        " e al verbale di audizione ", _dato(d, "numero_pratica", "AUD-%d/26-b" % seme), ".")
    d.h(2, "Esame delle giustificazioni")
    d.p("Lei è stato assistito da ", d.m(delegato), ", indicato nel verbale come ",
        d.mx(delegato, "M. V."), ". Il delegato ha prodotto la registrazione del badge ",
        _dato(d, "badge", "RFID:AA-%04X-09" % seme),
        " e del terminale assegnato ", _dato(d, "numero_dispositivo", "TERM-%d-Q4" % seme), ".")
    d.p("Il verbale menziona il suo incarico di ",
        _dato(d, "mansione", "unico addetto notturno alla camera di essiccazione numero sette", "indiretto"),
        ". Le giustificazioni sono state esaminate dalla consulente ", d.m(consulente, "init"), ".")
    d.p("La decisione è comunicata ai sensi dell'", d.neg("art. 7 dello Statuto dei lavoratori"),
        ", con riferimento alla documentazione allegata. Il saldo provvisorio è ",
        d.neg("euro 2.340,16"), ".")
    d.tabella([["Restituzione", "Identificativo", "Referente"],
               ["Telefono aziendale", _dato(d, "imei", "35%013d" % (seme * 81237)), d.m(direttrice, "rev")],
               ["Permesso parcheggio", _dato(d, "numero_permesso", "PARK-%d/β" % seme), d.m(consulente)]])
    d.p("Anagrafica paghe: C.F. ", _dato(d, "codice_fiscale", dip.p.cf),
        "; nato il ", _dato(d, "data_nascita", dip.p.nascita.strftime("%Y/%m/%d"), "indiretto"), ".")
    d.p("Recapito privato per la consegna del prospetto: ",
        _dato(d, "email", "personale.%d@example.invalid" % seme),
        "; SMS ", _dato(d, "telefono", "349-%03d-08-71" % seme),
        "; conto per le competenze residue ", _dato(d, "iban", dip.p.iban_compatto), ".")
    d.p("Restituzione fissata al ", d.neg("12 gennaio 2027, ore 11:30"),
        ". Ufficio richiamato nel modulo informativo: ", d.neg("Tribunale di Torino"), ".")
    d.p("Per ricevuta, ", d.m(dip, "init"), ". Per la società, ", d.m(direttrice, "capsd"), ".")
    d.caso("disciplinare", "identificativi_aziendali", "iniziali_autonome")
    return _chiusura(d, f, consulente, direttrice, s)


def accesso_atti(seme):
    d, f, (istante, delegata, funzionario, tecnico), s = _avvio(
        seme, "accesso_atti", "Istanza di accesso agli atti", [
            _adulto("Naïma", "Delle Onde", "F", "istante"),
            _adulto("Eva Sol", "Cenere", "F", "delegata"),
            _adulto("Artur", "Dei Venti", "M", "funzionario destinatario"),
            _adulto("Lorenzo Kai", "Foscalba", "M", "tecnico incaricato"),
        ], "Archivio Vetrariva")
    d.p("Alla segreteria del procedimento; all'attenzione di ", d.m(funzionario, "initr"), ".")
    d.p("La sottoscritta ", d.m(istante), ", a mezzo della delegata ", d.m(delegata),
        ", chiede copia integrale del fascicolo ", _dato(d, "numero_pratica", "ED/ACCESSO-%d/C" % seme), ".")
    cf = istante.p.cf
    d.p("Identificazione: C.F. ", _variante_md(d, "codice_fiscale", cf, cf[:6] + " " + cf[6:]),
        "; nata in data ", _dato(d, "data_nascita", istante.p.nascita_txt, "indiretto"),
        "; documento ", _dato(d, "documento_identita", istante.p.ci), ".")
    d.p("L'interesse deriva dalla proprietà dell'unità in ",
        _dato(d, "indirizzo", "Vicolo delle Sfere 11 rosso, piano ammezzato, 16129 Genova"),
        ", censita al ", _dato(d, "dati_catastali", "foglio 55, mappale %d, sub. 9" % seme, "indiretto"), ".")
    d.h(2, "Documenti richiesti")
    d.li("Autorizzazione ", _dato(d, "numero_autorizzazione", "AU-%d/1998-C" % seme), ".")
    d.li("Verbale di ispezione ", _dato(d, "numero_verbale", "ISP/%d/2024-V" % seme), ".")
    d.li("Tavola progettuale ", _dato(d, "numero_elaborato", "ELAB-%d-π2" % seme),
         " sottoscritta da ", d.m(tecnico), ".")
    d.p("Il materiale è stato digitalizzato da ", d.m(s), ", P.IVA ", _dato(d, "piva", s.p.piva),
        ". La segnatura di archivio è ", _dato(d, "numero_archivio", "BUSTA %d / faldone azzurro" % seme), ".")
    d.tabella([["Consegna", "Recapito"],
               [d.m(delegata, "capsd"), _dato(d, "pec", "delega.%d@pec.example.invalid" % seme)],
               [d.m(tecnico, "init"), _dato(d, "email", "rilievo.%d@example.invalid" % seme)],
               [d.m(istante, "sur"), _dato(d, "telefono", "+39 010 / 70 %04d" % seme)]])
    d.p("Documento della delegata: ", _dato(d, "documento_identita", delegata.p.passaporto),
        "; domicilio per eventuali copie cartacee: ",
        _dato(d, "indirizzo", "Salita delle Meridiane 2/8, 16128 Genova"), ".")
    d.p("Ricevuta del versamento ", _dato(d, "numero_operazione", "IUV-%015d" % (seme * 27181)),
        ", per ", d.neg("euro 18,50"), ". Si richiama l'", d.neg("art. 22 legge 241/1990"), ".")
    d.p("Accesso concordato per il ", d.neg("18 dicembre 2026 alle 10:00"),
        ". La copia serve anche per un procedimento dinanzi al ", d.neg("Tribunale di Genova"), ".")
    d.p("Firma della richiedente: ", d.m(istante, "rev"), ".")
    d.caso("accesso_documentale", "cf_md_spaziato", "indirizzi_con_civico_rosso")
    return _chiusura(d, f, delegata, tecnico, s)


def ricevuta_deposito(seme):
    d, f, (avv, cliente, cancelliera, tecnico), s = _avvio(
        seme, "ricevuta_deposito", "Ricevuta di deposito telematico", [
            _adulto("Nora Selin", "Dell'Arco", "F", "avvocata depositante"),
            _adulto("Tarek Ennio", "Valdombra", "M", "parte rappresentata"),
            _adulto("Ilse", "Prato", "F", "cancelliera"),
            _adulto("Elio Jun", "Ceralunga", "M", "tecnico dell'assistenza"),
        ], "Trasmissioni Nemboria")
    d.p("ESITO: ACCETTATO — ", d.neg("Tribunale di Verona"), " — area civile.")
    d.p("Depositante ", d.m(avv, "caps"), "; parte ", d.m(cliente),
        "; gestore del servizio ", d.m(s), ".")
    d.tabella([["Campo", "Valore"],
               ["Numero fascicolo", _dato(d, "numero_rg", "N.R.G.A.C. %d/2026" % seme, "indiretto")],
               ["Id busta", _dato(d, "id_busta", "busta-%08x-04af-4ade-bc12-000000000001" % seme)],
               ["Message-ID", _dato(d, "message_id", "<deposito.%d.007@pec.example.invalid>" % seme)],
               ["Mittente", _dato(d, "pec", "depositante.%d@pec.example.invalid" % seme)],
               ["Codice fiscale mittente", _dato(d, "codice_fiscale", avv.p.cf)],
               ["Codice fiscale parte", _dato(d, "codice_fiscale", cliente.p.cf)],
               ["Seriale firma", _dato(d, "seriale_certificato", "02:CA:%06X:71:AF" % seme)],
               ["Impronta allegato", _dato(d, "impronta_documento", "%064x" % (seme * 987654321))],
               ["Identificativo pagamento", _dato(d, "numero_operazione", "PAGOPA-%018d" % (seme * 12347))]])
    nome_file = "memoria_%s_%d.pdf.p7m" % (cliente.p.cognome, seme)
    d.p("Allegato principale: ", _dato(d, "nome_file", nome_file), ".")
    # Il cognome è una menzione effettiva anche dentro il nome dell'allegato.
    d.mx(cliente, cliente.p.cognome)
    d.p("Verifica manuale a cura di ", d.m(cancelliera),
        ". L'annotazione «firma leggibile» è riferita a ", d.m(avv, "init"), ".")
    d.h(2, "Estratto dell'assistenza allegato alla ricevuta")
    d.p("Operatore ", d.m(tecnico, "rev"), "; ticket ",
        _dato(d, "numero_pratica", "HELP-%d/PEC-04" % seme),
        "; postazione ", _dato(d, "indirizzo_ip", "192.0.2.%d" % (seme % 200 + 1)), ".")
    d.p("Recapito comunicato dal cliente: ", _dato(d, "email", "cliente.%d@example.invalid" % seme),
        "; numero per richiamata ", _dato(d, "telefono", "0039 328 %03d 64 18" % seme), ".")
    d.p("Il gestore, P.IVA ", _dato(d, "piva", s.p.piva),
        ", associa la ricevuta all'utenza ", _dato(d, "username", "utenza_civile_%d_x" % seme), ".")
    d.p("Codice di consultazione temporaneo: ", _dato(d, "codice_accesso", "READ-%d-Q8W2" % seme), ".")
    d.p("Ricezione: ", d.neg("2026-12-01T23:59:58+01:00"),
        "; contributo ", d.neg("euro 259,00"), "; udienza ", d.neg("14 aprile 2027"), ".")
    d.p("Attestazione finale della depositante: ", d.m(avv), ".")
    d.caso("deposito_telematico", "identificativi_macchina", "nome_nel_file")
    return _chiusura(d, f, avv, tecnico, s)


def elenco_creditori(seme):
    d, f, (debitore, gestore, creditrice, garante), s = _avvio(
        seme, "elenco_creditori", "Elenco creditori per sovraindebitamento", [
            _adulto("Oskar Eli", "Della Selce", "M", "debitore"),
            _adulto("Mina Louise", "Argento", "F", "gestora della procedura"),
            _adulto("Irène", "Vallescura", "F", "creditrice privata"),
            _adulto("Pietro Naim", "Sottocielo", "M", "garante"),
        ], "Credito Oricanto")
    d.p("Allegato riservato al fascicolo ", _dato(d, "numero_rg", "R.G. V.G. OCC-%d/2026" % seme,
                                             "indiretto"), " presso il ", d.neg("Tribunale di Parma"), ".")
    d.p("Debitore: ", d.m(debitore), ", C.F. ", _dato(d, "codice_fiscale", debitore.p.cf),
        ", nato il ", _dato(d, "data_nascita", debitore.p.nascita.strftime("%d %m %Y"), "indiretto"),
        ", residente in ", _dato(d, "indirizzo", "Borgata del Pendolo 8/C, 43126 Parma"), ".")
    d.p("Gestora incaricata: ", d.m(gestore), "; pratica interna ",
        _dato(d, "numero_pratica", "OCC/RIS-%d/26" % seme), ".")
    d.tabella([["Creditore", "Titolo e posizione", "Recapito", "Importo"],
               [d.m(s, "caps"), _dato(d, "numero_contratto", "FIN-%d/2019-8" % seme),
                _dato(d, "pec", "credito.%d@pec.example.invalid" % seme), d.neg("euro 19.450,00")],
               [d.m(creditrice, "rev"), _dato(d, "numero_riconoscimento", "SCR.PRIV.%d/2022" % seme),
                _dato(d, "indirizzo", "Vicolo delle Funi 3, 43125 Parma"), d.neg("euro 6.725,80")]])
    d.p("Identificazione della società creditrice: P.IVA ", _dato(d, "piva", s.p.piva),
        "; posizione debitoria ", _dato(d, "numero_posizione", "NDG:%09d/2" % seme), ".")
    d.p("La creditrice ", d.m(creditrice, "sur"), " ha comunicato il C.F. ",
        _dato(d, "codice_fiscale", creditrice.p.cf), "; il garante ", d.m(garante),
        " risulta nella fideiussione ", _dato(d, "numero_garanzia", "FID-%d-III" % seme), ".")
    d.h(2, "Risorse e recapiti")
    d.li("Rapporto di conto del debitore: ", _dato(d, "iban", debitore.p.iban), ".")
    d.li("Indirizzo per le comunicazioni: ", _dato(d, "email", "riservato.%d@example.invalid" % seme), ".")
    d.li("Telefono della gestora: ", _dato(d, "telefono", "+39.0521.%03d.08" % seme), ".")
    d.p("Il debitore svolge l'attività di ",
        _dato(d, "mansione", "restauratore di rulli per organetti da strada", "indiretto"),
        ". La relazione sociale riporta ",
        _dato(d, "dato_sanitario", "terapia continuativa per insufficienza renale", "indiretto"), ".")
    d.segnala("salute", "terapia continuativa per insufficienza renale")
    d.p("Documento del garante: ", _dato(d, "documento_identita", garante.p.ci),
        ". Il garante firma in elenco come ", d.m(garante, "initr"), ".")
    d.p("Comparizione fissata al ", d.neg("26 maggio 2027"), ".")
    d.p("Indice dei riferimenti da controllare: ",
        d.neg("Cass. civ., sez. I, n. 80672/2023"), " (citazione sintetica di collaudo).")
    d.p("Dichiarazione di completezza: ", d.m(debitore, "capsd"), "; verifica della gestora: ",
        d.m(gestore, "rev"), ".")
    d.caso("sovraindebitamento", "creditori_in_tabella", "salute", "identificatori_bancari")
    return _chiusura(d, f, gestore, garante, s)


MODELLI = [appello_civile, ricorso_tar, testamento_trascritto, denuncia_sinistro,
           licenziamento_disciplinare, accesso_atti, ricevuta_deposito, elenco_creditori]
SEMI_PREDEFINITI = range(201, 201 + len(MODELLI))

"""Terzo insieme indipendente: otto facsimili interamente sintetici.

Nessun precedente giudiziario viene asserito. I riferimenti agli uffici sono
controlli negativi; persone, imprese, vicende e identificativi sono inventati.
Dipendenze limitate all'API del corpus e alla fabbrica di identità.
"""
from identita import Identita
from modello_doc import Doc, B, I_, OCR


def _dato(d, categoria, testo, classe="diretto", dove="document"):
    """Registra anche la voce da indicare manualmente nell'oracolo."""
    categorie = {"url", "iban", "documento_identita", "targa", "numero_rg",
                 "codice_fiscale", "comune", "cap", "piva", "email", "altro",
                 "conto_corrente", "telefono", "indirizzo", "data_nascita", "pec"}
    valore = d.dato(categoria if categoria in categorie else "altro", testo, classe, dove=dove)
    voce = {"testo": testo, "segnaposto": "[%s]" % categoria}
    if voce not in d.oracolo_altri:
        d.oracolo_altri.append(voce)
    return valore


def _resa_md(d, categoria, originale, resa):
    """Una sola entità: originale nel DOCX, variante soltanto nel Markdown."""
    _dato(d, categoria, originale)
    e = next(e for e in d.entita
             if e.categoria == categoria and originale in e.menzioni)
    d.md_only(e, resa)
    # L'oracolo manuale deve funzionare anche sulla versione trascritta.
    d.oracolo_altri.append({"testo": resa, "segnaposto": "[%s]" % categoria})
    return OCR(originale, resa)


def _nome_md(d, e, iniziali=False):
    originale = d.m(e, "init" if iniziali else "full")
    resa = (e.p.nome[0] + "." if iniziali else e.p.nome) + "\n" + e.p.cognome
    d.md_only(e, resa)
    return OCR(originale, resa)


def _codice(i, prefisso):
    return "%s-%04d-%06d" % (prefisso, i.seme % 10000, i.rng.randrange(100000, 1000000))


def _base(seme, slug, titolo, ruoli, ruolo_societa, minore=None):
    i = Identita(seme)
    d = Doc(slug, titolo, seme)
    d.h(1, titolo.upper())
    # Nomi composti e stranieri: la scelta cambia con il seme. Le altre
    # caratteristiche e tutti i codici vengono calcolati da Identita.
    nomi = ("Anaïs Maëlle", "Nóra Eszter", "Inés Amalia", "Zoë Leonie",
            "Maryam Noor", "Chloé Agathe", "Lía Sol", "Sílvia Inês")
    cognomi = ("Del Ponte", "Della Neve", "Van der Linde", "De la Vega",
               "D'Avorio", "Di Porto", "Le Guen", "Da Costa", "Della Riva")
    p = []
    for n, ruolo in enumerate(ruoli):
        if n == 0:
            persona = i.persona("F", nome=nomi[seme % len(nomi)],
                                cognome=cognomi[(seme // len(nomi)) % len(cognomi)])
        elif n == minore:
            persona = i.persona("M", anni=(2012, 2017))
        else:
            persona = i.persona()
        p.append(d.persona(persona, ruolo, minore=n == minore))
    s = i.societa("srl")
    # Marchi costruiti qui, senza riutilizzare i nomi commerciali dei modelli.
    sillabe = ("va", "zu", "ne", "fro", "li", "be", "qua", "mo", "sa", "tre")
    marchio = "O" + "".join(sillabe[int(c)] for c in str(abs(seme)))
    s.nome = marchio + " " + ("Archivi", "Laboratori", "Servizi")[seme % 3]
    s.scritto, s.breve = s.nome + " S.r.l.", marchio
    s.pec = marchio.lower() + "@pec.example.invalid"
    soc = d.societa(s, ruolo_societa)
    d.caso("facsimile_indipendente", "identita_variabili", "parti_accessorie")
    if minore is not None:
        d.segnala("minore", d.m(p[minore]))
        # La stessa menzione è resa effettivamente nel corpo.
        d.p("Documento riservato: riguarda il minore ", d.m(p[minore]), ".")
    return d, i, p, soc


def _impresa(d, soc, funzione):
    d.p(funzione, ": ", d.m(soc), "; partita IVA ", _dato(d, "piva", soc.p.piva),
        "; sede di corrispondenza ", _dato(d, "indirizzo", soc.p.sede), ".")


def _controlli(d, i, ufficio, altro_ufficio, importo):
    data = i.data(2027, 2031).strftime("%d.%m.%Y")
    d.p("Dati organizzativi del fascicolo: ", d.neg(ufficio), "; ",
        d.neg(altro_ufficio), ". Importo di riferimento: ", d.neg(importo),
        ". Data di riesame documentale (non data di nascita): ", d.neg(data), ".")


def _accessori(d, i, p, soc):
    """Non introduce dati impliciti nei metadati o menzioni fuori dal gold."""
    curatore, verificatore = p[-1], p[-2]
    d.extras["header"] = "Copia riservata — " + d.m(soc, dove="header")
    email = "revisione.%d@atti.example.invalid" % i.seme
    d.extras["footer"] = "Facsimile sintetico — " + _dato(d, "email", email, dove="footer")
    d.extras["meta_autore"] = d.m(curatore, dove="metadati")
    d.extras["autore_revisione"] = d.m(curatore, dove="metadati")
    d.extras["meta_studio"] = d.m(soc, dove="metadati")
    ritirato = d.persona(i.persona(), "nominativo rimosso dalla bozza")
    ritirato.solo_rev = True
    d.p("Destinatario della copia di lavoro: ",
        *d.revisione(d.m(ritirato, dove="revisione_cancellata"), "archivio riservato"), ".")
    # Autore generico: il builder ne ricava automaticamente le iniziali.
    d.p(d.commento("Controllo della copia", "Redazione", "Lettura affidata a " +
                    d.m(verificatore, dove="comments") + "; non distribuire gli allegati."),
        d.nota("La copia è stata collazionata da " + d.m(curatore, dove="footnotes") + "."))
    url = "https://allegati.example.invalid/%d/%s" % (i.seme, d.slug)
    _dato(d, "url", url, dove="link")
    d.p("Indice degli allegati: ", d.link(_dato(d, "url", url), url), ".")
    d.p("Responsabile della copia: ", d.m(curatore, "init"),
        "; recapito per rettifiche ", _dato(d, "email", email), ".")
    return d


def opposizione_ingiunzione(seme):
    d, i, p, s = _base(seme, "opposizione_ingiunzione", "Opposizione a decreto ingiuntivo",
                       ("opponente", "difensore", "addetto al collaudo", "delegato della società",
                        "domiciliatario"), "opposta")
    a, legale, tecnico, delegato, domiciliatario = p
    _controlli(d, i, "Tribunale di Verona", "Corte d'appello di Venezia", "euro 7.460,25")
    d.p("L'opponente ", B(d.m(a, "rev")), ", codice fiscale ",
        _resa_md(d, "codice_fiscale", a.p.cf, a.p.cf[:8].lower() + " " + a.p.cf[8:].lower()),
        ", propone opposizione all'ingiunzione identificata da ",
        _dato(d, "numero_provvedimento", _codice(i, "D.I."), "indiretto"), ".")
    d.p("Fascicolo collegato: ", _dato(d, "numero_rg", "R.G.A.C./MON " + i.rg().split("n. ")[1], "indiretto"),
        ". Difesa assunta da ", d.m(legale), "; PEC eletta ",
        _dato(d, "pec", legale.p.pec), ". Domicilio presso ", d.m(domiciliatario),
        ", ", _dato(d, "indirizzo", domiciliatario.p.indirizzo), ".")
    _impresa(d, s, "Creditrice indicata nell'ingiunzione")
    d.h(2, "La consegna contestata")
    d.p("Il materiale consegnato non coincideva con il campione. Il collaudatore ",
        d.m(tecnico), " annotò il difetto sul buono ", _dato(d, "numero_pratica", _codice(i, "COLL")),
        ". L'addetto della creditrice, ", d.m(delegato), ", rifiutò la restituzione.")
    d.tabella([["Allegato", "Riferimento", "Sottoscrittore"],
               ["Ordine", _dato(d, "numero_contratto", _codice(i, "ORD")), d.m(a, "initr")],
               ["Documento di trasporto", _dato(d, "numero_documento", _codice(i, "DDT")), d.m(delegato, "rev")]])
    d.p("Il bonifico contestato reca l'IBAN ", _dato(d, "iban", a.p.iban_compatto.lower()),
        "; causale cliente ", _dato(d, "codice_cliente", _codice(i, "CLI")),
        ". Non si tratta di riconoscimento del debito.")
    d.li("Recapito per il confronto tecnico: ", _dato(d, "telefono", tecnico.p.tel.replace(" ", " / ")))
    d.li("Documento di identificazione della delegata: ", _dato(d, "documento_identita", a.p.ci))
    d.p("Nell'ordine l'opponente era registrata con data di nascita ",
        _dato(d, "data_nascita", a.p.nascita.strftime("%Y.%m.%d"), "indiretto"),
        "; indirizzo di consegna ", _dato(d, "indirizzo", a.p.indirizzo), ".")
    d.salto()
    d.h(2, "Richieste")
    d.p("Si domanda la revoca dell'ingiunzione e si contesta l'integrale esecuzione della fornitura. ",
        "La disponibilità al sopralluogo non implica accettazione delle opere. Firma: ", d.m(legale, "caps"), ".")
    return _accessori(d, i, p, s)


def compravendita_notarile(seme):
    d, i, p, s = _base(seme, "compravendita_notarile", "Atto di compravendita notarile",
                       ("venditrice", "acquirente", "interprete", "testimone", "notaio rogante"),
                       "società depositaria delle somme")
    vend, acq, interprete, teste, notaio = p
    _controlli(d, i, "Archivio notarile distrettuale di Bologna", "Tribunale di Bologna", "euro 146.500,00")
    d.p("Repertorio ", _dato(d, "numero_repertorio", _codice(i, "REP")),
        "; raccolta ", _dato(d, "numero_raccolta", _codice(i, "RACC")), ".")
    d.p("Avanti a me ", d.m(notaio), " compaiono ", d.m(vend), ", nata il ",
        _dato(d, "data_nascita", vend.p.nascita.strftime("%d — %m — %Y"), "indiretto"),
        ", identificata mediante passaporto ", _dato(d, "documento_identita", vend.p.passaporto),
        ", e ", d.m(acq), ", documento ", _dato(d, "documento_identita", acq.p.ci), ".")
    d.p("Codici fiscali dichiarati: venditrice ", _dato(d, "codice_fiscale", vend.p.cf),
        "; acquirente ", _dato(d, "codice_fiscale", acq.p.cf), ".")
    d.p("Assiste l'interprete ", d.m(interprete, "rev"), "; è presente il testimone ",
        d.m(teste), ". La parte venditrice dichiara di comprendere la traduzione integrale.")
    d.h(2, "Oggetto e provenienza")
    d.p("Si trasferisce l'unità sita in ", _dato(d, "indirizzo", acq.p.indirizzo),
        ", identificata al catasto da ", _dato(d, "dati_catastali",
        "foglio %d, particella %d, subalterno %d" % (i.rng.randint(10, 90), i.rng.randint(200, 999), i.rng.randint(2, 30)), "indiretto"),
        ". La provenienza è indicata nella nota ", _dato(d, "numero_trascrizione", _codice(i, "R.P.")), ".")
    _impresa(d, s, "Depositaria convenzionale del prezzo")
    d.p("Il prezzo resta sul conto dedicato ", _dato(d, "iban", s.p.iban_compatto),
        " fino alla formalità. Il mandato al pagamento è contraddistinto da ",
        _dato(d, "numero_pratica", _codice(i, "DEP-NOT")), ".")
    d.tabella([["Parte", "Recapito per comunicazioni"],
               [d.m(vend, "caps"), _dato(d, "email", "vendita.%d@rogito.example.invalid" % seme)],
               [d.m(acq, "init"), _dato(d, "telefono", acq.p.tel_fisso.replace(" ", "."))]])
    d.p("Lettura congiunta completata; la venditrice firma secondo l'uso del proprio paese: ",
        d.mx(vend, vend.p.cognome.upper() + ", " + vend.p.nome), ".")
    d.salto()
    d.p("Le chiavi vengono consegnate in busta chiusa; le parti dichiarano che non vi sono occupanti. ",
        "Sottoscrivono altresì ", d.m(interprete, "initr"), " e ", d.m(notaio, "init"), ".")
    return _accessori(d, i, p, s)


def esposto_ordine(seme):
    d, i, p, s = _base(seme, "esposto_ordine", "Esposto al consiglio dell'ordine",
                       ("esponente", "professionista segnalato", "testimone", "nuovo difensore",
                        "delegato al deposito"), "società incaricata dell'archiviazione")
    a, prof, teste, dif, delegato = p
    _controlli(d, i, "Consiglio dell'Ordine degli Avvocati di Genova", "Consiglio Nazionale Forense", "euro 960,00")
    d.p("La sottoscritta ", _nome_md(d, a), ", C.F. ", _dato(d, "codice_fiscale", a.p.cf),
        ", espone fatti relativi all'incarico ", _dato(d, "numero_incarico", _codice(i, "INC")), ".")
    d.p("Il professionista ", d.m(prof), ", tessera di iscrizione ",
        _dato(d, "iscrizione_albo", _codice(i, "ALBO")),
        ", avrebbe omesso di restituire gli originali richiesti. Si sollecita una verifica, senza anticiparne l'esito.")
    _impresa(d, s, "Depositaria materiale dei fascicoli")
    d.p("La busta ", _dato(d, "numero_pratica", _codice(i, "BUSTA")),
        " fu ritirata dal testimone ", d.m(teste), ", chiamato nelle ricevute «", d.mx(teste, "Brina"),
        "». Il nuovo difensore ", d.m(dif), " ne ha chiesto l'inventario.")
    d.tabella([["Fonte", "Identificativo"],
               ["Ricevuta del compenso", _dato(d, "numero_fattura", _codice(i, "PARC"))],
               ["Raccomandata", _dato(d, "codice_spedizione", "7%011d" % i.rng.randrange(10**10))],
               ["Polizza professionale comunicata", _dato(d, "numero_polizza", _codice(i, "RC-PRO"))]])
    d.p("Recapito dell'esponente: ", _dato(d, "indirizzo", a.p.indirizzo),
        "; posta elettronica indicata a voce come ",
        _dato(d, "email", "esponente.%d [chiocciola] posta.example.invalid" % seme),
        "; numero per richiamare ", _dato(d, "telefono", a.p.tel.replace(" ", "-")), ".")
    d.p("Il versamento partì dall'IBAN ", _dato(d, "iban", a.p.iban),
        ". Il registro di accesso riporta il documento ", _dato(d, "documento_identita", teste.p.ci), ".")
    d.li("Comunicazioni tramite PEC del nuovo difensore: ", _dato(d, "pec", dif.p.pec))
    d.li("Delega al deposito a ", d.m(delegato), ", documento ", _dato(d, "documento_identita", delegato.p.ci))
    d.p("Sono allegati soltanto i documenti pertinenti; il supporto consegnato reca matricola ",
        _dato(d, "numero_seriale", _codice(i, "USB")), ". Firma: ", d.m(a, "capsd"), ".")
    return _accessori(d, i, p, s)


def relazione_servizi(seme):
    d, i, p, s = _base(seme, "relazione_servizi", "Relazione dei servizi sociali",
                       ("genitrice", "minore", "educatore", "referente scolastico", "assistente sociale"),
                       "gestore del servizio educativo", minore=1)
    madre, figlio, educ, scuola, ass = p
    _controlli(d, i, "Tribunale per i minorenni di Firenze", "Comune di Firenze", "euro 320,00")
    d.p("Scheda familiare ", _dato(d, "numero_pratica", _codice(i, "NUC")),
        "; procedimento ", _dato(d, "numero_rg", "V.G. MIN./" + _codice(i, "T"), "indiretto"), ".")
    d.p("La madre ", d.m(madre), " riferisce che il figlio ", d.m(figlio, "nome"),
        ", nato il ", _dato(d, "data_nascita", figlio.p.nascita.strftime("%Y/%m/%d"), "indiretto"),
        ", ha ripreso la frequenza. Codice fiscale del minore: ", _dato(d, "codice_fiscale", figlio.p.cf), ".")
    d.p("Il colloquio è condotto da ", d.m(ass), " con l'educatore ", d.m(educ),
        ". Il referente scolastico ", d.m(scuola), " trasmette i soli dati di frequenza.")
    _impresa(d, s, "Gestore degli incontri")
    d.p("Il nucleo occupa l'alloggio ", _dato(d, "indirizzo",
        "Corte delle Lanterne %d, scala Ω, interno 2½, %s" % (seme, madre.p.comune)),
        "; codice assegnazione ", _dato(d, "codice_alloggio", _codice(i, "ALLOG")), ".")
    salute = "episodi di insonnia con risvegli frequenti dopo il trasferimento"
    d.p("È riportata, senza diagnosi formulata dal servizio, la seguente circostanza: ",
        _dato(d, "dato_sanitario", d.segnala("salute", salute), "indiretto"), ".")
    d.tabella([["Indicazione riservata", "Valore"],
               ["Tessera del servizio", _dato(d, "codice_assistito", _codice(i, "ASS"))],
               ["Plesso frequentato", _dato(d, "istituto_scolastico", "Scuola delle Otto Vele %d" % seme, "indiretto")],
               ["Classe", _dato(d, "classe_scolastica", "%dª sezione Q, gruppo %d" % (i.rng.randint(1, 5), seme), "indiretto")]])
    d.li("Contatto della madre: ", _dato(d, "telefono", madre.p.tel), "; ",
         _dato(d, "email", "nucleo.%d@contatti.example.invalid" % seme))
    d.li("Tessera del referente educativo: ", _dato(d, "matricola", _codice(i, "EDU")))
    d.p("Le disponibilità agli incontri sono associate alla prenotazione ",
        _dato(d, "numero_prenotazione", _codice(i, "INCONTRO")),
        ". Il servizio propone una rivalutazione dopo tre incontri, senza valutazioni sulla capacità genitoriale.")
    d.p("Sottoscrizione: ", _nome_md(d, ass), ".")
    return _accessori(d, i, p, s)


def comodato_attrezzature(seme):
    d, i, p, s = _base(seme, "comodato_attrezzature", "Contratto di comodato di attrezzature",
                       ("comodante", "comodatario", "incaricato alla consegna", "tecnico verificatore",
                        "estensore del contratto"), "depositaria logistica")
    a, b, consegna, tecnico, estensore = p
    _controlli(d, i, "Tribunale di Parma", "Camera di commercio dell'Emilia", "euro 4.200,00")
    d.p("Tra ", d.m(a), ", codice fiscale ", _dato(d, "codice_fiscale", a.p.cf),
        ", e ", d.m(b), ", codice fiscale ", _dato(d, "codice_fiscale", b.p.cf),
        ", si conviene l'uso gratuito del bene descritto nell'allegato ",
        _dato(d, "numero_contratto", _codice(i, "COMOD")), ".")
    _impresa(d, s, "Depositaria incaricata della consegna")
    d.tabella([["Bene", "Marcatura", "Condizione"],
               ["Scanner tridimensionale", _dato(d, "numero_seriale", _codice(i, "SCN")), "Funzionante"],
               ["Valigia di calibrazione", _dato(d, "numero_inventario", _codice(i, "INV")), "Sigillata"],
               ["Carrello rimorchio", _dato(d, "targa", i.targa()), "Da restituire con il bene"]])
    d.p("Ritiro presso ", _dato(d, "indirizzo",
        "Strada vicinale del Pozzo senza numero, cancello %d, %s" % (seme, b.p.comune)),
        ". Il consegnatario è ", d.m(consegna, "caps"), ", documento ",
        _dato(d, "documento_identita", consegna.p.patente), ".")
    d.p("Il controllo iniziale compete a ", d.m(tecnico), "; l'estensore ", d.m(estensore),
        " conserva il verbale. Il comodatario consente il controllo su appuntamento.")
    d.li("Richieste di manutenzione: ", _dato(d, "email", "assistenza.%d@comodato.example.invalid" % seme))
    d.li("Recapito del comodatario: ", _dato(d, "telefono", "+39 (0)" + b.p.tel_fisso))
    d.p("La copertura assicurativa comunicata reca numero ", _dato(d, "numero_polizza", _codice(i, "BENI")),
        "; l'eventuale rimborso delle sole spese concordate sarà versato su ",
        _resa_md(d, "iban", a.p.iban_compatto, a.p.iban_compatto.lower()), ".")
    d.p("Il verbale di restituzione userà il codice ", _dato(d, "codice_restituzione", _codice(i, "RESO")),
        ". La chiave elettronica del deposito è censita come ", _dato(d, "codice_accesso", _codice(i, "BADGE")), ".")
    d.p("Il bene non può essere ceduto a terzi. L'utilizzo si conclude alla richiesta di restituzione ",
        "con il preavviso concordato. Letto e sottoscritto: ", d.m(a, "rev"), "; ", d.m(b, "initr"), ".")
    return _accessori(d, i, p, s)


def pronto_soccorso(seme):
    d, i, p, s = _base(seme, "pronto_soccorso", "Verbale di pronto soccorso",
                       ("paziente", "accompagnatore", "infermiere di triage", "medico visitatore",
                        "medico validatore"), "gestore del trasporto sanitario")
    paz, accomp, inf, med, validatore = p
    _controlli(d, i, "Ministero della Salute", "Regione Toscana", "euro 25,00")
    d.p("Accesso ", _dato(d, "numero_accesso", _codice(i, "PS")),
        "; cartella ", _dato(d, "numero_cartella", _codice(i, "CCE")), ".")
    d.tabella([["Assistita", "Nascita", "Identificazione"],
               [d.m(paz, "capsd"), _dato(d, "data_nascita", paz.p.nascita.strftime("%d/%m/%y"), "indiretto"),
                _dato(d, "codice_fiscale", paz.p.cf.lower())]])
    d.p("Domicilio temporaneo: ", _dato(d, "indirizzo", paz.p.indirizzo),
        ". Accompagnatore ", d.m(accomp), ", riconosciuto con documento ",
        _dato(d, "documento_identita", accomp.p.ci), ".")
    _impresa(d, s, "Trasporto di rientro richiesto a")
    d.p("Triage a cura di ", d.m(inf, "init"), "; visita di ", d.m(med),
        "; validazione di ", d.m(validatore), ".")
    clinica = "contusione del polso sinistro con dolore alla pronosupinazione"
    terapia = "riferita terapia continuativa con levotiroxina"
    d.p("Esame obiettivo: ", _dato(d, "dato_sanitario", d.segnala("salute", clinica), "indiretto"),
        ". Anamnesi: ", _dato(d, "dato_sanitario", d.segnala("salute", terapia), "indiretto"), ".")
    d.p("Referto radiologico ", _dato(d, "numero_referto", _codice(i, "RX")),
        "; campione ematico ", _dato(d, "codice_campione", _codice(i, "LAB")),
        "; braccialetto identificativo ", _dato(d, "codice_assistito", _codice(i, "BR")), ".")
    d.li("Richiamare al numero ", _dato(d, "telefono", paz.p.tel.replace(" ", "\u00a0")))
    d.li("Invio del promemoria a ", _dato(d, "email", "assistita+%d@salute.example.invalid" % seme))
    d.p("Il trasporto sarà eseguito dal mezzo targato ", _dato(d, "targa", i.targa()),
        "; autorizzazione di servizio ", _dato(d, "numero_pratica", _codice(i, "TRASP")), ".")
    d.p("Alla dimissione sono consegnate le indicazioni di rivalutazione in caso di peggioramento. ",
        "Firma dell'accompagnatore per ricevuta: ", d.m(accomp, "rev"), ".")
    d.p("Registro delle firme infermieristiche: ", d.m(inf, "rev"), ".")
    return _accessori(d, i, p, s)


def inventario_ereditario(seme):
    d, i, p, s = _base(seme, "inventario_ereditario", "Verbale di inventario ereditario",
                       ("defunta", "chiamato all'eredità", "custode dei beni", "stimatore",
                        "pubblico ufficiale verbalizzante"), "depositaria dei beni mobili")
    defunta, erede, custode, perito, ufficiale = p
    _controlli(d, i, "Tribunale di Torino", "Corte d'appello di Torino", "euro 18.750,00")
    d.p("Fascicolo ", _dato(d, "numero_rg", "R.G.V.G. ERED. " + i.rg().split("n. ")[1], "indiretto"),
        "; repertorio ", _dato(d, "numero_repertorio", _codice(i, "INV-ER")), ".")
    d.p("Si procede all'inventario dei beni relitti da ", d.m(defunta),
        ", codice fiscale ", _dato(d, "codice_fiscale", defunta.p.cf),
        ", deceduta il ", _dato(d, "data_decesso", i.data(2022, 2025).strftime("%d.%m.%Y"), "indiretto"),
        ". È presente il chiamato ", d.m(erede), ", documento ", _dato(d, "documento_identita", erede.p.ci), ".")
    d.p("Il pubblico ufficiale ", d.m(ufficiale), " accede al locale ",
        _dato(d, "indirizzo", defunta.p.indirizzo), ", aperto dal custode ", d.m(custode),
        ". Le stime sono espresse da ", d.m(perito), " con riserva di verifica.")
    _impresa(d, s, "Depositaria designata per i colli")
    d.tabella([["Voce", "Identificativo", "Osservazioni"],
               ["Autoveicolo", _dato(d, "targa", i.targa()), "Chiavi in busta"],
               ["Telaio del veicolo", _dato(d, "numero_telaio", "ZFA%014d" % i.rng.randrange(10**13)), "Da riscontrare"],
               ["Cassetta di sicurezza", _dato(d, "numero_cassetta", _codice(i, "CASS")), "Non aperta"],
               ["Deposito titoli", _dato(d, "numero_conto", _codice(i, "TIT")), "Saldo da richiedere"]])
    d.p("È rinvenuta una contabile riferita all'IBAN ", _dato(d, "iban", defunta.p.iban),
        " e una polizza ", _dato(d, "numero_polizza", _codice(i, "VITA")),
        "; non si formula alcuna conclusione sulla titolarità delle somme.")
    d.li("Collo sigillato ", _dato(d, "codice_sigillo", _codice(i, "SIG")), ": corrispondenza privata")
    d.li("Recapito del custode ", _dato(d, "telefono", custode.p.tel_fisso),
         "; email ", _dato(d, "email", "custodia.%d@inventari.example.invalid" % seme))
    d.p("Il chiamato indica il proprio recapito in ", _dato(d, "indirizzo", erede.p.indirizzo),
        ". Si chiude l'accesso senza accertare la provenienza dei singoli beni. ",
        "Sottoscrizioni: ", d.m(erede, "initr"), "; ", d.m(ufficiale, "caps"), ".")
    return _accessori(d, i, p, s)


def deposito_opere(seme):
    d, i, p, s = _base(seme, "deposito_opere", "Contratto di deposito di opere d'arte",
                       ("depositante", "rappresentante della depositaria", "restauratore", "trasportatore",
                        "estensore dell'accordo"), "depositaria")
    a, rapp, rest, trasp, est = p
    _controlli(d, i, "Tribunale di Venezia", "Camera di commercio di Venezia Rovigo", "euro 2.150,00")
    d.p("La depositante ", d.m(a), ", C.F. ", _dato(d, "codice_fiscale", a.p.cf),
        ", affida i beni descritti alla depositaria rappresentata da ", d.m(rapp),
        ", documento ", _dato(d, "documento_identita", rapp.p.ci), ".")
    _impresa(d, s, "Parte depositaria")
    d.p("Accordo ", _dato(d, "numero_contratto", _codice(i, "DEP-ARTE")),
        ". L'imballaggio è consegnato dal trasportatore ", d.m(trasp),
        " e ispezionato dal restauratore ", d.m(rest), ".")
    d.tabella([["Descrizione inventariale", "Codice", "Stato alla consegna"],
               ["Studio di finestra, olio su tavola", _dato(d, "numero_inventario", _codice(i, "OP-A")), "Caduta di colore marginale"],
               ["Paesaggio con scala, grafite", _dato(d, "numero_inventario", _codice(i, "OP-B")), "Carta integra"],
               ["Cassa di trasporto", _dato(d, "numero_seriale", _codice(i, "CRATE")), "Sigillata"]])
    d.p("Il registro associa le opere alla depositante con la firma d'uso «", d.mx(a, "Nembia"),
        "». Questa indicazione non attribuisce l'autorialità dei dipinti. Il restauratore firma ",
        _nome_md(d, rest, iniziali=True), ".")
    d.p("Ubicazione riservata: ", _dato(d, "indirizzo",
        "Fondamenta dei Vetri %d/B, piano ammezzato, %s" % (seme, a.p.comune)),
        "; vano ", _dato(d, "codice_deposito", _codice(i, "VANO")),
        "; polizza all risks ", _dato(d, "numero_polizza", _codice(i, "AR")), ".")
    d.li("Trasporto sul mezzo ", _dato(d, "targa", i.targa()),
         ", lettera di vettura ", _dato(d, "numero_documento", _codice(i, "LDV")))
    d.li("Ritiro solo su richiesta da ", _dato(d, "pec", a.p.pec),
         "; contatto telefonico ", _dato(d, "telefono", a.p.tel))
    d.p("Le spese concordate sono corrisposte sul conto ", _dato(d, "iban", s.p.iban_compatto),
        ". È vietato esporre o fotografare le opere senza consenso. Il deposito non comporta facoltà di vendita.")
    d.p("Estensore ", d.m(est), "; firme per accettazione ", I_(d.m(a, "rev")),
        " e ", d.m(rapp, "capsd"), ".")
    return _accessori(d, i, p, s)


MODELLI = [opposizione_ingiunzione, compravendita_notarile, esposto_ordine,
           relazione_servizi, comodato_attrezzature, pronto_soccorso,
           inventario_ereditario, deposito_opere]
SEMI_PREDEFINITI = range(301, 301 + len(MODELLI))

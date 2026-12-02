# Catena PDF → Docling → anonimizza → IA in cloud → ripristino

Serve quando il documento è un PDF e la sua analisi va affidata a un'IA in cloud, ma i nomi non devono uscire dal
computer. Le pagine restano citabili in ogni passaggio.

1. **Conversione con Docling (skill docling-citazioni-pdf), senza portare il testo in chat.** Usa
   `convert_document_into_docling_document` e `save_docling_document`; **non** usare
   `export_docling_document_to_markdown`, che porterebbe tutto il testo nel contesto del modello in cloud.
   Per i PDF scansionati imposta l'OCR in italiano: accenti e apostrofi dei cognomi peggiorano con altre lingue.
2. **Segni di pagina.** `scripts/export_page_references.py` della skill Docling crea il file `.pagine.md`, con i titoli
   `## Pagina PDF N`, i blocchi e le celle delle tabelle.
3. **Pseudonimizzazione** del `.pagine.md` con il ramo A o B di SKILL.md. Il motore lascia intatti i titoli di pagina, i
   commenti `<!-- … -->` e i segni dei blocchi. Le parole spezzate a fine riga («Ros-\nsi») e i nomi deformati dall'OCR
   («R0ssi») vengono trattati e segnalati. Le immagini (`<!-- image -->`) non sono lette: vanno guardate nella scheda di
   revisione.
4. **Lavoro in cloud solo su `_ANON.pagine.md`.** La risposta usa pseudonimi e numeri di pagina («p. 3»).
5. **Ripristino** della risposta con la `_TABELLA.json`, in locale.
6. **Controllo delle citazioni sul PDF originale** con `check_pdf_quote.py` della skill Docling, dopo il ripristino.
   Prima del ripristino i virgolettati contengono pseudonimi e non coincidono con il PDF.

Per più PDF della stessa pratica usa la stessa TABELLA (`--tabella`): la stessa persona resta «Tizio» in tutti.

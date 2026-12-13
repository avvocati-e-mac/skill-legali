# Esiti dei test di accettazione

| # | Funzione | Esito | Metriche principali | Foglio |
|---|---|---|---|---|
| 1 | Prospettiva | SUPERATO | errore_angoli_px=3.0441; errore_angoli_perc_diagonale=0.0609; CER_uscita=0.0045; CER_ingresso_allineato=1.0 | [foglio-1-prospettiva.jpg](foglio-1-prospettiva.jpg) |
| 1b | Prospettiva, bordi invisibili | SUPERATO | prospettiva=non trovata; area_uscita_su_attesa=1.0111; parole_ritrovate_uscita=0.9794; parole_ritrovate_su_verita_riferimento=0.9765 | [foglio-1b-prospettiva-bordi-invisibili.jpg](foglio-1b-prospettiva-bordi-invisibili.jpg) |
| 2 | Raddrizzamento | SUPERATO | angolo_residuo_gradi=0.0014; inclinazione_stimata_dalla_pipeline=-4.0; cc_ECC=0.9805 | [foglio-2-raddrizzamento.jpg](foglio-2-raddrizzamento.jpg) |
| 3 | Rotazione 180 gradi | SUPERATO | rotate_pagina=180; CER_uscita=0.0054 | [foglio-3-rotazione-180-gradi.jpg](foglio-3-rotazione-180-gradi.jpg) |
| 4 | Ombre e luce | SUPERATO | CER_uscita=0.0054; CER_ingresso_allineato=0.0058; token_esatti=7/12 (verita' 7); SSIM_uscita=0.9909 | [foglio-4-ombre-e-luce.jpg](foglio-4-ombre-e-luce.jpg) |
| 4b | Matita tenue | SUPERATO | pixel_matita=14305; contrasto_verita=101.7748; contrasto_uscita=89.0161; rapporto=0.8746 | [foglio-4b-matita-tenue.jpg](foglio-4b-matita-tenue.jpg) |
| 5 | Colore conservato | NON SUPERATO | modalita=colore; pixel_timbro=12508; DeltaE00_medio=14.3384; falliti: DeltaE00 medio 14.34 > 12 | [foglio-5-colore-conservato.jpg](foglio-5-colore-conservato.jpg) |
| 6 | Decisione colore | SUPERATO | prospettiva=bn (atteso bn); matita=grigio (atteso grigio); timbro_firma=colore (atteso colore); carta_ingiallita=bn (atteso bn) | [foglio-6-decisione-colore.jpg](foglio-6-decisione-colore.jpg) |
| 7 | Bianco e nero | SUPERATO | modalita_auto=bn; bit_per_componente=[1]; filtro=['/CCITTFaxDecode']; CER_bn=0.0054 | [foglio-7-bianco-e-nero.jpg](foglio-7-bianco-e-nero.jpg) |
| 8 | Risoluzione | SUPERATO | mediabox_pt=595.2 x 841.9; dpi=300; modalita=bn; CER_uscita=0.0054 | [foglio-8-risoluzione.jpg](foglio-8-risoluzione.jpg) |
| 9 | Compressione | SUPERATO | peso_ingenuo_byte=1777390; peso_uscita_byte=40249; rapporto=0.0226; CER_uscita=0.0054 | [foglio-9-compressione.jpg](foglio-9-compressione.jpg) |
| 10 | G4 e JBIG2 senza perdita | SUPERATO | formato_pipeline=tiff-g4; filtro_con_jbig2=/JBIG2Decode; pixel_diversi_con_jbig2=0; filtro_senza_jbig2=/CCITTFaxDecode | [foglio-10-g4-e-jbig2-senza-perdita.jpg](foglio-10-g4-e-jbig2-senza-perdita.jpg) |
| 11 | Livello OCR | SUPERATO | modalita=colore; filtro_prima=/DCTDecode; filtro_dopo=/FlateDecode+/DCTDecode; byte_identici=False | [foglio-11-livello-ocr.jpg](foglio-11-livello-ocr.jpg) |
| 12 | Limiti e suddivisione | SUPERATO | peso_unico_senza_ocr_byte=3868919; limite_mb=1.2896; parti=3; pesi_parti_byte=[1188321, 1209407, 1247734] | [foglio-12-limiti-e-suddivisione.jpg](foglio-12-limiti-e-suddivisione.jpg) |
| 13 | Originale intatto | SUPERATO | codice_seconda_esecuzione=4; sha_ingresso_invariato=True; sha_ingresso_uguale_alla_generazione=True; uscita_invariata=True | [foglio-13-originale-intatto.jpg](foglio-13-originale-intatto.jpg) |
| 14 | PDF firmato o nativo | SUPERATO | codice_firmato=3; file_prodotti_firmato=[]; file_log_firmato=['firmato.out.log']; codice_nativo=3 |  |
| 15 | Riservatezza | SUPERATO | parole_stdout=33; parole_del_testo_vero_non_letterali_trovate=[]; nomi_trovati=[]; righe_stdout=7 |  |
| 16 | Profilo fedele | SUPERATO | DeltaE00_medio_pagina=0.3618; modalita=colore; dpi=300; cc_ECC=0.9974 | [foglio-16-profilo-fedele.jpg](foglio-16-profilo-fedele.jpg) |
| 17 | Fine a fine | NON SUPERATO | CER_uscita[realistica_bn]=0.0063; CER_ingresso_allineato[realistica_bn]=0.5328; token_esatti[realistica_bn]=8/12 (verita' 8); SSIM_uscita[realistica_bn]=0.9902; falliti: G: token critici non esatti nell'uscita ma esatti sulla verita': ['COD. B6l-116-8B'] | [foglio-17-fine-a-fine.jpg](foglio-17-fine-a-fine.jpg) |
| 18 | Ingrandimento | NON SUPERATO | altezza_caratteri_px=12.0; oversample=400; ramo=h<20 come esegui(); dpi=200; falliti: CER con oversample 0.2621 > senza 0.2058; token non esatti con oversample 55 > senza 53 | [foglio-18-ingrandimento.jpg](foglio-18-ingrandimento.jpg) |

Il controllo visivo dei fogli va annotato a mano in `TEST-REPORT.md`: un difetto evidente rende il test NON SUPERATO anche con le metriche in soglia.

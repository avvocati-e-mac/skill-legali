# Fonti dei dati di prova esterni

Le immagini di questi dataset **non sono nel repository**: si scaricano solo per le prove, in
una cartella temporanea, e si cancellano a prova finita. Qui restano i riferimenti per rifare
le verifiche. Data di consultazione: 13 dicembre 2026.

| Dataset | Contenuto | Download | Licenza | Uso nelle prove |
|---|---|---|---|---|
| DocUNet benchmark (Ma et al., CVPR 2018) | 130 foto da cellulare di 65 documenti piegati o curvi, su sfondi vari, con scansione piana di riferimento | <https://www3.cs.stonybrook.edu/~cvl/docunet.html> (`original.zip` 344 MB, `scan.zip` 436 MB) | non dichiarata | prova reale R1–R6 (`PREREGISTRAZIONE-reali.md`) |
| SmartDoc 2015, sfida 1 | riprese da cellulare di fogli su 5 sfondi, con gli angoli esatti del foglio | <https://zenodo.org/records/1230218> (campione 21 MB, test 1,5 GB) | CC BY 4.0 | rilevamento del foglio |
| Jung et al. 2018 | 87 foto con ombre e versione senza ombra | <https://static-content.springer.com/esm/chp%3A10.1007%2F978-3-030-20887-5_25/MediaObjects/484511_1_En_25_MOESM1_ESM.zip> | materiale supplementare dell'articolo | correzione delle ombre |
| OSR (Sensors 2020) | 237 foto con ombre colorate, versione senza ombra e maschera | <https://github.com/BingshuCV/DocumentShadowRemoval> | da verificare | correzione delle ombre |
| SROIE (ICDAR 2019) | scontrini con testo di riferimento (data, totale, negozio) | <https://huggingface.co/datasets/jsdnrs/ICDAR2019-SROIE> | CC BY 4.0 | cifre e importi dopo l'elaborazione |
| StaVer (stamp verification) | fatture stampate, timbrate e scansionate a 200 dpi, con maschera del timbro | <https://huggingface.co/datasets/bilal01/stamp-verification> (originale: <https://www.kaggle.com/datasets/rtatman/stamp-verification-staver-dataset>) | non dichiarata | conservazione dei timbri |

## Individuati e non scaricati

| Dataset | Motivo | Riferimento |
|---|---|---|
| DIR300 | 4,3 GB su Google Drive | <https://github.com/fh2019ustc/DocGeoNet> |
| Kligler et al. 2018 | solo su Baidu | <https://github.com/ZZZHANG-jx/Recommendations-Document-Image-Processing> |
| Roboflow «document corners» (2.991 immagini, CC BY 4.0) | richiede un account | <https://universe.roboflow.com/brilliantflux/document-corners> |
| Brno Mobile OCR | solo uso non commerciale; righe ritagliate | <https://zenodo.org/records/15310982> |
| MIDV-2020 | 124 GB, licenza con modulo | <https://l3i-share.univ-lr.fr/MIDV2020/midv2020.html> |
| SmartDoc 2015, sfida 2 | 38,8 GB, registrazione | <https://zenodo.org/records/2572929> |

Nessun dataset pubblico di **documenti italiani fotografati** è stato trovato (ricerche del
13/12/2026). Per questi serve la prova semi-reale con documenti fittizi stampati e fotografati.

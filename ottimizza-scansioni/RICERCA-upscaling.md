# Upscaling con IA di immagini di testo: sintesi della deep research (13 dicembre 2026)

Fonte: deep research Perplexity (focus accademico). Rassegna critica strutturata, non revisione
sistematica PRISMA. Le cifre qui riportate vengono dagli articoli citati; non sono state
riprodotte da noi.

## Risposta breve

1. **La letteratura esiste ed è solida**, ma riguarda soprattutto *parole o righe ritagliate*
   (testo di scena, insegne), non pagine A4 intere.
2. **Su quei ritagli l'IA batte l'interpolazione**, anche di molto. Su TextZoom, con il
   riconoscitore ASTER: bicubica 48,2% di parole corrette, TSRN 58,3%, LEMMA 66,0%; immagine
   ad alta risoluzione vera 86,6% ([Guo et al. 2023](https://arxiv.org/abs/2307.09749)).
   ICDAR 2015, Tesseract 3.02: Lanczos 64,4%, SRCNN 77,2%, originale 78,8%
   ([Dong et al. 2015](https://arxiv.org/abs/1506.02211)).
3. **Documenti stampati e scansionati**: c'è un risultato positivo, ma su righe a 75 dpi, su 20
   pagine e con ABBYY FineReader 14 ([Fu et al. 2019](https://arxiv.org/abs/1911.10714)):
   similarità Levenshtein 0,58 con la bicubica e 0,91 con la rete.
4. **Manca la prova che serve a noi**: pagine A4 intere a 100–200 dpi, caratteri di 8–12 punti,
   OCR moderno (Tesseract 5), confronto con Lanczos ben configurato e conteggio degli errori
   *nuovi* su cifre e codici. Nessuno studio trovato la fornisce.
5. **L'IA cambia i caratteri, ed è documentato**: `R` ricostruita come `B` o `S` (LEMMA); `k`
   finale ricostruita come `e` o `o` ([Zhao et al. 2024](https://arxiv.org/abs/2409.14483),
   preprint). Con indicazioni testuali sbagliate, DiffTSR produce caratteri veri ma errati
   ([Zhang et al., CVPR 2024](https://openaccess.thecvf.com/content/CVPR2024/html/Zhang_Diffusion-based_Blind_Text_Image_Super-Resolution_CVPR_2024_paper.html)).
   Un lavoro di ACM Multimedia 2026 osserva caratteri sbagliati anche quando l'ingresso era
   ancora leggibile ([Chen et al. 2026](https://doi.org/10.1145/3767308.3835128)). Un OCR medio
   migliore non esclude errori nuovi e nitidi: è il rischio del caso Xerox
   ([Kriesel 2013](https://www.dkriesel.com/en/blog/2013/0802_xerox-workcentres_are_switching_written_numbers_when_scanning)).
6. **Non esiste una metrica standard degli errori «giusto prima, sbagliato dopo»** nei
   benchmark: CER e word accuracy sommano correzioni ed errori nuovi.

## Strumenti locali (licenze del codice; i pesi vanno verificati a parte)

| Strumento | Esecuzione | Licenza | Nota |
|---|---|---|---|
| OpenCV `dnn_superres` (ESPCN, FSRCNN, EDSR, LapSRN) | CPU, già in OpenCV | Apache-2.0 | reti piccole, non addestrate su documenti |
| Real-ESRGAN (PyTorch / ncnn-vulkan) | GPU Vulkan per il binario | BSD-3 / MIT | restauro fotografico generico |
| Upscayl | GPU Vulkan | AGPL-3.0 | escluso per licenza |
| chaiNNer | CPU o GPU | GPL-3.0 | orchestratore; licenza dei modelli separata |
| DiffTSR | GPU, una riga di massimo 24 caratteri | Apache-2.0 | non accetta una pagina intera |
| MARCONet, StableSR | GPU | NTU S-Lab 1.0 | licenza non permissiva standard |

Tempi CPU pubblicati da OpenCV su un'immagine di 768×512 ingrandita 4×: bicubica 0,0003 s,
ESPCN 0,012 s, EDSR 3,27 s. Non sono tempi per una pagina A4.

## Alternative prudenti

- Risoluzione adeguata all'acquisizione (almeno 300 dpi secondo la documentazione di
  Tesseract). La regola «altezza della x 20–30 px» **non** è una legge della documentazione
  ufficiale: va tarata su un campione.
- Preprocessing classico verificato (raddrizzamento, Sauvola, ombre), sempre misurato.
- Un riconoscitore adattato alla bassa risoluzione può valere quanto la super-risoluzione
  (SVTR adattato 61,7% contro 61,6% di TG+SVTR, Zhao et al. 2024).

## Uso in un deposito (proposta tecnica, non valutazione giuridica)

- Mai sostituire la copia visibile con una ricostruzione IA non dichiarata.
- Un derivato IA, se usato, va separato e dichiarato, e non prova che i dettagli esistessero.
- L'uso «solo per l'OCR» è meno invasivo, ma il testo va controllato su cifre, date e codici.
- Il caso *State of Washington v. Puloka* (2024) non è stato verificato sulla fonte primaria
  e qui non si usa.

## Conseguenze per la skill

Nessuna modifica: la skill non usa IA generativa né sulla copia visibile né per l'OCR. L'unico
ingrandimento è Lanczos fino a 3×, che nei nostri test non aggiunge dettagli. Un eventuale ramo
sperimentale (per esempio ESPCN di OpenCV solo per l'OCR) andrebbe provato con il protocollo
del test 18, contando gli errori nuovi su cifre e codici, e attivato solo con consenso.

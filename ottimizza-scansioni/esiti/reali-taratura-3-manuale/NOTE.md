# Taratura DocUNet con gli angoli indicati a mano (13/12/2026)

Filippo ha indicato con `angoli.py` gli angoli delle 22 foto in cui il programma non trovava il foglio. Le foto 1_1 e le altre 21 sono quelle elencate come «NESSUNO» nella prova di DocAligner. I file `.angoli.json` restano accanto al dataset, fuori dal repository.

| Criterio | Automatico (taratura-2) | Con angoli manuali |
|---|---|---|
| Parole ritrovate in media (foto 0,281) | 0,539 | **0,668** |
| R1 nessuna perdita (soglia 90%) | 82,8% | **92,2% superato** |
| R2 mediana | +0,167 | +0,365 |
| R3 numeri (soglia 90%) | 90,4% | **100%** |
| R4 peso | 100% | 100% |
| R5 forma (soglia 90%) | 82,9% | 85,0% (non superato) |
| R6 | 64/64 | 64/64 |

R5 conta solo i fogli trovati in automatico, non quelli manuali: misura la precisione del ritaglio automatico.
Questa è la taratura: la prova vera, sui documenti 33–65, si fa una volta sola a modifiche concluse.

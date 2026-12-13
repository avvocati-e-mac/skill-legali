# Prove su altri dataset reali (13/12/2026, programma con DocAligner)

Le immagini non sono nel repository (vedi `FONTI-DATI.md`). Le misure vengono da `tests/prova_altri.py`.

| Dataset | Cosa misura | Esito |
|---|---|---|
| StaVer, 20 fatture timbrate | timbro ancora colorato | 85% in media, misurato senza allineamento con tolleranza di 3 px. Controllo visivo: timbri blu conservati. **La carta intestata gialla (14) sbiadisce.** Il 10 e il 13 hanno un «timbro» nero, quindi lo 0% è corretto. La prima misura con allineamento ECC era falsata dall'allineamento ed è stata scartata |
| Jung, 87 foto con ombre | parole ritrovate (riferimento: versione senza ombra) | 0,155 → 0,187; peggiorate oltre 0,05: 2. **Il peso cresce**: da 7,1 a 28,8 MB, perché le foto originali sono piccole e molto compresse |
| SROIE, 100 scontrini | data e totale presenti nel testo | data 80 → 86 (persa 1, guadagnate 7); **totale 87 → 85 (persi 8, guadagnati 6)** |
| OSR, 24 foto con ombre | solo controllo visivo | ombre ridotte; **Test001 e Test002: il raddrizzamento ruota di molti gradi foto in cui il testo è già fotografato di sbieco**; Test004: la scrittura a mano nella zona d'ombra sbiadisce |

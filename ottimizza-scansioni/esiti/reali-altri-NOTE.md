# Prove su altri dataset reali (13/12/2026, programma con DocAligner)

Le immagini non sono nel repository (vedi `FONTI-DATI.md`). Le misure vengono da `tests/prova_altri.py`.

| Dataset | Cosa misura | Esito |
|---|---|---|
| StaVer, 20 fatture timbrate | timbro ancora colorato | 85% in media, misurato senza allineamento con tolleranza di 3 px. Controllo visivo: timbri blu conservati. **La carta intestata gialla (14) sbiadisce.** Il 10 e il 13 hanno un «timbro» nero, quindi lo 0% è corretto. La prima misura con allineamento ECC era falsata dall'allineamento ed è stata scartata |
| Jung, 87 foto con ombre | parole ritrovate (riferimento: versione senza ombra) | 0,155 → 0,187; peggiorate oltre 0,05: 2. **Il peso cresce**: da 7,1 a 28,8 MB, perché le foto originali sono piccole e molto compresse |
| SROIE, 100 scontrini | data e totale presenti nel testo | data 80 → 86 (persa 1, guadagnate 7); **totale 87 → 85 (persi 8, guadagnati 6)** |
| OSR, 24 foto con ombre | solo controllo visivo | ombre ridotte; **Test001 e Test002: il raddrizzamento ruota di molti gradi foto in cui il testo è già fotografato di sbieco**; Test004: la scrittura a mano nella zona d'ombra sbiadisce |

## Dopo le correzioni (13/12/2026, taratura-2)

Correzioni:
- rotazione fine applicata solo se la metà sinistra e quella destra danno lo stesso angolo (±1°);
- segni colorati esclusi dallo schiarimento a ginocchio;
- avviso quando il PDF pesa più delle foto;
- metodo geometrico prima di DocAligner, con DocAligner accettato solo se almeno 2 lati separano la carta dallo sfondo. Senza questo, nel test sintetico 8 DocAligner ritagliava dentro una pagina che riempiva la foto.

Risultati:
- DocUNet taratura: R1 82,8%, R3 90,4% (ora superato), R5 82,9%, parole 0,539.
- OSR Test002: la rotazione sbagliata non avviene più. Test001 è ancora ruotato, ma lì la rotazione è corretta: il testo era davvero inclinato.
- **Resta aperto**: la scrittura a mano nella zona d'ombra più scura di Test004 è ancora sbiadita.
- Test sintetici: 29/31; falliscono il 17, già fallito nell'esecuzione 3, e l'archivio prima della rigenerazione.

## Tentativo non adottato: contrasto nelle ombre profonde (13/12/2026)

Il tentativo: guadagno di contrasto pari a √(sfondo di riferimento / sfondo locale), limitato a 2×.
- **Effetto positivo**: in OSR Test004 la scrittura a mano nell'ombra diventa leggibile.
- **Effetti negativi**: macchie grigie ai bordi dell'ombra.
  - DocUNet: R1 da 82,8% a 78,1%; R3 da 90,4% a 88,5%.
  - Jung: peggiorate da 2 a 3.
  - Test sintetico 7: fallisce.

Esito: annullato. Il caso resta un limite dichiarato. Per la scrittura in un'ombra profonda conviene il profilo `fedele`, che non corregge la luce.

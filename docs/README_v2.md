# Sine Drone in La — versione 2 "Modal Harmony" (20 minuti)

Evoluzione del primo brano sui quattro assi richiesti: **armonia, movimento,
spazio, variabilità**. Sempre e solo sinusoidi pure — nessun pianoforte,
chitarra, archi, flauto, campane, batteria, percussioni, voce, melodia o ritmo,
e nessuna forma d'onda con armonici.

## File
| File | Descrizione |
|---|---|
| `ambient_drone_20min_v2.mp3` | 320 kbps CBR, tag ID3 (46 MB) |
| `anteprima_v2_3min.mp3` | estratto 9:00–12:00 |
| `ambient_drone_20min_v2.wav` | master 44,1 kHz / 16 bit / stereo, 1200,000 s |
| `analisi_v2.png` | spettrogramma a 9 parziali + inviluppo stereo |
| `drone_generator_v2.py` | generatore modificabile |
| `analisi_v2.py` | script di verifica |

## 1. Armonia — 15 istanze su un accordo modale in La
Nona parziali "portanti" distribuite su quattro ottave, su un accordo
La–Mi–Do–Sol (sospeso/minore, nessuna terza maggiore: resta aperto e sospeso).

| Hz | Nota | Ruolo | Gain | Dove |
|---|---|---|---|---|
| 55,00 | La1 | sub, corpo | 0,40 | 0 → 20 |
| 82,41 | Mi2 | quinta grave, calore | 0,19 | 0 → 20 |
| 110,00 | La2 | fondamentale | 0,26 | 0 → 20 |
| 130,81 | Do3 | terza minore, colore | 0,105 | 4 → 19 |
| 164,81 | Mi3 | quinta, apertura | 0,095 | 5 → 19 (con dip a 13') |
| 196,00 | Sol3 | settima, sospensione | 0,070 | 8 → 19 |
| 220,00 | La3 | ottava, luce | 0,065 | 5 → 18 |
| 261,63 | Do4 | doppia ottava del colore | 0,042 | 9 → 19 |
| 329,63 | Mi4 | quinta acuta, brillantezza | 0,028 | 10 → 19 |

## 2. Movimento — sei coppie di battimento
Ogni coppia è due sinusoidi a pochi decimi di hertz di distanza: non si sente
una "nota doppia", si sente il volume che pulsa lentissimamente.

| Coppia | Battimento | Verificato |
|---|---|---|
| 110 / 110,3 | 0,30 Hz (un ciclo ogni 3,3 s) | 0,300 Hz |
| 82,41 / 82,6 | 0,19 Hz (ogni 5,3 s) | — |
| 130,81 / 131,1 | 0,29 Hz | — |
| 164,81 / 165,1 | 0,29 Hz | 0,283 Hz |
| 220 / 220,5 | 0,50 Hz (ogni 2 s) | 0,567 Hz |
| 261,63 / 261,9 | 0,27 Hz | — |

## 3. Spazio — riverbero a 14 secondi
Schroeder esteso: **8 comb + 4 allpass per canale**, RT60 14 s, pre-delay
45 ms a sinistra e 58 ms a destra, banchi di delay indipendenti e cross-feed
22 % per decorrelare le code. Il wet è automatizzato: 0,14 → 0,34 → 0,14,
quindi lo spazio si apre a metà brano e si richiude alla fine.

## 4. Variabilità — automazioni
- **Volume**: inviluppi smoothstep per ogni parziale (entrate e uscite mai a spigolo).
- **Apertura spettrale**: una curva `TILT` moltiplica tutte le parziali sopra i 130 Hz
  (0,45 → 1,05 → 0,30), ottenendo l'effetto di un filtro passa-basso che respira,
  mentre il sub resta fermo.
- **Pan**: equal-power con periodi da 6,5 a 16 minuti, fasi tutte diverse.
- **Micro-deriva di intonazione**: ±0,02–0,028 % con fase integrata (nessun click).
- **Respiro**: LFO di ampiezza da 97 a 142 s per parziale + uno globale a 113 s.
- **Tremolo impercettibile**: 1,2 % a 71 s e 0,8 % a 89 s sui due canali.
- **Fade** assoluto: 4 s in apertura, 8 s in chiusura.

## Struttura dei 20 minuti
| Tempo | Cosa succede |
|---|---|
| 0:00–2:00 | sub + Mi2 + La2, fade-in dal silenzio |
| 2:00–5:00 | entra il battimento 110,3 Hz, pan lentissimo |
| 4:00–5:00 | si affaccia il Do3 |
| 5:00–9:00 | entrano Mi3 e La3, il filtro si apre, riverbero in crescita |
| 8:00–9:00 | entra il Sol3: l'accordo si sospende |
| 9:00–11:00 | entrano Do4 e Mi4, massima apertura |
| 11:00–13:00 | la quinta scende, il pan si sposta, wet al massimo |
| 13:00–15:00 | la quinta quasi scompare, resta il tappeto |
| 15:00–17:00 | rientra la quinta (164,81) con il suo battimento |
| 17:00–20:00 | uscite scaglionate, fade finale, resta il sub |

## Verifiche
- Durata **1200,000 s** esatti, 52.920.000 campioni, stereo.
- Peak 0,566 nel render, 0,799 dopo normalizzazione: **nessun clipping**.
- Massima differenza campione-campione intra-canale **0,0091**: nessun click.
- Battimenti misurati con l'inviluppo a banda stretta: 0,300 / 0,283 / 0,567 Hz.
- Spettro: solo le parziali previste, nessun armonico.
- Immagine stereo: S/M −16,2 dB, correlazione L/R 0,955 (larga ma mono-compatibile).

## Modificare
```bash
python3 drone_generator_v2.py    # ~3 min, riscrive il WAV
python3 analisi_v2.py            # rigenera lo spettrogramma
```
Ogni voce della lista `parts` è
`Partial(nome, frequenza, gain, [(secondo, ampiezza), ...], pan_amp=..., tilt=...)`.
Le coppie `(secondo, ampiezza)` sono i punti dell'automazione di volume;
`tilt=True` fa ubbidire la parziale alla curva di apertura spettrale.

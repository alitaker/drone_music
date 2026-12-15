# Sine Drone in La — 20 minuti (Ambient / Drone / Meditation)

Traccia generata per sintesi additiva di **sole sinusoidi pure**.
Nessun pianoforte, chitarra, archi, flauto, campane, batteria, percussioni, voce,
melodia o ritmo. Nessuna forma d'onda non sinusoidale (niente quadra, triangolare
o dente di sega): quindi **zero armonici** oltre alle parziali scelte.

## File
| File | Descrizione |
|---|---|
| `ambient_drone_20min.wav` | master 44.1 kHz / 16 bit / stereo, 1200,000 s (211 MB) |
| `ambient_drone_20min.mp3` | 320 kbps CBR, tag ID3 (46 MB) |
| `anteprima_3min.mp3` | estratto 9:00–12:00 per un ascolto rapido |
| `analisi_spettro_onda.png` | spettrogramma + inviluppo stereo (verifica) |
| `drone_generator.py` | lo script che genera tutto (modificabile) |
| `analisi.py` | script di analisi/verifica |

## Parziali (tutte sinusoidi)
| Frequenza | Ruolo | Gain | Dove |
|---|---|---|---|
| 55 Hz (La1) | sub, corpo | 0.42 | 0 → 20 min |
| 110 Hz (La2) | fondamentale | 0.30 | 0 → 20 min |
| 110.3 Hz | battimento 0.3 Hz | 0.13 | 2 → 19 min |
| 165 Hz (Mi3) | quinta, colore | 0.085 | 5 → 13 min |
| 164 Hz | quinta calante (rientro) | 0.085 | 13 → 19 min |
| 220 Hz (La3) | ottava, luce | 0.070 | 5 → 18 min |
| 220.5 Hz | battimento 0.5 Hz | 0.055 | 10 → 18 min |

## Struttura dei 20 minuti
| Tempo | Evoluzione |
|---|---|
| 0:00–2:00 | sub + fondamentale, fade-in da silenzio |
| 2:00–5:00 | entra il battimento 110,3 Hz, pan lentissimo |
| 5:00–9:00 | entrano quinta e ottava, riverbero che si apre |
| 9:00–13:00 | esce la quinta, il pan si sposta, wet al massimo |
| 13:00–17:00 | rientra la quinta a 164 Hz, esce 220,5 Hz |
| 17:00–20:00 | fade-out graduale, resta il sub |

## Automazioni implementate
- **Volume**: inviluppi smoothstep (C1 continui) su ogni parziale, nessuno spigolo.
- **Pan**: equal-power, periodi da 8 a 16 minuti su 110,3 / 165 / 164 / 220 / 220,5 Hz.
- **Riverbero**: Schroeder (4 comb + 2 allpass, RT60 7,5 s), wet automatizzato 0,10 → 0,22 → 0,10.
- **Micro-deriva di intonazione**: ±0,02–0,04 % con fase integrata (nessun click, effetto "vivo").
- **Respiro**: LFO di ampiezza lentissimi (97–142 s) per parziale + uno globale a 113 s.
- **Fade** assoluto in apertura (3 s) e chiusura (6 s): partenza e fine senza click.

## Verifiche eseguite
- Durata esatta 1200,000 s, 52.920.000 campioni, stereo.
- Peak 0,577 prima della normalizzazione (+1,7 dB in uscita): nessun clipping.
- Massima differenza campione-campione intra-canale 0,0085: nessun click o discontinuità.
- Spettro: presenti solo 55 / 110 / 110,3 / 164 / 165 / 220 / 220,5 Hz, nessun armonico.

## Rigenerare o modificare
```bash
python3 drone_generator.py     # ~50 s, riscrive il WAV
python3 analisi.py             # rigenera lo spettrogramma
```
Per cambiare qualcosa, modifica la lista `parts` in `drone_generator.py`:
ogni voce è `Partial(nome, frequenza, gain, [(secondo, ampiezza), ...], pan_amp=..., ...)`.
Le coppie `(secondo, ampiezza)` sono i punti dell'automazione di volume.

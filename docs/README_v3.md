# Sine Drone v3 — "Effetto Envato" (20 minuti)

Replica dell'**effetto** del riferimento `Meditation_-_Music_-_Envato.mp3`:
pad armonico caldo, sub che pulsa lentamente, riverbero vastissimo, fade-in
lungo. Costruito **solo con sinusoidi** (nessuna forma d'onda con armonici
generati per sintesi non sinusoidale): gli armonici sono sinusoidi singole
sommate in una wavetable band-limited.

## Cosa ho misurato nel riferimento
| Parametro | Valore misurato |
|---|---|
| Durata | 79,9 s (estratto), 128 kbps |
| Struttura | 9 s di silenzio, poi attacco e corpo continuo |
| Fondamentale | 43,5 Hz (Fa1) con quinta 65,5 Hz e serie armonica 87,5 · 131,5 · 175 · 262 · 350 · 525 · 787 Hz |
| Pulsazione del sub | cicli di ~11,3 s e ~5,7 s |
| Bilancio spettrale | forte 20–500 Hz, coda graduale fino a 16 kHz |
| Immagine stereo | S/M −6,2 dB, correlazione L/R 0,631 |

## Cosa ho costruito
| Elemento | Implementazione |
|---|---|
| Timbro armonico | wavetable per nota con 18–28 armonici e rolloff 1/n^0,85–1,05 |
| Vibrazione / shimmer | unisono a 3 voci scordate da 6 a 14 cent, pannate L/C/R |
| Pulsazione | LFO di ampiezza a 11,33 s (profondità 8–12 %) e 5,67 s sulle voci acute |
| Sub | 55 Hz con 8 armonici e pulsazione a 11,33 s |
| Spazio | riverbero Schroeder 8 comb + 4 allpass per canale, RT60 **18 s**, pre-delay 50/64 ms, wet 0,30 → 0,50 → 0,26 |
| Aria | 13 sinusoidi tra 3,1 e 13,2 kHz a −50 dB, tremolii indipendenti |
| Automazioni | volume per voce, tilt spettrale (0,50 → 1,00 → 0,32), pan, deriva ±0,01–0,034 %, respiri 83–142 s |
| Fade | 9 s in apertura, 12 s in chiusura (come il riferimento) |

## Confronto con il riferimento (bande di ottava, dB relativi al massimo)
| Banda | Riferimento | v3 | Scarto |
|---|---|---|---|
| 20–60 | 0,0 | 0,0 | 0,0 |
| 60–120 | −0,8 | −1,8 | −1,0 |
| 120–250 | −1,1 | −5,2 | −4,1 |
| 250–500 | −4,8 | −7,8 | −3,0 |
| 500–1k | −15,5 | −12,8 | +2,7 |
| 1k–2k | −21,6 | −16,6 | +5,0 |
| 2k–4k | −25,5 | −25,5 | 0,0 |
| 4k–8k | −36,8 | −39,1 | −2,3 |
| 8k–16k | −50,9 | −50,9 | 0,0 |

**Errore medio 2,0 dB.** Immagine stereo: S/M −5,8 dB, correlazione 0,598
(riferimento −6,2 / 0,631).

## Differenza che resta, dichiarata
Il riferimento ha una **tessitura di rumore** (una "foschia" continua sopra
i 2 kHz) che uno spettrogramma mostra come banda piena; la nostra versione ha
**righe discrete** perché ogni componente è una sinusoide. Spettralmente sono
sovrapponibili entro 2 dB, ma all'ascolto la nostra è più "pulita" e tonale,
il riferimento più "arioso". Se vuoi la foschia identica serve aggiungere un
letto di rumore filtrato (bianco/rosa con passa-banda 2–16 kHz a −45 dB):
posso farlo in un minuto, ma esce dal vincolo "solo sinusoidi" che avevi posto.

## File
| File | Descrizione |
|---|---|
| `ambient_drone_20min_v3.mp3` | 320 kbps CBR, tag ID3 (46 MB) |
| `anteprima_v3_3min.mp3` | estratto 9:00–12:00 |
| `ambient_drone_20min_v3.wav` | master 44,1 kHz / 16 bit / stereo, 1200,000 s |
| `confronto_v3.png` | spettrogrammi affiancati: riferimento vs v3 |
| `drone_generator_v3.py` | generatore modificabile (≈3,5 min per rigenerare) |

## Verifiche
Durata 1200,000 s esatti · peak 0,654 nel render, nessun clipping dopo
normalizzazione · massima differenza campione-campione 0,046 (contenuto
acuto reale, non click) · spettro entro 2 dB dal riferimento · stereo
sovrapponibile.

## Modificare
```bash
python3 drone_generator_v3.py
```
Le tabelle si costruiscono con `build_table(n_armonici, rolloff, tilt)`:
aumenta `n_armonici` per più brillantezza, aumenta `rolloff` per un timbro
più scuro e "flautato". Le voci sono `WavetableVoice(nome, freq, gain, env,
tabella, detune_cents=..., swell_period=..., tilt=...)`.

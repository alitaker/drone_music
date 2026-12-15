#!/usr/bin/env python3
"""Trova la PULSAZIONE: un ronzio che sale e scende ogni 1-2 secondi.

Misuro lo spettro di modulazione dell'inviluppo (0.2-4 Hz) in ogni banda.
Un picco isolato a 0.5-1.5 Hz = il "respiro" che senti come interferenza.
Riporto anche il contrasto (picco - mediana), che dice quanto e' UDIBILE:
sotto 6 dB non si nota, sopra 12 dB e' un tremolo evidente.
"""
import sys
import wave
import numpy as np
from scipy.signal import butter, sosfilt

SR = 44100
BANDS = [(250, 500), (500, 1000), (1000, 2000), (2000, 4000), (4000, 8000)]


def load(p):
    with wave.open(p, "rb") as w:
        raw = w.readframes(w.getnframes())
        ch = w.getnchannels()
    x = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768.0
    return x.reshape(-1, ch).mean(1)


def am(x, lo, hi, f1=0.2, f2=4.0):
    ny = SR / 2
    hi = min(hi, ny - 300)
    y = sosfilt(butter(4, [lo / ny, hi / ny], btype="band", output="sos"), x)
    env = np.abs(y)
    env = sosfilt(butter(2, 80 / ny, btype="low", output="sos"), env)
    env = env - env.mean()
    if env.std() < 1e-12:
        return np.nan, np.nan, np.nan
    S = np.abs(np.fft.rfft(env * np.hanning(len(env))))
    f = np.fft.rfftfreq(len(env), 1 / SR)
    m = (f >= f1) & (f <= f2)
    if not m.any():
        return np.nan, np.nan, np.nan
    i = int(np.argmax(S[m]))
    fp = float(f[m][i])
    contrast = 20 * np.log10(S[m][i] / (np.median(S[m]) + 1e-12) + 1e-12)
    depth = 20 * np.log10(S[m][i] / (np.mean(S[f > 0.05]) + 1e-12) + 1e-12)
    return fp, contrast, depth


def main(paths):
    print("Pulsazione dell'inviluppo (0.2-4 Hz). contrasto >12 dB = tremolo evidente\n")
    hdr = f"{'file':<22}"
    for lo, hi in BANDS:
        hdr += f"{lo//1000}k-{hi//1000}k".rjust(18)
    print(hdr)
    print("-" * len(hdr))
    for p in paths:
        x = load(p)
        row = f"{p:<22}"
        for lo, hi in BANDS:
            fp, c, d = am(x, lo, hi)
            row += f"{fp:6.2f}Hz/{c:4.1f}".rjust(18)
        print(row)
    print("\n(formato: frequenza di pulsazione / contrasto in dB)")


if __name__ == "__main__":
    main(sys.argv[1:])

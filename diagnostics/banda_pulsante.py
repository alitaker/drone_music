#!/usr/bin/env python3
"""Trova la BANDA STRETTA che pulsa a 0.5-1.5 Hz (il "ronzio che sale e scende").

Scorro il spettro a passi di 1/6 d'ottava, misuro per ogni fetta la modulazione
dell'inviluppo a 0.5-1.5 Hz, e riporto le fette peggiori. Se il disturbo e' una
riga spettrale che pulsa, qui salta fuori con la sua frequenza esatta.
"""
import sys
import wave
import numpy as np
from scipy.signal import butter, sosfilt

SR = 44100


def load(p):
    with wave.open(p, "rb") as w:
        raw = w.readframes(w.getnframes())
        ch = w.getnchannels()
    x = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768.0
    return x.reshape(-1, ch).mean(1)


def am_depth(x, fc, bw_ratio=1.12, f1=0.5, f2=1.5):
    ny = SR / 2
    lo, hi = fc / np.sqrt(bw_ratio), min(fc * np.sqrt(bw_ratio), ny - 400)
    if hi <= lo + 5:
        return np.nan
    y = sosfilt(butter(3, [lo / ny, hi / ny], btype="band", output="sos"), x)
    env = np.abs(y)
    env = sosfilt(butter(2, 60 / ny, btype="low", output="sos"), env)
    env = env - env.mean()
    if env.std() < 1e-13:
        return np.nan
    S = np.abs(np.fft.rfft(env * np.hanning(len(env))))
    f = np.fft.rfftfreq(len(env), 1 / SR)
    m = (f >= f1) & (f <= f2)
    if not m.any():
        return np.nan
    return float(20 * np.log10(S[m].max() / (np.median(S[m]) + 1e-12) + 1e-12))


def scan(path, f_lo=200, f_hi=9000, step=2 ** (1 / 6)):
    x = load(path)
    fcs = []
    fc = f_lo
    while fc < f_hi:
        fcs.append(fc)
        fc *= step
    vals = [(fc, am_depth(x, fc)) for fc in fcs]
    vals = [(fc, v) for fc, v in vals if np.isfinite(v)]
    vals.sort(key=lambda t: -t[1])
    return vals


def main(paths):
    for p in paths:
        print(f"\n=== {p} ===")
        v = scan(p)
        print("  fette con la pulsazione 0.5-1.5 Hz piu' marcata:")
        for fc, d in v[:8]:
            print(f"    {fc:8.1f} Hz : {d:5.1f} dB")
        print(f"  mediana su tutte le fette: {np.median([d for _, d in v]):.1f} dB")


if __name__ == "__main__":
    main(sys.argv[1:])

#!/usr/bin/env python3
"""Profondita' AM a finestre corte: scopre rugosita' INTERMITTENTE.

Se il rattle a 13 Hz compare solo durante certe sovrapposizioni di note,
la profondita' mediata su tutto il file lo diluisce. Qui misuro la
profondita' in finestre di 2 s e riporto la distribuzione (mediana, p90,
massimo) per ogni banda.
"""
import sys
import wave
import numpy as np
from scipy.signal import butter, sosfilt, hilbert

SR = 44100
BANDS = [(30, 120), (120, 500), (500, 1000), (1000, 2000),
         (2000, 4000), (4000, 8000)]
WIN = 2.0


def load(p):
    with wave.open(p, "rb") as w:
        raw = w.readframes(w.getnframes())
        ch = w.getnchannels()
    x = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768.0
    return x.reshape(-1, ch).mean(1)


def depth_seg(y, fmin=5.0, fmax=30.0):
    env = np.abs(y)
    # envelope via hilbert
    env = np.abs(__import__("scipy").signal.hilbert(y))
    m = env.mean()
    if m < 1e-9:
        return None
    e = env - m
    win = np.hanning(len(e))
    S = np.abs(np.fft.rfft(e * win)) * 2.0 / win.sum()
    f = np.fft.rfftfreq(len(e), 1 / SR)
    sel = (f >= fmin) & (f <= fmax)
    if not sel.any():
        return None
    i = int(np.argmax(S[sel]))
    mi = min(float(S[sel][i] / m), 0.999)
    db = 20 * np.log10((1 + mi) / (1 - mi) + 1e-12)
    return float(f[sel][i]), db


def main(paths):
    for p in paths:
        x = load(p)
        x = x[int(2 * SR):int(len(x) / SR - 2) * SR]
        print(f"\n=== {p} ===")
        print(f"  {'banda':>13} {'mediana':>9} {'p90':>7} {'max':>7}  "
              f"{'freq al max':>12}")
        for lo, hi in BANDS:
            ny = SR / 2
            y = sosfilt(butter(4, [lo / ny, min(hi, ny - 300) / ny],
                               btype="band", output="sos"), x)
            n = int(WIN * SR)
            vals = []
            for i in range(0, len(y) - n, n):
                r = depth_seg(y[i:i + n])
                if r:
                    vals.append(r)
            if not vals:
                continue
            d = np.array([v[1] for v in vals])
            fm = np.array([v[0] for v in vals])
            imax = int(np.argmax(d))
            print(f"  {lo:5d}-{hi:5d} {np.median(d):8.2f} {np.percentile(d, 90):7.2f} "
                  f"{d.max():7.2f}  {fm[imax]:9.2f} Hz")


if __name__ == "__main__":
    main(sys.argv[1:])

#!/usr/bin/env python3
"""Cerca TICK usando l'inviluppo (Hilbert) per banda: nessun artefatto di
finestra mediana. Un tick e' un picco di inviluppo molto piu' alto della
mediana locale, con durata breve.
"""
import sys
import wave
import numpy as np
from scipy.signal import butter, sosfilt, hilbert

BANDS = [(30, 120), (120, 500), (500, 2000), (2000, 8000), (8000, 16000)]


def load(path):
    with wave.open(path, "rb") as w:
        sr = w.getframerate()
        nch = w.getnchannels()
        raw = w.readframes(w.getnframes())
    x = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768.0
    return x.reshape(-1, nch), sr


def eventi(s, sr, lo, hi, soglia=10.0):
    ny = sr / 2
    hi2 = min(hi, ny - 300)
    y = sosfilt(butter(4, [lo / ny, hi2 / ny], btype="band", output="sos"), s)
    env = np.abs(hilbert(y))
    # mediana locale su 300 ms, a passi grossi per velocita'
    w = int(0.15 * sr)
    step = 4096
    med = np.empty(len(env))
    for i in range(0, len(env), step):
        j = min(i + step, len(env))
        med[i:j] = np.median(env[max(0, i - w):min(len(env), j + w)]) + 1e-12
    r = env / med
    idx = np.where(r > soglia)[0]
    out = []
    if len(idx) == 0:
        return out
    gap = int(0.008 * sr)
    cur = [idx[0]]
    for p, q in zip(idx[:-1], idx[1:]):
        if q - p <= gap:
            cur.append(q)
        else:
            out.append((cur[0] / sr, r[cur].max(), (cur[-1] - cur[0]) / sr))
            cur = [q]
    out.append((cur[0] / sr, r[cur].max(), (cur[-1] - cur[0]) / sr))
    return out


def analizza(path, soglia=10.0, etichetta=""):
    x, sr = load(path)
    dur = len(x) / sr
    print(f"\n{etichetta or path}  ({dur:.1f}s)")
    print(f"  {'banda':>14} {'eventi':>7} {'crest max':>10} {'durata':>8}   primi 5")
    for lo, hi in BANDS:
        tutti = []
        for ch in range(x.shape[1]):
            tutti += eventi(x[:, ch], sr, lo, hi, soglia)
        tutti.sort(key=lambda t: -t[1])
        if tutti:
            c = np.array([t[1] for t in tutti])
            d = np.array([t[2] for t in tutti]) * 1000
            primi = ", ".join(f"{t[0]:.2f}s/{t[1]:.0f}" for t in tutti[:5])
            print(f"  {lo:5d}-{hi:5d} {len(tutti):7d} {c.max():10.1f} "
                  f"{np.median(d):7.1f}ms   {primi}")
        else:
            print(f"  {lo:5d}-{hi:5d} {0:7d} {'-':>10} {'-':>8}")


if __name__ == "__main__":
    for p in sys.argv[1:]:
        analizza(p)

#!/usr/bin/env python3
"""Cerca DISCONTINUITA' (tick) con il residuo di predizione lineare.

Un drone di sinusoidi e' quasi perfettamente predicibile da un filtro
all-pole di ordine basso. Un tick, un gradino o un click NON lo sono: il
residuo di predizione (x - x_predetto) esplode in corrispondenza del
punto di rottura, mentre altrove resta vicino al pavimento.

Misuro l'energia del residuo in finestre di 5 ms e la confronto con la
mediana locale su 1 s.  Un tick vero da' un rapporto > 5-10.
"""
import sys
import wave
import numpy as np
from scipy.signal import lfilter, butter, sosfilt

SR = 44100
ORD = 24
FRAME = 2048
HOP = 256


def load(p):
    with wave.open(p, "rb") as w:
        raw = w.readframes(w.getnframes())
        ch = w.getnchannels()
    x = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768.0
    return x.reshape(-1, ch)


def lpc(x, order):
    """LPC con autocorrelazione + Levinson-Durbin."""
    r = np.correlate(x, x, "full")[len(x) - 1:len(x) + order]
    if r[0] <= 0:
        return np.r_[1.0, np.zeros(order)]
    a = np.zeros(order + 1)
    a[0] = 1.0
    e = r[0]
    for i in range(1, order + 1):
        k = -(r[i] + np.dot(a[1:i], r[i - 1:0:-1])) / e
        a_new = a.copy()
        a_new[i] = k
        a_new[1:i] = a[1:i] + k * a[i - 1:0:-1]
        a = a_new
        e *= (1.0 - k * k)
        if e <= 1e-20:
            break
    return a


def residuo(x):
    n = len(x)
    out = np.zeros(n)
    for i in range(0, n - FRAME, HOP):
        seg = x[i:i + FRAME]
        a = lpc(seg, ORD)
        r = lfilter(a, [1.0], seg)
        # il filtro ha bisogno di un transitorio: scarto i primi ORD campioni
        out[i + ORD:i + FRAME] = r[ORD:]
    return out


def analizza(p):
    x = load(p)
    print(f"\n=== {p} ===  ({len(x)/SR:.1f}s, {x.shape[1]} canali)")
    for ch in range(x.shape[1]):
        r = residuo(x[:, ch])
        # energia in finestre di 5 ms
        w = int(0.005 * SR)
        nf = len(r) // w
        e = np.sqrt((r[:nf * w].reshape(nf, w) ** 2).mean(1)) + 1e-12
        # mediana locale su ~1 s (200 finestre)
        med = np.array([np.median(e[max(0, i - 100):min(nf, i + 100)])
                        for i in range(nf)])
        ratio = e / med
        # ignora i primi/ultimi 0.5 s (fade)
        lo = int(0.5 / 0.005)
        ratio[:lo] = 1.0
        ratio[-lo:] = 1.0
        idx = np.argsort(-ratio)[:12]
        print(f"  canale {ch}: rapporto residuo max={ratio.max():.2f} "
              f"p99.9={np.percentile(ratio, 99.9):.2f} "
              f"mediana={np.median(ratio):.2f}")
        print("    primi eventi (tempo, rapporto, durata stimata):")
        for i in idx[:8]:
            t = i * 0.005
            print(f"      {t:8.3f} s   x{ratio[i]:6.2f}")


if __name__ == "__main__":
    for p in sys.argv[1:]:
        analizza(p)

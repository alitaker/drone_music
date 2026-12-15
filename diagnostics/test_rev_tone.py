#!/usr/bin/env python3
"""Test unitario del riverbero: una SINE PURA in ingresso.

Un riverbero lineare e tempo-invariante NON puo' modulare l'ampiezza di una
sinusoide in regime stazionario. Se l'uscita pulsa, il riverbero ha un
artefatto periodico. Misuro la profondita' AM dell'uscita in 2 s.
"""
import numpy as np
from scipy.signal import hilbert
import importlib.util

spec = importlib.util.spec_from_file_location("gen", "drone_generator_v4.py")
# non eseguo il generatore: estraggo solo le classi
src = open("drone_generator_v4.py").read()
head = src.split("# ----------------------------------------------------------------------\n# costruzione delle note")[0]
ns = {}
exec(compile(head, "head", "exec"), ns)
DampedComb = ns["DampedComb"]
FracAllpass = ns["FracAllpass"]
Reverb = ns["Reverb"]
SR = 44100


def am_depth(y, f1=5.0, f2=40.0):
    env = np.abs(hilbert(y))
    m = env.mean()
    e = env - m
    w = np.hanning(len(e))
    S = np.abs(np.fft.rfft(e * w)) * 2.0 / w.sum()
    f = np.fft.rfftfreq(len(e), 1 / SR)
    sel = (f >= f1) & (f <= f2)
    i = int(np.argmax(S[sel]))
    mi = min(float(S[sel][i] / m), 0.999)
    return float(f[sel][i]), 20 * np.log10((1 + mi) / (1 - mi) + 1e-12)


def prova(freq=65.41, secs=90.0, **kw):
    rev = Reverb(**kw)
    n = int(secs * SR)
    t = np.arange(n) / SR
    x = 0.1 * np.sin(2 * np.pi * freq * t)
    # a blocchi come nel generatore
    out = np.zeros(n)
    CH = int(2.0 * SR)
    for i in range(0, n, CH):
        j = min(i + CH, n)
        wl, wr = rev.process(x[i:j], x[i:j])
        out[i:j] = wl
    # scarto i primi 40 s (assestamento)
    seg = out[int(40 * SR):]
    vals = []
    W = 2 * SR
    for i in range(0, len(seg) - W, W):
        vals.append(am_depth(seg[i:i + W]))
    d = np.array([v[1] for v in vals])
    fm = np.array([v[0] for v in vals])
    return np.median(d), d.max(), fm[int(np.argmax(d))]


if __name__ == "__main__":
    print("riverbero attuale (comb equidistanti 29-93 ms, 24 comb, RT60 28 s)")
    for f in (43.65, 49.0, 55.0, 65.41):
        med, mx, fm = prova(f)
        print(f"  {f:6.2f} Hz : profondita' mediana {med:5.2f} dB  "
              f"max {mx:5.2f} dB  a {fm:5.2f} Hz")

#!/usr/bin/env python3
"""Immagine diagnostica: inviluppo a 1 ms + spettrogramma ad alta risoluzione.

Serve a vedere a occhio se ci sono impulsi periodici (tick) o righe verticali.
"""
import sys
import wave
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.signal import spectrogram
from scipy.ndimage import median_filter

SR = 44100
p = sys.argv[1]
out = sys.argv[2] if len(sys.argv) > 2 else "diag.png"
t_lo = float(sys.argv[3]) if len(sys.argv) > 3 else 60.0
t_hi = float(sys.argv[4]) if len(sys.argv) > 4 else 90.0

with wave.open(p, "rb") as w:
    raw = w.readframes(w.getnframes())
    ch = w.getnchannels()
x = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768.0
x = x.reshape(-1, ch).mean(1)

# inviluppo a 1 ms
w1 = int(0.001 * SR)
nf = len(x) // w1
env = np.sqrt((x[:nf * w1].reshape(nf, w1) ** 2).mean(1))
te = np.arange(nf) * 0.001

fig, ax = plt.subplots(3, 1, figsize=(20, 12))

ax[0].plot(te, 20 * np.log10(env + 1e-9), lw=0.3, color="tab:blue")
ax[0].set_xlim(0, te[-1])
ax[0].set_ylabel("RMS 1 ms (dBFS)")
ax[0].set_title(f"inviluppo a 1 ms — {p}")
ax[0].grid(alpha=0.3)

med = median_filter(env, size=201)
r = env / (med + 1e-12)
ax[1].plot(te, 20 * np.log10(r + 1e-12), lw=0.3, color="tab:red")
ax[1].set_xlim(0, te[-1])
ax[1].axhline(6, color="k", ls="--", lw=0.8)
ax[1].set_ylabel("env / mediana (dB)")
ax[1].set_title("scarto dalla mediana scorrevole (200 ms) — picchi > 6 dB = tick")
ax[1].grid(alpha=0.3)

seg = x[int(t_lo * SR):int(t_hi * SR)]
f, t, Sxx = spectrogram(seg, SR, nperseg=1024, noverlap=896, mode="magnitude")
Sdb = 20 * np.log10(Sxx + 1e-12)
ax[2].pcolormesh(t + t_lo, f, Sdb, shading="auto", cmap="magma",
                 vmin=np.percentile(Sdb, 50), vmax=np.percentile(Sdb, 99.9))
ax[2].set_ylim(0, 8000)
ax[2].set_ylabel("Hz")
ax[2].set_xlabel("s")
ax[2].set_title(f"spettrogramma {t_lo:.0f}-{t_hi:.0f} s, 0-8 kHz (risoluzione 23 ms)")

plt.tight_layout()
plt.savefig(out, dpi=85)
print("scritto", out)

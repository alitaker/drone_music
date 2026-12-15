#!/usr/bin/env python3
"""Aliasing reale dell'oscillatore: 1 voce, nessuno scordato, banda fino all'ultima armonica.

Confronta 44.1 kHz contro 96 kHz per rispondere alla domanda: il campionamento
piu' alto serve davvero?
"""
import numpy as np
from scipy.signal import resample_poly

TABLE = 16384
_MAIN_CORE = [
    1.00, 0.010, 0.850, 0.600, 0.140, 0.130, 0.008, 0.110,
    0.045, 0.010, 0.006, 0.050, 0.004, 0.003, 0.008, 0.004,
    0.002, 0.002, 0.002, 0.010]
_MAIN_TAIL = [0.010 * (20.0 / n) ** 0.8 * (1.25 if n % 2 else 1.0)
              for n in range(21, 45)]
AMPS = _MAIN_CORE + _MAIN_TAIL
N_H = len(AMPS)


def build(amps):
    ph = 2.0 * np.pi * np.arange(TABLE) / TABLE
    tab = np.zeros(TABLE)
    for n, a in enumerate(amps, start=1):
        tab += a * np.sin(n * ph + 0.37 * n)
    return tab / np.max(np.abs(tab))


TAB = build(AMPS)


def render(f, dur, sr):
    n = int(dur * sr)
    ph = 2.0 * np.pi * f * np.arange(n) / sr
    pos = (ph / (2.0 * np.pi) * TABLE) % TABLE
    i0 = pos.astype(np.int64)
    frac = pos - i0
    i1 = (i0 + 1) % TABLE
    return TAB[i0] * (1.0 - frac) + TAB[i1] * frac


def inharm(x, sr, f0, n_h=N_H):
    """energia inarmonica DENTRO la banda delle armoniche (dove dovrebbe essere 0)."""
    n = len(x)
    S = np.abs(np.fft.rfft(x * np.hanning(n))) ** 2
    f = np.fft.rfftfreq(n, 1.0 / sr)
    hi = min(f0 * n_h * 1.06, sr / 2 * 0.97)
    band = (f > f0 * 0.5) & (f < hi)
    on = np.zeros_like(band)
    for k in range(1, n_h + 1):
        on |= np.abs(f - f0 * k) < max(f0 * 0.02, 4.0)
    on &= band
    off = band & ~on
    if on.sum() == 0 or off.sum() == 0:
        return float("nan")
    return 10 * np.log10((S[off].sum() + 1e-30) / (S[on].sum() + 1e-30))


print("=" * 78)
print("ALIASING dell'oscillatore — 1 voce, nessuno scordato")
print("=" * 78)
print(f"{'nota':>10} {'ultima arm.':>12} {'44.1 kHz':>12} {'96 kHz':>12} {'guadagno':>10}")
for f in (43.65, 65.41, 130.81, 261.63):
    top = f * N_H
    a44 = inharm(render(f, 4.0, 44100), 44100, f)
    x96 = render(f, 4.0, 96000)
    x44_from96 = resample_poly(x96, 147, 320)      # 96000 -> 44100
    a96 = inharm(x44_from96, 44100, f)
    print(f"{f:8.2f} Hz {top:9.0f} Hz {a44:9.1f} dB {a96:9.1f} dB {a44-a96:9.1f} dB")

print()
print("Nota: valori molto negativi = pulito. Se 96 kHz non migliora,")
print("il campionamento NON e' la causa del suono lo-fi.")

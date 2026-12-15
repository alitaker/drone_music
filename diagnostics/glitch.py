#!/usr/bin/env python3
"""Trova le discontinuita' (click/glitch) nel file e le mappa sui confini delle note."""
import numpy as np, wave, sys

PATH = sys.argv[1] if len(sys.argv) > 1 else "ambient_drone_20min_v4.wav"
NOTE_LEN = 5.75

w = wave.open(PATH, "rb")
sr = w.getframerate()
nfr = w.getnframes()

# secondo differenza = rivelatore di click (una sinusoide liscia la tiene bassa)
prev = np.zeros(2)
prev2 = np.zeros(2)
scores = []          # (t, score, ch)
overall = 0.0
w.setpos(0)
while True:
    raw = w.readframes(sr * 5)
    if not raw:
        break
    a = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768.0
    a = a.reshape(-1, 2)
    x = np.vstack([prev2, prev, a])
    d2 = np.abs(np.diff(x, n=2, axis=0))
    m = d2.max(axis=1)
    overall = max(overall, m.max())
    # picchi locali sopra soglia
    thr = max(0.004, 0.35 * m.max())
    idx = np.where(m > thr)[0]
    base = len(scores)
    for j in idx:
        scores.append((j / sr, m[j]))
    prev2, prev = a[-2], a[-1]
    if len(scores) > 400000:
        break
w.close()

scores.sort(key=lambda z: -z[1])
print(f"file: {PATH}   durata {nfr/sr:.1f}s")
print(f"max |2a differenza| globale = {overall:.5f}")
print(f"picchi rilevati = {len(scores)}")
print("\n20 discontinuita' piu' forti:")
print(f"{'t (s)':>9} {'score':>9} {'nota n.':>8} {'offset dalla nota':>18}")
for t, s in scores[:20]:
    n = int(round(t / NOTE_LEN))
    off = t - n * NOTE_LEN
    print(f"{t:9.2f} {s:9.5f} {n:8d} {off:+18.3f}")

# statistica: quante discontinuita' cadono vicino a un confine di nota
near = sum(1 for t, s in scores if abs(t - round(t / NOTE_LEN) * NOTE_LEN) < 0.02)
print(f"\ndi {len(scores)} picchi, {near} cadono entro 20 ms da un confine di nota "
      f"({100*near/max(len(scores),1):.0f}%)")

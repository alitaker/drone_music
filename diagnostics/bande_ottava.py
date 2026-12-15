#!/usr/bin/env python3
"""Livelli per banda d'ottava, confronto con il riferimento."""
import sys
import wave
import numpy as np
from scipy.signal import butter, sosfilt

SR = 44100
EDGES = [20, 40, 80, 160, 320, 640, 1280, 2560, 5120, 10240, 20000]


def load(p):
    with wave.open(p, "rb") as w:
        raw = w.readframes(w.getnframes())
        ch = w.getnchannels()
    x = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768.0
    x = x.reshape(-1, ch).mean(1)
    return x[int(2 * SR):int(len(x) / SR - 2) * SR]


def bands(x):
    ny = SR / 2
    out = []
    for lo, hi in zip(EDGES[:-1], EDGES[1:]):
        hi2 = min(hi, ny - 200)
        if hi2 <= lo:
            out.append(np.nan)
            continue
        y = sosfilt(butter(6, [lo / ny, hi2 / ny], btype="band", output="sos"), x)
        out.append(20 * np.log10(np.sqrt(np.mean(y ** 2)) + 1e-12))
    return np.array(out)


def main(paths):
    hdr = f"{'file':<24}"
    for lo, hi in zip(EDGES[:-1], EDGES[1:]):
        lab = f"{lo}-{hi}" if hi < 1000 else f"{lo//1000}-{hi//1000}k"
        hdr += f"{lo:>5}".rjust(8)
    print("Livelli RMS per banda d'ottava (dBFS)")
    print(f"{'banda':<24}" + "".join(f"{lo:>8}" for lo in EDGES[:-1]))
    print("-" * (24 + 8 * (len(EDGES) - 1)))
    for p in paths:
        b = bands(load(p))
        print(f"{p:<24}" + "".join(f"{v:8.1f}" for v in b))
    print()
    # differenza rispetto al primo file
    b0 = bands(load(paths[0]))
    for p in paths[1:]:
        b = bands(load(p))
        print(f"{p} - {paths[0]:<24}"[:24].ljust(24) +
              "".join(f"{v:8.1f}" for v in (b - b0)))


if __name__ == "__main__":
    main(sys.argv[1:])

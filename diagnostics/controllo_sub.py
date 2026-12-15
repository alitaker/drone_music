#!/usr/bin/env python3
"""Controlla: energia sub-20 Hz, offset DC, e i primi/ultimi campioni."""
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
    return x.reshape(-1, ch)


def main(paths):
    for p in paths:
        x = load(p)
        m = x.mean(1)
        print(f"\n=== {p} ===")
        print(f"  DC offset: L={x[:,0].mean():+.6f}  R={x[:,1].mean():+.6f}")
        ny = SR / 2
        for lo, hi in [(1, 5), (5, 10), (10, 20), (20, 30), (30, 45)]:
            y = sosfilt(butter(6, [lo / ny, hi / ny], btype="band", output="sos"), m)
            r = 20 * np.log10(np.sqrt(np.mean(y ** 2)) + 1e-12)
            pk = 20 * np.log10(np.abs(y).max() + 1e-12)
            print(f"  {lo:3d}-{hi:3d} Hz : RMS {r:7.1f} dBFS   picco {pk:7.1f} dBFS")
        # primi / ultimi campioni
        for lab, seg in [("inizio", x[:int(0.05 * SR)]),
                         ("fine", x[-int(0.05 * SR):])]:
            print(f"  {lab}: max|x|={np.abs(seg).max():.6f}  "
                  f"primo={seg[0,0]:+.6f}  ultimo={seg[-1,0]:+.6f}")
        # derivata seconda massima (discontinuita')
        d2 = np.abs(np.diff(x[:, 0], 2))
        print(f"  max |d2| = {d2.max():.3e}   (un click vero vale 0.05-0.5)")


if __name__ == "__main__":
    main(sys.argv[1:])

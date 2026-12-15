#!/usr/bin/env python3
"""Cerca la ROUGHNESS: battimenti a 5-40 Hz dentro fette strette (1/6 d'ottava).

Due parziali vicini dentro la stessa fetta producono una modulazione di
ampiezza alla loro differenza. Fra 10 e 40 Hz la si percepisce come
ruvidezza/raspio/tick veloce, non come "respiro". Le bande larghe diluiscono
il fenomeno (ci sono altri parziali che riempiono il ventre), quindi qui
scorro fette strette e riporto profondita' (m in dB) e frequenza del picco.
"""
import sys
import wave
import numpy as np
from scipy.signal import butter, sosfilt, hilbert

SR = 44100


def load(p):
    with wave.open(p, "rb") as w:
        raw = w.readframes(w.getnframes())
        ch = w.getnchannels()
    x = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768.0
    x = x.reshape(-1, ch).mean(1)
    return x[int(1.0 * SR):-int(1.0 * SR)]


def slice_am(x, fc, ratio=2 ** (1 / 6), f1=5.0, f2=40.0):
    ny = SR / 2
    lo = fc / np.sqrt(ratio)
    hi = min(fc * np.sqrt(ratio), ny - 500)
    if hi <= lo * 1.02 or hi <= 200:
        return None
    y = sosfilt(butter(4, [lo / ny, hi / ny], btype="band", output="sos"), x)
    env = np.abs(hilbert(y))
    env = sosfilt(butter(2, 80 / ny, btype="low", output="sos"), env)
    dc = env.mean()
    if dc < 1e-9:
        return None
    env = env - dc
    if env.std() < 1e-14:
        return None
    w = np.hanning(len(env))
    S = np.abs(np.fft.rfft(env * w)) * 2.0 / w.sum()
    f = np.fft.rfftfreq(len(env), 1 / SR)
    m = (f >= f1) & (f <= f2)
    if not m.any():
        return None
    i = int(np.argmax(S[m]))
    mi = min(float(S[m][i] / dc), 0.999)
    db = 20 * np.log10((1 + mi) / (1 - mi) + 1e-12)
    return float(f[m][i]), db, float(dc)


def main(paths):
    for p in paths:
        x = load(p)
        print(f"\n=== {p} ===")
        rows = []
        fc = 100.0
        while fc < 9000:
            r = slice_am(x, fc)
            if r:
                rows.append((fc, r[0], r[1], r[2]))
            fc *= 2 ** (1 / 6)
        rows.sort(key=lambda t: -t[2])
        print("  fette con la modulazione 5-40 Hz piu' PROFONDA:")
        for fc, fm, db, dc in rows[:12]:
            print(f"    centro {fc:7.1f} Hz : picco {fm:6.2f} Hz   "
                  f"profondita' {db:6.2f} dB   livello {20*np.log10(dc+1e-12):6.1f} dBFS")
        print(f"  mediana profondita' su tutte le fette: "
              f"{np.median([r[2] for r in rows]):.2f} dB")


if __name__ == "__main__":
    main(sys.argv[1:])

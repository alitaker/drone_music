#!/usr/bin/env python3
"""Roughness / ruvidita': il "rumore metallico" e' spesso battimento veloce.

Se due voci sono scordate di X cent, il battimento tra loro vale
    f_batt = f * (2**(X/1200) - 1)
cioe' cresce con la frequenza. A 65 Hz sono 0.3 Hz (lento, piacevole), al
20o armonico (1300 Hz) sono 7 Hz: zona di ROUGHNESS, che l'orecchio sente
come ronzio metallico.

Misuro la profondita' di modulazione dell'inviluppo (1-40 Hz) per banda.
"""
import sys
import wave
import numpy as np
from scipy.signal import butter, sosfilt

SR = 44100


def load_mono(path):
    with wave.open(path, "rb") as w:
        raw = w.readframes(w.getnframes())
        ch = w.getnchannels()
    x = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768.0
    x = x.reshape(-1, ch).mean(axis=1)
    return x


def modulazione(x, lo, hi, fmin=1.0, fmax=40.0):
    """Profondita' di modulazione dell'inviluppo nella banda lo-hi."""
    ny = SR / 2
    if hi >= ny - 200:
        hi = ny - 200
    sos = butter(4, [lo / ny, hi / ny], btype="band", output="sos")
    y = sosfilt(sos, x)
    # inviluppo: rettificazione + passa-basso 60 Hz
    env = np.abs(y)
    sos2 = butter(2, 60 / ny, btype="low", output="sos")
    env = sosfilt(sos2, env)
    env = env - env.mean()
    if env.std() < 1e-12:
        return np.nan, np.nan
    S = np.abs(np.fft.rfft(env * np.hanning(len(env))))
    f = np.fft.rfftfreq(len(env), 1 / SR)
    m = (f >= fmin) & (f <= fmax)
    if not m.any():
        return np.nan, np.nan
    # profondita' = (picco RMS nella banda di modulazione) / (media)
    depth = 20 * np.log10(np.sqrt(np.mean(S[m] ** 2)) / (np.mean(S[f > 0.05]) + 1e-12) + 1e-12)
    fpeak = f[m][np.argmax(S[m])]
    return depth, fpeak


def main(paths):
    bands = [(125, 250), (250, 500), (500, 1000), (1000, 2000),
             (2000, 4000), (4000, 8000)]
    print(f"{'file':<28}" + "".join(f"{a}-{b}".rjust(14) for a, b in bands))
    print("-" * (28 + 14 * len(bands)))
    for p in paths:
        x = load_mono(p)
        row = ""
        for lo, hi in bands:
            d, fp = modulazione(x, lo, hi)
            row += f"{d:7.1f}@{fp:4.1f}".rjust(14)
        print(f"{p:<28}" + row)
    print("\n(valore = profondita' di modulazione in dB; @ = frequenza di modulazione in Hz)")
    print("Roughness massima percepita intorno a 15-40 Hz di modulazione.")


if __name__ == "__main__":
    main(sys.argv[1:])

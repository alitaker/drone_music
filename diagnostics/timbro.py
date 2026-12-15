#!/usr/bin/env python3
"""Misura il timbro (armoniche) del riferimento su una singola nota, e lo stereo."""
import numpy as np, wave

def load(path, start=0.0, dur=None):
    w = wave.open(path, "rb")
    sr, nch = w.getframerate(), w.getnchannels()
    total = w.getnframes()
    s0 = int(start * sr)
    n = total - s0 if dur is None else int(dur * sr)
    n = min(n, total - s0)
    w.setpos(s0)
    a = np.frombuffer(w.readframes(n), dtype=np.int16).astype(np.float64) / 32768.0
    w.close()
    return (a.reshape(-1, 2) if nch == 2 else np.stack([a, a], 1)), sr

def stereo_metrics(x):
    L, R = x[:, 0], x[:, 1]
    M, S = (L + R) / 2, (L - R) / 2
    sm = 20 * np.log10((np.sqrt(np.mean(S**2)) + 1e-12) / (np.sqrt(np.mean(M**2)) + 1e-12))
    return sm, np.corrcoef(L, R)[0, 1]

def harmonics(x, sr, f0, n_h=20, win=4.0):
    n = int(win * sr)
    seg = x[:n] * np.hanning(n)
    S = np.abs(np.fft.rfft(seg))
    f = np.fft.rfftfreq(n, 1.0 / sr)
    def amp(fr):
        m = (f > fr * 0.99) & (f < fr * 1.01)
        return S[m].max() if m.any() else 1e-12
    a1 = amp(f0)
    return np.array([20 * np.log10(amp(f0 * k) / a1 + 1e-12) for k in range(1, n_h + 1)])

def track(x, sr, lo=35, hi=90, hop=0.25):
    hopn = int(hop * sr); nfft = 16384
    f = np.fft.rfftfreq(nfft, 1.0 / sr)
    m = (f >= lo) & (f <= hi)
    out = []
    for i in range(0, len(x) - nfft, hopn):
        S = np.abs(np.fft.rfft(x[i:i+nfft] * np.hanning(nfft)))
        acc = np.zeros_like(S)
        for k in range(1, 5):
            mk = (f >= lo * k) & (f <= hi * k)
            acc[mk] += S[mk]
        out.append((i / sr, f[m][np.argmax(acc[m])]))
    return out

def nm(fr):
    n = int(round(12 * np.log2(fr / 440.0) + 69))
    return ["C","C#","D","D#","E","F","F#","G","G#","A","A#","B"][n % 12] + str(n // 12 - 1)

ref, sr = load("ref_stereo.wav")
refm = ref.mean(1)

sm, c = stereo_metrics(ref[int(9*sr):int(69*sr)])
print(f"RIFERIMENTO stereo: S/M={sm:.2f} dB  corr={c:.3f}")

tr = track(refm, sr)
runs = []
for t, f in tr:
    if runs and abs(f - runs[-1][1]) < 1.0:
        runs[-1][2] = t
    else:
        runs.append([t, f, t])
print("\nRIFERIMENTO: run di nota base (durata >= 2 s)")
for t0, f, t1 in runs:
    if t1 - t0 >= 2.0:
        print(f"  {t0:6.2f} -> {t1:6.2f} s  ({t1-t0:5.2f} s)  {f:6.2f} Hz  {nm(f)}")

c2 = [(t0, t1) for t0, f, t1 in runs if abs(f - 65.41) < 2.0 and t1 - t0 > 3.0]
print(f"\nfinestre C2: {[(round(a,2), round(b,2)) for a, b in c2[:6]]}")
if c2:
    t0, t1 = c2[0]
    hr = harmonics(refm[int((t0 + 0.6) * sr):], sr, 65.41, win=min(4.0, t1 - t0 - 1.0))
    print("RIF  armoniche:", " ".join(f"{v:6.1f}" for v in hr))

hv = harmonics(load("ambient_drone_20min_v4.wav", 600.0, 20.0)[0].mean(1), 44100, 65.41, win=4.0)
print("V4   armoniche:", " ".join(f"{v:6.1f}" for v in hv))
print("n            :", " ".join(f"{k:6d}" for k in range(1, 21)))

#!/usr/bin/env python3
"""Confronto v4 <-> riferimento Envato: bande d'ottava, stereo, armoniche, melodia."""
import numpy as np, wave, sys

def load(path, start=0.0, dur=None):
    w = wave.open(path, "rb")
    sr, nch, sw = w.getframerate(), w.getnchannels(), w.getsampwidth()
    total = w.getnframes()
    s0 = int(start * sr)
    n = total - s0 if dur is None else int(dur * sr)
    n = min(n, total - s0)
    w.setpos(s0)
    raw = w.readframes(n)
    w.close()
    a = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768.0
    if nch == 2:
        a = a.reshape(-1, 2)
    else:
        a = np.stack([a, a], axis=1)
    return a, sr

def mono(x):
    return x.mean(axis=1)

def bands(x, sr, nfft=32768):
    n = min(len(x), sr * 20)
    seg = x[:n] * np.hanning(n)
    S = np.abs(np.fft.rfft(seg)) ** 2
    f = np.fft.rfftfreq(n, 1.0 / sr)
    edges = [20, 40, 80, 160, 315, 630, 1250, 2500, 5000, 10000, 20000]
    out = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (f >= lo) & (f < hi)
        e = S[m].sum() / max(m.sum(), 1)
        out.append(10 * np.log10(e + 1e-20))
    return out, edges

def stereo_metrics(x):
    L, R = x[:, 0], x[:, 1]
    M = (L + R) / 2.0
    S = (L - R) / 2.0
    sm = 20 * np.log10((np.sqrt(np.mean(S ** 2)) + 1e-12) / (np.sqrt(np.mean(M ** 2)) + 1e-12))
    c = np.corrcoef(L, R)[0, 1]
    return sm, c

def harmonic_series(x, sr, f0, n_h=12):
    n = min(len(x), sr * 20)
    seg = x[:n] * np.hanning(n)
    S = np.abs(np.fft.rfft(seg))
    f = np.fft.rfftfreq(n, 1.0 / sr)
    def amp(fr):
        m = (f > fr * 0.985) & (f < fr * 1.015)
        return S[m].max() if m.any() else 1e-9
    a1 = amp(f0)
    return [20 * np.log10(amp(f0 * k) / amp(f0) + 1e-12) for k in range(1, n_h + 1)]

def track(x, sr, lo=35, hi=90, hop=0.5):
    """traccia la nota base nel tempo (argmax FFT in banda)."""
    hopn = int(hop * sr)
    nfft = 16384
    f = np.fft.rfftfreq(nfft, 1.0 / sr)
    m = (f >= lo) & (f <= hi)
    res = []
    for i in range(0, len(x) - nfft, hopn):
        seg = x[i:i + nfft] * np.hanning(nfft)
        S = np.abs(np.fft.rfft(seg))
        out = np.zeros_like(S)
        # somma le armoniche 1..4 per robustezza
        for k in range(1, 5):
            mk = (f >= lo * k) & (f <= hi * k)
            idx = np.where(mk)[0]
            out[idx] += S[idx]
        j = np.argmax(out[m])
        res.append((i / sr, f[m][j]))
    return res

def name(fr):
    if fr <= 0:
        return "?"
    n = int(round(12 * np.log2(fr / 440.0) + 69))
    nm = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
    return f"{nm[n % 12]}{n // 12 - 1}"

# ---------------------------------------------------------------- riferimento
ref, sr = load("ref_mono.wav", start=9.0, dur=60.0)
refm = mono(ref)
rb, edges = bands(refm, sr)
rsm, rc = stereo_metrics(ref)

# ---------------------------------------------------------------- v4
v4, sr4 = load("ambient_drone_20min_v4.wav", start=600.0, dur=60.0)
v4m = mono(v4)
vb, _ = bands(v4m, sr4)
vsm, vc = stereo_metrics(v4)

print("=== BANDE D'OTTAVA (dB, relativo alla banda piu' forte) ===")
print(f"{'banda':>14} {'rif':>8} {'v4':>8} {'diff':>8}")
errs = []
rb = rb - max(rb)
vb = vb - max(vb)
for i, (lo, hi) in enumerate(zip(edges[:-1], edges[1:])):
    d = vb[i] - rb[i]
    errs.append(d)
    print(f"{lo:5d}-{hi:<6d} {rb[i]:8.1f} {vb[i]:8.1f} {d:8.1f}")
print(f"errore medio |dB| = {np.mean(np.abs(errs)):.2f}")

print("\n=== STEREO ===")
print(f"  riferimento: S/M={rsm:6.2f} dB   corr={rc:.3f}")
print(f"  v4         : S/M={vsm:6.2f} dB   corr={vc:.3f}")

# ---------------------------------------------------------------- armoniche
print("\n=== SERIE ARMONICA (relativa alla fondamentale) ===")
hr = harmonic_series(mono(load("ref_mono.wav", start=9.0, dur=20.0)[0]), 44100, 65.41)
hv4 = harmonic_series(mono(load("ambient_drone_20min_v4.wav", start=600.0, dur=20.0)[0]),
                      44100, 65.41)
print("n :", " ".join(f"{k:6d}" for k in range(1, len(hr) + 1)))
print("rif:", " ".join(f"{x:6.1f}" for x in hr))
print("v4 :", " ".join(f"{x:6.1f}" for x in hv4))

# ---------------------------------------------------------------- melodia
print("\n=== MELODIA: nota base nel tempo (v4, 600-660 s) ===")
tr = track(mono(load("ambient_drone_20min_v4.wav", start=600.0, dur=60.0)[0]), 44100)
for t, fr in tr[::2]:
    print(f"  t={600+t:7.1f}s  {fr:6.2f} Hz  {name(fr)}")

print("\n=== MELODIA: nota base nel tempo (riferimento) ===")
trr = track(mono(load("ref_mono.wav", start=9.0, dur=60.0)[0]), 44100)
for t, fr in trr[::2]:
    print(f"  t={9+t:7.1f}s  {fr:6.2f} Hz  {name(fr)}")

# ---------------------------------------------------------------- voce acuta
def track_high(x, sr, lo=600, hi=1400, hop=0.5):
    hopn = int(hop * sr)
    nfft = 8192
    f = np.fft.rfftfreq(nfft, 1.0 / sr)
    m = (f >= lo) & (f <= hi)
    res = []
    for i in range(0, len(x) - nfft, hopn):
        seg = x[i:i + nfft] * np.hanning(nfft)
        S = np.abs(np.fft.rfft(seg))
        res.append((i / sr, f[m][np.argmax(S[m])]))
    return res

print("\n=== ACCOMPAGNAMENTO ACUTO 600-1400 Hz (v4) ===")
for t, fr in track_high(mono(load("ambient_drone_20min_v4.wav", start=600.0, dur=40.0)[0]), 44100)[::2]:
    print(f"  t={600+t:7.1f}s  {fr:7.1f} Hz  {name(fr)}")
print("\n=== ACCOMPAGNAMENTO ACUTO 600-1400 Hz (riferimento) ===")
for t, fr in track_high(mono(load("ref_mono.wav", start=9.0, dur=40.0)[0]), 44100)[::2]:
    print(f"  t={9+t:7.1f}s  {fr:7.1f} Hz  {name(fr)}")

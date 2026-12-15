#!/usr/bin/env python3
"""Verifica finale del file v4: durata, picco, click, melodia, accompagnamento acuto."""
import numpy as np, wave

import sys
PATH = sys.argv[1] if len(sys.argv) > 1 else "ambient_drone_20min_v4_master.wav"
w = wave.open(PATH, "rb")
sr, nch, nfr = w.getframerate(), w.getnchannels(), w.getnframes()
print(f"durata   : {nfr/sr:.3f} s   ({nfr/sr/60:.2f} min)")
print(f"canali   : {nch}   sr={sr}   bit=16")
w.close()

def load(start, dur):
    w = wave.open(PATH, "rb")
    w.setpos(int(start * sr))
    a = np.frombuffer(w.readframes(int(dur * sr)), dtype=np.int16).astype(np.float64) / 32768.0
    w.close()
    return a.reshape(-1, 2)

# --- picco e click su tutto il file
peak = 0.0
maxd = 0.0
w = wave.open(PATH, "rb")
while True:
    raw = w.readframes(sr * 10)
    if not raw:
        break
    a = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768.0
    a = a.reshape(-1, 2)
    peak = max(peak, np.abs(a).max())
    maxd = max(maxd, np.abs(np.diff(a, axis=0)).max())
w.close()
print(f"picco    : {peak:.4f}   {'OK (nessun clipping)' if peak < 1.0 else 'CLIPPING!'}")
print(f"max delta: {maxd:.4f}   {'OK (nessun click)' if maxd < 0.25 else 'ATTENZIONE: possibile click'}")

# --- RMS per sezione
print("\nRMS per sezione (dBFS):")
for t0 in range(0, 1200, 120):
    a = load(t0, 120)
    r = 20 * np.log10(np.sqrt(np.mean(a ** 2)) + 1e-12)
    print(f"  {t0:4d}-{t0+120:4d}s : {r:7.2f} dB")

# --- melodia: nota base
def track(x, lo=35, hi=90, hop=0.5):
    m = x.mean(1)
    hopn = int(hop * sr); nfft = 16384
    f = np.fft.rfftfreq(nfft, 1.0 / sr)
    mask = (f >= lo) & (f <= hi)
    out = []
    for i in range(0, len(m) - nfft, hopn):
        S = np.abs(np.fft.rfft(m[i:i+nfft] * np.hanning(nfft)))
        acc = np.zeros_like(S)
        for k in range(1, 5):
            mk = (f >= lo * k) & (f <= hi * k)
            acc[mk] += S[mk]
        out.append((i / sr, f[mask][np.argmax(acc[mask])]))
    return out

def nm(fr):
    n = int(round(12 * np.log2(fr / 440.0) + 69))
    return ["C","C#","D","D#","E","F","F#","G","G#","A","A#","B"][n % 12] + str(n // 12 - 1)

print("\nMELODIA (nota base, 300-330 s) — atteso C2 G1 A1 F1 ogni 5.75 s:")
for t, fr in track(load(300, 30))[::2]:
    print(f"  {300+t:7.1f}s  {fr:6.2f} Hz  {nm(fr):>3s}")

# --- accompagnamento acuto
def track_hi(x, lo=600, hi=1400, hop=0.5):
    m = x.mean(1)
    hopn = int(hop * sr); nfft = 8192
    f = np.fft.rfftfreq(nfft, 1.0 / sr)
    mask = (f >= lo) & (f <= hi)
    out = []
    for i in range(0, len(m) - nfft, hopn):
        S = np.abs(np.fft.rfft(m[i:i+nfft] * np.hanning(nfft)))
        out.append((i / sr, f[mask][np.argmax(S[mask])]))
    return out

print("\nACCOMPAGNAMENTO ACUTO 600-1400 Hz (300-330 s) — deve seguire la melodia:")
for t, fr in track_hi(load(300, 30))[::2]:
    print(f"  {300+t:7.1f}s  {fr:7.1f} Hz  {nm(fr):>3s}")

# --- coda finale
a = load(1180, 20)
print(f"\nfade-out finale: RMS ultimi 2 s = "
      f"{20*np.log10(np.sqrt(np.mean(a[-2*sr:]**2))+1e-12):.1f} dBFS")

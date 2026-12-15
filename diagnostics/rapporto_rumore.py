#!/usr/bin/env python3
"""Quanto e' 'rumoroso' il suono? Flatness spettrale + pavimento tra le armoniche."""
import numpy as np, wave, sys

def load_mono(path, start, dur):
    w = wave.open(path, "rb")
    sr, nch = w.getframerate(), w.getnchannels()
    w.setpos(int(start * sr))
    a = np.frombuffer(w.readframes(int(dur * sr)), dtype=np.int16).astype(np.float64) / 32768.0
    w.close()
    a = a.reshape(-1, nch)
    return (a.mean(1) if nch == 2 else a[:, 0]), sr

def flatness(x, sr, lo, hi, nfft=32768):
    """geometric/arithmetic mean dello spettro di potenza: 1=rumore bianco, ~0=tonale"""
    n = min(len(x), sr * 12)
    S = np.abs(np.fft.rfft(x[:n] * np.hanning(n))) ** 2
    f = np.fft.rfftfreq(n, 1.0 / sr)
    m = (f >= lo) & (f <= hi)
    p = S[m] + 1e-20
    return float(np.exp(np.mean(np.log(p))) / np.mean(p))

def noise_floor(x, sr, f0, lo_h=2, hi_h=40, nfft=32768):
    """energia FUORI dalle armoniche / energia SULLE armoniche (in dB)."""
    n = min(len(x), sr * 12)
    S = np.abs(np.fft.rfft(x[:n] * np.hanning(n))) ** 2
    f = np.fft.rfftfreq(n, 1.0 / sr)
    band = (f >= f0 * lo_h * 0.9) & (f <= f0 * hi_h * 1.1)
    on = np.zeros_like(band)
    for k in range(lo_h, hi_h + 1):
        on |= (np.abs(f - f0 * k) < f0 * 0.18)
    on &= band
    off = band & ~on
    if on.sum() == 0 or off.sum() == 0:
        return float("nan")
    return 10 * np.log10((S[off].mean() + 1e-20) / (S[on].mean() + 1e-20))

print(f"{'file':>34} {'flatness 200-2k':>17} {'pavimento tra armoniche':>24}")
for label, path, start in [
        ("RIFERIMENTO Envato", "ref_stereo.wav", 9.0),
        ("v4 (nuovo, pad)", "ambient_drone_20min_v4.wav", 600.0)]:
    x, sr = load_mono(path, start, 20)
    fl = flatness(x, sr, 200, 2000)
    nf = noise_floor(x, sr, 65.41)
    print(f"{label:>34} {fl:17.4f} {nf:20.1f} dB")

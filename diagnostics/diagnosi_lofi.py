#!/usr/bin/env python3
"""Da dove viene la sensazione di 'lo-fi'? Tre test oggettivi.

A) ALIASING dell'oscillatore a wavetable: una nota suonata da sola, senza
   riverbero, deve avere energia SOLO sulle armoniche. Tutto il resto e' aliasing.
B) RIVERBERO: la risposta all'impulso deve decadere in modo liscio. Un Schroeder
   con pochi comb e ritardi interi produce colorazione metallica (comb ripple).
C) DITHER: quanto contribuisce la quantizzazione a 16 bit senza dithering.
"""
import numpy as np

SR = 44100
TABLE = 16384

_MAIN_CORE = [
    1.00, 0.010, 0.850, 0.600, 0.140, 0.130, 0.008, 0.110,
    0.045, 0.010, 0.006, 0.050, 0.004, 0.003, 0.008, 0.004,
    0.002, 0.002, 0.002, 0.010]
_MAIN_TAIL = [0.010 * (20.0 / n) ** 0.8 * (1.25 if n % 2 else 1.0)
              for n in range(21, 45)]


def build_custom(amps):
    ph = 2.0 * np.pi * np.arange(TABLE) / TABLE
    tab = np.zeros(TABLE)
    for n, a in enumerate(amps, start=1):
        tab += a * np.sin(n * ph + 0.37 * n)
    return tab / np.max(np.abs(tab))


TAB_MAIN = build_custom(_MAIN_CORE + _MAIN_TAIL)


def render_note(f, tab, dur, sr, voices=1, detune_c=0.0):
    n = int(dur * sr)
    out = np.zeros(n)
    for k in range(voices):
        off = (k - (voices - 1) / 2.0) * detune_c / 1200.0
        inst = f * (2.0 ** off)
        ph = np.cumsum(2.0 * np.pi * inst / sr)
        pos = (ph / (2.0 * np.pi) * TABLE) % TABLE
        i0 = pos.astype(np.int64)
        frac = pos - i0
        i1 = (i0 + 1) % TABLE
        out += tab[i0] * (1.0 - frac) + tab[i1] * frac
    return out / np.sqrt(voices)


def inharmonic_ratio(x, sr, f0, n_h=44):
    n = len(x)
    seg = x * np.hanning(n)
    S = np.abs(np.fft.rfft(seg)) ** 2
    f = np.fft.rfftfreq(n, 1.0 / sr)
    band = (f > f0 * 0.5) & (f < sr / 2 * 0.98)
    on = np.zeros_like(band)
    for k in range(1, n_h + 1):
        on |= np.abs(f - f0 * k) < max(f0 * 0.06, 12.0)
    on &= band
    off = band & ~on
    e_on, e_off = S[on].sum(), S[off].sum()
    return 10 * np.log10((e_off + 1e-30) / (e_on + 1e-30)), e_off, e_on


print("=" * 74)
print("A) ALIASING / DISTORSIONE dell'oscillatore (nota singola, secco)")
print("=" * 74)
print(f"{'nota':>12} {'voci':>5} {'armonica piu alta':>18} {'contenuto inarmonico':>22}")
for f, v in [(65.41, 5), (130.81, 5), (261.63, 3), (523.25, 3), (1046.5, 2)]:
    x = render_note(f, TAB_MAIN, 4.0, SR, voices=v, detune_c=9.0)
    r, eoff, eon = inharmonic_ratio(x, SR, f)
    top = f * 44
    flag = "  <-- OLTRE NYQUIST" if top > SR / 2 else ""
    print(f"{f:9.2f} Hz {v:5d} {top:14.0f} Hz {r:19.1f} dB{flag}")

print()
print("=" * 74)
print("B) RIVERBERO: colorazione (comb ripple) della risposta all'impulso")
print("=" * 74)


class Comb:
    def __init__(self, d, rt60, sr):
        self.D = max(1, int(round(d * sr)))
        self.g = 10.0 ** (-3.0 * d / rt60)
        self.buf = np.zeros(self.D)
        self.pos = 0

    def process(self, x):
        out = np.empty_like(x)
        n = len(x)
        i = 0
        while i < n:
            L = min(self.D, n - i)
            idx = (self.pos + np.arange(L)) % self.D
            y = x[i:i + L] + self.g * self.buf[idx]
            self.buf[idx] = y
            self.pos = (self.pos + L) % self.D
            out[i:i + L] = y
            i += L
        return out


class Allpass:
    def __init__(self, d, sr, g=0.5):
        self.D = max(1, int(round(d * sr)))
        self.g = g
        self.xb = np.zeros(self.D)
        self.yb = np.zeros(self.D)
        self.pos = 0

    def process(self, x):
        out = np.empty_like(x)
        n = len(x)
        i = 0
        while i < n:
            L = min(self.D, n - i)
            idx = (self.pos + np.arange(L)) % self.D
            y = -self.g * x[i:i + L] + self.xb[idx] + self.g * self.yb[idx]
            self.xb[idx] = x[i:i + L]
            self.yb[idx] = y
            self.pos = (self.pos + L) % self.D
            out[i:i + L] = y
            i += L
        return out


def ir_test(n_combs, sr=SR, rt60=6.0, dur=6.0, frac=False):
    base = (0.0297, 0.0371, 0.0411, 0.0437, 0.0533, 0.0617, 0.0701, 0.0797,
            0.0887, 0.0971, 0.1061, 0.1153, 0.1249, 0.1347, 0.1447, 0.1549)
    dl = base[:n_combs]
    combs = [Comb(d, rt60, sr) for d in dl]
    aps = [Allpass(d, sr, 0.5) for d in (0.0050, 0.0017, 0.0031, 0.0009)]
    n = int(dur * sr)
    imp = np.zeros(n)
    imp[0] = 1.0
    acc = np.zeros(n)
    for c in combs:
        acc += c.process(imp)
    acc /= len(combs)
    for a in aps:
        acc = a.process(acc)
    return acc


def ripple(ir, sr, t_from=0.5, t_to=2.0):
    """irregolarita' spettrale: quanto la risposta e' 'pettinata'."""
    a, b = int(t_from * sr), int(t_to * sr)
    seg = ir[a:b] * np.hanning(b - a)
    S = np.abs(np.fft.rfft(seg))
    f = np.fft.rfftfreq(b - a, 1.0 / sr)
    m = (f > 200) & (f < 6000)
    L = 20 * np.log10(S[m] + 1e-12)
    # togli l'andamento medio e misura quanto resta (comb ripple)
    k = 25
    sm = np.convolve(L, np.ones(k) / k, mode="same")
    return float(np.std(L[k:-k] - sm[k:-k]))


for nc in (4, 8, 12, 16):
    ir = ir_test(nc)
    print(f"  {nc:2d} comb  ->  ripple spettrale {ripple(ir, SR):5.2f} dB")

print()
print("=" * 74)
print("C) QUANTIZZAZIONE 16 bit: dither si / no")
print("=" * 74)
rng = np.random.default_rng(3)
t = np.arange(int(3 * SR)) / SR
sig = 0.03 * np.sin(2 * np.pi * 220 * t)          # segnale a -30 dBFS
q = np.round(sig * 32767.0) / 32767.0
err = q - sig
print(f"  senza dither: errore RMS = {20*np.log10(np.sqrt(np.mean(err**2))):6.1f} dBFS "
      f"(segnale {20*np.log10(np.sqrt(np.mean(sig**2))):.1f} dBFS)")
dith = (rng.random(len(sig)) - rng.random(len(sig))) / 32767.0
qd = np.round((sig + dith) * 32767.0) / 32767.0
errd = qd - sig
print(f"  con dither  : errore RMS = {20*np.log10(np.sqrt(np.mean(errd**2))):6.1f} dBFS "
      f"(rumore non correlato, ma nessuna distorsione)")

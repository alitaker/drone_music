#!/usr/bin/env python3
"""Riverbero nuovo: comb con ritardo FRAZIONARIO e smorzamento in frequenza.

Il problema del riverbero precedente: ritardi interi (colorazione) e nessuno
smorzamento (la coda resta brillante e metallica fino alla fine). Un riverbero
naturale ha code che si scuriscono: gli acuti decadono prima dei bassi.
"""
import numpy as np
from scipy.signal import lfilter


class DampedComb:
    """Comb con ritardo frazionario (interpolazione a 2 punti) e lowpass nel loop."""

    def __init__(self, d, rt60, sr, damp=0.35):
        D = d * sr
        self.Di = int(np.floor(D))
        self.fr = D - self.Di
        self.buf = np.zeros(self.Di + 2)
        self.pos = 0
        self.damp = damp
        # guadagno perche' il decadimento a -60 dB avvenga in rt60
        self.g = 10.0 ** (-3.0 * d / rt60)
        self.z = 0.0

    def process(self, x):
        n = len(x)
        out = np.empty(n)
        i = 0
        while i < n:
            k = min(self.Di + 1, n - i)
            idx = (self.pos + np.arange(k)) % (self.Di + 2)
            idx2 = (idx - 1) % (self.Di + 2)
            dly = self.buf[idx] * (1.0 - self.fr) + self.buf[idx2] * self.fr
            y = x[i:i + k] + self.g * dly
            # smorzamento: una polo sugli acuti
            z, self.z = lfilter([1.0 - self.damp], [1.0, -self.damp], y, zi=[self.z * 0.0])
            # nota: zi va gestito come stato continuo
            self.z = float(z[-1])
            self.buf[idx] = z
            self.pos = (self.pos + k) % (self.Di + 2)
            out[i:i + k] = y
            i += k
        return out


class DampedComb2:
    """Versione corretta: stato del filtro passato correttamente tra i blocchi."""

    def __init__(self, d, rt60, sr, damp=0.35):
        D = d * sr
        self.Di = int(np.floor(D))
        self.fr = D - self.Di
        self.N = self.Di + 2
        self.buf = np.zeros(self.N)
        self.pos = 0
        self.damp = damp
        self.g = 10.0 ** (-3.0 * d / rt60)
        self.zi = np.zeros(1)

    def process(self, x):
        n = len(x)
        out = np.empty(n)
        i = 0
        while i < n:
            k = min(self.Di + 1, n - i)
            idx = (self.pos + np.arange(k)) % self.N
            idx2 = (idx - 1) % self.N
            dly = self.buf[idx] * (1.0 - self.fr) + self.buf[idx2] * self.fr
            y = x[i:i + k] + self.g * dly
            z, self.zi = lfilter([1.0 - self.damp], [1.0, -self.damp], y, zi=self.zi)
            self.buf[idx] = z
            self.pos = (self.pos + k) % self.N
            out[i:i + k] = y
            i += k
        return out


class Allpass:
    def __init__(self, d, sr, g=0.5):
        D = d * sr
        self.Di = int(np.floor(D))
        self.fr = D - self.Di
        self.N = self.Di + 2
        self.buf = np.zeros(self.N)
        self.pos = 0
        self.g = g

    def process(self, x):
        n = len(x)
        out = np.empty(n)
        i = 0
        while i < n:
            k = min(self.Di + 1, n - i)
            idx = (self.pos + np.arange(k)) % self.N
            idx2 = (idx - 1) % self.N
            dly = self.buf[idx] * (1.0 - self.fr) + self.buf[idx2] * self.fr
            y = -self.g * x[i:i + k] + dly
            self.buf[idx] = x[i:i + k] + self.g * y
            self.pos = (self.pos + k) % self.N
            out[i:i + k] = y
            i += k
        return out


def make_delays(n, sr):
    """ritardi sparsi e non armonicamente legati (evita il 'pettine')."""
    rng = np.random.default_rng(7)
    base = np.linspace(0.029, 0.093, n)
    jitter = rng.uniform(-0.0018, 0.0018, n)
    return base + jitter


def ir_test(n_combs, damp, sr=44100, rt60=6.0, dur=6.0):
    dl = make_delays(n_combs, sr)
    combs = [DampedComb2(d, rt60, sr, damp) for d in dl]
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
    a, b = int(t_from * sr), int(t_to * sr)
    seg = ir[a:b] * np.hanning(b - a)
    S = np.abs(np.fft.rfft(seg))
    f = np.fft.rfftfreq(b - a, 1.0 / sr)
    m = (f > 200) & (f < 6000)
    L = 20 * np.log10(S[m] + 1e-12)
    k = 25
    sm = np.convolve(L, np.ones(k) / k, mode="same")
    return float(np.std(L[k:-k] - sm[k:-k]))


def hf_decay(ir, sr, rt60=6.0):
    """quanto si scurisce la coda: differenza di energia 1-2k vs 5-8k nel tempo."""
    def band(t0, t1, lo, hi):
        a, b = int(t0 * sr), int(t1 * sr)
        S = np.abs(np.fft.rfft(ir[a:b])) ** 2
        f = np.fft.rfftfreq(b - a, 1.0 / sr)
        m = (f >= lo) & (f < hi)
        return 10 * np.log10(S[m].sum() + 1e-20)
    early = band(0.3, 1.0, 5000, 8000) - band(0.3, 1.0, 1000, 2000)
    late = band(3.0, 4.0, 5000, 8000) - band(3.0, 4.0, 1000, 2000)
    return early, late


print(f"{'comb':>5} {'damp':>6} {'ripple':>9} {'acuti precoci':>15} {'acuti tardi':>13}")
for nc in (8, 16, 24, 32):
    for dp in (0.0, 0.35, 0.6):
        ir = ir_test(nc, dp)
        e, l = hf_decay(ir, 44100)
        print(f"{nc:5d} {dp:6.2f} {ripple(ir, 44100):8.2f} dB {e:14.1f} dB {l:12.1f} dB")

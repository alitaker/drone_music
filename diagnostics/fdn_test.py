#!/usr/bin/env python3
"""FDN (Feedback Delay Network) 8 linee, matrice di Hadamard, smorzamento per linea.

E' la topologia dei riverberi di qualita': la matrice ortogonale distribuisce
l'energia su tutte le linee a ogni passaggio, quindi la densita' cresce
esponenzialmente e non si formano i 'pettini' del riverbero a comb paralleli.
"""
import numpy as np
from scipy.signal import lfilter


def hadamard(n):
    H = np.array([[1.0]])
    while H.shape[0] < n:
        H = np.block([[H, H], [H, -H]])
    return H / np.sqrt(n)


class FDN:
    def __init__(self, sr, rt60=28.0, damp=0.30, n_lines=8, spread=0.0):
        self.sr = sr
        self.N = n_lines
        # ritardi primi tra loro, 30-95 ms: nessuna periodicita' comune
        base = np.array([0.0301, 0.0367, 0.0431, 0.0499,
                         0.0571, 0.0649, 0.0733, 0.0821])[:n_lines]
        base = base * (1.0 + spread)
        self.delays = base
        self.D = [int(np.floor(d * sr)) for d in base]
        self.fr = [d * sr - np.floor(d * sr) for d in base]
        self.buf = [np.zeros(Di + 2) for Di in self.D]
        self.pos = 0
        self.A = hadamard(n_lines)
        self.g = np.array([10.0 ** (-3.0 * d / rt60) for d in base])
        self.damp = damp
        self.zi = [np.zeros(1) for _ in range(n_lines)]
        # il blocco non puo' superare la linea di ritardo piu' corta, altrimenti
        # l'indice circolare si avvolge e si scrive due volte nello stesso punto
        self.L = min(self.D) + 2

    def process(self, x):
        """x: (2, k) -> (2, k)"""
        n = x.shape[1]
        out = np.zeros((2, n))
        i = 0
        while i < n:
            k = min(self.L, n - i)
            # leggi i ritardi
            D = np.empty((self.N, k))
            for j in range(self.N):
                N = self.D[j] + 2
                idx = (self.pos + np.arange(k)) % N
                idx2 = (idx - 1) % N
                D[j] = self.buf[j][idx] * (1 - self.fr[j]) + self.buf[j][idx2] * self.fr[j]
            # mescola e applica i guadagni
            mixed = self.A @ (D * self.g[:, None])
            # iniezione dell'ingresso (mono + un po' di differenza)
            inp = 0.5 * (x[0, i:i + k] + x[1, i:i + k])
            dif = 0.5 * (x[0, i:i + k] - x[1, i:i + k])
            mixed += inp[None, :]
            mixed += dif[None, :] * np.array([1, -1, 1, -1, 1, -1, 1, -1])[:self.N, None]
            # smorzamento per linea
            y = np.empty_like(mixed)
            for j in range(self.N):
                y[j], self.zi[j] = lfilter([1 - self.damp], [1, -self.damp],
                                           mixed[j], zi=self.zi[j])
            # scrivi nei buffer
            for j in range(self.N):
                N = self.D[j] + 2
                idx = (self.pos + np.arange(k)) % N
                self.buf[j][idx] = y[j]
            # uscita: segni alterni per decorrelare L/R
            sgn = np.array([1, -1, -1, 1, 1, -1, 1, -1])[:self.N]
            out[0, i:i + k] = (sgn[None, :] * y.T).sum(axis=1)
            out[1, i:i + k] = ((sgn * np.array([1, 1, -1, -1, 1, 1, -1, -1])[:self.N])[None, :]
                               * y.T).sum(axis=1)
            self.pos = (self.pos + k) % self.L
            i += k
        return out / self.N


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


def decay_curve(ir, sr):
    """energia per 0.5 s: deve essere una retta in dB (decadimento esponenziale)."""
    step = int(0.5 * sr)
    e = []
    for a in range(0, len(ir) - step, step):
        e.append(10 * np.log10(np.sum(ir[a:a + step] ** 2) + 1e-20))
    return np.array(e)


def hf_decay(ir, sr):
    def band(t0, t1, lo, hi):
        a, b = int(t0 * sr), int(t1 * sr)
        S = np.abs(np.fft.rfft(ir[a:b])) ** 2
        f = np.fft.rfftfreq(b - a, 1.0 / sr)
        m = (f >= lo) & (f < hi)
        return 10 * np.log10(S[m].sum() + 1e-20)
    return (band(0.3, 1.0, 5000, 8000) - band(0.3, 1.0, 1000, 2000),
            band(3.0, 4.0, 5000, 8000) - band(3.0, 4.0, 1000, 2000))


SR = 44100


class Diffuser:
    """catena di allpass: sminuzza l'ingresso cosi' l'eco diventa densa subito."""

    def __init__(self, sr, delays, g=0.62):
        self.aps = [[Allpass(d, sr, g) for d in delays] for _ in range(2)]

    def process(self, x):
        out = np.empty_like(x)
        for ch in range(x.shape[0]):
            y = x[ch]
            for a in self.aps[ch]:
                y = a.process(y)
            out[ch] = y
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


DIFF = (0.0043, 0.0113, 0.0071, 0.0157, 0.0029, 0.0191, 0.0233, 0.0271)

for rt in (6.0, 28.0):
    for dp in (0.0, 0.25, 0.40):
        for nl in (8, 16):
            fdn = FDN(SR, rt60=rt, damp=dp, n_lines=nl)
            dif = Diffuser(SR, DIFF)
            n = int(6.0 * SR)
            imp = np.zeros((2, n))
            imp[:, 0] = 1.0
            out = fdn.process(dif.process(imp))
            ir = out[0]
            e = decay_curve(ir, SR)
            t = np.arange(len(e)) * 0.5
            good = e > e.max() - 45
            if good.sum() > 3:
                p = np.polyfit(t[good], e[good], 1)
                pred = np.polyval(p, t[good])
                ss = 1 - np.sum((e[good] - pred) ** 2) / np.sum((e[good] - e[good].mean()) ** 2)
            else:
                ss = float("nan")
            h1, h2 = hf_decay(ir, SR)
            print(f"RT60={rt:5.1f} damp={dp:4.2f} linee={nl:2d}  "
                  f"ripple={ripple(ir, SR):5.2f} dB  R2={ss:5.3f}  "
                  f"acuti precoci={h1:6.1f} tardi={h2:6.1f} dB")

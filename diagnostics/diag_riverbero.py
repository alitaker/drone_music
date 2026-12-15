#!/usr/bin/env python3
"""Diagnostica del riverbero e dell'echo: cerco la firma "metallica".

Un riverbero metallico ha due sintomi misurabili:
  1. la coda resta BRILLANTE fino alla fine (gli acuti non decadono prima dei bassi)
  2. la coda contiene RISONANZE STRETTE (pettine) invece di un fondo liscio

Misuro:
  - T30 per banda d'ottava (un riverbero naturale: acuti molto piu' corti)
  - ripple del pettine in dB (deviazione della risposta in frequenza dalla media)
  - "tonalita'" della coda in banda 2-8 kHz (flatness: basso = ronzio metallico)
"""
import numpy as np
from scipy.signal import lfilter, butter, sosfilt

SR = 44100


# ---------------------------------------------------------------- classi
class DampedComb:
    def __init__(self, d, rt60, damp=0.35):
        D = d * SR
        self.Di = max(1, int(np.floor(D)))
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


class FracAllpass:
    def __init__(self, d, g=0.62):
        D = d * SR
        self.Di = max(1, int(np.floor(D)))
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


class Reverb:
    def __init__(self, rt60=28.0, spread=0.0040, n_comb=24, damp=0.22, ap_g=0.62):
        self.N_COMB = n_comb
        self.DAMP = damp
        self.AP_G = ap_g
        rng = np.random.default_rng(7)
        base = np.linspace(0.029, 0.093, self.N_COMB)
        jit = rng.uniform(-0.0018, 0.0018, self.N_COMB)
        self.cL = [DampedComb(d, rt60, self.DAMP) for d in base + jit]
        self.cR = [DampedComb(d, rt60, self.DAMP) for d in base * (1.0 + spread) + jit * 1.37]
        dif = (0.0043, 0.0113, 0.0071, 0.0157, 0.0029, 0.0191, 0.0233, 0.0271)
        self.dL = [FracAllpass(d, self.AP_G) for d in dif]
        self.dR = [FracAllpass(d * 1.19, self.AP_G) for d in dif]
        self.preL, self.preR = int(0.055 * SR), int(0.071 * SR)
        self.bL, self.bR = np.zeros(self.preL), np.zeros(self.preR)

    def _tail(self, x, combs, aps):
        for a in aps:
            x = a.process(x)
        acc = np.zeros_like(x)
        for c in combs:
            acc += c.process(x)
        return acc / len(combs)

    @staticmethod
    def _pre(x, buf, d):
        n = len(x)
        p = np.concatenate([buf, x])
        return p[:n], p[n:n + d]

    def process(self, L, R):
        xl, self.bL = self._pre(L, self.bL, self.preL)
        xr, self.bR = self._pre(R, self.bR, self.preR)
        return (self._tail(0.7 * xl + 0.3 * xr, self.cL, self.dL),
                self._tail(0.7 * xr + 0.3 * xl, self.cR, self.dR))


class PingPongBuggy:
    """Versione ATTUALE del generatore: lo 'smorzamento' e' un blend a blocchi."""

    def __init__(self, delay_s=2.875, fb=0.42, damp=0.45):
        self.D = int(round(delay_s * SR))
        self.fb = fb
        self.damp = damp
        self.bL = np.zeros(self.D)
        self.bR = np.zeros(self.D)
        self.pos = 0
        self.lpL = 0.0
        self.lpR = 0.0

    def process(self, L, R):
        n = len(L)
        outL = np.empty(n)
        outR = np.empty(n)
        i = 0
        while i < n:
            k = min(self.D, n - i)
            idx = (self.pos + np.arange(k)) % self.D
            dL = self.bL[idx]
            dR = self.bR[idx]
            outL[i:i + k] = dL
            outR[i:i + k] = dR
            self.lpL = self.damp * self.lpL + (1 - self.damp) * dL
            self.lpR = self.damp * self.lpR + (1 - self.damp) * dR
            self.bL[idx] = R[i:i + k] + self.fb * self.lpL
            self.bR[idx] = L[i:i + k] + self.fb * self.lpR
            self.pos = (self.pos + k) % self.D
            i += k
        return outL, outR


class PingPong:
    """Versione CORRETTA: vero passa-basso a una polo nel loop."""

    def __init__(self, delay_s=2.875, fb=0.42, damp=0.45):
        self.D = int(round(delay_s * SR))
        self.fb = fb
        self.damp = damp
        self.bL = np.zeros(self.D)
        self.bR = np.zeros(self.D)
        self.pos = 0
        self.ziL = np.zeros(1)
        self.ziR = np.zeros(1)

    def process(self, L, R):
        n = len(L)
        outL = np.empty(n)
        outR = np.empty(n)
        i = 0
        while i < n:
            k = min(self.D, n - i)
            idx = (self.pos + np.arange(k)) % self.D
            dL = self.bL[idx]
            dR = self.bR[idx]
            outL[i:i + k] = dL
            outR[i:i + k] = dR
            lpL, self.ziL = lfilter([1 - self.damp], [1, -self.damp], dL, zi=self.ziL)
            lpR, self.ziR = lfilter([1 - self.damp], [1, -self.damp], dR, zi=self.ziR)
            self.bL[idx] = R[i:i + k] + self.fb * lpL
            self.bR[idx] = L[i:i + k] + self.fb * lpR
            self.pos = (self.pos + k) % self.D
            i += k
        return outL, outR


# ---------------------------------------------------------------- metriche
def t30_band(ir, fc):
    """Tempo di decadimento -5..-35 dB nella banda d'ottava centrata su fc."""
    sos = butter(4, [fc / np.sqrt(2) / (SR / 2), min(fc * np.sqrt(2), SR / 2 - 100) / (SR / 2)],
                 btype="band", output="sos")
    y = sosfilt(sos, ir)
    env = np.sqrt(np.convolve(y ** 2, np.ones(512) / 512, mode="same"))
    db = 20 * np.log10(env + 1e-12)
    db -= db.max()
    ipk = int(np.argmax(db))
    seg = db[ipk:]
    hit5 = np.where(seg <= -5)[0]
    hit35 = np.where(seg <= -35)[0]
    if len(hit5) == 0 or len(hit35) == 0:
        return np.nan
    i0, i1 = int(hit5[0]), int(hit35[0])
    if i1 <= i0:
        return np.nan
    return (i1 - i0) / SR * 2.0  # T30 -> T60


def ripple_db(ir, t_from=0.5, t_to=6.0):
    """Deviazione della risposta in frequenza della coda dalla sua media mobile."""
    seg = ir[int(t_from * SR):int(t_to * SR)]
    if len(seg) < 4096:
        return np.nan
    w = np.hanning(len(seg))
    S = np.abs(np.fft.rfft(seg * w))
    f = np.fft.rfftfreq(len(seg), 1 / SR)
    m = (f > 200) & (f < 8000)
    Sd = 20 * np.log10(S[m] + 1e-12)
    # media mobile larga ~ 1/12 d'ottava per togliere l'inviluppo generale
    k = 257
    ker = np.ones(k) / k
    sm = np.convolve(Sd, ker, mode="same")
    dev = Sd - sm
    # ignora i bordi della convoluzione
    dev = dev[k:-k]
    return float(np.std(dev))


def tonalita(ir, t_from=0.5, t_to=6.0, f1=2000, f2=8000):
    """Flatness spettrale 2-8 kHz della coda: basso = ronzio metallico."""
    seg = ir[int(t_from * SR):int(t_to * SR)]
    if len(seg) < 4096:
        return np.nan
    S = np.abs(np.fft.rfft(seg * np.hanning(len(seg)))) ** 2
    f = np.fft.rfftfreq(len(seg), 1 / SR)
    m = (f > f1) & (f < f2)
    P = S[m] + 1e-20
    return float(np.exp(np.mean(np.log(P))) / np.mean(P))


def hf_ratio(ir):
    """Quanta energia resta sopra 4 kHz nella coda (0.5-6 s) rispetto al totale."""
    seg = ir[int(0.5 * SR):int(6.0 * SR)]
    S = np.abs(np.fft.rfft(seg)) ** 2
    f = np.fft.rfftfreq(len(seg), 1 / SR)
    tot = S[(f > 50)].sum()
    hi = S[(f > 4000)].sum()
    return float(10 * np.log10(hi / (tot + 1e-20) + 1e-20))


def misura(nome, ir):
    bands = [125, 250, 500, 1000, 2000, 4000, 8000]
    t = [t30_band(ir, fc) for fc in bands]
    print(f"\n=== {nome} ===")
    print("  T60 per banda (s): " + "  ".join(
        f"{fc}Hz:{('%.1f' % v) if np.isfinite(v) else '--'}" for fc, v in zip(bands, t)))
    print(f"  ripple pettine 200-8000 Hz : {ripple_db(ir):.2f} dB")
    print(f"  tonalita' coda 2-8 kHz     : {tonalita(ir):.5f}  (basso = metallico)")
    print(f"  energia >4 kHz nella coda  : {hf_ratio(ir):.1f} dB")
    return t


def main():
    N = int(24 * SR)
    imp = np.zeros(N)
    imp[0] = 1.0
    z = np.zeros(N)

    print("=" * 70)
    print("RIVERBERO — varianti di smorzamento (damp)")
    print("=" * 70)
    for damp in (0.22, 0.45, 0.60, 0.75):
        r = Reverb(rt60=28.0, spread=0.0055, n_comb=24, damp=damp, ap_g=0.62)
        l, rr = r.process(imp, z)
        misura(f"damp={damp}", l)

    print("\n" + "=" * 70)
    print("RIVERBERO — varianti allpass di diffusione (ap_g)")
    print("=" * 70)
    for g in (0.62, 0.45, 0.30):
        r = Reverb(rt60=28.0, spread=0.0055, n_comb=24, damp=0.60, ap_g=g)
        l, rr = r.process(imp, z)
        misura(f"damp=0.60 ap_g={g}", l)

    print("\n" + "=" * 70)
    print("RIVERBERO — quantita' di comb (densita' dei modi)")
    print("=" * 70)
    for nc in (24, 40, 56):
        r = Reverb(rt60=28.0, spread=0.0055, n_comb=nc, damp=0.45, ap_g=0.62)
        l, rr = r.process(imp, z)
        misura(f"n_comb={nc} damp=0.45", l)

    print("\n" + "=" * 70)
    print("ECHO PING-PONG")
    print("=" * 70)
    CH = int(2.0 * SR)  # il generatore lavora a blocchi da 2.0 s

    def run_echo(proc, total=N):
        oL = np.zeros(total)
        oR = np.zeros(total)
        for s in range(0, total, CH):
            e = min(s + CH, total)
            a, b = proc.process(imp[s:e], z[s:e])
            oL[s:e] = a
            oR[s:e] = b
        return 0.5 * (oL + oR)  # il ping-pong scambia i canali: sommo

    l = run_echo(PingPongBuggy(delay_s=5.75 / 2.0, fb=0.44, damp=0.42))
    misura("ATTUALE (blend a blocchi, fb=0.44 damp=0.42)", l)
    for fb, damp in ((0.44, 0.42), (0.44, 0.75), (0.30, 0.75), (0.22, 0.80)):
        l = run_echo(PingPong(delay_s=5.75 / 2.0, fb=fb, damp=damp))
        misura(f"CORRETTO fb={fb} damp={damp}", l)


if __name__ == "__main__":
    main()

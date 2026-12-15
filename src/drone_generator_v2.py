#!/usr/bin/env python3
"""
Ambient / Drone / Meditation - 20 minuti  (versione 2, arricchita)

Quattro assi:
  1. ARMONIA   -> 15 istanze sinusoidali su un accordo modale in La
                  (La, Mi, Do, Sol) su 4 ottave.
  2. MOVIMENTO -> 6 coppie di toni vicini (battimenti da 0.2 a 0.6 Hz).
  3. SPAZIO    -> riverbero Schroeder a 8 comb + 4 allpass, RT60 14 s,
                  pre-delay, decorrelazione L/R.
  4. VARIABILITA' -> automazioni di volume, pan, "apertura" spettrale
                  (filtro che respira), wet e micro-deriva di intonazione.

Solo sinusoidi pure: nessun armonico, nessun rumore, nessun ritmo.
Uscita: WAV 44.1 kHz, stereo, 16 bit, 1200.0 s.
"""

import numpy as np
import wave

SR = 44100
DUR = 1200.0
CHUNK = 2.0
N_TOTAL = int(round(SR * DUR))
MASTER = 0.62


def smooth_env(t, points):
    """Interpolazione smoothstep tra punti di controllo (t, valore)."""
    times = np.array([p[0] for p in points], dtype=np.float64)
    vals = np.array([p[1] for p in points], dtype=np.float64)
    idx = np.clip(np.searchsorted(times, t, side='right') - 1, 0, len(times) - 2)
    t0, t1 = times[idx], times[idx + 1]
    v0, v1 = vals[idx], vals[idx + 1]
    u = np.clip((t - t0) / np.maximum(t1 - t0, 1e-9), 0.0, 1.0)
    s = u * u * (3.0 - 2.0 * u)
    return v0 + (v1 - v0) * s


class Partial:
    """Sinusoide con inviluppo, pan, deriva di intonazione, respiro, tilt."""

    def __init__(self, name, freq, gain, env, pan_amp=0.0, pan_period=600.0,
                 pan_phase=0.0, drift=0.0, drift_period=300.0, drift_phase=0.0,
                 breath=0.0, breath_period=140.0, breath_phase=0.0,
                 tilt=False, pan_center=0.0):
        self.name = name
        self.freq = float(freq)
        self.gain = float(gain)
        self.env = env
        self.pan_amp = pan_amp
        self.pan_period = pan_period
        self.pan_phase = pan_phase
        self.drift = drift
        self.drift_period = drift_period
        self.drift_phase = drift_phase
        self.breath = breath
        self.breath_period = breath_period
        self.breath_phase = breath_phase
        self.tilt = tilt
        self.pan_center = pan_center
        self.phase = 0.0

    def render(self, t, tilt_curve):
        if self.drift > 0.0:
            inst = self.freq * (1.0 + self.drift *
                                np.sin(2 * np.pi * t / self.drift_period + self.drift_phase))
        else:
            inst = np.full_like(t, self.freq)
        inc = 2.0 * np.pi * inst / SR
        ph = self.phase + np.cumsum(inc)
        self.phase = float(ph[-1])

        amp = smooth_env(t, self.env) * self.gain
        if self.breath > 0.0:
            amp = amp * (1.0 + self.breath *
                         np.sin(2 * np.pi * t / self.breath_period + self.breath_phase))
        if self.tilt:
            amp = amp * smooth_env(t, tilt_curve)

        sig = np.sin(ph) * amp

        if self.pan_amp > 0.0:
            p = self.pan_center + self.pan_amp * np.sin(
                2 * np.pi * t / self.pan_period + self.pan_phase)
        else:
            p = np.full_like(t, self.pan_center)
        p = np.clip(p, -1.0, 1.0)
        theta = (p + 1.0) * (np.pi / 4.0)
        return sig * np.cos(theta), sig * np.sin(theta)


# ----------------------------------------------------------------------
# riverbero lungo: 8 comb + 4 allpass per canale, RT60 14 s
# ----------------------------------------------------------------------
class Comb:
    def __init__(self, delay_s, rt60, damp=0.35):
        self.D = max(1, int(round(delay_s * SR)))
        self.g = 10.0 ** (-3.0 * delay_s / rt60)
        self.damp = damp
        self.buf = np.zeros(self.D)
        self.lp = 0.0
        self.pos = 0

    def process(self, x):
        out = np.empty_like(x)
        n = len(x)
        i = 0
        while i < n:
            L = min(self.D, n - i)
            idx = (self.pos + np.arange(L)) % self.D
            delayed = self.buf[idx]
            y = x[i:i + L] + self.g * delayed
            self.buf[idx] = y
            self.pos = (self.pos + L) % self.D
            out[i:i + L] = y
            i += L
        return out


class Allpass:
    def __init__(self, delay_s, g=0.5):
        self.D = max(1, int(round(delay_s * SR)))
        self.g = g
        self.xbuf = np.zeros(self.D)
        self.ybuf = np.zeros(self.D)
        self.pos = 0

    def process(self, x):
        out = np.empty_like(x)
        n = len(x)
        i = 0
        while i < n:
            L = min(self.D, n - i)
            idx = (self.pos + np.arange(L)) % self.D
            xd = self.xbuf[idx]
            yd = self.ybuf[idx]
            y = -self.g * x[i:i + L] + xd + self.g * yd
            self.xbuf[idx] = x[i:i + L]
            self.ybuf[idx] = y
            self.pos = (self.pos + L) % self.D
            out[i:i + L] = y
            i += L
        return out


class Reverb:
    """Stereo: delay set diverso per L e R -> immagine ampia e stabile."""

    def __init__(self, rt60=14.0, spread=0.0055):
        dl = (0.0297, 0.0371, 0.0411, 0.0437, 0.0533, 0.0617, 0.0701, 0.0797)
        dr = tuple(d + spread * (1 + 0.4 * k) for k, d in enumerate(dl))
        self.combsL = [Comb(d, rt60) for d in dl]
        self.combsR = [Comb(d, rt60) for d in dr]
        ap = (0.0050, 0.0017, 0.0031, 0.0009)
        self.apsL = [Allpass(d, 0.5) for d in ap]
        self.apsR = [Allpass(d * 1.37, 0.5) for d in ap]
        self.preL = int(0.045 * SR)         # pre-delay 45 ms
        self.preR = int(0.058 * SR)         # pre-delay diverso a destra
        self.bufL = np.zeros(self.preL)
        self.bufR = np.zeros(self.preR)

    def _tail(self, x, combs, aps):
        acc = np.zeros_like(x)
        for c in combs:
            acc += c.process(x)
        acc *= 1.0 / len(combs)
        for a in aps:
            acc = a.process(acc)
        return acc

    @staticmethod
    def _pre(x, buf, d):
        n = len(x)
        padded = np.concatenate([buf, x])
        return padded[:n], padded[n:n + d]

    def process(self, L, R):
        xl, self.bufL = self._pre(L, self.bufL, self.preL)
        xr, self.bufR = self._pre(R, self.bufR, self.preR)
        # cross-feed leggero: mantiene il centro, allarga la coda
        inl = 0.78 * xl + 0.22 * xr
        inr = 0.78 * xr + 0.22 * xl
        return self._tail(inl, self.combsL, self.apsL), self._tail(inr, self.combsR, self.apsR)


# ----------------------------------------------------------------------
# automazione di "apertura" spettrale: il filtro che respira
# (le parziali alte si aprono e si chiudono, il sub resta fermo)
# ----------------------------------------------------------------------
TILT = [(0, 0.45), (150, 0.70), (420, 1.00), (600, 0.85),
        (780, 1.05), (960, 0.70), (1080, 0.50), (1200, 0.30)]

WET = [(0, 0.14), (180, 0.18), (420, 0.24), (600, 0.30),
       (780, 0.34), (960, 0.26), (1080, 0.20), (1200, 0.14)]

# ----------------------------------------------------------------------
# 15 sinusoidi: accordo modale in La (La-Mi-Do-Sol) su 4 ottave
# ----------------------------------------------------------------------
parts = [
    # --- fondamento -------------------------------------------------
    Partial("55 A1", 55.0, 0.40,
            [(0, 0.0), (90, 0.90), (600, 1.0), (1020, 0.95), (1200, 0.55)],
            drift=1.2e-4, drift_period=420.0, breath=0.05, breath_period=97.0),
    Partial("82.41 E2", 82.41, 0.19,
            [(0, 0.0), (110, 0.55), (240, 0.85), (900, 1.0), (1080, 0.70), (1200, 0.30)],
            drift=1.3e-4, drift_period=395.0, drift_phase=0.8,
            breath=0.07, breath_period=104.0, breath_phase=1.4),
    Partial("110 A2", 110.0, 0.26,
            [(0, 0.0), (120, 0.85), (300, 1.0), (900, 1.0), (1080, 0.80), (1200, 0.35)],
            drift=1.2e-4, drift_period=380.0, drift_phase=1.1,
            breath=0.05, breath_period=113.0, breath_phase=0.7),

    # --- colore armonico --------------------------------------------
    Partial("130.81 C3", 130.81, 0.105,
            [(0, 0.0), (240, 0.0), (420, 0.85), (720, 1.0), (960, 0.55), (1140, 0.0), (1200, 0.0)],
            pan_amp=0.40, pan_period=760.0, pan_phase=0.3,
            drift=2.0e-4, drift_period=350.0, breath=0.16, breath_period=124.0,
            tilt=True),
    Partial("164.81 E3", 164.81, 0.095,
            [(0, 0.0), (300, 0.0), (540, 1.0), (680, 0.72), (780, 0.12),
             (900, 0.95), (1020, 0.80), (1140, 0.35), (1200, 0.0)],
            pan_amp=0.50, pan_period=960.0, pan_phase=-np.pi / 2,
            drift=2.0e-4, drift_period=340.0, breath=0.20, breath_period=142.0,
            tilt=True),
    Partial("196 G3", 196.0, 0.070,
            [(0, 0.0), (480, 0.0), (660, 0.90), (840, 1.0), (1020, 0.35), (1140, 0.0), (1200, 0.0)],
            pan_amp=0.45, pan_period=620.0, pan_phase=2.1,
            drift=2.2e-4, drift_period=310.0, breath=0.18, breath_period=133.0,
            tilt=True),
    Partial("220 A3", 220.0, 0.065,
            [(0, 0.0), (300, 0.0), (540, 0.90), (900, 1.0), (1080, 0.40), (1200, 0.0)],
            pan_amp=0.45, pan_period=480.0, pan_phase=0.9,
            drift=2.0e-4, drift_period=260.0, breath=0.22, breath_period=118.0,
            breath_phase=2.4, tilt=True),
    Partial("261.63 C4", 261.63, 0.042,
            [(0, 0.0), (540, 0.0), (720, 0.80), (900, 1.0), (1020, 0.40), (1140, 0.0), (1200, 0.0)],
            pan_amp=0.55, pan_period=430.0, pan_phase=1.6,
            drift=2.5e-4, drift_period=280.0, breath=0.24, breath_period=111.0,
            tilt=True),
    Partial("329.63 E4", 329.63, 0.028,
            [(0, 0.0), (600, 0.0), (780, 0.85), (900, 1.0), (1020, 0.30), (1140, 0.0), (1200, 0.0)],
            pan_amp=0.60, pan_period=390.0, pan_phase=-0.6,
            drift=2.8e-4, drift_period=240.0, breath=0.26, breath_period=101.0,
            tilt=True),

    # --- coppie di battimento (movimento) ---------------------------
    Partial("110.3", 110.3, 0.100,          # 0.30 Hz con 110
            [(0, 0.0), (120, 0.0), (300, 0.90), (900, 1.0), (1020, 0.70), (1140, 0.0), (1200, 0.0)],
            pan_amp=0.25, pan_period=600.0, pan_phase=0.4,
            drift=1.0e-4, drift_period=310.0, breath=0.06, breath_period=131.0),
    Partial("82.6", 82.6, 0.055,            # 0.19 Hz con 82.41
            [(0, 0.0), (300, 0.0), (480, 0.85), (840, 1.0), (1020, 0.45), (1140, 0.0), (1200, 0.0)],
            pan_amp=0.30, pan_period=700.0, pan_phase=1.9,
            drift=1.2e-4, drift_period=360.0, breath=0.10, breath_period=127.0),
    Partial("131.1", 131.1, 0.045,          # 0.29 Hz con 130.81
            [(0, 0.0), (420, 0.0), (600, 0.85), (840, 1.0), (1020, 0.40), (1140, 0.0), (1200, 0.0)],
            pan_amp=0.35, pan_period=560.0, pan_phase=-1.2,
            drift=1.5e-4, drift_period=330.0, breath=0.14, breath_period=119.0,
            tilt=True),
    Partial("165.1", 165.1, 0.045,          # 0.29 Hz con 164.81
            [(0, 0.0), (300, 0.0), (540, 0.85), (700, 1.0), (800, 0.0), (1200, 0.0)],
            pan_amp=0.50, pan_period=880.0, pan_phase=1.0,
            drift=1.8e-4, drift_period=300.0, breath=0.18, breath_period=137.0,
            tilt=True),
    Partial("220.5", 220.5, 0.040,          # 0.50 Hz con 220
            [(0, 0.0), (600, 0.0), (780, 0.90), (960, 1.0), (1080, 0.0), (1200, 0.0)],
            pan_amp=0.40, pan_period=900.0, pan_phase=np.pi / 2,
            drift=1.5e-4, drift_period=330.0, breath=0.20, breath_period=137.0,
            breath_phase=0.2, tilt=True),
    Partial("261.9", 261.9, 0.026,          # 0.27 Hz con 261.63
            [(0, 0.0), (660, 0.0), (840, 0.85), (960, 1.0), (1080, 0.0), (1200, 0.0)],
            pan_amp=0.55, pan_period=520.0, pan_phase=0.5,
            drift=2.2e-4, drift_period=270.0, breath=0.22, breath_period=107.0,
            tilt=True),
]

# ----------------------------------------------------------------------
# rendering in streaming
# ----------------------------------------------------------------------
out_path = "ambient_drone_20min_v2.wav"
wav = wave.open(out_path, "wb")
wav.setnchannels(2)
wav.setsampwidth(2)
wav.setframerate(SR)

rev = Reverb(rt60=14.0)
peak = 0.0
n_chunk = int(round(CHUNK * SR))
pos = 0
chunk_i = 0
n_chunks = int(np.ceil(N_TOTAL / n_chunk))

while pos < N_TOTAL:
    n = min(n_chunk, N_TOTAL - pos)
    t = (pos + np.arange(n)) / SR

    L = np.zeros(n)
    R = np.zeros(n)
    for p in parts:
        l, r = p.render(t, TILT)
        L += l
        R += r

    # respiro globale + leggerissimo tremolo a 71 s (mai udibile come ritmo)
    g = (1.0 + 0.03 * np.sin(2 * np.pi * t / 113.0)) * (1.0 + 0.012 * np.sin(2 * np.pi * t / 71.0))
    L *= g
    R *= g * (1.0 + 0.008 * np.sin(2 * np.pi * t / 89.0 + 1.0))

    wet = smooth_env(t, WET)
    wl, wr = rev.process(L, R)
    L = L + wet * wl
    R = R + wet * wr

    fade = np.ones(n)
    fi = t < 4.0
    fade[fi] = 0.5 - 0.5 * np.cos(np.pi * t[fi] / 4.0)
    fo = t > (DUR - 8.0)
    fade[fo] = 0.5 + 0.5 * np.cos(np.pi * (t[fo] - (DUR - 8.0)) / 8.0)
    L *= fade * MASTER
    R *= fade * MASTER

    peak = max(peak, float(np.max(np.abs(L))), float(np.max(np.abs(R))))

    stereo = np.empty(2 * n, dtype=np.int16)
    stereo[0::2] = np.clip(np.round(L * 32767.0), -32768, 32767).astype(np.int16)
    stereo[1::2] = np.clip(np.round(R * 32767.0), -32768, 32767).astype(np.int16)
    wav.writeframes(stereo.tobytes())

    pos += n
    chunk_i += 1
    if chunk_i % 60 == 0 or chunk_i == n_chunks:
        print(f"  {pos / SR:7.1f}s / {DUR:.0f}s  peak={peak:.3f}", flush=True)

wav.close()
print(f"OK -> {out_path}  durata={N_TOTAL / SR:.3f}s  peak={peak:.4f}")

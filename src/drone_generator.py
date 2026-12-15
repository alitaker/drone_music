#!/usr/bin/env python3
"""
Ambient / Drone / Meditation - 20 minuti
Sintesi additiva di SOLE sinusoidi pure (nessun armonico, nessun rumore,
nessun ritmo). Automazioni lente di ampiezza, pan, riverbero e micro-detune.

Uscita: WAV 44.1 kHz, stereo, 16 bit, 1200.0 s esatti.
"""

import numpy as np
import wave

SR = 44100
DUR = 1200.0                     # 20 minuti
CHUNK = 2.0                      # secondi per blocco di rendering
N_TOTAL = int(round(SR * DUR))
MASTER = 0.68                    # headroom di sicurezza (no clipping)


# ----------------------------------------------------------------------
# utilità
# ----------------------------------------------------------------------
def smooth_env(t, points):
    """Interpolazione smoothstep tra punti di controllo (t, valore)."""
    times = np.array([p[0] for p in points], dtype=np.float64)
    vals = np.array([p[1] for p in points], dtype=np.float64)
    idx = np.clip(np.searchsorted(times, t, side='right') - 1, 0, len(times) - 2)
    t0, t1 = times[idx], times[idx + 1]
    v0, v1 = vals[idx], vals[idx + 1]
    u = np.clip((t - t0) / np.maximum(t1 - t0, 1e-9), 0.0, 1.0)
    s = u * u * (3.0 - 2.0 * u)          # smoothstep: nessuno spigolo
    return v0 + (v1 - v0) * s


class Partial:
    """Una sinusoide con inviluppo, pan, micro-deriva di intonazione."""

    def __init__(self, name, freq, gain, env, pan_amp=0.0, pan_period=600.0,
                 pan_phase=0.0, drift=0.0, drift_period=300.0, drift_phase=0.0,
                 breath=0.0, breath_period=140.0, breath_phase=0.0):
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
        self.phase = 0.0

    def render(self, t):
        """Ritorna (L, R) per il blocco temporale t."""
        # micro-deriva di intonazione: frequenza istantanea, fase continua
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

        sig = np.sin(ph) * amp

        # pan equal-power, lentissimo
        if self.pan_amp > 0.0:
            p = self.pan_amp * np.sin(2 * np.pi * t / self.pan_period + self.pan_phase)
        else:
            p = np.zeros_like(t)
        theta = (p + 1.0) * (np.pi / 4.0)
        return sig * np.cos(theta), sig * np.sin(theta)


# ----------------------------------------------------------------------
# riverbero: Schroeder (4 comb + 2 allpass), stato persistente
# ----------------------------------------------------------------------
class Comb:
    def __init__(self, delay_s, rt60):
        self.D = max(1, int(round(delay_s * SR)))
        self.g = 10.0 ** (-3.0 * delay_s / rt60)
        self.buf = np.zeros(self.D, dtype=np.float64)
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
    def __init__(self, rt60=7.5):
        self.combs = [Comb(d, rt60) for d in (0.0297, 0.0371, 0.0411, 0.0437)]
        self.aps = [Allpass(0.0050, 0.5), Allpass(0.0017, 0.5)]

    def process(self, x):
        acc = np.zeros_like(x)
        for c in self.combs:
            acc += c.process(x)
        acc *= 0.25
        for a in self.aps:
            acc = a.process(acc)
        return acc


# ----------------------------------------------------------------------
# le sinusoidi (nessun'altra forma d'onda, nessun armonico)
# ----------------------------------------------------------------------
parts = [
    # sub, corpo: presente per tutta la durata
    Partial("55Hz", 55.0, 0.42,
            [(0, 0.0), (90, 0.90), (600, 1.0), (1020, 0.95), (1200, 0.55)],
            drift=1.2e-4, drift_period=420.0, breath=0.05, breath_period=97.0),

    # fondamentale
    Partial("110Hz", 110.0, 0.30,
            [(0, 0.0), (120, 0.85), (300, 1.0), (900, 1.0), (1080, 0.80), (1200, 0.35)],
            drift=1.2e-4, drift_period=380.0, drift_phase=1.1,
            breath=0.05, breath_period=113.0, breath_phase=0.7),

    # primo battimento (0.3 Hz)
    Partial("110.3Hz", 110.3, 0.13,
            [(0, 0.0), (120, 0.0), (300, 0.90), (900, 1.0), (1020, 0.70), (1140, 0.0), (1200, 0.0)],
            pan_amp=0.25, pan_period=600.0, pan_phase=0.4,
            drift=1.0e-4, drift_period=310.0, breath=0.06, breath_period=131.0),

    # quinta (prima apparizione)
    Partial("165Hz", 165.0, 0.085,
            [(0, 0.0), (300, 0.0), (540, 1.0), (660, 0.90), (780, 0.0), (1200, 0.0)],
            pan_amp=0.50, pan_period=960.0, pan_phase=-np.pi / 2,
            drift=2.0e-4, drift_period=340.0, breath=0.20, breath_period=142.0),

    # quinta che rientra, leggermente calante (colore diverso)
    Partial("164Hz", 164.0, 0.085,
            [(0, 0.0), (780, 0.0), (1020, 1.0), (1140, 0.50), (1200, 0.0)],
            pan_amp=0.50, pan_period=700.0, pan_phase=np.pi / 2,
            drift=2.0e-4, drift_period=290.0, drift_phase=2.0,
            breath=0.18, breath_period=126.0, breath_phase=1.3),

    # ottava, "luce"
    Partial("220Hz", 220.0, 0.070,
            [(0, 0.0), (300, 0.0), (540, 0.90), (900, 1.0), (1080, 0.40), (1200, 0.0)],
            pan_amp=0.45, pan_period=480.0, pan_phase=0.9,
            drift=2.0e-4, drift_period=260.0, breath=0.22, breath_period=118.0, breath_phase=2.4),

    # secondo battimento (0.5 Hz), entra a metà traccia
    Partial("220.5Hz", 220.5, 0.055,
            [(0, 0.0), (600, 0.0), (780, 0.90), (960, 1.0), (1080, 0.0), (1200, 0.0)],
            pan_amp=0.40, pan_period=900.0, pan_phase=np.pi / 2,
            drift=1.5e-4, drift_period=330.0, breath=0.20, breath_period=137.0, breath_phase=0.2),
]

# automazione del riverbero (wet): "respiro" di spazio
WET = [(0, 0.10), (300, 0.14), (720, 0.22), (1020, 0.18), (1200, 0.10)]

# ----------------------------------------------------------------------
# rendering in streaming
# ----------------------------------------------------------------------
out_path = "ambient_drone_20min.wav"
wav = wave.open(out_path, "wb")
wav.setnchannels(2)
wav.setsampwidth(2)
wav.setframerate(SR)

revL, revR = Reverb(), Reverb()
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
        l, r = p.render(t)
        L += l
        R += r

    # respiro globale, molto lento e molto lieve
    L *= (1.0 + 0.035 * np.sin(2 * np.pi * t / 113.0))
    R *= (1.0 + 0.035 * np.sin(2 * np.pi * t / 113.0 + 0.6))

    # riverbero (wet automatizzato)
    wet = smooth_env(t, WET)
    L = L + wet * revL.process(L)
    R = R + wet * revR.process(R)

    # fade-in / fade-out assoluti agli estremi (nessun click)
    fade = np.ones(n)
    fi = t < 3.0
    fade[fi] = 0.5 - 0.5 * np.cos(np.pi * t[fi] / 3.0)
    fo = t > (DUR - 6.0)
    fade[fo] = 0.5 + 0.5 * np.cos(np.pi * (t[fo] - (DUR - 6.0)) / 6.0)
    L *= fade * MASTER
    R *= fade * MASTER

    peak = max(peak, float(np.max(np.abs(L))), float(np.max(np.abs(R))))

    stereo = np.empty(2 * n, dtype=np.int16)
    stereo[0::2] = np.clip(np.round(L * 32767.0), -32768, 32767).astype(np.int16)
    stereo[1::2] = np.clip(np.round(R * 32767.0), -32768, 32767).astype(np.int16)
    wav.writeframes(stereo.tobytes())

    pos += n
    chunk_i += 1
    if chunk_i % 50 == 0 or chunk_i == n_chunks:
        print(f"  {pos / SR:7.1f}s / {DUR:.0f}s  ({100.0 * pos / N_TOTAL:5.1f}%)  peak={peak:.3f}",
              flush=True)

wav.close()
print(f"OK -> {out_path}  durata={N_TOTAL / SR:.3f}s  peak={peak:.4f}")

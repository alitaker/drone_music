#!/usr/bin/env python3
"""
"Effetto Envato" — pad armonico meditativo, 20 minuti.

Replica le caratteristiche misurate nel riferimento:
  - timbro armonico denso (serie di armonici con rolloff)
  - unisono leggermente scordato (+-6..9 cent) per la vibrazione/shimmer
  - sub che pulsa con cicli lenti (~11.3 s e ~5.7 s)
  - riverbero lunghissimo (RT60 18 s) con wet alto
  - fade-in lungo (9 s) e fade-out lungo (12 s)

Tecnica: ogni armonico e' una sinusoide pura. Per efficienza gli armonici di
una nota vengono pre-sommati in una tabella di un periodo (wavetable
band-limited), letta con interpolazione lineare. Nessuna forma d'onda
generata con sintesi non sinusoidale.
"""

import numpy as np
import wave

SR = 44100
DUR = 1200.0
CHUNK = 2.0
N_TOTAL = int(round(SR * DUR))
MASTER = 0.082
TABLE = 16384


def smooth_env(t, points):
    times = np.array([p[0] for p in points], dtype=np.float64)
    vals = np.array([p[1] for p in points], dtype=np.float64)
    idx = np.clip(np.searchsorted(times, t, side='right') - 1, 0, len(times) - 2)
    t0, t1 = times[idx], times[idx + 1]
    v0, v1 = vals[idx], vals[idx + 1]
    u = np.clip((t - t0) / np.maximum(t1 - t0, 1e-9), 0.0, 1.0)
    s = u * u * (3.0 - 2.0 * u)
    return v0 + (v1 - v0) * s


def build_table(n_harm, rolloff=1.35, tilt=0.0):
    """Somma di sinusoidi: armonico n con ampiezza 1/n^rolloff."""
    ph = 2.0 * np.pi * np.arange(TABLE) / TABLE
    tab = np.zeros(TABLE)
    for n in range(1, n_harm + 1):
        a = 1.0 / (n ** rolloff)
        if tilt:
            a *= np.exp(-tilt * n)
        tab += a * np.sin(n * ph)
    return tab / np.max(np.abs(tab))


class WavetableVoice:
    """Una nota: wavetable armonica, unisono scordato, inviluppo, pan, swell."""

    def __init__(self, name, freq, gain, env, table, detune_cents=6.0,
                 voices=3, pan_spread=0.55, pan_center=0.0,
                 swell_period=11.33, swell_depth=0.10, swell_phase=0.0,
                 drift=1.5e-4, drift_period=300.0, drift_phase=0.0,
                 breath=0.0, breath_period=120.0, breath_phase=0.0,
                 tilt=False):
        self.name = name
        self.freq = float(freq)
        self.gain = float(gain)
        self.env = env
        self.table = table
        self.voices = voices
        self.detune = detune_cents / 1200.0
        self.pan_spread = pan_spread
        self.pan_center = pan_center
        self.swell_period = swell_period
        self.swell_depth = swell_depth
        self.swell_phase = swell_phase
        self.drift = drift
        self.drift_period = drift_period
        self.drift_phase = drift_phase
        self.breath = breath
        self.breath_period = breath_period
        self.breath_phase = breath_phase
        self.tilt = tilt
        self.phases = [0.0] * voices
        self.offsets = [0.0] * voices
        if voices > 1:
            for k in range(voices):
                self.offsets[k] = (k - (voices - 1) / 2.0) * self.detune

    def render(self, t, tilt_curve):
        amp = smooth_env(t, self.env) * self.gain
        if self.tilt:
            amp = amp * smooth_env(t, tilt_curve)
        if self.breath > 0.0:
            amp = amp * (1.0 + self.breath *
                         np.sin(2 * np.pi * t / self.breath_period + self.breath_phase))
        amp = amp * (1.0 + self.swell_depth *
                     np.sin(2 * np.pi * t / self.swell_period + self.swell_phase))

        L = np.zeros_like(t)
        R = np.zeros_like(t)
        n = len(t)
        for k in range(self.voices):
            ratio = 2.0 ** self.offsets[k]
            if self.drift > 0.0:
                inst = self.freq * ratio * (1.0 + self.drift * np.sin(
                    2 * np.pi * t / self.drift_period + self.drift_phase + 0.7 * k))
            else:
                inst = np.full(n, self.freq * ratio)
            ph = self.phases[k] + np.cumsum(2.0 * np.pi * inst / SR)
            self.phases[k] = float(ph[-1]) % (2.0 * np.pi)
            pos = (ph / (2.0 * np.pi) * TABLE) % TABLE
            i0 = pos.astype(np.int64)
            frac = pos - i0
            i1 = (i0 + 1) % TABLE
            sig = self.table[i0] * (1.0 - frac) + self.table[i1] * frac
            sig *= amp / np.sqrt(self.voices)

            if self.voices > 1:
                p = self.pan_center + self.pan_spread * (
                    (k / (self.voices - 1)) * 2.0 - 1.0)
            else:
                p = self.pan_center
            theta = (np.clip(p, -1, 1) + 1.0) * (np.pi / 4.0)
            L += sig * np.cos(theta)
            R += sig * np.sin(theta)
        return L, R


# ----------------------------------------------------------------------
# riverbero lungo (RT60 18 s): 8 comb + 4 allpass per canale
# ----------------------------------------------------------------------
class Comb:
    def __init__(self, delay_s, rt60):
        self.D = max(1, int(round(delay_s * SR)))
        self.g = 10.0 ** (-3.0 * delay_s / rt60)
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
    def __init__(self, delay_s, g=0.5):
        self.D = max(1, int(round(delay_s * SR)))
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


class Reverb:
    def __init__(self, rt60=18.0, spread=0.0061):
        dl = (0.0297, 0.0371, 0.0411, 0.0437, 0.0533, 0.0617, 0.0701, 0.0797)
        dr = tuple(d + spread * (1 + 0.4 * k) for k, d in enumerate(dl))
        self.cL = [Comb(d, rt60) for d in dl]
        self.cR = [Comb(d, rt60) for d in dr]
        ap = (0.0050, 0.0017, 0.0031, 0.0009)
        self.aL = [Allpass(d, 0.5) for d in ap]
        self.aR = [Allpass(d * 1.37, 0.5) for d in ap]
        self.preL, self.preR = int(0.050 * SR), int(0.064 * SR)
        self.bL, self.bR = np.zeros(self.preL), np.zeros(self.preR)

    def _tail(self, x, combs, aps):
        acc = np.zeros_like(x)
        for c in combs:
            acc += c.process(x)
        acc /= len(combs)
        for a in aps:
            acc = a.process(acc)
        return acc

    @staticmethod
    def _pre(x, buf, d):
        n = len(x)
        padded = np.concatenate([buf, x])
        return padded[:n], padded[n:n + d]

    def process(self, L, R):
        xl, self.bL = self._pre(L, self.bL, self.preL)
        xr, self.bR = self._pre(R, self.bR, self.preR)
        return (self._tail(0.8 * xl + 0.2 * xr, self.cL, self.aL),
                self._tail(0.8 * xr + 0.2 * xl, self.cR, self.aR))


# ----------------------------------------------------------------------
# il pad: accordo modale in La, ogni nota con 6-9 armonici e unisono
# ----------------------------------------------------------------------
TILT = [(0, 0.50), (180, 0.80), (420, 1.00), (600, 0.88),
        (780, 1.00), (960, 0.72), (1080, 0.52), (1200, 0.32)]
WET = [(0, 0.30), (180, 0.34), (420, 0.40), (600, 0.46),
       (780, 0.50), (960, 0.42), (1080, 0.34), (1200, 0.26)]

tab_sub = build_table(8, rolloff=1.75)
tab_low = build_table(18, rolloff=1.05, tilt=0.02)
tab_mid = build_table(24, rolloff=0.95, tilt=0.03)
tab_hi = build_table(28, rolloff=0.85, tilt=0.05)
tab_air = build_table(16, rolloff=0.75, tilt=0.03)

parts = [
    WavetableVoice("A1 55", 55.0, 0.235,
                   [(0, 0.0), (120, 0.85), (600, 1.0), (1020, 0.95), (1200, 0.50)],
                   tab_sub, voices=2, detune_cents=3.0, pan_spread=0.10,
                   swell_period=11.33, swell_depth=0.12, swell_phase=0.0,
                   drift=1.0e-4, drift_period=420.0),
    WavetableVoice("E2 82.41", 82.41, 0.205,
                   [(0, 0.0), (240, 0.60), (420, 0.95), (900, 1.0), (1080, 0.75), (1200, 0.30)],
                   tab_low, voices=3, detune_cents=6.0, pan_spread=0.55,
                   swell_period=11.33, swell_depth=0.10, swell_phase=1.0,
                   drift=1.4e-4, drift_period=380.0, breath=0.06, breath_period=104.0),
    WavetableVoice("A2 110", 110.0, 0.265,
                   [(0, 0.0), (180, 0.80), (420, 1.0), (900, 1.0), (1080, 0.80), (1200, 0.35)],
                   tab_low, voices=3, detune_cents=6.5, pan_spread=0.65,
                   swell_period=11.33, swell_depth=0.10, swell_phase=2.2,
                   drift=1.4e-4, drift_period=350.0, breath=0.06, breath_period=113.0),

    WavetableVoice("C3 130.81", 130.81, 0.190,
                   [(0, 0.0), (300, 0.0), (540, 0.85), (780, 1.0), (1020, 0.55), (1140, 0.0), (1200, 0.0)],
                   tab_mid, voices=3, detune_cents=7.0, pan_spread=0.75,
                   swell_period=11.33, swell_depth=0.09, swell_phase=0.6,
                   drift=1.8e-4, drift_period=330.0, breath=0.10, breath_period=124.0,
                   tilt=True),
    WavetableVoice("E3 164.81", 164.81, 0.160,
                   [(0, 0.0), (360, 0.0), (600, 1.0), (760, 0.75), (900, 0.20),
                    (1020, 0.85), (1140, 0.45), (1200, 0.0)],
                   tab_mid, voices=3, detune_cents=7.5, pan_spread=0.85,
                   swell_period=11.33, swell_depth=0.09, swell_phase=3.1,
                   drift=1.8e-4, drift_period=300.0, breath=0.10, breath_period=142.0,
                   tilt=True),
    WavetableVoice("G3 196", 196.0, 0.088,
                   [(0, 0.0), (540, 0.0), (720, 0.90), (900, 1.0), (1080, 0.35), (1200, 0.0)],
                   tab_mid, voices=3, detune_cents=8.0, pan_spread=0.90,
                   swell_period=11.33, swell_depth=0.08, swell_phase=1.7,
                   drift=2.0e-4, drift_period=310.0, breath=0.12, breath_period=133.0,
                   tilt=True),
    WavetableVoice("A3 220", 220.0, 0.074,
                   [(0, 0.0), (360, 0.0), (600, 0.85), (900, 1.0), (1080, 0.35), (1200, 0.0)],
                   tab_mid, voices=3, detune_cents=8.0, pan_spread=0.95,
                   swell_period=11.33, swell_depth=0.08, swell_phase=4.0,
                   drift=2.0e-4, drift_period=260.0, breath=0.12, breath_period=118.0,
                   tilt=True),
    WavetableVoice("C4 261.63", 261.63, 0.040,
                   [(0, 0.0), (600, 0.0), (780, 0.80), (960, 1.0), (1080, 0.30), (1200, 0.0)],
                   tab_hi, voices=3, detune_cents=9.0, pan_spread=1.0,
                   swell_period=5.67, swell_depth=0.07, swell_phase=2.6,
                   drift=2.4e-4, drift_period=280.0, breath=0.14, breath_period=111.0,
                   tilt=True),
    WavetableVoice("E4 329.63", 329.63, 0.026,
                   [(0, 0.0), (660, 0.0), (840, 0.80), (960, 1.0), (1080, 0.25), (1200, 0.0)],
                   tab_hi, voices=3, detune_cents=9.5, pan_spread=1.0,
                   swell_period=5.67, swell_depth=0.07, swell_phase=0.9,
                   drift=2.6e-4, drift_period=240.0, breath=0.14, breath_period=101.0,
                   tilt=True),

    WavetableVoice("110.3", 110.3, 0.075,
                   [(0, 0.0), (180, 0.0), (420, 0.90), (900, 1.0), (1020, 0.65), (1140, 0.0), (1200, 0.0)],
                   tab_low, voices=2, detune_cents=4.0, pan_spread=0.35,
                   swell_period=11.33, swell_depth=0.06, swell_phase=0.3,
                   drift=1.0e-4, drift_period=310.0),
    # "aria": armonici alti, livello bassissimo, molto riverbero -> il velo del riferimento
    WavetableVoice("A4 440 air", 440.0, 0.024,
                   [(0, 0.0), (600, 0.0), (780, 0.70), (960, 1.0), (1080, 0.45), (1200, 0.0)],
                   tab_air, voices=3, detune_cents=11.0, pan_spread=1.0,
                   swell_period=5.67, swell_depth=0.10, swell_phase=1.2,
                   drift=3.0e-4, drift_period=220.0, breath=0.18, breath_period=97.0,
                   tilt=True),
    WavetableVoice("C5 523.25 air", 523.25, 0.015,
                   [(0, 0.0), (720, 0.0), (900, 0.75), (1080, 1.0), (1140, 0.3), (1200, 0.0)],
                   tab_air, voices=3, detune_cents=12.0, pan_spread=1.0,
                   swell_period=5.67, swell_depth=0.10, swell_phase=3.4,
                   drift=3.2e-4, drift_period=200.0, breath=0.18, breath_period=89.0,
                   tilt=True),

    WavetableVoice("A5 880 air", 880.0, 0.007,
                   [(0, 0.0), (780, 0.0), (960, 0.70), (1080, 1.0), (1200, 0.0)],
                   tab_air, voices=3, detune_cents=14.0, pan_spread=1.0,
                   swell_period=5.67, swell_depth=0.12, swell_phase=0.4,
                   drift=3.4e-4, drift_period=180.0, breath=0.20, breath_period=83.0,
                   tilt=True),

    WavetableVoice("220.5", 220.5, 0.032,
                   [(0, 0.0), (660, 0.0), (840, 0.85), (1020, 1.0), (1140, 0.0), (1200, 0.0)],
                   tab_mid, voices=2, detune_cents=5.0, pan_spread=0.70,
                   swell_period=5.67, swell_depth=0.06, swell_phase=1.5,
                   drift=1.5e-4, drift_period=330.0, tilt=True),
]

# cluster d'aria: solo sinusoidi, livello ~-50 dB, tremolii indipendenti
tab_sine = build_table(1, rolloff=1.0)
for i, (fr, g, per) in enumerate([
        (3135.0, 0.0016, 3.7), (3520.0, 0.0014, 4.3), (4186.0, 0.0012, 5.1),
        (4699.0, 0.0011, 4.7), (5274.0, 0.0010, 3.3), (5919.0, 0.0009, 5.9),
        (6645.0, 0.0008, 4.1), (7450.0, 0.0007, 6.3),
        (8372.0, 0.00060, 5.3), (9397.0, 0.00052, 4.9), (10465.0, 0.00046, 6.7),
        (11747.0, 0.00040, 5.7), (13185.0, 0.00034, 7.1)]):
    parts.append(WavetableVoice(f"air{i} {fr:.0f}", fr, g,
                                [(0, 0.0), (240, 0.0), (600, 0.9), (1080, 1.0), (1200, 0.0)],
                                tab_sine, voices=1, pan_spread=0.0,
                                pan_center=(-0.9 + 1.8 * i / 12.0),
                                swell_period=per, swell_depth=0.55,
                                swell_phase=0.9 * i,
                                drift=6.0e-4, drift_period=150.0 + 23.0 * i,
                                breath=0.35, breath_period=70.0 + 11.0 * i,
                                tilt=True))

# ----------------------------------------------------------------------
# rendering
# ----------------------------------------------------------------------
out_path = "ambient_drone_20min_v3.wav"
wav = wave.open(out_path, "wb")
wav.setnchannels(2)
wav.setsampwidth(2)
wav.setframerate(SR)

rev = Reverb(rt60=18.0)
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

    g = 1.0 + 0.025 * np.sin(2 * np.pi * t / 127.0)
    L *= g
    R *= g

    wet = smooth_env(t, WET)
    wl, wr = rev.process(L, R)
    L = L + wet * wl
    R = R + wet * wr

    fade = np.ones(n)
    fi = t < 9.0
    fade[fi] = 0.5 - 0.5 * np.cos(np.pi * t[fi] / 9.0)
    fo = t > (DUR - 12.0)
    fade[fo] = 0.5 + 0.5 * np.cos(np.pi * (t[fo] - (DUR - 12.0)) / 12.0)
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

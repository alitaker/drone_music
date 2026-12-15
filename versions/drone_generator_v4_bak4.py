#!/usr/bin/env python3
"""
v4 — "Meditation Pad": melodia di note base + accompagnamento acuto.

Caratteristiche misurate nel riferimento Envato:
  - la nota base cambia ogni 5.75 s ciclando C2 -> G1 -> A1 -> F1
  - l'"accompagnamento acuto" sono le armoniche superiori che si spostano
    con la nota (16a, 20a, 24a, 32a) -> qui c'e' anche una voce acuta dedicata
  - riverbero lunghissimo, coda che si allunga oltre il brano

Scelte timbriche richieste:
  - attacco lento (1.6 s) e rilascio lungo (3.5 s), note legate: niente "organo"
  - vibrato lento con attacco ritardato, soffio d'aria filtrato: "flauto" ma non flauto
  - riverbero 28 s + echo ping-pong: suono meno netto, piu' immerso
"""

import numpy as np
import wave
from scipy.signal import lfilter, butter, sosfilt

SR = 44100
DUR = 1200.0
CHUNK = 2.0
N_TOTAL = int(round(SR * DUR))
MASTER = 0.255
TABLE = 16384

NOTE_LEN = 5.75                       # misurato nel riferimento
HIGH_GAIN = 0.016                     # livello dell'accordo acuto (timbro flauto)
# ----------------------------------------------------------------------
# PRESET DI PROGRESSIONE. Ogni preset definisce:
#   bass   : le 4 note base (Hz) che ciclano ogni NOTE_LEN secondi
#   chords : per ciascuna, l'accordo acuto come lista di (rapporto, peso)
#            RAPPORTO = multiplo della nota base, in intonazione giusta
#            (8 = fondamentale 3 ottave sopra, 12 = quinta, 10 = terza maggiore,
#             9.6 = terza minore, 15 = settima maggiore, 18 = nona ...)
# Per crearne uno nuovo basta aggiungere una voce a questo dizionario.
# ----------------------------------------------------------------------
PRESETS = {
    # A: la melodia originale (C2 G1 A1 F1), accordo aperto fondamentale-quinta-ottava-dodicesima
    "A": dict(
        nome="A - melodia originale, accordo aperto (senza terza)",
        bass=[65.41, 49.00, 55.00, 43.65],
        chords=[[(8, 1.00), (12, 0.90), (16, 0.75), (24, 0.42)]] * 4),
    # B: stessa famiglia timbrica, altra progressione  Am - F - C - G  (vi IV I V)
    "B": dict(
        nome="B - Am / Fmaj7 / Cadd9 / Gsus2",
        bass=[55.00, 43.65, 65.41, 49.00],
        chords=[
            [(8, 1.00), (9.6, 0.70), (12, 0.85), (16, 0.65), (24, 0.35)],     # La minore
            [(8, 1.00), (10, 0.70), (12, 0.80), (15, 0.60), (16, 0.45)],      # Fa maj7
            [(8, 1.00), (10, 0.70), (12, 0.85), (18, 0.50), (24, 0.35)],      # Do add9
            [(8, 1.00), (9, 0.60), (12, 0.90), (16, 0.65), (24, 0.35)],       # Sol sus2
        ]),
}

import argparse as _ap
_parser = _ap.ArgumentParser(description="Generatore Meditation Pad v4")
_parser.add_argument("--preset", default="A", choices=sorted(PRESETS),
                     help="progressione: " + " | ".join(f"{k}: {v['nome']}" for k, v in PRESETS.items()))
_parser.add_argument("--out", default=None, help="file WAV di uscita")
_args = _parser.parse_args()
PRESET = _args.preset
PROG = PRESETS[PRESET]["bass"]
CHORDS = PRESETS[PRESET]["chords"]
OUT_PATH = _args.out or ("ambient_drone_20min_v4.wav" if PRESET == "A"
                         else f"ambient_drone_20min_v4_{PRESET}.wav")


def smooth_env(t, points):
    times = np.array([p[0] for p in points], dtype=np.float64)
    vals = np.array([p[1] for p in points], dtype=np.float64)
    idx = np.clip(np.searchsorted(times, t, side='right') - 1, 0, len(times) - 2)
    t0, t1 = times[idx], times[idx + 1]
    v0, v1 = vals[idx], vals[idx + 1]
    u = np.clip((t - t0) / np.maximum(t1 - t0, 1e-9), 0.0, 1.0)
    s = u * u * (3.0 - 2.0 * u)
    return v0 + (v1 - v0) * s


def build_table(n_harm, rolloff=1.5, tilt=0.0, formant=None):
    """Somma di sinusoidi. formant = (centro_armonico, larghezza, guadagno)."""
    ph = 2.0 * np.pi * np.arange(TABLE) / TABLE
    tab = np.zeros(TABLE)
    for n in range(1, n_harm + 1):
        a = 1.0 / (n ** rolloff)
        if tilt:
            a *= np.exp(-tilt * n)
        if formant:
            c, w, g = formant
            a *= (1.0 + g * np.exp(-((n - c) ** 2) / (2.0 * w * w)))
        tab += a * np.sin(n * ph + 0.37 * n)
    return tab / np.max(np.abs(tab))


def build_table_custom(amps):
    ph = 2.0 * np.pi * np.arange(TABLE) / TABLE
    tab = np.zeros(TABLE)
    for n, a in enumerate(amps, start=1):
        tab += a * np.sin(n * ph + 0.37 * n)
    return tab / np.max(np.abs(tab))


# timbro principale: armoniche DISPARI dominanti -> cavo, legnoso, "flauto" e non organo
# (misurato sul riferimento: 3a a -8.7 dB, 5a a -11 dB, 2a quasi assente)
_MAIN_CORE = [
    1.00, 0.010, 0.850, 0.600, 0.140, 0.130, 0.008, 0.110,
    0.045, 0.010, 0.006, 0.050, 0.004, 0.003, 0.008, 0.004,
    0.002, 0.002, 0.002, 0.010]
# coda di armoniche alte: riempie 1,2-5 kHz con contenuto INTONATO (pad)
# invece che con rumore a banda larga (che suonava come risacca)
_MAIN_TAIL = [0.010 * (20.0 / n) ** 0.8 * (1.25 if n % 2 else 1.0)
              for n in range(21, 45)]
TAB_MAIN = build_table_custom(_MAIN_CORE + _MAIN_TAIL)
# voce acuta: quasi sinusoidale con un velo di armonici
TAB_HIGH = build_table(6, rolloff=2.9, tilt=0.14)
# Timbro "flauto" per le frequenze alte. Solo sinusoidi (nessun rumore).
# Un flauto vero ha il fondamentale dominante e la 2a armonica ben presente,
# poi un crollo rapido; e il timbro NON e' fisso: si apre quando si soffia piu'
# forte e si ammorbidisce a regime. Due tabelle, fuse nel tempo dal morph.
TAB_FL_SOFT = build_table_custom([1.00, 0.26, 0.075, 0.020, 0.006])
TAB_FL_BRIGHT = build_table_custom([1.00, 0.62, 0.30, 0.13, 0.055, 0.022, 0.008])
# sub: sinusoidale
TAB_SUB = build_table(1, rolloff=1.0)


class Note:
    """Una nota: wavetable, unisono, attacco lento, vibrato ritardato, soffio."""

    def __init__(self, t0, freq, dur, gain, table, voices=3, detune=5.0,
                 attack=1.6, release=3.5, vib_rate=4.6, vib_depth=0.0025,
                 vib_delay=0.9, pan_spread=0.6, pan_center=0.0,
                 breath=0.0, drift=1.2e-4, drift_period=300.0):
        self.t0 = t0
        self.freq = freq
        self.dur = dur
        self.gain = gain
        self.table = table
        self.voices = voices
        self.detune = detune / 1200.0
        self.attack = attack
        self.release = release
        self.vib_rate = vib_rate
        self.vib_depth = vib_depth
        self.vib_delay = vib_delay
        self.pan_spread = pan_spread
        self.pan_center = pan_center
        self.breath = breath
        self.drift = drift
        self.drift_period = drift_period
        self.phases = [0.0] * voices
        self.offsets = [((k - (voices - 1) / 2.0) * self.detune) for k in range(voices)]
        self.end = t0 + dur + release

    def env(self, local):
        """attacco lento, sustain, rilascio lungo (smoothstep, nessuno spigolo)."""
        a, r = self.attack, self.release
        e = np.zeros_like(local)
        m = (local >= 0.0) & (local < a)
        u = local[m] / a
        e[m] = u * u * (3.0 - 2.0 * u)
        e[(local >= a) & (local <= self.dur)] = 1.0
        m2 = local > self.dur
        u2 = np.clip((local[m2] - self.dur) / r, 0.0, 1.0)
        e[m2] = 1.0 - (u2 * u2 * (3.0 - 2.0 * u2))
        return e

    def render(self, t):
        local = t - self.t0
        amp = self.env(local) * self.gain
        # vibrato con attacco ritardato (tipico del fiato)
        vg = np.clip((local - self.vib_delay) / 1.5, 0.0, 1.0)
        vib = self.vib_depth * vg * np.sin(2 * np.pi * self.vib_rate * local)
        L = np.zeros_like(t)
        R = np.zeros_like(t)
        for k in range(self.voices):
            ratio = 2.0 ** self.offsets[k]
            inst = self.freq * ratio * (1.0 + vib + self.drift *
                                        np.sin(2 * np.pi * local / self.drift_period + k))
            ph = self.phases[k] + np.cumsum(2.0 * np.pi * inst / SR)
            self.phases[k] = float(ph[-1]) % (2.0 * np.pi)
            pos = (ph / (2.0 * np.pi) * TABLE) % TABLE
            i0 = pos.astype(np.int64)
            frac = pos - i0
            i1 = (i0 + 1) % TABLE
            sig = (self.table[i0] * (1.0 - frac) + self.table[i1] * frac)
            sig *= amp / np.sqrt(self.voices)
            if self.voices > 1:
                p = self.pan_center + self.pan_spread * ((k / (self.voices - 1)) * 2 - 1)
            else:
                p = self.pan_center
            th = (np.clip(p, -1, 1) + 1.0) * (np.pi / 4.0)
            L += sig * np.cos(th)
            R += sig * np.sin(th)
        return L, R


class FluteNote(Note):
    """Voce acuta "tipo flauto", solo sinusoidi (nessun rumore).

    Perche' una sinusoide acuta suona metallica, e cosa fa questa classe:
      1. battimenti: il detune in cent, a 1500 Hz, da' battimenti di 15 Hz =
         rugosita'. Qui lo scarto e' fissato in HERTZ (poco piu' di 1 Hz), quindi
         lento e morbido a qualsiasi altezza.
      2. vibrato identico su tutte le voci = suono "a fase" artificiale. Qui ogni
         voce ha vibrato con frequenza, profondita' e fase proprie, piu' una lenta
         deriva di intonazione indipendente.
      3. timbro fisso = suono da organo. Qui il timbro si MUOVE: all'attacco e'
         piu' ricco (fusione verso TAB_FL_BRIGHT) e poi si ammorbidisce, come
         soffiando piu' forte all'inizio della nota.
      4. attacco "a gradino" di intonazione: il flauto parte appena sotto
         l'altezza e la raggiunge in ~0.2 s (glide). Nessun rumore di soffio.
    """

    def __init__(self, *a, beat_hz=1.1, **kw):
        kw["table"] = TAB_FL_SOFT
        super().__init__(*a, **kw)
        v = self.voices
        self.beat_hz = beat_hz
        rs = np.random.default_rng(int(self.freq * 10) % 10007)
        self.offs_hz = [((k - (v - 1) / 2.0) * beat_hz) for k in range(v)]
        self.v_rate = [self.vib_rate * (1.0 + 0.11 * (k - (v - 1) / 2.0)) for k in range(v)]
        self.v_depth = [self.vib_depth * rs.uniform(0.75, 1.25) for _ in range(v)]
        self.v_ph = [rs.uniform(0, 2 * np.pi) for _ in range(v)]
        self.w_rate = [rs.uniform(0.045, 0.11) for _ in range(v)]
        self.w_ph = [rs.uniform(0, 2 * np.pi) for _ in range(v)]
        self.a_rate = [rs.uniform(0.17, 0.41) for _ in range(v)]
        self.a_ph = [rs.uniform(0, 2 * np.pi) for _ in range(v)]

    def render(self, t):
        local = t - self.t0
        amp = self.env(local) * self.gain
        vg = np.clip((local - self.vib_delay) / 1.8, 0.0, 1.0)
        # glide d'attacco: parte 28 cent sotto e sale in 0.22 s (smoothstep)
        gu = np.clip(local / 0.22, 0.0, 1.0)
        glide = -0.0162 * (1.0 - gu * gu * (3.0 - 2.0 * gu))
        # timbro: ricco all'inizio, morbido a regime
        wmix = np.clip(0.80 * np.exp(-np.maximum(local, 0.0) / 1.9), 0.0, 1.0)
        L = np.zeros_like(t)
        R = np.zeros_like(t)
        for k in range(self.voices):
            vib = self.v_depth[k] * vg * np.sin(2 * np.pi * self.v_rate[k] * local + self.v_ph[k])
            wan = 0.0007 * np.sin(2 * np.pi * self.w_rate[k] * local + self.w_ph[k])
            inst = (self.freq + self.offs_hz[k]) * (1.0 + vib + wan + glide)
            ph = self.phases[k] + np.cumsum(2.0 * np.pi * inst / SR)
            self.phases[k] = float(ph[-1]) % (2.0 * np.pi)
            pos = (ph / (2.0 * np.pi) * TABLE) % TABLE
            i0 = pos.astype(np.int64)
            fr = pos - i0
            i1 = (i0 + 1) % TABLE
            soft = TAB_FL_SOFT[i0] * (1.0 - fr) + TAB_FL_SOFT[i1] * fr
            brt = TAB_FL_BRIGHT[i0] * (1.0 - fr) + TAB_FL_BRIGHT[i1] * fr
            sig = soft * (1.0 - wmix) + brt * wmix
            shimmer = 1.0 + 0.055 * np.sin(2 * np.pi * self.a_rate[k] * local + self.a_ph[k])
            sig = sig * amp * shimmer / np.sqrt(self.voices)
            if self.voices > 1:
                pn = self.pan_center + self.pan_spread * ((k / (self.voices - 1)) * 2 - 1)
            else:
                pn = self.pan_center
            th = (np.clip(pn, -1, 1) + 1.0) * (np.pi / 4.0)
            L += sig * np.cos(th)
            R += sig * np.sin(th)
        return L, R


# ----------------------------------------------------------------------
# riverbero 28 s
# ----------------------------------------------------------------------
class DampedComb:
    """Comb con ritardo FRAZIONARIO e smorzamento degli acuti nel loop.

    Due difetti del riverbero precedente, entrambi causa di suono "economico":
      - ritardi interi  -> le risonanze cadono su frequenze regolari (pettine)
      - nessuno smorzamento -> la coda resta brillante per 28 s (fruscio metallico)
    Qui il ritardo e' frazionario (interpolazione a 2 punti) e ogni passaggio
    nel loop attraversa un passa-basso a una polo: gli acuti muoiono prima dei
    bassi, come in uno spazio reale.
    """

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
    """Allpass con ritardo frazionario: diffonde senza colorare."""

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
    """24 comb smorzati + 8 allpass di diffusione, ritardi sparsi non armonici."""

    N_COMB = 24
    DAMP = 0.22

    def __init__(self, rt60=28.0, spread=0.0040):
        rng = np.random.default_rng(7)
        base = np.linspace(0.029, 0.093, self.N_COMB)
        jit = rng.uniform(-0.0018, 0.0018, self.N_COMB)
        dl = base + jit
        dr = base * (1.0 + spread) + jit * 1.37
        self.cL = [DampedComb(d, rt60, self.DAMP) for d in base + jit]
        self.cR = [DampedComb(d, rt60, self.DAMP) for d in base * (1.0 + spread) + jit * 1.37]
        # diffusione in ingresso: rende densa l'eco nei primi millisecondi
        dif = (0.0043, 0.0113, 0.0071, 0.0157, 0.0029, 0.0191, 0.0233, 0.0271)
        self.dL = [FracAllpass(d, 0.62) for d in dif]
        self.dR = [FracAllpass(d * 1.19, 0.62) for d in dif]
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


class PingPong:
    """Echo ping-pong con filtro nel loop: coda morbida, mai metallica."""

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
            # filtro passa-basso nel loop (una polo)
            self.lpL = self.damp * self.lpL + (1 - self.damp) * dL
            self.lpR = self.damp * self.lpR + (1 - self.damp) * dR
            self.bL[idx] = R[i:i + k] + self.fb * self.lpL
            self.bR[idx] = L[i:i + k] + self.fb * self.lpR
            self.pos = (self.pos + k) % self.D
            i += k
        return outL, outR


# ----------------------------------------------------------------------
# costruzione delle note: progressione C2 -> G1 -> A1 -> F1 ogni 5.75 s
# ----------------------------------------------------------------------
notes = []
sub_notes = []
mid_notes = []
high_notes = []
n_notes = int(DUR / NOTE_LEN)
for i in range(n_notes):
    t0 = i * NOTE_LEN
    f = PROG[i % 4]
    # dinamica: crescendo lento, poi calo finale
    dyn = smooth_env(np.array([t0]), [(0, 0.0), (240, 0.55), (480, 0.85),
                                      (780, 1.0), (1020, 0.80), (1200, 0.35)])[0]
    # ogni tanto una nota resta piu' a lungo (respiro)
    dur = NOTE_LEN + 0.35
    if i % 16 == 7:
        dur = NOTE_LEN * 2.0
    notes.append(Note(t0, f, dur, 0.52 * dyn, TAB_MAIN, voices=5, detune=9.0,
                      attack=1.6, release=2.6, vib_rate=4.6, vib_depth=0.0026,
                      vib_delay=0.9, pan_spread=0.45,
                      breath=0.0, drift=1.2e-4, drift_period=310.0))
    # strato intermedio a 4x (stessa classe di nota): e' questo che rende
    # "pad" il suono al posto del rumore a banda larga
    mid_notes.append(Note(t0 + 0.20, f * 4.0, dur * 1.15, 0.080 * dyn, TAB_MAIN,
                          voices=3, detune=11.0, attack=3.2, release=4.2,
                          vib_rate=3.9, vib_depth=0.0030, vib_delay=1.4,
                          pan_spread=0.72, drift=1.8e-4, drift_period=265.0))
    sub_notes.append(Note(t0, f, dur + 0.5, 0.10 * dyn, TAB_SUB, voices=1,
                          detune=0.0, attack=2.4, release=4.0, vib_rate=0.0,
                          vib_depth=0.0, pan_center=0.0, drift=0.8e-4,
                          drift_period=420.0))
    # ottava sotto: da' il "corpo" grave che nel riferimento sta nei 20-40 Hz
    sub_notes.append(Note(t0, f * 0.5, dur + 1.0, 0.007 * dyn, TAB_SUB, voices=1,
                          detune=0.0, attack=3.0, release=5.0, vib_rate=0.0,
                          vib_depth=0.0, pan_center=0.0, drift=0.5e-4,
                          drift_period=520.0))
    # Voce acuta: accordo del preset scelto, timbro "flauto" (FluteNote).
    # Il livello e' normalizzato sul numero di note, cosi' preset con piu' note
    # non risultano piu' forti di quelli con meno.
    chord = CHORDS[i % 4]
    norm = np.sqrt(4.0 / len(chord))
    hg = HIGH_GAIN * norm * dyn * float(smooth_env(np.array([t0]),
                                                   [(0, 0.0), (118, 0.0), (150, 1.0)])[0])
    for _j, (_ratio, _cg) in enumerate(chord):
        _sp = 0.62 + 0.34 * ((_j * 0.618) % 1.0)          # pan diverso per ogni nota
        high_notes.append(FluteNote(t0 + 0.55, f * _ratio, dur * 0.85, hg * _cg,
                                    voices=4, beat_hz=1.1, attack=2.2, release=4.5,
                                    vib_rate=5.0, vib_depth=0.0042, vib_delay=1.0,
                                    pan_spread=_sp, pan_center=0.0,
                                    drift=0.0, drift_period=240.0))

# ----------------------------------------------------------------------
# soffio d'aria: rumore filtrato a basso livello, gated dall'inviluppo
# ----------------------------------------------------------------------
rng = np.random.default_rng(11)


def biquad_bp(f0, Q, sr=SR):
    w0 = 2 * np.pi * f0 / sr
    alpha = np.sin(w0) / (2 * Q)
    b = np.array([alpha, 0.0, -alpha])
    a = np.array([1 + alpha, -2 * np.cos(w0), 1 - alpha])
    return b / a[0], a / a[0]


def biquad_lp(f0, Q, sr=SR):
    w0 = 2 * np.pi * f0 / sr
    alpha = np.sin(w0) / (2 * Q)
    c = np.cos(w0)
    b = np.array([(1 - c) / 2, 1 - c, (1 - c) / 2])
    a = np.array([1 + alpha, -2 * c, 1 - alpha])
    return b / a[0], a / a[0]


def biquad_hp(f0, Q, sr=SR):
    w0 = 2 * np.pi * f0 / sr
    alpha = np.sin(w0) / (2 * Q)
    c = np.cos(w0)
    b = np.array([(1 + c) / 2, -(1 + c), (1 + c) / 2])
    a = np.array([1 + alpha, -2 * c, 1 - alpha])
    return b / a[0], a / a[0]


# letto d'aria: rumore largo 100 Hz - 2 kHz (il "velo" che rende il suono
# meno netto, tipo fiato). Il riferimento ha un rumore che cala di ~18 dB/ottava
# sopra i 2 kHz: da qui il passa-basso Butterworth del 3o ordine.
# soffio: rumore MOLTO basso e in banda calda (200-900 Hz). Prima era largo
# 100 Hz-2 kHz a livello alto: suonava come risacca, non come pad.
SOS_HP = butter(2, 900.0, btype="high", fs=SR, output="sos")
SOS_LP = butter(3, 2000.0, btype="low", fs=SR, output="sos")
AIR_GAIN = 0.040
SOS_HP2 = butter(2, 2000.0, btype="high", fs=SR, output="sos")
SOS_LP2 = butter(2, 3500.0, btype="low", fs=SR, output="sos")
AIR2_GAIN = 0.005

_air_state = [dict(hp=np.zeros((SOS_HP.shape[0], 2)), lp=np.zeros((SOS_LP.shape[0], 2)),
                   hp2=np.zeros((SOS_HP2.shape[0], 2)), lp2=np.zeros((SOS_LP2.shape[0], 2)))
              for _ in range(2)]


def air_noise(n, ch):
    """rumore filtrato, stereo decorrelato."""
    st = _air_state[ch]
    x = rng.standard_normal(n)
    x, st["hp"] = sosfilt(SOS_HP, x, zi=st["hp"])
    x, st["lp"] = sosfilt(SOS_LP, x, zi=st["lp"])
    y = rng.standard_normal(n)
    y, st["hp2"] = sosfilt(SOS_HP2, y, zi=st["hp2"])
    y, st["lp2"] = sosfilt(SOS_LP2, y, zi=st["lp2"])
    return x, y


def biquad_peak(f0, gain_db, Q, sr=SR):
    """RBJ peaking EQ."""
    A = 10 ** (gain_db / 40.0)
    w0 = 2 * np.pi * f0 / sr
    alpha = np.sin(w0) / (2 * Q)
    c = np.cos(w0)
    b = np.array([1 + alpha * A, -2 * c, 1 - alpha * A])
    a = np.array([1 + alpha / A, -2 * c, 1 - alpha / A])
    return b / a[0], a / a[0]


# correzione timbrica fine: il riferimento ha piu' corpo nei medio-bassi
EQ1 = biquad_peak(200.0, 2.0, 0.9)
EQ2 = biquad_peak(480.0, 0.5, 1.0)
EQ3 = biquad_peak(3000.0, 1.5, 0.7)
EQ4 = biquad_peak(9000.0, -4.0, 0.8)
EQ5 = biquad_peak(14000.0, -4.0, 0.7)
EQ6 = biquad_peak(800.0, -3.5, 0.9)
_eq_state = [dict(e1=np.zeros(2), e2=np.zeros(2), e3=np.zeros(2), e4=np.zeros(2),
                  e5=np.zeros(2), e6=np.zeros(2)) for _ in range(2)]


def master_eq(x, ch):
    st = _eq_state[ch]
    for key, flt in (("e1", EQ1), ("e2", EQ2), ("e3", EQ3), ("e4", EQ4), ("e5", EQ5), ("e6", EQ6)):
        x, st[key] = lfilter(flt[0], flt[1], x, zi=st[key])
    return x


# inviluppo del soffio: segue le note (una voce per canale)
def breath_env(t):
    """Finestra che parte da 0 e torna a 0: nessun salto al confine di nota.

    La versione precedente scendeva a 0.25 e poi saltava a 0: un gradino
    di ampiezza sul rumore, udibile come click 208 volte nel brano.
    """
    frac = (t / NOTE_LEN) % 1.0
    up = np.clip(frac / 0.22, 0.0, 1.0)
    up = up * up * (3.0 - 2.0 * up)
    down = np.clip((1.0 - frac) / 0.38, 0.0, 1.0)
    down = down * down * (3.0 - 2.0 * down)
    return up * down

# ----------------------------------------------------------------------
# rendering
# ----------------------------------------------------------------------
out_path = OUT_PATH
wav = wave.open(out_path, "wb")
wav.setnchannels(2)
wav.setsampwidth(2)
wav.setframerate(SR)

rev = Reverb(rt60=28.0, spread=0.0055)
echo = PingPong(delay_s=NOTE_LEN / 2.0, fb=0.44, damp=0.42)
_HP_SOS = butter(2, 2200.0 / (SR / 2.0), "low", output="sos")
_hl_zi = np.zeros((_HP_SOS.shape[0], 2))
_hr_zi = np.zeros((_HP_SOS.shape[0], 2))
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
    for grp in (notes, sub_notes, mid_notes):
        for nt in grp:
            if nt.t0 < t[-1] + 0.1 and nt.end > t[0] - 0.1:
                l, r = nt.render(t)
                L += l
                R += r

    # voce acuta: resa separata e poi filtrata. Il passa-basso a 2.2 kHz le
    # toglie l'asprezza nel registro 1-4 kHz, dove l'orecchio e' piu' sensibile
    # ed era il punto in cui il tono suonava "metallico".
    HL = np.zeros(n)
    HR = np.zeros(n)
    for nt in high_notes:
        if nt.t0 < t[-1] + 0.1 and nt.end > t[0] - 0.1:
            l, r = nt.render(t)
            HL += l
            HR += r
    HL, _hl_zi = sosfilt(_HP_SOS, HL, zi=_hl_zi)
    HR, _hr_zi = sosfilt(_HP_SOS, HR, zi=_hr_zi)
    L += HL
    R += HR

    # NESSUN rumore aggiunto. Il rumore a banda larga, in qualunque banda lo si
    # metta, viene percepito come "soffio" separato dal pad: e' stato rimosso
    # del tutto. La naturalezza la danno l'accordo acuto e il detune, non il hiss.

    # echo ping-pong (prima del riverbero)
    el, er = echo.process(L, R)
    L = L + 0.62 * el
    R = R + 0.62 * er

    # riverbero: wet alto e crescente
    wet = smooth_env(t, [(0, 0.34), (300, 0.40), (600, 0.46),
                         (900, 0.50), (1080, 0.45), (1200, 0.40)])
    wl, wr = rev.process(L, R)
    L = L + wet * wl
    R = R + wet * wr

    fade = np.ones(n)
    fi = t < 8.0
    fade[fi] = 0.5 - 0.5 * np.cos(np.pi * t[fi] / 8.0)
    fo = t > (DUR - 14.0)
    fade[fo] = 0.5 + 0.5 * np.cos(np.pi * (t[fo] - (DUR - 14.0)) / 14.0)
    L = master_eq(L, 0) * fade * MASTER
    R = master_eq(R, 1) * fade * MASTER

    peak = max(peak, float(np.max(np.abs(L))), float(np.max(np.abs(R))))

    # dither TPDF: senza, la quantizzazione a 16 bit produce distorsione
    # correlata col segnale (granulosita' udibile nei passaggi pianissimo)
    L = L + 0.5 * (rng.random(n) - rng.random(n)) / 32767.0
    R = R + 0.5 * (rng.random(n) - rng.random(n)) / 32767.0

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

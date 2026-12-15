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

SR = 44100                            # default; sovrascritta da --sr dopo il parsing
# Frequenza di campionamento di RIFERIMENTO: e' quella su cui sono stati
# tarati tutti i coefficienti "a orecchio" (smorzamenti, ecc.).
SR_REF = 44100.0


def _pole(damp, sr=None):
    """Coefficiente di un passa-basso a un polo con la STESSA frequenza di taglio
    a qualunque frequenza di campionamento.

    Un passa-basso a un polo  y[n] = (1-a)*x[n] + a*y[n-1]  ha taglio
    fc = -ln(a)*SR/(2*pi): a parita' di a il taglio SCALA con SR. Finche' SR
    era una costante il problema non esisteva, ma esponendolo come parametro un
    coefficiente fisso avrebbe reso lo smorzamento di echo e riverbero piu'
    brillante dell'8.8% a 48 kHz (0.42 -> 6087 Hz a 44.1k, 6625 Hz a 48k).
    Qui a viene ricalcolato come a**(SR_REF/SR), cosi' fc resta identico.
    Con SR = SR_REF l'esponente vale esattamente 1 e il coefficiente e' quello
    di sempre: i render a 44100 restano identici al bit.
    """
    if sr is None:
        sr = SR
    return damp if sr == SR_REF else damp ** (SR_REF / sr)


# Durata di RIFERIMENTO. Le tabelle di automazione (dinamica, riverbero,
# ingresso degli acuti) sono scritte in secondi su questa durata: vengono
# riscalate automaticamente su --dur tramite _sc(), cosi' l'arco del brano
# (crescendo, culmine a 2/3, calo finale) resta identico a qualsiasi durata.
DUR_REF = 1200.0
DUR = DUR_REF                         # sovrascritta da --dur dopo il parsing
CHUNK = 2.0
N_TOTAL = int(round(SR * DUR))        # ricalcolata dopo il parsing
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
_parser.add_argument("--fade-in", type=float, default=15.0,
                     help="secondi per arrivare al livello di regime all'inizio "
                          "del brano (default 15). Prima erano 240 s, e i primi "
                          "quattro minuti risultavano molto piu' bassi del resto. "
                          "E' un tempo ASSOLUTO, non riscalato da --dur")
_parser.add_argument("--dur", type=float, default=DUR_REF,
                     help="durata del brano in secondi (default 1200 = 20 min; "
                          "1800 = 30 min). Tutte le automazioni vengono riscalate "
                          "in proporzione, quindi l'arco del brano resta lo stesso. "
                          "La lunghezza delle singole note (NOTE_LEN = 5.75 s) NON "
                          "cambia: un brano piu' lungo ha piu' note, non note piu' "
                          "lente")
_parser.add_argument("--no-high", action="store_true",
                     help="toglie del tutto l'accompagnamento acuto (si reinserisce omettendo l'opzione)")
_parser.add_argument("--high-level", type=float, default=1.0,
                     help="moltiplicatore del livello dell'accompagnamento acuto (1.0 = normale, 0.5 = meta', 0 = spento)")
_parser.add_argument("--start", type=float, default=0.0,
                     help="inizio (s) della finestra da renderizzare: la linea temporale resta quella del brano completo")
_parser.add_argument("--seg", type=float, default=None,
                     help="durata (s) della finestra; senza questa opzione si renderizza il brano intero")
# --- parametri di riverbero ed echo (tutti reversibili) -------------------
_parser.add_argument("--rev-damp", type=float, default=0.22,
                     help="smorzamento acuti del riverbero (polo del passa-basso nel loop): "
                          "0.22 = quasi nessuno smorzamento, 0.60 = coda scura")
_parser.add_argument("--rev-rt60", type=float, default=28.0,
                     help="RT60 del riverbero in secondi")
_parser.add_argument("--rev-comb", type=int, default=24,
                     help="numero di comb del riverbero (piu' comb = modi piu' densi, meno pettine)")
_parser.add_argument("--rev-wet", type=float, default=1.0,
                     help="moltiplicatore del livello di riverbero (wet)")
_parser.add_argument("--ap-g", type=float, default=0.62,
                     help="guadagno degli allpass di diffusione (0 = nessuna diffusione)")
_parser.add_argument("--echo-fb", type=float, default=0.44,
                     help="retroazione dell'echo ping-pong")
_parser.add_argument("--echo-damp", type=float, default=0.42,
                     help="smorzamento acuti dell'echo (polo): 0.42 = brillante, 0.75 = scuro")
_parser.add_argument("--echo-mix", type=float, default=0.62,
                     help="quanto echo si somma al segnale diretto (0 = echo spento)")
_parser.add_argument("--echo-delay", type=float, default=None,
                     help="ritardo dell'echo in secondi (default = NOTE_LEN/2 = 2.875 s)")
_parser.add_argument("--tag", default="", help="etichetta aggiunta al nome del file di uscita")
_parser.add_argument("--only", default="all",
                     choices=["all", "pad", "mid", "sub", "high"],
                     help="isola uno strato per la diagnostica: pad, mid (4x), sub, high (acuti)")
_parser.add_argument("--detune-hz", type=float, default=None,
                     help="detune in Hz per il PAD (voci scostate di un numero fisso di Hz). "
                          "Il battimento all'armonico n vale n*detune_hz")
_parser.add_argument("--detune-hz-mid", type=float, default=None,
                     help="detune in Hz per lo strato MEDIO (4x). E' lo strato che produceva "
                          "il ronzio a 13,3 Hz: con 0.25 Hz l'8o armonico batte a 2 Hz")
_parser.add_argument("--vib-rate-mid", type=float, default=None,
                     help="frequenza del vibrato dello strato MEDIO in Hz (default 3.9). "
                          "Il riferimento ha movimento intorno a 1 Hz: 1.3 e' piu' calmo")
_parser.add_argument("--high-beat", type=float, default=1.1,
                     help="distanza in Hz tra le voci dell'accordo acuto. E' questa a "
                          "produrre il battimento: 1.1 Hz = pulsazione ogni 0.91 s")
_parser.add_argument("--high-voices", type=int, default=4,
                     help="numero di voci per nota dell'accordo acuto (1 = nessun battimento)")
_parser.add_argument("--chunk", type=float, default=None,
                     help="durata del blocco di render in secondi (default 2.0). "
                          "Serve a verificare se un artefatto dipende dal blocchaggio")
_parser.add_argument("--lp-pad", type=float, default=0.0,
                     help="passa-basso (Hz, 8o ordine) sullo strato pad; 0 = spento. "
                          "Toglie la zona 2-4 kHz dove nasce il rattle a 13 Hz")
_parser.add_argument("--lp-mid", type=float, default=0.0,
                     help="passa-basso (Hz, 8o ordine) sullo strato medio; 0 = spento")
_parser.add_argument("--rev-hp", type=float, default=160.0,
                     help="passa-alto (Hz, 4o ordine) sul SEND del riverbero; "
                          "0 = spento. Con RT60 28 s e un cambio di altezza ogni "
                          "5.75 s nel coda convivono 4-5 altezze diverse, che "
                          "battono fra loro a 16-22 Hz: e' il flutter del basso. "
                          "Tagliando il basso dal send il riverbero resta lungo "
                          "sugli acuti e il registro grave resta pulito.")
_parser.add_argument("--echo-hp", type=float, default=160.0,
                     help="passa-alto (Hz, 4o ordine) sul SEND dell'echo; 0 = spento")
_parser.add_argument("--xfade", type=float, default=1.6,
                     help="durata in secondi della sovrapposizione fra due note "
                          "consecutive di pad e sub (0 = comportamento classico, "
                          "sovrapposizione lunga). Con un valore > 0 attacco e "
                          "rilascio valgono esattamente --xfade e la nota dura "
                          "NOTE_LEN, cosi' le due envelope sommano a 1: nessun "
                          "buco di livello e la finestra in cui due altezze "
                          "diverse suonano insieme si riduce a --xfade secondi. "
                          "E' questo che toglie il flutter a 16 Hz del basso.")
_parser.add_argument("--detune-scale", type=float, default=1.0,
                     help="moltiplicatore del detune in cent di pad e voci medie. "
                          "Il battimento all'armonico n vale n*f*(2^(c/1200)-1): "
                          "per stare sotto i 3 Hz a 2.6 kHz serve c ~ 2 cent (scale ~0.22)")
_parser.add_argument("--sr", type=int, default=44100,
                     help="frequenza di campionamento in Hz (default 44100). "
                          "48000 evita il ricampionamento di Windows in shared mode, "
                          "che sui materiali a grande dinamica produce click irregolari. "
                          "Il brano NON cambia: cambia solo la griglia di campionamento.")
_args = _parser.parse_args()
PRESET = _args.preset
# --- frequenza di campionamento (fase 17) --------------------------------
# SR era una costante. Ora e' un parametro. Il punto delicato e' che TUTTO
# cio' che dipende da SR deve essere costruito DOPO questa riga: i 24 ritardi
# frazionari dei comb del riverbero (d*SR), gli 8 allpass diffusori, il ritardo
# dell'echo (round(delay_s*SR)), le normalizzazioni dei passa-alto/passa-basso
# su SR/2, i picchi di EQ del master, i periodi di drift e vibrato, la
# lunghezza dei blocchi di render. Nel file tutte queste costruzioni cadono
# dopo il parsing, quindi basta riassegnare SR qui. Verificato per misura,
# non per ipotesi: vedi il test 44100 vs 48000.
SR = int(_args.sr)
if SR < 8000 or SR > 384000:
    _parser.error("--sr deve stare fra 8000 e 384000 Hz")
# --- durata parametrica (fase 15) ----------------------------------------
# DUR e' la durata effettiva; _SCALE e' il fattore con cui riscalare le
# tabelle di automazione scritte su DUR_REF. _sc() applica il fattore.
DUR = float(_args.dur)
if DUR < 60.0:
    _parser.error("--dur deve essere almeno 60 secondi")
N_TOTAL = int(round(SR * DUR))
_SCALE = DUR / DUR_REF
# Il fade-in e' un tempo ASSOLUTO (un gesto, non una proporzione del brano).
# Va pero' limitato, altrimenti con durate molto corte cadrebbe dopo il primo
# punto della tabella e la renderebbe non monotona.
FADE_IN = max(2.0, float(_args.fade_in))
FADE_IN = min(FADE_IN, 0.15 * DUR)


def _sc(points):
    """Riscala le coordinate temporali di una tabella di automazione.

    Le tabelle sono scritte in secondi sulla durata di riferimento (1200 s).
    Con --dur 1800 ogni istante viene moltiplicato per 1.5, quindi il
    crescendo, il culmine a 2/3 e il calo finale cadono negli stessi punti
    RELATIVI del brano. Senza questo, allungando solo DUR il brano
    raggiungerebbe il minimo di dinamica a 20 minuti e resterebbe piatto
    per i 10 minuti successivi.
    """
    return [(float(p[0]) * _SCALE, float(p[1])) for p in points]


PROG = PRESETS[PRESET]["bass"]
CHORDS = PRESETS[PRESET]["chords"]
HIGH_LEVEL = 0.0 if _args.no_high else max(0.0, _args.high_level)
SEG_START = max(0.0, _args.start)
SEG_DUR = _args.seg                       # None = brano intero
REV_DAMP = _args.rev_damp
REV_RT60 = _args.rev_rt60
REV_COMB = _args.rev_comb
REV_WET = _args.rev_wet
AP_G = _args.ap_g
ECHO_FB = _args.echo_fb
ECHO_DAMP = _args.echo_damp
ECHO_MIX = _args.echo_mix
ECHO_DELAY = NOTE_LEN / 2.0 if _args.echo_delay is None else _args.echo_delay
TAG = _args.tag
DETUNE_HZ = _args.detune_hz
DETUNE_HZ_MID = _args.detune_hz_mid
VIB_RATE_MID = 3.9 if _args.vib_rate_mid is None else float(_args.vib_rate_mid)
HIGH_BEAT = float(_args.high_beat)
HIGH_VOICES = max(1, int(_args.high_voices))
if _args.chunk is not None:
    CHUNK = float(_args.chunk)
DETUNE_SCALE = float(_args.detune_scale)
ONLY = _args.only
LP_PAD = float(_args.lp_pad)
LP_MID = float(_args.lp_mid)
XFADE = max(0.0, float(_args.xfade))
REV_HP = max(0.0, float(_args.rev_hp))
ECHO_HP = max(0.0, float(_args.echo_hp))
_base = "ambient_drone_20min_v4" + ("" if PRESET == "A" else f"_{PRESET}")
if _args.out:
    OUT_PATH = _args.out
elif SEG_DUR is None:
    OUT_PATH = _base + (f"_{TAG}" if TAG else "") + ".wav"
else:
    OUT_PATH = (f"test_{int(SEG_DUR)}s_{PRESET}_"
                + ("senza_acuti" if HIGH_LEVEL == 0.0 else f"acuti{HIGH_LEVEL:g}")
                + (f"_{TAG}" if TAG else "") + ".wav")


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
                 breath=0.0, drift=1.2e-4, drift_period=300.0,
                 detune_hz=None):
        self.t0 = t0
        self.freq = freq
        self.dur = dur
        self.gain = gain
        self.table = table
        self.voices = voices
        self.detune = detune / 1200.0
        # detune in Hz: se attivo, le voci sono scostate di un numero FISSO di Hz.
        # Il battimento vale allora lo stesso a ogni armonico (lento e regolare),
        # invece di crescere con la frequenza fino alla zona di roughness.
        self.detune_hz = detune_hz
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
        # Fase iniziale CASUALE per ogni voce dell'unisono (fase 13).
        # Con tutte le voci a fase 0 l'unisono e' perfettamente coerente
        # all'attacco: la somma delle voci parte al massimo e poi crolla a
        # quasi zero entro ~0.35 s. Misurato: profondita' di modulazione
        # 49.1 dB con nulli a 0.012 (cioe' un buco). Si sente come un "bump"
        # sull'attacco seguito da un vuoto: il glitch percepito come click.
        # Con fasi iniziali casuali la profondita' scende a 24.3 dB (il
        # riferimento sta a 25 dB) e i nulli spariscono (minimo 0.149).
        # Il seme dipende da frequenza e t0, quindi il render e' riproducibile.
        _rs = np.random.default_rng((int(abs(freq) * 1000.0) + int(t0 * 7919)) % (2 ** 31))
        self.phases = [float(_rs.uniform(0.0, 2.0 * np.pi)) for _ in range(voices)]
        self.offsets = [((k - (voices - 1) / 2.0) * self.detune) for k in range(voices)]
        if detune_hz is not None:
            self.off_hz = [((k - (voices - 1) / 2.0) * float(detune_hz)) for k in range(voices)]
        else:
            self.off_hz = None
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
            if self.off_hz is not None:
                base = self.freq + self.off_hz[k]
            else:
                base = self.freq * (2.0 ** self.offsets[k])
            inst = base * (1.0 + vib + self.drift *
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

    BUG CORRETTO (fase 12). La versione precedente leggeva il campione per
    l'interpolazione frazionaria con `buf[idx-1]`, ma lavorava a blocchi di
    Di+1 campioni scrivendo il buffer DOPO averlo letto tutto: per ogni
    campione del blocco tranne il primo, `buf[idx-1]` era una posizione che
    il blocco stava per scrivere, quindi conteneva un valore VECCHIO. Il
    risultato era un filtro diverso da quello voluto, con una discontinuita'
    a ogni confine di blocco interno (e quindi a ogni confine di chunk da 2 s).
    Ora le letture usano un indice di ritardo esplicito (pos - D), che cade
    sempre nel PASSATO, e il buffer e' abbastanza lungo da non far mai
    sovrapporre letture e scritture. Verificato identico a un riferimento
    campione-per-campione (differenza < 1e-13).
    """

    def __init__(self, d, rt60, damp=0.35):
        self.D = d * SR
        self.Di = max(1, int(np.floor(self.D)))
        self.fr = self.D - self.Di
        self.M = 2 * self.Di + 8          # storico sufficiente: letture != scritture
        self.buf = np.zeros(self.M)
        self.pos = 0
        self.damp = _pole(damp)          # stesso taglio a qualunque --sr
        self.g = 10.0 ** (-3.0 * d / rt60)
        self.zi = np.zeros(1)

    def process(self, x):
        n = len(x)
        out = np.empty(n)
        i = 0
        while i < n:
            k = min(self.Di, n - i)
            rd = (self.pos + np.arange(k) - self.D) % self.M
            i0 = np.floor(rd).astype(np.int64)
            f = rd - i0
            dly = self.buf[i0] * (1.0 - f) + self.buf[(i0 + 1) % self.M] * f
            y = x[i:i + k] + self.g * dly
            z, self.zi = lfilter([1.0 - self.damp], [1.0, -self.damp], y, zi=self.zi)
            self.buf[(self.pos + np.arange(k)) % self.M] = z
            self.pos = (self.pos + k) % self.M
            out[i:i + k] = y
            i += k
        return out


class FracAllpass:
    """Allpass con ritardo frazionario: diffonde senza colorare.

    Stesso bug e stessa correzione del DampedComb (vedi sopra): prima leggeva
    `buf[idx-1]`, cioe' una posizione che il blocco corrente stava per
    scrivere. Era questa la sorgente principale del "ronzio metallico" che
    pulsava a ogni confine di blocco.
    """

    def __init__(self, d, g=0.62):
        self.D = d * SR
        self.Di = max(1, int(np.floor(self.D)))
        self.fr = self.D - self.Di
        self.M = 2 * self.Di + 8
        self.buf = np.zeros(self.M)
        self.pos = 0
        self.g = g

    def process(self, x):
        n = len(x)
        out = np.empty(n)
        i = 0
        while i < n:
            k = min(self.Di, n - i)
            rd = (self.pos + np.arange(k) - self.D) % self.M
            i0 = np.floor(rd).astype(np.int64)
            f = rd - i0
            dly = self.buf[i0] * (1.0 - f) + self.buf[(i0 + 1) % self.M] * f
            y = -self.g * x[i:i + k] + dly
            self.buf[(self.pos + np.arange(k)) % self.M] = x[i:i + k] + self.g * y
            self.pos = (self.pos + k) % self.M
            out[i:i + k] = y
            i += k
        return out


class Reverb:
    """24 comb smorzati + 8 allpass di diffusione, ritardi sparsi non armonici."""

    N_COMB = 24
    DAMP = 0.22

    N_COMB = 24
    DAMP = 0.22

    def __init__(self, rt60=28.0, spread=0.0040, n_comb=None, damp=None, ap_g=0.62):
        self.N_COMB = self.N_COMB if n_comb is None else int(n_comb)
        self.DAMP = self.DAMP if damp is None else float(damp)
        self.AP_G = float(ap_g)
        rng = np.random.default_rng(7)
        base = np.linspace(0.029, 0.093, self.N_COMB)
        jit = rng.uniform(-0.0018, 0.0018, self.N_COMB)
        self.cL = [DampedComb(d, rt60, self.DAMP) for d in base + jit]
        self.cR = [DampedComb(d, rt60, self.DAMP)
                   for d in base * (1.0 + spread) + jit * 1.37]
        # diffusione in ingresso: rende densa l'eco nei primi millisecondi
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


class PingPong:
    """Echo ping-pong con VERO passa-basso a una polo nel loop.

    Prima del fix lo "smorzamento" era un blend a blocchi:
        lpL = damp*lpL_blocco_precedente + (1-damp)*dL
    che non filtrava nulla (mescolava due blocchi da 2 s) e per giunta
    abbassava il guadagno per passata a ~0.255 invece di 0.44. Risultato:
    ripetizioni poche ma tutte a piena banda, cioe' brillanti e "metalliche".
    Ora il filtro e' applicato campione per campione con stato persistente.
    """

    def __init__(self, delay_s=2.875, fb=0.42, damp=0.45):
        self.D = int(round(delay_s * SR))
        self.fb = fb
        self.damp = _pole(damp)          # stesso taglio a qualunque --sr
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
            # filtro passa-basso a una polo, stato continuo tra i blocchi
            lpL, self.ziL = lfilter([1.0 - self.damp], [1.0, -self.damp], dL, zi=self.ziL)
            lpR, self.ziR = lfilter([1.0 - self.damp], [1.0, -self.damp], dR, zi=self.ziR)
            self.bL[idx] = R[i:i + k] + self.fb * lpL
            self.bR[idx] = L[i:i + k] + self.fb * lpR
            self.pos = (self.pos + k) % self.D
            i += k
        return outL, outR


# ----------------------------------------------------------------------
# costruzione delle note: progressione C2 -> G1 -> A1 -> F1 ogni 5.75 s
# ----------------------------------------------------------------------
# Dinamica (fase 16). Prima la tabella era
#     (0, 0.0), (240, 0.55), (480, 0.85), (780, 1.0), (1020, 0.80), (1200, 0.35)
# cioe' il brano arrivava a 0.55 (circa -5 dB) solo dopo QUATTRO minuti: i
# primi 240 s risultavano molto piu' bassi del resto (misurato: primi 20 s a
# -74.8 dBFS, -30 dBFS solo dopo ~180 s). Ora il livello di regime si
# raggiunge in FADE_IN secondi (default 15) e da li' parte l'arco del brano,
# che resta invariato: 0.65 all'inizio, 1.0 al culmine a 780 s, 0.35 alla fine.
# Il picco globale non cambia, perche' resta quello del culmine a dyn = 1.0.
#
# Il fade-in NON e' piu' dentro questa tabella. La prima versione della fase 16
# faceva partire la dinamica da 0 e la portava a 0.65 in FADE_IN secondi, ma la
# dinamica e' valutata una volta per nota, all'istante t0 della nota: con
# dyn(0) = 0 la PRIMA nota usciva muta, e siccome le note sono distanziate di
# NOTE_LEN = 5.75 s il file cominciava con 5.75 s di silenzio digitale esatto
# (misurato: campioni tutti a zero fino a 5.75 s). In piu' il fade-in veniva
# applicato due volte, perche' il render ha gia' il suo fade: due rampe in
# cascata, quindi un ingresso piu' lento del richiesto.
# Ora la tabella parte direttamente dal livello di regime e l'unico fade-in e'
# quello del render, lungo esattamente FADE_IN.
_DYN_ARC = [(240, 0.72), (480, 0.85), (780, 1.0), (1020, 0.80), (1200, 0.35)]
_DYN_TABLE = [(0.0, 0.65)] + _sc(_DYN_ARC)
notes = []
sub_notes = []
mid_notes = []
high_notes = []
n_notes = int(DUR / NOTE_LEN)
for i in range(n_notes):
    t0 = i * NOTE_LEN
    f = PROG[i % 4]
    # dinamica: livello di regime in FADE_IN secondi, poi l'arco del brano
    dyn = smooth_env(np.array([t0]), _DYN_TABLE)[0]
    # ogni tanto una nota resta piu' a lungo (respiro)
    dur = NOTE_LEN + 0.35
    if i % 16 == 7:
        dur = NOTE_LEN * 2.0
    # --- modalita' CROSSFADE (fase 14) -------------------------------------
    # Problema misurato: con la sovrapposizione classica la nota vecchia e'
    # ancora a LIVELLO PIENO quando entra la nuova. Due altezze diverse dentro
    # la stessa banda critica (a 50 Hz la banda critica e' larga ~30-100 Hz)
    # producono una modulazione di ampiezza alla loro differenza: 65.41 - 49.00
    # = 16.4 Hz, cioe' 16 impulsi al secondo. Misurato sullo strato sub:
    # profondita' MEDIANA 8.1 dB (massimo 13.2) contro 0.30 dB del riferimento.
    # Si sente come un flutter/raspio continuo nel registro grave.
    # Rimedio: attacco = rilascio = XFADE e durata = NOTE_LEN. Le due envelope
    # (smoothstep e il suo complemento) sommano esattamente a 1, quindi il
    # livello totale resta costante: nessun buco, nessun rigonfiamento. La
    # finestra in cui le due altezze convivono scende da ~3 s a XFADE.
    if XFADE > 0.0:
        _pad_a = _pad_r = XFADE
        _pad_d = NOTE_LEN * (2.0 if i % 16 == 7 else 1.0)
        _sub_a = _sub_r = XFADE
        _sub_d = NOTE_LEN * (2.0 if i % 16 == 7 else 1.0)
        # la nota lunga copre gia' il posto della successiva: crearla anche
        # quella successiva rimetterebbe due altezze insieme per 5.75 s.
        _skip_pad_sub = (i % 16 == 8)
    else:
        _pad_a, _pad_r, _pad_d = 1.6, 2.6, dur
        _sub_a, _sub_r, _sub_d = 2.4, 4.0, dur + 0.5
        _skip_pad_sub = False
    # Detune in Hz invece che in cent (fase 14). Con il detune in cent lo
    # scostamento fra le voci e' proporzionale alla frequenza, quindi il
    # BATTIMENTO cresce con l'armonico: 9 cent a 65 Hz sono 0.34 Hz (lento,
    # piacevole) ma a 2159 Hz sono 11.2 Hz, e 11 cent sull'8o armonico dello
    # strato medio (2093 Hz) sono 13.3 Hz. La zona 10-40 Hz e' quella della
    # ROUGHNESS: si sente come un ronzio/tick veloce, 13 impulsi al secondo.
    # Il valore scelto riproduce ESATTAMENTE l'apertura attuale sul
    # fondamentale -- f*(2^(cent/1200)-1) -- quindi il carattere del registro
    # grave non cambia, ma ogni armonico batte alla stessa velocita' lenta.
    _dh_pad = f * (2.0 ** (9.0 * DETUNE_SCALE / 1200.0) - 1.0)
    _dh_mid = (f * 4.0) * (2.0 ** (11.0 * DETUNE_SCALE / 1200.0) - 1.0)
    if not _skip_pad_sub:
        notes.append(Note(t0, f, _pad_d, 0.52 * dyn, TAB_MAIN, voices=5,
                          detune=9.0 * DETUNE_SCALE,
                          attack=_pad_a, release=_pad_r,
                          vib_rate=4.6, vib_depth=0.0026,
                          vib_delay=0.9, pan_spread=0.45,
                          breath=0.0, drift=1.2e-4, drift_period=310.0,
                          detune_hz=_dh_pad if DETUNE_HZ is None else DETUNE_HZ))
    # strato intermedio a 4x (stessa classe di nota): e' questo che rende
    # "pad" il suono al posto del rumore a banda larga
    mid_notes.append(Note(t0 + 0.20, f * 4.0, dur * 1.15, 0.080 * dyn, TAB_MAIN,
                          voices=3, detune=11.0 * DETUNE_SCALE, attack=3.2, release=4.2,
                          vib_rate=VIB_RATE_MID, vib_depth=0.0030, vib_delay=1.4,
                          pan_spread=0.72, drift=1.8e-4, drift_period=265.0,
                          detune_hz=_dh_mid if DETUNE_HZ_MID is None else DETUNE_HZ_MID))
    if not _skip_pad_sub:
        sub_notes.append(Note(t0, f, _sub_d, 0.10 * dyn, TAB_SUB, voices=1,
                              detune=0.0, attack=_sub_a, release=_sub_r,
                              vib_rate=0.0,
                              vib_depth=0.0, pan_center=0.0, drift=0.8e-4,
                              drift_period=420.0))
        # ottava sotto: da' il "corpo" grave che nel riferimento sta nei 20-40 Hz
        sub_notes.append(Note(t0, f * 0.5, _sub_d, 0.007 * dyn, TAB_SUB, voices=1,
                              detune=0.0, attack=_sub_a, release=_sub_r,
                              vib_rate=0.0,
                              vib_depth=0.0, pan_center=0.0, drift=0.5e-4,
                              drift_period=520.0))
    # Voce acuta: accordo del preset scelto, timbro "flauto" (FluteNote).
    # Il livello e' normalizzato sul numero di note, cosi' preset con piu' note
    # non risultano piu' forti di quelli con meno.
    chord = CHORDS[i % 4]
    norm = np.sqrt(4.0 / len(chord))
    hg = HIGH_GAIN * HIGH_LEVEL * norm * dyn * float(smooth_env(np.array([t0]),
                                                   _sc([(0, 0.0), (118, 0.0), (150, 1.0)]))[0])
    for _j, (_ratio, _cg) in (enumerate(chord) if HIGH_LEVEL > 0.0 else []):
        _sp = 0.62 + 0.34 * ((_j * 0.618) % 1.0)          # pan diverso per ogni nota
        high_notes.append(FluteNote(t0 + 0.55, f * _ratio, dur * 0.85, hg * _cg,
                                    voices=HIGH_VOICES, beat_hz=HIGH_BEAT,
                                    attack=2.2, release=4.5,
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
# --- selezione degli strati (per la diagnostica) -------------------------
_GROUPS = []
if ONLY in ("all", "pad"):
    _GROUPS.append((notes, LP_PAD))
if ONLY in ("all", "sub"):
    _GROUPS.append((sub_notes, 0.0))
if ONLY in ("all", "mid"):
    _GROUPS.append((mid_notes, LP_MID))
_HIGH_NOTES = high_notes if ONLY in ("all", "high") else []
# Filtro passa-basso opzionale per singolo strato (fase 14). Serve a togliere
# la zona 2-4 kHz a pad e voci medie, dove gli armonici alti di due note
# sovrapposte si scontrano (65.41x32 = 2093 Hz contro 49.00x43 = 2107 Hz,
# differenza 13.9 Hz) e producono una modulazione di ampiezza a 13 Hz, cioe'
# 13 impulsi al secondo: si sente come un rattle/tick veloce. Gli acuti
# restano accesi e coprono quella zona con un timbro morbido (vibrato 5.7 Hz).
_GRP = []
for _g, _fc in _GROUPS:
    if _fc and _fc > 0.0:
        _sos = butter(8, min(_fc, SR / 2 - 200) / (SR / 2), "low", output="sos")
        _GRP.append([_g, _sos, np.zeros((_sos.shape[0], 2)),
                     np.zeros((_sos.shape[0], 2))])
    else:
        _GRP.append([_g, None, None, None])

out_path = OUT_PATH
wav = wave.open(out_path, "wb")
wav.setnchannels(2)
wav.setsampwidth(2)
wav.setframerate(SR)

rev = Reverb(rt60=REV_RT60, spread=0.0055, n_comb=REV_COMB, damp=REV_DAMP, ap_g=AP_G)
echo = PingPong(delay_s=ECHO_DELAY, fb=ECHO_FB, damp=ECHO_DAMP)
_HP_SOS = butter(2, 2200.0 / (SR / 2.0), "low", output="sos")
_hl_zi = np.zeros((_HP_SOS.shape[0], 2))
_hr_zi = np.zeros((_HP_SOS.shape[0], 2))
# --- passa-alto sul send di riverbero ed echo (fase 14) --------------------
# Il riverbero ha RT60 28 s mentre l'altezza del basso cambia ogni 5.75 s:
# nella coda convivono 4-5 altezze diverse, che battendo fra loro producono
# una modulazione a 16-22 Hz nel registro grave (misurata: 8.1 dB di
# profondita' mediana contro 0.30 dB del riferimento). Tagliando il basso dal
# SEND il riverbero resta lungo e ampio sugli strati medio/acuto, ma il basso
# non entra piu' nella coda e resta pulito.
_REV_SOS = _ECHO_SOS = None
_rz_l = _rz_r = _ez_l = _ez_r = None
if REV_HP > 0.0:
    _REV_SOS = butter(4, min(REV_HP, SR / 2 - 200) / (SR / 2), "high", output="sos")
    _rz_l = np.zeros((_REV_SOS.shape[0], 2))
    _rz_r = np.zeros((_REV_SOS.shape[0], 2))
if ECHO_HP > 0.0:
    _ECHO_SOS = butter(4, min(ECHO_HP, SR / 2 - 200) / (SR / 2), "high", output="sos")
    _ez_l = np.zeros((_ECHO_SOS.shape[0], 2))
    _ez_r = np.zeros((_ECHO_SOS.shape[0], 2))
peak = 0.0
n_chunk = int(round(CHUNK * SR))
chunk_i = 0
# Finestra di test: si renderizza la STESSA linea temporale del brano da 20 min
# (stessi accordi, stessa dinamica) ma solo per SEG_DUR secondi. Prima della
# finestra c'e' un pre-riscaldamento scartato, cosi' echo e riverbero (RT60 28 s)
# partono con la coda gia' piena invece che vuota.
if SEG_DUR is None:
    SEG_START = 0.0
    pos, END, KEEP_FROM = 0, N_TOTAL, 0.0
else:
    WARM = min(SEG_START, 40.0)
    pos = int(round((SEG_START - WARM) * SR))
    END = min(N_TOTAL, int(round((SEG_START + SEG_DUR) * SR)))
    KEEP_FROM = SEG_START
n_chunks = int(np.ceil((END - pos) / n_chunk))

while pos < END:
    n = min(n_chunk, END - pos)
    n_adv = n
    t = (pos + np.arange(n)) / SR

    L = np.zeros(n)
    R = np.zeros(n)
    for _it in _GRP:
        grp, _sos, _zl, _zr = _it
        gl = np.zeros(n)
        gr = np.zeros(n)
        for nt in grp:
            if nt.t0 < t[-1] + 0.1 and nt.end > t[0] - 0.1:
                # Si renderizzano SOLO i campioni che cadono dentro la vita della
                # nota. La fase viene accumulata campione per campione a partire
                # dal primo campione >= t0, quindi il riferimento di fase e'
                # sempre t0 e non il bordo del blocco: il risultato non dipende
                # piu' dalla dimensione dei blocchi (bug fase 12).
                m = (t >= nt.t0) & (t < nt.end)
                if not m.any():
                    continue
                l, r = nt.render(t[m])
                gl[m] += l
                gr[m] += r
        if _sos is not None:
            gl, _it[2] = sosfilt(_sos, gl, zi=_it[2])
            gr, _it[3] = sosfilt(_sos, gr, zi=_it[3])
        L += gl
        R += gr

    # voce acuta: resa separata e poi filtrata. Il passa-basso a 2.2 kHz le
    # toglie l'asprezza nel registro 1-4 kHz, dove l'orecchio e' piu' sensibile
    # ed era il punto in cui il tono suonava "metallico".
    HL = np.zeros(n)
    HR = np.zeros(n)
    for nt in _HIGH_NOTES:
        if nt.t0 < t[-1] + 0.1 and nt.end > t[0] - 0.1:
            m = (t >= nt.t0) & (t < nt.end)
            if not m.any():
                continue
            l, r = nt.render(t[m])
            HL[m] += l
            HR[m] += r
    HL, _hl_zi = sosfilt(_HP_SOS, HL, zi=_hl_zi)
    HR, _hr_zi = sosfilt(_HP_SOS, HR, zi=_hr_zi)
    L += HL
    R += HR

    # NESSUN rumore aggiunto. Il rumore a banda larga, in qualunque banda lo si
    # metta, viene percepito come "soffio" separato dal pad: e' stato rimosso
    # del tutto. La naturalezza la danno l'accordo acuto e il detune, non il hiss.

    # echo ping-pong (prima del riverbero)
    if _ECHO_SOS is not None:
        _sl, _ez_l = sosfilt(_ECHO_SOS, L, zi=_ez_l)
        _sr, _ez_r = sosfilt(_ECHO_SOS, R, zi=_ez_r)
    else:
        _sl, _sr = L, R
    el, er = echo.process(_sl, _sr)
    L = L + ECHO_MIX * el
    R = R + ECHO_MIX * er

    # riverbero: wet alto e crescente
    wet = REV_WET * smooth_env(t, _sc([(0, 0.34), (300, 0.40), (600, 0.46),
                                       (900, 0.50), (1080, 0.45), (1200, 0.40)]))
    if _REV_SOS is not None:
        _rl, _rz_l = sosfilt(_REV_SOS, L, zi=_rz_l)
        _rr, _rz_r = sosfilt(_REV_SOS, R, zi=_rz_r)
    else:
        _rl, _rr = L, R
    wl, wr = rev.process(_rl, _rr)
    L = L + wet * wl
    R = R + wet * wr

    fade = np.ones(n)
    # Il fade-in del render e' l'UNICO fade-in del brano: la sua durata e'
    # FADE_IN (default 15 s). Prima era min(8, FADE_IN) perche' la dinamica
    # faceva gia' la sua rampa; ora che la dinamica parte dal livello di
    # regime, se qui restasse 8 s il brano andrebbe a regime in 8 s e
    # --fade-in non avrebbe piu' effetto.
    _fi_dur = FADE_IN
    fi = t < _fi_dur
    fade[fi] = 0.5 - 0.5 * np.cos(np.pi * t[fi] / _fi_dur)
    fo = t > (DUR - 14.0)
    fade[fo] = 0.5 + 0.5 * np.cos(np.pi * (t[fo] - (DUR - 14.0)) / 14.0)
    L = master_eq(L, 0) * fade * MASTER
    R = master_eq(R, 1) * fade * MASTER

    if SEG_DUR is not None:
        # dissolvenza di 1.5 s ai due bordi della finestra di test
        ts = t - SEG_START
        edge = np.clip(ts / 1.5, 0.0, 1.0) * np.clip((SEG_DUR - ts) / 1.5, 0.0, 1.0)
        edge = edge * edge * (3.0 - 2.0 * edge)
        L = L * edge
        R = R * edge
        keep = t >= KEEP_FROM - 1e-9
        if not keep.any():          # chunk di solo riscaldamento: niente da scrivere
            pos += n_adv
            chunk_i += 1
            continue
        L = L[keep]
        R = R[keep]
        n = int(keep.sum())

    peak = max(peak, float(np.max(np.abs(L))), float(np.max(np.abs(R))))

    # dither TPDF: senza, la quantizzazione a 16 bit produce distorsione
    # correlata col segnale (granulosita' udibile nei passaggi pianissimo)
    L = L + 0.5 * (rng.random(n) - rng.random(n)) / 32767.0
    R = R + 0.5 * (rng.random(n) - rng.random(n)) / 32767.0

    stereo = np.empty(2 * n, dtype=np.int16)
    stereo[0::2] = np.clip(np.round(L * 32767.0), -32768, 32767).astype(np.int16)
    stereo[1::2] = np.clip(np.round(R * 32767.0), -32768, 32767).astype(np.int16)
    wav.writeframes(stereo.tobytes())

    pos += n_adv
    chunk_i += 1
    if chunk_i % 60 == 0 or chunk_i == n_chunks:
        print(f"  {pos / SR:7.1f}s / {END / SR:.0f}s  peak={peak:.3f}", flush=True)

wav.close()
_dur_out = (N_TOTAL if SEG_DUR is None else (END - int(round(SEG_START * SR)))) / SR
print(f"OK -> {out_path}  durata={_dur_out:.3f}s  peak={peak:.4f}")

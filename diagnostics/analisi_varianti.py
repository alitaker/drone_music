#!/usr/bin/env python3
"""Confronto delle varianti di riverbero/echo sul brano vero (non sull'impulso).

Tre indicatori di "metallicita'":
  1. PICCO_1_6k : quanti bin nella banda 1-6 kHz superano di >10 dB la mediana
                  locale. Un riverbero metallico e' fatto di risonanze strette,
                  quindi molti picchi isolati.
  2. HF_REL     : energia sopra 4 kHz rispetto al totale (dB). Coda brillante
                  = piu' energia in alto.
  3. SHIMMER    : profondita' di modulazione (dB) della banda 2-8 kHz tra 0.3 e
                  8 Hz. Il "fruscio metallico" e' un tremolio veloce degli acuti.
"""
import sys
import wave
import numpy as np

SR = 44100


def load(path):
    with wave.open(path, "rb") as w:
        n = w.getnframes()
        ch = w.getnchannels()
        raw = w.readframes(n)
    x = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768.0
    if ch == 2:
        x = x.reshape(-1, 2)
    else:
        x = x.reshape(-1, 1)
    return x


def picchi_1_6k(mono):
    """Frazione di bin 1-6 kHz che sono massimi locali >10 dB sopra la mediana."""
    n = 1 << 18
    seg = mono[:n] if len(mono) >= n else np.pad(mono, (0, n - len(mono)))
    S = 20 * np.log10(np.abs(np.fft.rfft(seg * np.hanning(n))) + 1e-12)
    f = np.fft.rfftfreq(n, 1 / SR)
    m = (f >= 1000) & (f <= 6000)
    Sd = S[m]
    k = 401
    med = np.array([np.median(Sd[max(0, i - k // 2):i + k // 2 + 1])
                    for i in range(0, len(Sd), 1)])
    loc = np.zeros(len(Sd), dtype=bool)
    loc[1:-1] = (Sd[1:-1] > Sd[:-2]) & (Sd[1:-1] > Sd[2:])
    strong = loc & ((Sd - med) > 10.0)
    return 100.0 * strong.sum() / max(1, loc.sum()), float(np.median(Sd - med))


def hf_rel(mono):
    n = 1 << 18
    seg = mono[:n] if len(mono) >= n else np.pad(mono, (0, n - len(mono)))
    S = np.abs(np.fft.rfft(seg * np.hanning(n))) ** 2
    f = np.fft.rfftfreq(n, 1 / SR)
    tot = S[f > 50].sum()
    hi = S[f > 4000].sum()
    return 10 * np.log10(hi / (tot + 1e-20) + 1e-20)


def shimmer(mono):
    """Profondita' di modulazione della banda 2-8 kHz, 0.3-8 Hz, in dB."""
    from scipy.signal import butter, sosfilt
    sos = butter(4, [2000 / (SR / 2), 8000 / (SR / 2)], btype="band", output="sos")
    y = sosfilt(sos, mono)
    # inviluppo a ~20 ms
    w = 882
    env = np.sqrt(np.convolve(y ** 2, np.ones(w) / w, mode="same"))[::441]
    env = env[env > 1e-9]
    if len(env) < 64:
        return np.nan
    db = 20 * np.log10(env)
    db -= np.median(db)
    # spettro dell'inviluppo
    e = db - db.mean()
    S = np.abs(np.fft.rfft(e * np.hanning(len(e))))
    f = np.fft.rfftfreq(len(e), 441 / SR)
    m = (f >= 0.3) & (f <= 8.0)
    return float(20 * np.log10(S[m].max() / (np.median(S[m]) + 1e-12) + 1e-12))


def bands(mono):
    n = 1 << 18
    seg = mono[:n] if len(mono) >= n else np.pad(mono, (0, n - len(mono)))
    S = np.abs(np.fft.rfft(seg * np.hanning(n))) ** 2
    f = np.fft.rfftfreq(n, 1 / SR)
    edges = [31.5, 63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000]
    out = []
    for a, b in zip(edges[:-1], edges[1:]):
        m = (f >= a) & (f < b)
        out.append(10 * np.log10(S[m].sum() + 1e-20))
    return np.array(out)


def main(paths):
    print(f"{'file':<26}{'picchi%':>9}{'med.dB':>8}{'HF>4k':>8}{'shimmer':>9}{'RMS':>8}")
    print("-" * 70)
    res = {}
    for p in paths:
        x = load(p)
        mono = x.mean(axis=1)
        pc, md = picchi_1_6k(mono)
        hf = hf_rel(mono)
        sh = shimmer(mono)
        rms = 20 * np.log10(np.sqrt(np.mean(mono ** 2)) + 1e-12)
        res[p] = (bands(mono), pc, hf, sh)
        print(f"{p:<26}{pc:9.1f}{md:8.1f}{hf:8.1f}{sh:9.1f}{rms:8.1f}")

    # tabella bande relative al primo file
    print("\nDifferenza per banda d'ottava rispetto a " + paths[0] + " (dB):")
    edges = ["32", "63", "125", "250", "500", "1k", "2k", "4k", "8k", "16k"]
    print(f"{'file':<26}" + "".join(f"{e:>7}" for e in edges))
    b0 = res[paths[0]][0]
    for p in paths:
        d = res[p][0] - b0
        print(f"{p:<26}" + "".join(f"{v:+7.1f}" for v in d))
    return res


if __name__ == "__main__":
    main(sys.argv[1:])

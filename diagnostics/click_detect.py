#!/usr/bin/env python3
"""Rilevatore di click robusto: cerca IMPULSI ISOLATI, non contenuto in alta frequenza.

Un click e' un picco della derivata seconda molto piu' grande dei vicini.
Il rapporto |d2[i]| / mediana(|d2| intorno a i) e' insensibile al livello e al
contenuto spettrale: vale ~1-3 per musica normale, >10 per un click.
"""
import numpy as np, wave, sys

def analyse(path, win_ms=6.0):
    w = wave.open(path, "rb")
    sr, nch = w.getframerate(), w.getnchannels()
    nfr = w.getnframes()
    # carica tutto in float32 a blocchi per non esplodere in RAM
    out = np.empty((nfr, nch), dtype=np.float32)
    p = 0
    while p < nfr:
        raw = w.readframes(min(sr * 30, nfr - p))
        if not raw:
            break
        a = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
        a = a.reshape(-1, nch)
        out[p:p + len(a)] = a
        p += len(a)
    w.close()

    hw = int(win_ms / 1000.0 * sr)
    worst = []
    for ch in range(nch):
        x = out[:, ch].astype(np.float64)
        d2 = np.abs(np.diff(x, n=2))
        # mediana mobile come riferimento locale (finestra ~12 ms)
        step = hw
        for i0 in range(0, len(d2) - step, step):
            seg = d2[i0:i0 + step]
            ref = np.median(seg) + 1e-9
            j = int(np.argmax(seg))
            worst.append((seg[j] / ref, (i0 + j) / sr, ch))
    worst.sort(key=lambda z: -z[0])
    return worst, sr, nfr

for path in sys.argv[1:]:
    worst, sr, nfr = analyse(path)
    ratios = np.array([r for r, _, _ in worst])
    print(f"\n{path}   ({nfr/sr:.1f}s)")
    print(f"  rapporto impulso/mediana: mediana={np.median(ratios):.1f}  "
          f"99%={np.percentile(ratios,99):.1f}  max={ratios.max():.1f}")
    n_bad = int((ratios > 8).sum())
    print(f"  impulsi con rapporto > 8 (candidati click): {n_bad} su {len(ratios)} finestre")
    for r, t, ch in worst[:5]:
        print(f"    t={t:8.2f}s  canale {ch}  rapporto {r:6.1f}")

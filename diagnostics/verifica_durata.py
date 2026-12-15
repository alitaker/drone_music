#!/usr/bin/env python3
"""Verifica che le automazioni siano davvero INVARIANTI per scala.

Se la durata e' parametrica in modo corretto, il valore di ogni automazione
(volume, dinamica, wet del riverbero, ingresso degli acuti) allo stesso
PUNTO RELATIVO del brano deve essere identico per qualunque durata.
Qui si confronta DUR=1200 (originale) con DUR=1800, 900 e 600.
"""
import numpy as np

DUR_REF = 1200.0

DYN = [(0, 0.0), (780 / 1200, 1.0), (1020 / 1200, 0.80), (1.0, 0.35)]
DYN = [(0, 0.0), (240, 0.55), (480, 0.85), (780, 1.0), (1020, 0.80), (1200, 0.35)]
WET = [(0, 0.34), (300, 0.40), (600, 0.46), (900, 0.50), (1080, 0.45), (1200, 0.40)]
HIGH = [(0, 0.0), (118, 0.0), (150, 1.0)]


def smooth_env(t, points):
    times = np.array([p[0] for p in points], dtype=np.float64)
    vals = np.array([p[1] for p in points], dtype=np.float64)
    idx = np.clip(np.searchsorted(times, t, side="right") - 1, 0, len(times) - 2)
    t0, t1 = times[idx], times[idx + 1]
    v0, v1 = vals[idx], vals[idx + 1]
    u = np.clip((t - t0) / np.maximum(t1 - t0, 1e-9), 0.0, 1.0)
    s = u * u * (3.0 - 2.0 * u)
    return v0 + (v1 - v0) * s


def sc(points, dur):
    k = dur / DUR_REF
    return [(p[0] * k, p[1]) for p in points]


def main():
    frazioni = np.array([0.0, 0.1, 0.25, 0.4, 0.5, 0.65, 0.75, 0.9, 1.0])
    print("Valori delle automazioni allo stesso punto RELATIVO del brano\n")
    for nome, tab in (("dinamica", DYN), ("wet riverbero", WET),
                      ("ingresso acuti", HIGH)):
        print(f"--- {nome} ---")
        print(f"{'frazione':>9}" + "".join(f"{d:>10.0f}s" for d in
                                           (600, 900, 1200, 1800, 2400)))
        for f in frazioni:
            riga = f"{f:9.2f}"
            for dur in (600, 900, 1200, 1800, 2400):
                v = smooth_env(np.array([f * dur]), sc(tab, dur))[0]
                riga += f"{v:10.4f}"
            print(riga)
        # controllo di invarianza: per ogni frazione, i valori ottenuti con
        # durate diverse devono coincidere fra loro
        ok = True
        for f in frazioni:
            vals = [smooth_env(np.array([f * d]), sc(tab, d))[0]
                    for d in (600, 900, 1200, 1800, 2400)]
            if max(vals) - min(vals) > 1e-12:
                ok = False
        print(f"  invarianza per scala: {'OK' if ok else 'FALLITA'}\n")

    print("--- coerenza con NOTE_LEN ---")
    for dur in (600, 900, 1200, 1800, 2400):
        n = int(dur / 5.75)
        print(f"  durata {dur:5.0f}s -> {n:4d} note, ultima a "
              f"{n * 5.75:7.2f}s, resto {dur - n * 5.75:5.2f}s")


if __name__ == "__main__":
    main()

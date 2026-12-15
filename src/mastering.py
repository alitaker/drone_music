#!/usr/bin/env python3
"""Mastering: pre-guadagno + limiter di picco con look-ahead e rilascio lento.

Alza il livello medio (il riferimento e' un master compresso) senza mai
superare la soglia: nessun clipping, nessun pompaggio udibile sull'ambient.
"""
import numpy as np, wave, sys

SRC = sys.argv[1] if len(sys.argv) > 1 else "ambient_drone_20min_v4.wav"
DST = sys.argv[2] if len(sys.argv) > 2 else "ambient_drone_20min_v4_master.wav"
PRE_DB = float(sys.argv[3]) if len(sys.argv) > 3 else 4.0
TH = 0.89
BLK = 64                 # ~1.45 ms
LA_MS = 80.0             # look-ahead (finestra del minimo)
REL_MS = 40.0            # finestra di smoothing del guadagno

w = wave.open(SRC, "rb")
sr, nch, nfr = w.getframerate(), w.getnchannels(), w.getnframes()
pre = 10 ** (PRE_DB / 20.0)

# ---------------------------------------------------------------- pass 1: picchi
n_blk = (nfr + BLK - 1) // BLK
peaks = np.zeros(n_blk)
w.setpos(0)
bi = 0
while bi < n_blk:
    raw = w.readframes(BLK * 4096)
    if not raw:
        break
    a = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768.0
    a = np.abs(a.reshape(-1, nch)).max(axis=1) * pre
    nb = (len(a) + BLK - 1) // BLK
    pad = nb * BLK - len(a)
    if pad:
        a = np.concatenate([a, np.zeros(pad)])
    peaks[bi:bi + nb] = a.reshape(nb, BLK).max(axis=1)
    bi += nb
w.close()

# ---------------------------------------------------------------- curva di guadagno
need = np.minimum(1.0, TH / np.maximum(peaks, 1e-9))
# look-ahead: il guadagno scende PRIMA del picco (minimo scorrevole).
# La finestra di minimo deve essere MOLTO piu' larga di quella di smoothing:
# se fosse piu' stretta, lo smoothing cancellerebbe le tacche e il picco
# passerebbe oltre la soglia (overshoot -> clipping).
la = max(1, int(LA_MS / 1000.0 * sr / BLK))
pad = np.ones(la)
ext = np.concatenate([need, pad])
from numpy.lib.stride_tricks import sliding_window_view
need_la = sliding_window_view(ext, la).min(axis=1)[:n_blk]

# smoothing zero-phase con finestra di Hann, sempre piu' stretta del minimo
sm = max(3, (int(REL_MS / 1000.0 * sr / BLK) | 1))
sm = min(sm, (la // 2) | 1)
win = np.hanning(sm)
win /= win.sum()
need_pad = np.concatenate([np.full(sm, need_la[0]), need_la,
                           np.full(sm, need_la[-1])])
g = np.convolve(need_pad, win, mode="same")[sm:sm + n_blk]
g = np.minimum(g, 1.0)

print(f"blocchi={n_blk}  la={la}  sm={sm}  guadagno min={g.min():.3f}  "
      f"riduzione max={20*np.log10(g.min()):.1f} dB  "
      f"riduzione media={20*np.log10(g.mean()):.1f} dB")
# previsione del picco in uscita (per la rete di sicurezza globale)
pred = float((peaks * g).max())
print(f"picco previsto in uscita = {pred:.4f}")
SAFE = min(1.0, TH / pred) if pred > TH else 1.0
if SAFE < 1.0:
    print(f"rete di sicurezza: guadagno globale {20*np.log10(SAFE):.2f} dB")
g *= SAFE

# ---------------------------------------------------------------- pass 2: applica
w = wave.open(SRC, "rb")
o = wave.open(DST, "wb")
o.setnchannels(nch)
o.setsampwidth(2)
o.setframerate(sr)

pos = 0
peak_out = 0.0
while pos < nfr:
    n = min(BLK * 4096, nfr - pos)
    raw = w.readframes(n)
    if not raw:
        break
    a = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768.0
    a = a.reshape(-1, nch) * pre
    # guadagno per blocco, interpolato linearmente campione per campione
    b0 = pos // BLK
    nb = (len(a) + BLK - 1) // BLK
    gb = g[b0:b0 + nb + 1]
    if len(gb) < nb + 1:
        gb = np.concatenate([gb, np.full(nb + 1 - len(gb), gb[-1])])
    gi = np.interp(np.arange(len(a)) / BLK, np.arange(len(gb)), gb)
    a = a * gi[:, None]
    peak_out = max(peak_out, np.abs(a).max())
    a = np.clip(a, -1.0, 1.0)
    o.writeframes(np.round(a * 32767.0).astype(np.int16).tobytes())
    pos += n
w.close()
o.close()

# ---------------------------------------------------------------- resoconto
w = wave.open(DST, "rb")
a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float64) / 32768.0
a = a.reshape(-1, nch)
w.close()
print(f"scritto {DST}: picco={np.abs(a).max():.4f}  "
      f"RMS={20*np.log10(np.sqrt(np.mean(a**2))):.2f} dBFS  "
      f"crest={20*np.log10(np.abs(a).max()/np.sqrt(np.mean(a**2))):.1f} dB")

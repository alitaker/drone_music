#!/usr/bin/env python3
"""Analisi visiva del brano: spettrogramma + inviluppo stereo."""
import wave
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SR = 44100
w = wave.open("ambient_drone_20min_v2.wav")
N = w.getnframes()

# ---- lettura a blocchi: spettrogramma + inviluppo ----
win = 16384
hop = 8192
n_frames = (N - win) // hop
freqs = np.fft.rfftfreq(win, 1 / SR)
keep = freqs <= 420
S = np.zeros((int(keep.sum()), n_frames), dtype=np.float32)
envL = np.zeros(n_frames, dtype=np.float32)
envR = np.zeros(n_frames, dtype=np.float32)
window = np.hanning(win).astype(np.float32)

w.setpos(0)
buf = np.frombuffer(w.readframes(N), dtype=np.int16).astype(np.float32).reshape(-1, 2) / 32768.0
mono = buf.mean(axis=1)

for i in range(n_frames):
    seg = mono[i * hop:i * hop + win] * window
    S[:, i] = np.abs(np.fft.rfft(seg))[keep]
    blk = buf[i * hop:i * hop + hop]
    envL[i] = np.max(np.abs(blk[:, 0]))
    envR[i] = np.max(np.abs(blk[:, 1]))

S_db = 20 * np.log10(S + 1e-9)
S_db -= S_db.max()
S_db = np.clip(S_db, -90, 0)
times = (np.arange(n_frames) * hop + win / 2) / SR

fig, ax = plt.subplots(2, 1, figsize=(16, 9), height_ratios=[2.1, 1],
                       gridspec_kw={"hspace": 0.28})
im = ax[0].pcolormesh(times, freqs[keep], S_db, shading="auto",
                      cmap="magma", vmin=-90, vmax=0)
ax[0].set_yscale("symlog", linthresh=40)
ax[0].set_ylim(40, 420)
ax[0].set_yticks([55, 82, 110, 131, 165, 196, 220, 262, 330])
ax[0].set_yticklabels(["55", "82", "110", "131", "165", "196", "220", "262", "330"])
ax[0].set_ylabel("frequenza")
ax[0].set_title("Spettrogramma — solo sinusoidi: nessun armonico oltre le parziali scelte",
                fontsize=12, loc="left")
cb = fig.colorbar(im, ax=ax[0], pad=0.01)
cb.set_label("dB")
ax[0].grid(alpha=0.15, color="w", lw=0.5)

ax[1].fill_between(times, -envL, envL, color="#66ccff", alpha=0.85, lw=0, label="canale L")
ax[1].plot(times, envR, color="#ff9966", lw=0.7, label="canale R")
ax[1].set_xlim(0, N / SR)
ax[1].set_ylim(-0.8, 0.8)
ax[1].set_xlabel("tempo (minuti)")
ax[1].set_ylabel("ampiezza")
ax[1].set_xticks(np.arange(0, 1201, 120))
ax[1].set_xticklabels([f"{m//60}" for m in np.arange(0, 1201, 120)])
ax[1].legend(loc="upper right", fontsize=8, framealpha=0.2)
ax[1].set_title("Inviluppo stereo: entrate, uscite, pan e fade finali", fontsize=12, loc="left")
ax[1].grid(alpha=0.2)

for a in ax:
    a.set_facecolor("#0d0d12")
fig.patch.set_facecolor("#0d0d12")
for a in ax:
    a.tick_params(colors="#cccccc")
    a.xaxis.label.set_color("#cccccc")
    a.yaxis.label.set_color("#cccccc")
    a.title.set_color("#eeeeee")
    for s in a.spines.values():
        s.set_color("#444444")
cb.ax.yaxis.set_tick_params(color="#cccccc")
plt.setp(cb.ax.get_yticklabels(), color="#cccccc")
cb.set_label("dB", color="#cccccc")

plt.savefig("analisi_v2.png", dpi=110, facecolor=fig.get_facecolor(),
            bbox_inches="tight")
print("salvato analisi_v2.png")

# ---- controllo numerico: energia per banda nel tempo ----
bands = {"55": (54, 56), "82.41": (81, 84), "110": (109, 111), "130.81": (129, 132), "164.81": (163, 166), "196": (195, 197), "220": (219, 221), "261.63": (260, 263)}
print("\nlivello relativo per banda (dB re max), ogni 2 minuti:")
for name, (lo, hi) in bands.items():
    m = (freqs[keep] >= lo) & (freqs[keep] <= hi)
    e = 10 * np.log10((S[m] ** 2).sum(axis=0) + 1e-12)
    e -= e.max()
    samples = []
    for minute in range(0, 20, 2):
        i0 = int(minute * 60 / (hop / SR))
        i1 = int((minute + 2) * 60 / (hop / SR))
        samples.append(f"{e[i0:i1].mean():6.1f}")
    print(f"  {name:>4} Hz: " + " ".join(samples))

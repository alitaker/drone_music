#!/usr/bin/env python3
"""Immagine di confronto: spettrogrammi + bande d'ottava + inviluppo."""
import numpy as np, wave
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

def load(path, start, dur):
    w = wave.open(path, "rb")
    sr, nch = w.getframerate(), w.getnchannels()
    w.setpos(int(start * sr))
    a = np.frombuffer(w.readframes(int(dur * sr)), dtype=np.int16).astype(np.float64) / 32768.0
    w.close()
    a = a.reshape(-1, nch)
    return (a.mean(1) if nch == 2 else a[:, 0]), sr

def spec(x, sr, nfft=4096, hop=1024, fmax=4000):
    win = np.hanning(nfft)
    frames = []
    for i in range(0, len(x) - nfft, hop):
        frames.append(np.abs(np.fft.rfft(x[i:i+nfft] * win)))
    S = np.array(frames).T
    f = np.fft.rfftfreq(nfft, 1.0 / sr)
    m = f <= fmax
    S = 20 * np.log10(S[m] + 1e-9)
    S -= S.max()
    return S, f[m], hop / sr

def bands(x, sr, nfft=32768):
    n = min(len(x), sr * 20)
    S = np.abs(np.fft.rfft(x[:n] * np.hanning(n))) ** 2
    f = np.fft.rfftfreq(n, 1.0 / sr)
    edges = [20, 40, 80, 160, 315, 630, 1250, 2500, 5000, 10000, 20000]
    out = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (f >= lo) & (f < hi)
        out.append(10 * np.log10(S[m].sum() / max(m.sum(), 1) + 1e-20))
    return np.array(out), edges

ref, sr = load("ref_stereo.wav", 9.0, 61.0)
v4, _ = load("ambient_drone_20min_v4_master.wav", 600.0, 61.0)

fig = plt.figure(figsize=(15, 11), facecolor="#0e1014")
gs = fig.add_gridspec(4, 2, height_ratios=[1.5, 1.5, 0.9, 0.9], hspace=0.45, wspace=0.18)

for col, (x, title, color) in enumerate([
        (ref, "RIFERIMENTO — Envato «Meditation»", "#7fd4ff"),
        (v4, "v4 — «Meditation Pad» (melodia + accompagnamento acuto)", "#ffb86b")]):
    S, f, dt = spec(x, sr)
    ax = fig.add_subplot(gs[0, col])
    ax.imshow(S, origin="lower", aspect="auto", cmap="magma",
              extent=[0, S.shape[1] * dt, f[0], f[-1]], vmin=-80, vmax=0)
    ax.set_title(title, color=color, fontsize=11, pad=8)
    ax.set_ylabel("Hz", color="#c8ccd4")
    ax.set_xlabel("s", color="#c8ccd4")
    ax.tick_params(colors="#8b909b", labelsize=8)
    for s in ax.spines.values():
        s.set_color("#2a2f38")

    ax2 = fig.add_subplot(gs[1, col])
    ax2.specgram(x, NFFT=8192, Fs=sr, noverlap=4096, cmap="viridis", vmin=-120, vmax=-30)
    ax2.set_ylim(0, 600)
    ax2.set_ylabel("Hz (zoom 0-600)", color="#c8ccd4")
    ax2.set_xlabel("s", color="#c8ccd4")
    ax2.tick_params(colors="#8b909b", labelsize=8)
    for s in ax2.spines.values():
        s.set_color("#2a2f38")

# --- bande d'ottava
rb, edges = bands(ref, sr)
vb, _ = bands(v4, sr)
rb -= rb.max(); vb -= vb.max()
ax = fig.add_subplot(gs[2, :])
xpos = np.arange(len(rb))
lbl = [f"{lo}-{hi}" for lo, hi in zip(edges[:-1], edges[1:])]
ax.bar(xpos - 0.2, rb, 0.4, label="riferimento", color="#7fd4ff")
ax.bar(xpos + 0.2, vb, 0.4, label="v4", color="#ffb86b")
ax.set_xticks(xpos); ax.set_xticklabels(lbl, color="#8b909b", fontsize=8)
ax.set_ylabel("dB (rel.)", color="#c8ccd4")
ax.set_title(f"Bande d'ottava — errore medio {np.mean(np.abs(vb-rb)):.2f} dB",
             color="#e8eaee", fontsize=11)
ax.legend(facecolor="#1a1e26", edgecolor="#2a2f38", labelcolor="#c8ccd4", fontsize=9)
ax.tick_params(colors="#8b909b", labelsize=8)
ax.set_facecolor("#12151b")
for s in ax.spines.values():
    s.set_color("#2a2f38")

# --- inviluppo dinamico del v4 completo
ax = fig.add_subplot(gs[3, :])
w = wave.open("ambient_drone_20min_v4_master.wav", "rb")
sr2 = w.getframerate()
env = []
while True:
    raw = w.readframes(sr2)
    if not raw:
        break
    a = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768.0
    env.append(np.sqrt(np.mean(a ** 2)))
w.close()
env = 20 * np.log10(np.array(env) + 1e-12)
ax.plot(np.arange(len(env)), env, color="#ffb86b", lw=1.2)
ax.set_xlabel("s", color="#c8ccd4")
ax.set_ylabel("RMS dBFS", color="#c8ccd4")
ax.set_title("v4 — arco dinamico dei 20 minuti", color="#e8eaee", fontsize=11)
ax.grid(alpha=0.15, color="#4a505c")
ax.set_facecolor("#12151b")
ax.tick_params(colors="#8b909b", labelsize=8)
for s in ax.spines.values():
    s.set_color("#2a2f38")

fig.suptitle("Confronto spettrale — riferimento vs v4", color="#ffffff", fontsize=15, y=0.975)
fig.savefig("confronto_v4.png", dpi=110, facecolor="#0e1014", bbox_inches="tight")
print("OK -> confronto_v4.png")

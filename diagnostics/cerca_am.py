import sys
import numpy as np
from scipy.signal import butter, sosfilt

src = open("drone_generator_v4.py").read()
cut = src.index("out_path = OUT_PATH")
head = src[:cut]
sys.argv = ["x", "--seg", "1"]
g = {"__name__": "mod"}
exec(compile(head, "dg", "exec"), g)

SR = g["SR"]
notes = g["notes"]
mid_notes = g["mid_notes"]
sub_notes = g["sub_notes"]
high_notes = g["high_notes"]

T0, T1 = 300.0, 330.0
t = np.arange(int(T0 * SR), int(T1 * SR)) / SR


def rendi(grp):
    L = np.zeros(len(t))
    R = np.zeros(len(t))
    for nt in grp:
        m = (t >= nt.t0) & (t < nt.end)
        if not m.any():
            continue
        l, r = nt.render(t[m])
        L[m] += l
        R[m] += r
    return 0.5 * (L + R)


def am_picco(x, lo, hi):
    ny = SR / 2
    y = sosfilt(butter(4, [lo / ny, hi / ny], btype="band", output="sos"), x)
    e = np.abs(y)
    e = sosfilt(butter(2, 150 / ny, "low", output="sos"), e)
    e = e - e.mean()
    S = np.abs(np.fft.rfft(e * np.hanning(len(e))))
    f = np.fft.rfftfreq(len(e), 1 / SR)
    m = (f >= 5) & (f <= 45)
    i = np.argmax(S[m])
    return f[m][i], 20 * np.log10(S[m][i] / (np.median(S[m]) + 1e-12))


print("Solo segnale asciutto, nessun riverbero/echo, finestra 300-330 s")
print(f"{'strato':>10} {'2-4 kHz':>20} {'1-2 kHz':>20}")
for nome, grp in [("pad", notes), ("mid", mid_notes),
                  ("sub", sub_notes), ("high", high_notes)]:
    x = rendi(grp)
    a = am_picco(x, 2000, 4000)
    b = am_picco(x, 1000, 2000)
    print(f"{nome:>10} {a[0]:11.2f}Hz{a[1]:6.1f}dB {b[0]:11.2f}Hz{b[1]:6.1f}dB")

# dettaglio: quali frequenze hanno energia in 2-4 kHz nel pad?
x = rendi(notes)
f, P = __import__("scipy.signal", fromlist=["welch"]).welch(x, SR, nperseg=65536)
m = (f >= 1500) & (f <= 4500)
idx = np.argsort(P[m])[::-1][:12]
print("\npad: picchi spettrali fra 1.5 e 4.5 kHz")
for i in sorted(idx):
    print(f"   {f[m][i]:8.2f} Hz   {10*np.log10(P[m][i]+1e-30):7.1f} dB")

import numpy as np

def load(path):
    import wave
    f = open(path, 'rb')
    w = wave.open(f, 'rb')
    n = w.getnframes()
    d = np.frombuffer(w.readframes(n), dtype='<i2').astype(np.float64) / 32768.0
    w.close(); f.close()
    return d.reshape(-1, 2)[:, 0]

def align(a, b):
    n = len(a)
    A = np.fft.rfft(a); B = np.fft.rfft(b)
    cc = np.fft.irfft(A * np.conj(B), n)
    k = int(np.argmax(cc))
    y0, y1, y2 = cc[(k - 1) % n], cc[k], cc[(k + 1) % n]
    den = y0 - 2 * y1 + y2
    frac = 0.5 * (y0 - y2) / den if den != 0 else 0.0
    lag = k + frac
    if lag > n / 2:
        lag -= n
    f = np.fft.rfftfreq(n, 1.0)
    bs = np.fft.irfft(B * np.exp(-2j * np.pi * f * lag), n)
    null = 10 * np.log10(np.mean((bs - a) ** 2) / np.mean(a ** 2))
    return lag, null, bs

for tag, fa, fb in [("DRY  (riverbero + echo spenti)", 'dry44.wav', 'dry48_soxr.wav'),
                    ("WET  (catena completa)", 'reg_new.wav', 'sr48_soxr.wav')]:
    a = load(fa); b = load(fb)
    m = min(len(a), len(b)); a, b = a[:m], b[:m]
    lag, null, bs = align(a, b)
    d = bs - a
    print(tag)
    print("  ritardo stimato: %+.4f campioni = %+.4f ms" % (lag, lag / 44.1))
    print("  null dopo allineamento: %.2f dB" % null)
    print("  correlazione: %.10f" % np.corrcoef(a, bs)[0, 1])
    print("  |diff| max: %.1f LSB   medio: %.3f LSB" % (np.abs(d).max() * 32768, np.abs(d).mean() * 32768))
    print()

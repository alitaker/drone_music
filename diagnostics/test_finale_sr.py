import numpy as np, wave

def load(path):
    w = wave.open(path, 'rb'); sr = w.getframerate(); n = w.getnframes()
    d = np.frombuffer(w.readframes(n), dtype='<i2').astype(np.float64) / 32768.0
    w.close(); return sr, d.reshape(-1, 2)[:, 0]

EDGES = (31.5, 63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000)
LABS = ['31.5-63', '63-125', '125-250', '250-500', '500-1k', '1k-2k', '2k-4k', '4k-8k', '8k-16k']

def bands(x, sr):
    X = np.fft.rfft(x * np.hanning(len(x))); f = np.fft.rfftfreq(len(x), 1.0/sr)
    P = np.abs(X)**2
    e = np.array([10*np.log10(P[(f >= EDGES[i]) & (f < EDGES[i+1])].sum() + 1e-30)
                  for i in range(len(EDGES)-1)])
    return e - 10*np.log10(np.sum(10**(e/10)))

def am_depth(x, sr, lo=30, hi=120, win=2.0):
    from scipy.signal import butter, sosfilt
    sos = butter(4, [lo/(sr/2), hi/(sr/2)], 'band', output='sos')
    y = sosfilt(sos, x); n = int(win*sr); out = []
    for s in range(0, len(y)-n+1, n):
        env = np.abs(y[s:s+n]); env = env - env.mean()
        E = np.abs(np.fft.rfft(env*np.hanning(len(env))))
        f = np.fft.rfftfreq(len(env), 1.0/sr)
        m = (f >= 8) & (f <= 40)
        dc = np.sqrt(np.mean(env**2))*len(env)*0.5
        if dc <= 0: continue
        mm = min(2*E[m].max()/dc, 0.999)
        out.append(20*np.log10((1+mm)/(1-mm)))
    return np.array(out)

def envelope(x, sr, win=0.05):
    n = int(win*sr); k = len(x)//n
    return 20*np.log10(np.sqrt(np.mean(x[:k*n].reshape(k, n)**2, axis=1))+1e-30)

ref_sr, ref = load('reg_new2.wav')
print("Riferimento: 44100 Hz\n")
print(f"{'frequenza':>10} {'RMS dBFS':>9} {'crest dB':>9} {'AM med':>7} {'AM max':>7} {'bande vs 44.1k':>16} {'env max dev':>12}")
er = bands(ref, ref_sr)
envr = envelope(ref, ref_sr)

import os
for sr, path in [(44100, 'reg_new2.wav'), (48000, 'sr48b.wav'), (96000, 'sr96.wav')]:
    if not os.path.exists(path):
        print(f'{sr:10d}  (file assente, salto)')
        continue
    s, x = load(path)
    rms = 20*np.log10(np.sqrt(np.mean(x**2)))
    crest = 20*np.log10(np.max(np.abs(x))/np.sqrt(np.mean(x**2)))
    am = am_depth(x, s)
    eb = bands(x, s)
    dev = np.max(np.abs(eb - er))
    e = envelope(x, s)
    m = min(len(e), len(envr))
    edev = np.max(np.abs(e[:m] - envr[:m]))
    print(f"{s:10d} {rms:9.3f} {crest:9.2f} {np.median(am):7.2f} {am.max():7.2f} {dev:15.2f}  {edev:11.2f}")

print("\nDettaglio bande d'ottava (dB relativi al totale):")
print(f"{'banda':>10} {'44.1k':>9} {'48k':>9} {'96k':>9}")
for i, l in enumerate(LABS):
    vals = []
    for path in ['reg_new2.wav', 'sr48b.wav', 'sr96.wav']:
        if not os.path.exists(path):
            vals.append(float('nan')); continue
        s, x = load(path); vals.append(bands(x, s)[i])
    print(f"{l:>10} {vals[0]:9.2f} {vals[1]:9.2f} {vals[2]:9.2f}")

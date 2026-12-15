import numpy as np, wave
from scipy.signal import resample_poly

def load(p):
    w = wave.open(p, 'rb')
    sr = w.getframerate(); n = w.getnframes(); ch = w.getnchannels()
    d = np.frombuffer(w.readframes(n), dtype='<i2').astype(np.float64) / 32768.0
    w.close()
    d = d.reshape(-1, ch)
    return sr, d[:, 0], d[:, 1]

srA, aL, aR = load('reg_new.wav')
srB, bL, bR = load('sr48.wav')
print(f"A: sr={srA}  campioni={len(aL)}  durata={len(aL)/srA:.6f}s")
print(f"B: sr={srB}  campioni={len(bL)}  durata={len(bL)/srB:.6f}s")
print(f"durata identica: {abs(len(aL)/srA - len(bL)/srB) < 1e-9}")

# --- spettro per bande d'ottava ---------------------------------------
def bande(x, sr, edges=(31.5,63,125,250,500,1000,2000,4000,8000,16000)):
    n = len(x)
    win = np.hanning(n)
    X = np.fft.rfft(x * win)
    f = np.fft.rfftfreq(n, 1.0/sr)
    P = np.abs(X)**2
    out = []
    for i in range(len(edges)-1):
        m = (f >= edges[i]) & (f < edges[i+1])
        out.append(10*np.log10(P[m].sum() + 1e-30))
    return np.array(out)

ea = bande(aL, srA); eb = bande(bL, srB)
# normalizza al totale
ea -= 10*np.log10(np.sum(10**(ea/10))); eb -= 10*np.log10(np.sum(10**(eb/10)))
print("\nbanda Hz     44.1k dB   48k dB    delta")
for i, lab in enumerate(["31.5-63","63-125","125-250","250-500","500-1k","1k-2k","2k-4k","4k-8k","8k-16k"]):
    print(f"{lab:>10}  {ea[i]:9.2f} {eb[i]:9.2f} {eb[i]-ea[i]:+8.2f}")

# --- RMS globale e crest ----------------------------------------------
def rms(x): return 20*np.log10(np.sqrt(np.mean(x**2))+1e-30)
print(f"\nRMS  A={rms(aL):.3f} dBFS  B={rms(bL):.3f} dBFS  delta={rms(bL)-rms(aL):+.3f} dB")
print(f"peak A={20*np.log10(np.max(np.abs(aL))):.3f}  B={20*np.log10(np.max(np.abs(bL))):.3f}")

# --- profondita' AM 30-120 Hz -----------------------------------------
from scipy.signal import butter, sosfilt
def am_depth(x, sr, lo=30, hi=120, win_s=2.0):
    sos = butter(4, [lo/(sr/2), hi/(sr/2)], 'band', output='sos')
    y = sosfilt(sos, x)
    n = int(win_s*sr)
    res = []
    for s in range(0, len(y)-n, n):
        seg = y[s:s+n]
        env = np.abs(seg)
        env = env - env.mean()
        E = np.abs(np.fft.rfft(env*np.hanning(len(env))))
        f = np.fft.rfftfreq(len(env), 1.0/sr)
        m = (f >= 8) & (f <= 40)
        dc = np.abs(np.fft.rfft(env*np.hanning(len(env))))[0]
        # usa RMS dell'inviluppo come DC robusto
        dc = np.sqrt(np.mean(env**2))*len(env)*0.5
        if dc <= 0: continue
        k = np.argmax(E[m]); mm = 2*E[m][k]/dc
        mm = min(mm, 0.999)
        res.append(20*np.log10((1+mm)/(1-mm)))
    return np.array(res)

da = am_depth(aL, srA); db = am_depth(bL, srB)
print(f"\nAM depth 30-120 Hz (finestre 2 s): A mediana={np.median(da):.2f} dB  B mediana={np.median(db):.2f} dB")
print(f"                                   A max={da.max():.2f}  B max={db.max():.2f}")

# --- ricampiona 48k -> 44.1k e confronta campione per campione --------
b44L = resample_poly(bL, 147, 160)
b44R = resample_poly(bR, 147, 160)
n = min(len(b44L), len(aL))
# allinea (il ricampionamento introduce un piccolo ritardo di gruppo)
from scipy.signal import correlate
c = correlate(b44L[:n], aL[:n], mode='full', method='fft')
lag = np.argmax(c) - (n-1)
print(f"\nritardo di gruppo stimato: {lag} campioni")
if abs(lag) < 200:
    if lag > 0: x = b44L[lag:lag+n]; y = aL[:len(x)]
    elif lag < 0: y = aL[-lag:-lag+n]; x = b44L[:len(y)]
    else: x, y = b44L[:n], aL[:n]
    m = min(len(x), len(y)); x, y = x[:m], y[:m]
    diff = x - y
    null = 10*np.log10(np.mean(diff**2)/np.mean(y**2))
    corr = np.corrcoef(x, y)[0, 1]
    print(f"correlazione forma d'onda: {corr:.6f}")
    print(f"profondita' di null (48k->44.1k vs 44.1k nativo): {null:.2f} dB")

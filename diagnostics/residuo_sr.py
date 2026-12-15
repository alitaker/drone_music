import numpy as np, wave
from scipy.signal import resample_poly, butter, sosfilt

def load(p):
    w = wave.open(p, 'rb'); sr = w.getframerate(); n = w.getnframes()
    d = np.frombuffer(w.readframes(n), dtype='<i2').astype(np.float64)/32768.0
    w.close(); return sr, d.reshape(-1, w.getnchannels())[:, 0]

srA, a = load('reg_new.wav')
srB, b = load('sr48.wav')
b44 = resample_poly(b, 147, 160)
m = min(len(a), len(b44)); a, b44 = a[:m], b44[:m]
d = b44 - a

# spettro del residuo per bande d'ottava, normalizzato al segnale
def band_db(x, sr, edges):
    n = len(x); X = np.fft.rfft(x*np.hanning(n)); f = np.fft.rfftfreq(n, 1.0/sr)
    P = np.abs(X)**2
    return np.array([10*np.log10(P[(f>=edges[i])&(f<edges[i+1])].sum()+1e-30)
                     for i in range(len(edges)-1)])

edges = (31.5,63,125,250,500,1000,2000,4000,8000,16000)
la = band_db(a, srA, edges); ld = band_db(d, srA, edges)
print("banda Hz     segnale dB   residuo dB   residuo relativo")
for i, lab in enumerate(["31.5-63","63-125","125-250","250-500","500-1k","1k-2k","2k-4k","4k-8k","8k-16k"]):
    print(f"{lab:>10} {la[i]:11.1f} {ld[i]:12.1f} {ld[i]-la[i]:+14.1f}")

# energia del residuo dentro e fuori la banda del soffio (900-3500 Hz)
sos_in = butter(6, [900/(srA/2), 3500/(srA/2)], 'band', output='sos')
sos_out = butter(6, [900/(srA/2), 3500/(srA/2)], 'bandstop', output='sos')
din = sosfilt(sos_in, d); dout = sosfilt(sos_out, d)
print(f"\nenergia residuo in 900-3500 Hz (banda del soffio): {10*np.log10(np.mean(din**2)):.1f} dB")
print(f"energia residuo fuori 900-3500 Hz:                 {10*np.log10(np.mean(dout**2)):.1f} dB")

# null del residuo filtrato fuori banda soffio
af = sosfilt(sos_out, a); bf = sosfilt(sos_out, b44)
print(f"null 48k->44.1k vs 44.1k, ESCLUSO il soffio: {10*np.log10(np.mean((bf-af)**2)/np.mean(af**2)):.2f} dB")
print(f"correlazione fuori soffio: {np.corrcoef(af, bf)[0,1]:.8f}")

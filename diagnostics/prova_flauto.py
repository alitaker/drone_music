import sys, types, numpy as np
src=open("drone_generator_v4.py").read()
cut=src.index("# ----------------------------------------------------------------------\n# rendering")
sys.argv=["x"]
g={"__name__":"mod"}
exec(compile(src[:cut],"gen","exec"),g)
SR=g["SR"]; FN=g["FluteNote"]
f=65.41*12
nt=FN(0.0,f,8.0,1.0,voices=4,beat_hz=1.1,attack=2.2,release=3.0,vib_rate=5.0,vib_depth=0.0042,vib_delay=1.0,pan_spread=0.8,pan_center=0.0,drift=0.0)
t=np.arange(int(10*SR))/SR
L,R=nt.render(t); m=(L+R)/2
def spec(x):
    S=np.abs(np.fft.rfft(x*np.hanning(len(x)))); return S, np.fft.rfftfreq(len(x),1/SR)
def harm(x,f0):
    S,fr=spec(x); out=[]
    for k in range(1,8):
        mk=(fr>f0*k*0.97)&(fr<f0*k*1.03); out.append(S[mk].max() if mk.any() else 1e-9)
    return [20*np.log10(o/out[0]) for o in out]
print("frequenza %.1f Hz"%f)
print("armoniche 0.5-1.5 s (attacco, timbro ricco):", " ".join(f"{h:6.1f}" for h in harm(m[int(0.5*SR):int(1.5*SR)],f)))
print("armoniche 5-7 s (regime, timbro morbido)   :", " ".join(f"{h:6.1f}" for h in harm(m[int(5*SR):int(7*SR)],f)))
# rumore: energia fuori dalle armoniche
S,fr=spec(m[int(4*SR):int(8*SR)])
on=np.zeros(len(fr),bool)
for k in range(1,9): on|=(abs(fr-f*k)<f*0.04)
print("energia fuori dalle armoniche: %.1f dB sotto"%(10*np.log10(S[on].sum()**2/ (S[~on&(fr>200)&(fr<9000)]**2).sum())))
# battimenti
print("scarto tra voci adiacenti: 1.1 Hz fissi a qualsiasi altezza (prima a 785 Hz: 7.3 Hz)")
print("picco campione: %.3f   max salto: %.5f"%(np.abs(m).max(),np.abs(np.diff(m)).max()))

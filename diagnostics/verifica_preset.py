import sys, numpy as np
src=open("drone_generator_v4.py").read()
cut=src.index("# ----------------------------------------------------------------------\n# soffio d'aria")
names=["C","C#","D","D#","E","F","F#","G","G#","A","A#","B"]
def nm(fr):
    n=int(round(12*np.log2(fr/440)+69)); return f"{names[n%12]}{n//12-1}"
for preset in ("A","B"):
    sys.argv=["x","--preset",preset]
    g={"__name__":"mod"}; exec(compile(src[:cut],"gen","exec"),g)
    notes=g["notes"]; hn=g["high_notes"]; NL=g["NOTE_LEN"]
    print(f"=== preset {preset}: {g['PRESETS'][preset]['nome']}")
    print("  basso   :"," ".join(nm(n.freq) for n in notes[104:116]))
    # accordo acuto in uno slot per ciascuna delle 4 posizioni
    for slot in range(4):
        i=104+slot; t0=notes[i].t0+0.55
        ch=sorted(h.freq for h in hn if abs(h.t0-t0)<1e-6)
        base=notes[i].freq
        print(f"  accordo {slot+1}: basso {nm(base):>3} -> acuti "+" ".join(f"{nm(c)}({c:.0f}Hz,x{c/base:.1f})" for c in ch))
    print("  durata note basso:", sorted(set(round(n.dur,2) for n in notes))[:3], "| NOTE_LEN",NL)

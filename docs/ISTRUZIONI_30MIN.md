# Generare il brano sul tuo PC — durata parametrica

> **Riferimento completo di tutte le 31 opzioni:** `PARAMETRI.md`.
> Questo documento è la guida operativa essenziale; `PARAMETRI.md` elenca ogni
> parametro con default, valori sensati e interazioni.

Da questa versione la durata è un'opzione da riga di comando: `--dur`. Non serve
più toccare il codice, e soprattutto non serve più riscalare a mano le
automazioni (era il punto in cui un allungamento "ingenuo" rompeva il brano).

---

## 1. Cosa ti serve

Due file soltanto:

| file | serve per |
|---|---|
| `drone_generator_v4.py` | genera il WAV |
| `mastering.py` | alza il livello e limita i picchi |

Tutti gli altri script nella cartella (`verifica_durata.py`, `misura_depth.py`,
`cerca_roughness.py`, …) sono gli strumenti con cui ho diagnosticato i difetti
nelle fasi precedenti. **Non servono per generare il brano**: puoi ignorarli o
cancellarli.

Python 3.9 o superiore, con due librerie:

```bash
pip install numpy scipy
```

`matplotlib` serve solo agli script diagnostici, non al generatore.

---

## 2. Il comando per i 30 minuti

```bash
python3 drone_generator_v4.py --dur 1800 --out ambient_drone_30min.wav
```

`--dur` è in **secondi**: 1200 = 20 min (il default storico), 1800 = 30 min,
2400 = 40 min. Il minimo accettato è 60.

`--fade-in` (default 15 s) e' il tempo che il brano impiega a raggiungere il
livello di regime. E' un tempo **assoluto**, non riscalato con la durata: e' un
gesto, e deve durare lo stesso sia a 20 sia a 30 minuti.

Se vuoi l'altra progressione armonica aggiungi `--preset B`. Se vuoi sentire il
brano senza l'accompagnamento acuto aggiungi `--no-high`.

### La frequenza di campionamento: `--sr`

Il default e' 44100 Hz. Se il tuo PC ha l'uscita audio impostata a 48 kHz (e'
il caso piu' comune su Windows), renderizza direttamente a 48 kHz:

```bash
python3 drone_generator_v4.py --dur 1800 --sr 48000 --out ambient_drone_30min_48k.wav
```

Non e' un dettaglio estetico. Windows, in *shared mode*, ricampiona tutto quello
che non e' alla frequenza del dispositivo: un file a 44,1 kHz su un'uscita a
48 kHz passa da un ricampionatore 160/147 che, con catene di effetti audio
scadenti, produce click irregolari. Renderizzare a 48 kHz elimina il passaggio.

Il brano **non cambia**: cambia solo la griglia su cui viene scritto. Verificato
per misura su 44100, 48000 e 96000 Hz: stesse bande d'ottava entro 0,23 dB,
stesso RMS entro 0,02 dB, stessa modulazione 30-120 Hz. Il segnale asciutto e'
identico fino al dither (null -64,9 dB). Cambia solo la dimensione del file:
346 MB invece di 317 MB per 30 minuti.

---

## 3. Cosa cambia e cosa NON cambia allungando la durata

Questa è la parte che conta, perché è il motivo per cui non bastava cambiare una
costante.

**Non cambia la lunghezza delle note.** `NOTE_LEN` resta 5,75 s, il valore
misurato nel riferimento Envato. Un brano più lungo ha **più note**, non note più
lente: 313 note a 30 minuti contro 208 a 20 minuti. Il respiro del brano resta
quello, semplicemente continua più a lungo.

**Cambiano in proporzione le tre automazioni**, che sono scritte in secondi su
una durata di riferimento di 1200 s e vengono riscalate da `_sc()`:

| automazione | a 20 min | a 30 min | effetto |
|---|---|---|---|
| dinamica (crescendo → culmine → calo) | culmine a 780 s | culmine a 1170 s | il culmine resta a **2/3** del brano |
| wet del riverbero | 0,34 → 0,50 → 0,40 | stessi valori, istanti × 1,5 | il riverbero cresce lungo tutto l'arco |
| ingresso degli acuti | a 118 s | a 177 s | gli acuti entrano sempre dopo il **10%** del brano |

Senza questa scalatura, allungando solo la durata il brano avrebbe raggiunto il
minimo di dinamica a 20 minuti ed era rimasto piatto e basso per i 10 minuti
successivi, con il fade-out a 29:46. Ora l'arco musicale è identico a qualsiasi
durata: è verificato numericamente, e il valore di ogni automazione allo stesso
punto relativo del brano coincide per 600, 900, 1200, 1800 e 2400 secondi
(`python3 verifica_durata.py`).

Restano invece **assoluti**, perche' sono gesti e non proporzioni del brano: il
fade-in iniziale, il fade-out finale di 14 s, il ritardo dell'echo (2,875 s) e il
tempo di riverbero (RT60 28 s).

### Il fade-in non e' piu' una proporzione: e' un gesto

Questo e' il punto su cui la versione precedente di queste istruzioni sbagliava.
Il fade-in **non** viene riscalato da `_sc()`. E' un tempo assoluto, impostabile
con `--fade-in` (default **15 secondi**):

```bash
python3 drone_generator_v4.py --dur 1800 --fade-in 15 --out ambient_drone_30min.wav
```

Il motivo e' che il livello di regime non viene piu' raggiunto per gradi lenti.
Fino alla fase 15 la tabella di dinamica partiva da 0 e arrivava solo a 0,55 dopo
**quattro minuti**: i primi 240 s risultavano molto piu' bassi del resto del
brano, e allungando la durata la rampa si allungava ancora. Ora la tabella di
dinamica parte gia' dal livello di regime (0,65, cioe' -3,7 dB dal massimo) e
l'unico fade-in e' quello del render, lungo `--fade-in` secondi. Da li' parte
l'arco del brano, che e' rimasto identico: culmine a 2/3, calo finale. Il picco
globale non cambia, perche' resta quello del culmine.

Il fade-in viene comunque limitato a `0,15 x durata`, cosi' con durate molto
corte non finisce oltre il primo punto della tabella. Il minimo e' 2 s.

Se vuoi un ingresso ancora piu' rapido, `--fade-in 10`. Se vuoi che il brano
emerga piu' lentamente dal silenzio, `--fade-in 25`. Oltre i 30 s non ha senso:
il primo punto dell'arco e' a 240 s (riscalato), e un fade-in piu' lungo
schiaccerebbe la rampa iniziale contro di esso.

---

## 4. Prima di impegnare mezz'ora di calcolo

Fai un test da 60 secondi. Il generatore ricostruisce la stessa linea temporale
del brano completo, quindi il suono è identico a quello che otterrai:

```bash
python3 drone_generator_v4.py --dur 1800 --seg 60 --out test60.wav
```

Attenzione a una cosa: con `--seg` il generatore parte da `--start 0` e
**riscalda** echo e riverbero renderizzando dall'inizio fino alla fine della
finestra. Per un test a metà brano usa `--start`, sapendo che il tempo di calcolo
è quello del tratto da 0 fino a `--start + --seg`:

```bash
python3 drone_generator_v4.py --dur 1800 --start 900 --seg 60 --out test_meta.wav
```

Una nota su `--seg`: sui bordi del segmento viene applicato un fade di 1,5 s, così
il ritaglio non produce click all'ascolto. È voluto e serve solo ai test: il
render completo non ha nessun fade artificiale oltre a quelli del brano.

---

## 5. Tempi e spazio

Il render è a thread singolo e procede a **circa un quarto del tempo reale**:
3 minuti di audio in circa 50 secondi. Per i 30 minuti metti in conto
**8–10 minuti**, a seconda del processore. La RAM richiesta è modesta (il render
è a blocchi da 2 secondi), 1–2 GB liberi bastano.

Lo spazio invece conta, perché durante il mastering esistono due copie del WAV:

| file | dimensione |
|---|---|
| WAV 16 bit 44,1 kHz stereo (30 min) | **317 MB** |
| WAV 16 bit 48 kHz stereo (30 min) | **346 MB** |
| copia masterizzata | **317 MB** |
| MP3 320 kbps | **72 MB** |
| **totale** | **circa 710 MB** |

---

## 6. Mastering

Il mastering alza il livello e limita i picchi senza clipping. Il pre-guadagno va
calcolato sul picco che il generatore stampa alla fine del render (`peak=...`):

```
PRE_DB = 20 * log10(0.95 / picco)
```

Esempio: se il render finisce con `peak=0.1306`, allora
`20 * log10(0.95 / 0.1306) = 17.2`, e lanci:

```bash
python3 mastering.py ambient_drone_30min.wav ambient_drone_30min_master.wav 17.2
```

Lo script stampa picco, RMS e crest in uscita. Criteri di controllo: **picco
sotto 0,95** (nessun clipping) e **crest intorno a 19 dB** (nessun pompaggio).
Se il picco esce più alto del previsto lo script applica da solo una rete di
sicurezza, ma è meglio rifare il calcolo.

---

## 7. MP3

```bash
ffmpeg -i ambient_drone_30min_master.wav -codec:a libmp3lame -b:a 320k ambient_drone_30min.mp3
```

Se non hai ffmpeg: su Windows `winget install ffmpeg`, su macOS
`brew install ffmpeg`, su Linux `sudo apt install ffmpeg`.

---

## 8. Riepilogo, da copiare e incollare

```bash
pip install numpy scipy

# test rapido
python3 drone_generator_v4.py --dur 1800 --seg 60 --out test60.wav

# render completo (8-10 minuti). --fade-in e' il tempo (assoluto) per
# raggiungere il livello di regime: default 15 s, accettabile 10-25.
# --sr 48000 evita il ricampionamento di Windows in shared mode (vedi sez. 2).
python3 drone_generator_v4.py --dur 1800 --fade-in 15 --sr 48000 --out ambient_drone_30min_48k.wav
# -> leggi il peak stampato, es. peak=0.1306

# mastering (sostituisci 17.2 col valore della formula)
python3 mastering.py ambient_drone_30min.wav ambient_drone_30min_master.wav 17.2

# MP3
ffmpeg -i ambient_drone_30min_master.wav -codec:a libmp3lame -b:a 320k ambient_drone_30min.mp3
```

---

## 9. Se qualcosa non torna

**`ModuleNotFoundError: No module named 'numpy'`** — l'ambiente non è quello in
cui hai fatto `pip install`. Su Windows prova `python -m pip install numpy scipy`
e lancia con `python` invece di `python3`.

**`--dur deve essere almeno 60 secondi`** — è un controllo voluto, sotto il
minuto il riverbero non ha spazio per esistere.

**Il file esce quasi muto** — succede se renderizzi solo i primi secondi con
`--seg`: il brano entra dal silenzio, quindi i primi istanti sono tenui per
progetto. Con il default `--fade-in 15` il livello di regime arriva però entro
15 s (misurato: da -58,5 a -24,9 dBFS nei primi 20 s, cioè +33,7 dB rispetto
alla versione precedente). Ascolta almeno i primi 30 secondi. Se anche così ti
sembra troppo tenue, abbassa `--fade-in` verso 10.

**L'inizio è troppo brusco** — alza `--fade-in` (per esempio 25). Non oltre i
30 s, perché il primo punto dell'arco di dinamica è a 240 s riscalati e un
fade-in più lungo comprimerebbe la rampa contro quel punto.

**Il file esce troppo piano** — manca il mastering, oppure hai dato un
pre-guadagno troppo basso. Il generatore scrive a `MASTER = 0.255`, quindi il
WAV grezzo è volutamente basso: serve headroom per il riverbero.

**Vuoi cambiare il carattere del brano** — le opzioni sono documentate in
`README_v4.md`, sezione delle fasi 12–14. Le due che contano di più:
`--rev-wet` (quanto riverbero) e `--high-level` (quanto accompagnamento acuto,
da 0 a 1).

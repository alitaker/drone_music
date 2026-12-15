# Riferimento completo dei parametri

Documento di riferimento per `drone_generator_v4.py` e `mastering.py`.
Elenca **tutti** i parametri passabili da riga di comando, i loro default, cosa
fanno, i valori sensati e le interazioni da conoscere. In fondo ci sono le
costanti che *non* sono esposte come opzione e il punto esatto del codice in cui
modificarle.

---

## I due programmi

Il progetto è composto da due script indipendenti:

| file | cosa fa | argomenti |
|---|---|---|
| `drone_generator_v4.py` | sintetizza il brano e scrive un WAV a 16 bit | 31 opzioni con nome |
| `mastering.py` | pre-guadagno + limiter di picco con look-ahead | 3 argomenti posizionali |

Il generatore scrive volutamente basso (`MASTER = 0.255`): serve headroom per il
riverbero. Il livello definitivo lo dà `mastering.py`.

Requisiti: `pip install numpy scipy`. `matplotlib` serve solo agli script
diagnostici, non al generatore.

---

## 1. Sintassi

```bash
python3 drone_generator_v4.py [opzioni]
python3 mastering.py SRC.wav DST.wav PRE_DB
```

Tutte le opzioni sono opzionali: `python3 drone_generator_v4.py` senza argomenti
produce il brano storico da 20 minuti, preset A, con acuti.

---

## 2. Elenco completo delle opzioni

Trentadue opzioni, in ordine alfabetico. La colonna "default" indica il valore
effettivo se l'opzione viene omessa.

| opzione | tipo | default | cosa fa |
|---|---|---|---|
| `--ap-g` | float | `0.62` | guadagno degli allpass di diffusione del riverbero |
| `--chunk` | float | `2.0` | durata del blocco di render in secondi |
| `--detune-hz` | float | calcolato | detune del PAD in Hz |
| `--detune-hz-mid` | float | calcolato | detune dello strato MEDIO in Hz |
| `--detune-scale` | float | `1.0` | moltiplicatore del detune in cent |
| `--dur` | float | `1200.0` | durata del brano in secondi |
| `--echo-damp` | float | `0.42` | smorzamento acuti dell'echo |
| `--echo-delay` | float | `2.875` | ritardo dell'echo in secondi |
| `--echo-fb` | float | `0.44` | retroazione dell'echo ping-pong |
| `--echo-hp` | float | `160.0` | passa-alto sul send dell'echo |
| `--echo-mix` | float | `0.62` | quanto echo si somma al segnale diretto |
| `--fade-in` | float | `15.0` | secondi per arrivare al livello di regime |
| `--high-beat` | float | `1.1` | distanza in Hz fra le voci dell'accordo acuto |
| `--high-level` | float | `1.0` | moltiplicatore del livello degli acuti |
| `--high-voices` | int | `4` | voci per nota dell'accordo acuto |
| `--lp-mid` | float | `0.0` | passa-basso sullo strato medio (0 = spento) |
| `--lp-pad` | float | `0.0` | passa-basso sullo strato pad (0 = spento) |
| `--no-high` | flag | assente | toglie del tutto l'accompagnamento acuto |
| `--only` | scelta | `all` | isola uno strato: `all`, `pad`, `mid`, `sub`, `high` |
| `--out` | stringa | automatico | percorso del WAV di uscita |
| `--preset` | scelta | `A` | progressione armonica: `A` oppure `B` |
| `--sr` | int | `44100` | frequenza di campionamento in Hz |
| `--rev-comb` | int | `24` | numero di comb del riverbero |
| `--rev-damp` | float | `0.22` | smorzamento acuti del riverbero |
| `--rev-hp` | float | `160.0` | passa-alto sul send del riverbero |
| `--rev-rt60` | float | `28.0` | tempo di riverbero RT60 in secondi |
| `--rev-wet` | float | `1.0` | moltiplicatore del livello di riverbero |
| `--seg` | float | nessuno | durata della finestra di test |
| `--start` | float | `0.0` | inizio della finestra di test |
| `--tag` | stringa | vuota | etichetta aggiunta al nome del file |
| `--vib-rate-mid` | float | `3.9` | frequenza del vibrato dello strato medio |
| `--xfade` | float | `1.6` | sovrapposizione fra due note consecutive |

---

## 3. Durata e finestra di render

### `--dur SECONDI`

Durata del brano. Default `1200` (20 minuti). Minimo accettato **60**: sotto il
minuto il riverbero non ha spazio per esistere e il programma si ferma con
`--dur deve essere almeno 60 secondi`.

| valore | durata | note generate |
|---|---|---|
| `600` | 10 min | 104 |
| `1200` | 20 min | 208 |
| `1800` | 30 min | 313 |
| `2400` | 40 min | 417 |

Il numero di note è `int(DUR / 5.75)`. **La lunghezza delle singole note non
cambia**: un brano più lungo ha *più note*, non note più lente. Il respiro resta
lo stesso.

Cambiando `--dur` vengono riscalate in proporzione tre automazioni, perché sono
scritte in secondi su una durata di riferimento di 1200 s:

| automazione | forma | a 30 min |
|---|---|---|
| dinamica | 0,72 → 0,85 → 1,0 → 0,80 → 0,35 | istanti × 1,5, culmine a 1170 s |
| wet del riverbero | 0,34 → 0,40 → 0,46 → 0,50 → 0,45 → 0,40 | istanti × 1,5 |
| ingresso degli acuti | 0 fino a 118 s, pieno a 150 s | 0 fino a 177 s, pieno a 225 s |

L'arco musicale resta quindi identico a qualsiasi durata: il culmine cade sempre
a 2/3 del brano. Restano invece **assoluti**, perché sono gesti e non proporzioni:
`--fade-in`, il fade-out finale di 14 s, il ritardo dell'echo e l'RT60.

### `--start SECONDI`

Inizio della finestra da renderizzare. Default `0`. La linea temporale resta
quella del brano completo: con `--start 900` si ottiene il brano *come suona a 15
minuti*, non un brano nuovo che parte da zero.

Non ha effetto senza `--seg`.

### `--seg SECONDI`

Durata della finestra di test. Senza questa opzione si renderizza il brano intero.

```bash
python3 drone_generator_v4.py --dur 1800 --seg 60 --out test60.wav
```

Tre cose da sapere:

1. **Sui bordi viene applicato un fade di 1,5 s**, così il ritaglio non produce
   click. È voluto e serve solo ai test: il render completo non ha fade
   artificiali oltre a quelli del brano.
2. **C'è un pre-riscaldamento** di `min(--start, 40)` secondi prima della
   finestra, scartato: echo e riverbero partono con la coda già piena invece che
  vuota. Per questo un test a metà brano costa il tempo da 0 fino a
  `--start + --seg`.

| comando | tempo di calcolo per 60 s di ascolto |
|---|---|
| `--seg 60` | ~15 s |
| `--start 900 --seg 60` | ~4 minuti |

### `--chunk SECONDI`

Durata del blocco di render. Default `2.0`. Non ha effetto sul suono: esiste solo
per verificare se un artefatto dipende dal blocchaggio. Se un difetto sparisce
cambiando `--chunk`, il problema è nel codice di concatenazione dei blocchi, non
nella sintesi.

---

## 4. Dinamica e fade

### `--fade-in SECONDI`

Tempo per raggiungere il livello di regime all'inizio del brano. Default **15**.

È un tempo **assoluto**, non riscalato da `--dur`: è un gesto, e deve durare lo
stesso a 20 e a 30 minuti. Viene limitato a `0,15 × durata` (minimo 2 s), così
con durate molto corte non finisce oltre il primo punto della tabella di
dinamica.

| valore | effetto |
|---|---|
| `5` | ingresso quasi immediato, può sembrare brusco |
| `10` | ingresso rapido, consigliato se 15 sembra lento |
| `15` | default, compromesso fra emergere dal silenzio e non far attendere |
| `25` | emersione lenta e graduale |
| oltre `30` | sconsigliato: il primo punto dell'arco è a 240 s riscalati e la rampa iniziale verrebbe schiacciata contro di esso |

Il fade è una coseno rialzata, quindi C1-continua ai due estremi: nessuno spigolo
all'inizio né alla fine della rampa. È l'**unico** fade-in del brano: la tabella
di dinamica parte già dal livello di regime e non fa una seconda rampa.

### Il fade-out

Non è un'opzione: è fisso a **14 secondi** alla fine del brano, sempre coseno
rialzata. Per cambiarlo vedi la sezione 11.

---

## 5. Strati e timbro

Il brano è costruito da quattro strati sovrapposti, tutti di sole sinusoidi:

| strato | frequenza | ruolo |
|---|---|---|
| `pad` | la nota base (43–65 Hz) | il corpo, 5 voci in unisono leggermente scostate |
| `sub` | la nota base e la sua ottava sotto | il peso grave, 20–40 Hz |
| `mid` | 4× la nota base | ciò che rende "pad" il suono invece di rumore |
| `high` | 8×–24× la nota base | l'accordo acuto, timbro tipo flauto |

### `--preset A|B`

La progressione armonica. Default `A`.

| preset | note base | accordo acuto |
|---|---|---|
| `A` | C2 G1 A1 F1 (65,41 / 49,00 / 55,00 / 43,65 Hz) | aperto, senza terza: fondamentale, quinta, ottava, dodicesima |
| `B` | Am F C G (55,00 / 43,65 / 65,41 / 49,00 Hz) | Am / Fmaj7 / Cadd9 / Gsus2, con terze e none |

Per crearne uno nuovo si aggiunge una voce al dizionario `PRESETS` in cima al
file: `bass` è la lista delle 4 note base, `chords` la lista degli accordi come
coppie `(rapporto, peso)`. I rapporti sono multipli della nota base in
intonazione giusta: `8` = fondamentale tre ottave sopra, `12` = quinta, `10` =
terza maggiore, `9.6` = terza minore, `15` = settima maggiore, `18` = nona.

### `--no-high`

Toglie completamente l'accompagnamento acuto. Si reinserisce semplicemente
omettendo l'opzione. Ha precedenza su `--high-level`.

### `--high-level MOLTIPLICATORE`

Livello dell'accompagnamento acuto. Default `1.0`.

| valore | effetto |
|---|---|
| `1.0` | normale |
| `0.5` | metà, più discreto |
| `0.2` | appena percettibile |
| `0` | spento, equivalente a `--no-high` |

Valori negativi vengono portati a zero.

### `--high-voices N`

Numero di voci per ogni nota dell'accordo acuto. Default `4`. Minimo 1.

Con `1` non c'è battimento: la nota è una sinusoide pura e ferma. Con più voci le
frequenze vengono scostate di `--high-beat` l'una dall'altra e si produce il
battimento lento che dà movimento.

### `--high-beat HZ`

Distanza in Hz fra le voci dell'accordo acuto. Default `1.1`.

È questa a produrre la pulsazione: `1.1 Hz` significa una pulsazione ogni 0,91 s.
Valori bassi (`0.3`–`0.6`) danno un movimento più lento e sospeso; valori alti
(oltre 3–4 Hz) entrano nella zona della roughness e si sentono come ronzio.

### `--only STRATO`

Isola uno strato per la diagnostica. Default `all`.

| valore | cosa resta |
|---|---|
| `all` | tutto |
| `pad` | solo il pad |
| `sub` | solo il grave (nota base + ottava sotto) |
| `mid` | solo lo strato a 4× |
| `high` | solo l'accordo acuto |

Riverbero ed echo restano attivi anche isolando uno strato: serve proprio a capire
se un artefatto nasce dalle note o dagli effetti. È così che è stato trovato il
flutter a 16–22 Hz della fase 14.

### `--lp-pad HZ` e `--lp-mid HZ`

Passa-basso dell'ottavo ordine sullo strato indicato. Default `0` = spento.

Servono a togliere la zona 2–4 kHz. **Attenzione**: sono stati provati per
eliminare il rattle a 13 Hz e si sono rivelati una pista sbagliata — misuravano
solo 0,5 dB di profondità di modulazione, cioè inaudibile, e costavano 7,7 dB in
2–4 kHz. Sono rimasti come strumento diagnostico, non come rimedio. Lasciali a 0
salvo che tu stia indagando su un artefatto preciso.

---

## 6. Riverbero

Il riverbero è un banco di comb a ritardo frazionario con smorzamento, seguito da
8 allpass di diffusione. È ciò che dà lo spazio.

### `--rev-rt60 SECONDI`

Tempo di riverbero. Default `28`.

| valore | effetto |
|---|---|
| `8`–`12` | spazio piccolo, la coda si chiude in fretta |
| `20` | ambiente medio |
| `28` | default, cattedrale |
| `40`+ | coda che non si chiude mai, rischio di accumulo |

Valori molto alti con un cambio di altezza ogni 5,75 s fanno convivere molte
altezze diverse nella coda: è la causa del flutter del basso descritta alla
sezione `--rev-hp`.

### `--rev-damp VALORE`

Smorzamento degli acuti dentro il loop del riverbero (polo del passa-basso).
Default `0.22`.

| valore | effetto |
|---|---|
| `0.22` | quasi nessuno smorzamento, coda brillante |
| `0.40` | coda media |
| `0.60` | coda scura, gli acuti si spengono prima |

### `--rev-comb N`

Numero di comb. Default `24`. Più comb significa modi più densi e meno effetto
pettine. Sotto 12 il riverbero comincia a suonare metallico e risonante; sopra 40
il costo di calcolo cresce senza vantaggi udibili.

### `--rev-wet MOLTIPLICATORE`

Livello del riverbero. Default `1.0`. `0` lo spegne del tutto, `0.5` lo dimezza,
`2.0` lo raddoppia. Il valore finale è questo moltiplicatore per la tabella di
automazione del wet (0,34 → 0,50 → 0,40 lungo il brano).

### `--ap-g VALORE`

Guadagno degli allpass di diffusione. Default `0.62`. `0` significa nessuna
diffusione: il riverbero diventa un semplice banco di comb e suona come un
pettine. Valori oltre `0.75` possono far divergere la coda.

### `--rev-hp HZ`

Passa-alto del quarto ordine sul **send** del riverbero. Default `160`. `0` =
spento.

È la correzione della fase 14 ed è la più importante di questo gruppo. Con RT60
28 s e un cambio di altezza ogni 5,75 s, nella coda convivono 4–5 altezze diverse.
A 50 Hz la banda critica è larga 30–100 Hz, quindi due altezze distanti 16–22 Hz
non vengono risolte come due note: sommano nello stesso filtro cocleare e
producono una modulazione di ampiezza alla loro differenza, cioè 16–22 impulsi al
secondo. Si sentono come **tick brevi** nel registro grave.

Tagliando il basso dal send, il riverbero resta lungo sugli acuti e il registro
grave resta pulito. Misurato: la profondità di modulazione in banda 30–120 Hz
scende da 5,16 dB a 0,21 dB, contro 0,30 dB del riferimento. **Non alzarlo a 0
senza motivo**: il difetto torna.

---

## 7. Echo

Echo ping-pong, cioè un ritardo che alterna i due canali. È applicato *prima* del
riverbero.

### `--echo-delay SECONDI`

Ritardo. Default `2.875`, cioè esattamente `NOTE_LEN / 2`. Non è un caso: metà
della durata di una nota fa sì che l'eco cada sul cambio di nota e si fonda con
esso invece di creare un ritmo proprio. Cambiandolo si perde questa relazione e
l'echo comincia a suonare come un evento separato.

### `--echo-fb VALORE`

Retroazione. Default `0.44`. `0` significa un solo rimbalzo. Sopra `0.7` la coda
diventa lunga e rischia di accumulare; sopra `0.9` può divergere.

### `--echo-damp VALORE`

Smorzamento degli acuti nell'echo. Default `0.42`.

| valore | effetto |
|---|---|
| `0.42` | brillante |
| `0.60` | medio |
| `0.75` | scuro, ogni rimbalzo perde gli acuti |

### `--echo-mix VALORE`

Quanto echo si somma al segnale diretto. Default `0.62`. `0` spegne l'echo
(equivalente a non usarlo), `1.0` lo rende molto presente. È un'addizione, non un
mix a percentuale: il segnale diretto resta sempre a livello pieno.

### `--echo-hp HZ`

Passa-alto del quarto ordine sul send dell'echo. Default `160`, `0` = spento.
Stessa logica di `--rev-hp`: tiene il basso fuori dall'eco. Misurato: il solo
echo contribuiva 6,45 dB di flutter in banda 30–120 Hz.

---

## 8. Battimento e detune

Il movimento del brano viene dal battimento fra sinusoidi vicine. Questi
parametri ne controllano la velocità.

### `--detune-hz HZ`

Detune del **pad** espresso in Hz invece che in cent. Se omesso viene calcolato
dai cent: `f × (2^(9·scale/1200) − 1)`.

Il motivo per cui esiste: con il detune in cent lo scostamento è proporzionale
alla frequenza, quindi il battimento cresce con l'armonico. Nove cent a 65 Hz sono
0,34 Hz (lento e piacevole), ma a 2159 Hz sono 11,2 Hz, che è la zona della
roughness. Esprimendolo in Hz ogni armonico batte alla stessa velocità lenta.

Il battimento all'armonico *n* vale `n × detune_hz`. Con `0.25` Hz l'ottavo
armonico batte a 2 Hz.

### `--detune-hz-mid HZ`

Come sopra, per lo strato **medio** (4×). È lo strato che produceva il ronzio a
13,3 Hz: con `0.25` Hz l'ottavo armonico batte a 2 Hz invece che a 13.

### `--detune-scale MOLTIPLICATORE`

Moltiplicatore del detune in cent di pad e voci medie. Default `1.0`. `0` elimina
il detune (unisono perfetto, nessun battimento). Per stare sotto i 3 Hz a 2,6 kHz
serve circa 2 cent, cioè `scale ≈ 0.22`.

Ha effetto solo dove `--detune-hz` o `--detune-hz-mid` non sono specificati,
perché quei due hanno precedenza.

### `--vib-rate-mid HZ`

Frequenza del vibrato dello strato medio. Default `3.9`. Il riferimento Envato ha
movimento intorno a 1 Hz: `1.3` è più calmo, `3.9` è il valore storico.

---

## 9. `--xfade SECONDI`

Sovrapposizione fra due note consecutive di pad e sub. Default `1.6`.

È la correzione che, insieme a `--rev-hp`, ha eliminato i tick brevi.

Con `0` si torna al comportamento classico: attacco 1,6 s, rilascio 2,6 s, durata
`NOTE_LEN + 0,35`. Il risultato è che la nota vecchia è **ancora a livello pieno**
quando entra la nuova, e per circa 3 secondi due altezze diverse suonano insieme
dentro la stessa banda critica. Misurato: 2,02 dB di modulazione da solo.

Con un valore maggiore di zero, attacco e rilascio valgono esattamente `--xfade` e
la nota dura `NOTE_LEN`. Le due envelope (smoothstep e il suo complemento) sommano
esattamente a 1, quindi il livello totale resta costante: nessun buco, nessun
rigonfiamento. La finestra in cui due altezze convivono scende da ~3 s a `--xfade`.

| valore | effetto |
|---|---|
| `0` | comportamento classico, il flutter torna |
| `0.8` | sovrapposizione molto corta, può dare un leggero senso di stacco |
| `1.6` | default, compromesso |
| `2.5` | più fluido, la finestra di convivenza si allarga |

Non metterlo a zero: da solo riporta 2,02 dB di flutter nel grave.

---

## 10. Uscita e nomi dei file

### `--out PERCORSO`

Percorso del WAV di uscita. Se specificato ha precedenza su qualsiasi nome
automatico.

### `--tag ETICHETTA`

Etichetta aggiunta al nome del file, **solo quando `--out` non è specificato**.

I nomi automatici sono:

| condizione | nome |
|---|---|
| senza `--seg` | `ambient_drone_20min_v4.wav` |
| senza `--seg`, preset B | `ambient_drone_20min_v4_B.wav` |
| con `--seg` | `test_{N}s_{preset}_{acuti}.wav` |

dove `{acuti}` è `senza_acuti` oppure `acuti{livello}`. Con `--tag prova` si
ottiene per esempio `ambient_drone_20min_v4_prova.wav`.

Il nome contiene `20min` anche quando la durata è diversa: è un nome storico, non
una descrizione. Per questo conviene sempre passare `--out`.

---

## 11. Costanti non esposte come opzione

Queste non si possono passare da riga di comando. Vanno cambiate nel sorgente,
e il punto è indicato.

| costante | valore | riga | cosa è |
|---|---|---|---|
| `SR_REF` | `44100.0` | 24 | frequenza su cui sono tarati i coefficienti "a orecchio" |
| `DUR_REF` | `1200.0` | 49 | durata di riferimento su cui sono scritte le automazioni |
| `CHUNK` | `2.0` | 51 | blocco di render (sovrascritto da `--chunk`) |
| `MASTER` | `0.255` | 53 | livello di uscita del generatore |
| `TABLE` | `16384` | 54 | punti della wavetable |
| `NOTE_LEN` | `5.75` | 56 | durata di una nota, misurata sul riferimento |
| `HIGH_GAIN` | `0.016` | 57 | livello di base dell'accordo acuto |

`SR` non e' piu' in questo elenco: dalla fase 17 e' un'opzione, `--sr`.

Altre costanti utili, tutte nel blocco di costruzione delle note:

| cosa | valore | dove |
|---|---|---|
| fade-out finale | 14 s | blocco `fade` nel loop di render |
| guadagno pad | `0.52 × dyn` | `notes.append(Note(t0, f, _pad_d, 0.52 * dyn, ...` |
| guadagno sub | `0.10 × dyn` | `sub_notes.append(Note(t0, f, _sub_d, 0.10 * dyn, ...` |
| guadagno ottava sotto | `0.007 × dyn` | seconda `sub_notes.append` |
| guadagno strato medio | `0.080 × dyn` | `mid_notes.append(Note(t0 + 0.20, f * 4.0, ...` |
| attacco/rilascio pad classico | 1,6 / 2,6 s | ramo `else` di `if XFADE > 0.0` |
| attacco/rilascio sub classico | 2,4 / 4,0 s | stesso ramo |
| attacco/rilascio strato medio | 3,2 / 4,2 s | `mid_notes.append(...)` |
| attacco/rilascio acuti | 2,2 / 4,5 s | `high_notes.append(FluteNote(...))` |
| vibrato pad | 4,6 Hz, profondità 0,0026 | `notes.append(... vib_rate=4.6, vib_depth=0.0026` |
| vibrato acuti | 5,0 Hz, profondità 0,0042 | `FluteNote(... vib_rate=5.0, vib_depth=0.0042` |
| ritardo d'ingresso acuti | +0,55 s sulla nota | `high_notes.append(FluteNote(t0 + 0.55, ...` |
| ritardo strato medio | +0,20 s sulla nota | `mid_notes.append(Note(t0 + 0.20, ...` |
| pan spread pad / medio / acuti | 0,45 / 0,72 / 0,62–0,96 | argomenti `pan_spread` |
| nota lunga ogni 16 | durata ×2 | `if i % 16 == 7: dur = NOTE_LEN * 2.0` |

Le tre tabelle di automazione, tutte riscalate da `_sc()`:

```python
# dinamica (valori assoluti, l'arco)
_DYN_ARC = [(240, 0.72), (480, 0.85), (780, 1.0), (1020, 0.80), (1200, 0.35)]
# wet del riverbero
[(0, 0.34), (300, 0.40), (600, 0.46), (900, 0.50), (1080, 0.45), (1200, 0.40)]
# ingresso degli acuti
[(0, 0.0), (118, 0.0), (150, 1.0)]
```

Per cambiare il carattere del crescendo si modificano i valori (la seconda
colonna), non gli istanti: gli istanti sono già riscalati in proporzione.

---

## 12. `mastering.py`

Tre argomenti **posizionali**, non opzioni:

```bash
python3 mastering.py SRC.wav DST.wav PRE_DB
```

| argomento | cosa è |
|---|---|
| `SRC.wav` | file in ingresso (l'uscita del generatore) |
| `DST.wav` | file in uscita, masterizzato |
| `PRE_DB` | pre-guadagno in dB da applicare prima del limiter |

`PRE_DB` si calcola dal picco stampato dal generatore:

```
PRE_DB = 20 × log10(0.95 / peak)
```

Esempio: con `peak=0.2598` si ottiene `20 × log10(0.95 / 0.2598) = 11.26`.

Costanti interne del limiter:

| costante | valore | cosa è |
|---|---|---|
| `TH` | `0.89` | soglia di picco |
| `BLK` | `64` | blocchi di ~1,45 ms |
| `LA_MS` | `80` | look-ahead, finestra del minimo |
| `REL_MS` | `40` | finestra di smoothing del guadagno |

Il limiter stampa riduzione massima e media, e applica una rete di sicurezza con
guadagno globale se il picco previsto supera la soglia. Con pre-guadagni molto
alti (oltre ~15 dB) la riduzione diventa udibile come pompaggio: meglio restare
sotto.

---

## 13. Ricette pronte

**Brano da 20 minuti, default**

```bash
python3 drone_generator_v4.py --out brano20.wav
python3 mastering.py brano20.wav brano20_master.wav 11.3
```

**Brano da 30 minuti, preset B, senza acuti**

```bash
python3 drone_generator_v4.py --dur 1800 --preset B --no-high --out brano30.wav
python3 mastering.py brano30.wav brano30_master.wav 11.3
```

**Ingresso più rapido**

```bash
python3 drone_generator_v4.py --fade-in 10 --out brano20.wav
```

**Riverbero più corto e coda più scura**

```bash
python3 drone_generator_v4.py --rev-rt60 16 --rev-damp 0.45 --out brano20.wav
```

**Spazio più ampio e più presente**

```bash
python3 drone_generator_v4.py --rev-rt60 36 --rev-wet 1.3 --echo-mix 0.75 --out brano20.wav
```

**Test da 60 secondi prima di impegnare mezz'ora di calcolo**

```bash
python3 drone_generator_v4.py --dur 1800 --seg 60 --out test60.wav
```

**Ascoltare un punto preciso del brano**

```bash
python3 drone_generator_v4.py --dur 1800 --start 900 --seg 60 --out test_meta.wav
```

**Diagnostica: solo il grave, senza effetti sul send**

```bash
python3 drone_generator_v4.py --only sub --rev-hp 0 --echo-hp 0 --seg 30 --out diag.wav
```

**Conversione MP3**

```bash
ffmpeg -i brano20_master.wav -codec:a libmp3lame -b:a 320k brano20.mp3
```

---

## 14. Interazioni e trappole

**`--no-high` ha precedenza su `--high-level`.** Se passi entrambi, vince
`--no-high`.

**`--detune-hz` ha precedenza su `--detune-scale`** per il pad, e
`--detune-hz-mid` per lo strato medio. `--detune-scale` agisce solo dove i due
valori in Hz non sono specificati.

**`--out` disattiva `--tag`.** Il tag serve solo a costruire il nome automatico.

**`--seg` comprime l'arco del brano.** Con `--dur 180` il culmine cade a 117 s e
il brano è già in calo a 180 s. Non confrontare i livelli degli ultimi secondi di
un test da 3 minuti con quelli di un test da 20: non sono la stessa parte del
brano.

**`--rev-hp 0` e `--echo-hp 0` riportano il flutter nel grave.** Sono i due
parametri che hanno risolto i tick brevi della fase 14. Se li azzeri per fare un
test, aspettati 5 dB di modulazione in banda 30–120 Hz.

**`--xfade 0` riporta il flutter anche da solo**, per un motivo diverso: la
sovrapposizione classica lascia due altezze a livello pieno per ~3 secondi.

**Il WAV grezzo è volutamente basso.** `MASTER = 0.255` serve a dare headroom al
riverbero. Un file che sembra troppo piano prima del mastering è normale.

**I primi secondi sono tenui per progetto.** Il brano entra dal silenzio. Con
`--fade-in 15` il livello di regime arriva però entro 15 secondi. Se ascolti solo
i primi 5 secondi di un test, stai ascoltando il fade-in, non il brano.

**La durata minima è 60 secondi.** Sotto, il programma si ferma: il riverbero non
ha spazio per esistere.

**Il render è a thread singolo**, a circa un quarto del tempo reale. Venti minuti
costano 8–10 minuti di calcolo e circa 710 MB per un brano da 30 minuti a 44,1
kHz stereo 16 bit.

---

## 15. Frequenza di campionamento (`--sr`)

### `--sr HZ`

Valori ammessi: da 8000 a 384000. Default `44100`.

Il brano non cambia: cambia solo la griglia su cui viene scritto. Tutto quello
che dipende da `SR` viene costruito dopo il parsing dell'opzione — i 24 ritardi
frazionari dei comb del riverbero (`d * SR`), gli 8 allpass diffusori, il
ritardo dell'echo (`round(delay_s * SR)`), le normalizzazioni dei passa-alto e
passa-basso su `SR/2`, i picchi di EQ del master, i periodi di drift e vibrato,
la lunghezza dei blocchi di render. Non serve toccare nient'altro.

```bash
python3 drone_generator_v4.py --dur 1200 --sr 48000 --out brano_48k.wav
```

### Perche' esiste

Su Windows l'audio in *shared mode* passa da un ricampionatore di sistema. Se il
dispositivo e' impostato a 48 kHz e il file e' a 44,1 kHz, quel ricampionatore
lavora sul rapporto esatto 160/147 e, con catene di effetti (APO) scadenti,
introduce discontinuita' di fase irregolari: si sentono come click che non
cadono mai nello stesso punto. Non sono nel file — sullo stesso file, su Android,
non ci sono. Renderizzare nativamente a 48 kHz toglie il ricampionamento di
mezzo.

### Cosa cambia davvero e cosa no

Misurato su una finestra di 8 s (da 100 s a 108 s, `--dur 120`), confrontando
44100, 48000 e 96000 Hz:

| grandezza | 44100 | 48000 | 96000 |
|---|---|---|---|
| RMS | −26,870 dBFS | −26,852 | −26,885 |
| crest factor | 13,73 dB | 13,72 | 13,62 |
| AM 30–120 Hz (mediana) | 0,34 dB | 0,34 | 0,35 |
| AM 30–120 Hz (max) | 0,43 dB | 0,43 | 0,42 |
| scarto massimo per banda d'ottava | — | 0,23 dB | 0,70 dB |
| scarto massimo dell'inviluppo (50 ms) | — | 0,12 dB | 0,86 dB |

Il **segnale asciutto** (riverbero ed echo spenti) e' identico fino al dither:
confrontando 48 kHz ricampionato a 44,1 kHz con il render nativo a 44,1 kHz si
ottiene un null di −64,9 dB, differenza massima 3 LSB su 32768, correlazione
0,99999984. A 96 kHz: null −62,2 dB, 6,5 LSB. Il generatore, insomma, non
dipende dalla frequenza di campionamento.

La **coda degli effetti** invece non e' identica al campione, ed e' inevitabile:
i ritardi dei comb e degli allpass cadono su una griglia di campioni diversa, e
l'interpolazione lineare del ritardo frazionario ha una risposta che dipende da
`fr`. A 44,1 kHz un comb da 29 ms vale 1278,9 campioni, a 48 kHz 1392,0: stesso
tempo, parte frazionaria diversa. Il risultato e' la stessa riverberazione con
la stessa energia per banda e la stessa modulazione, ma con le fasi modali
disposte diversamente. Si misura come differenza di forma d'onda (−35 dB
relativi), non come differenza di timbro o di livello: le bande d'ottava
coincidono entro 0,23 dB a 48 kHz. E' una diversa "realizzazione" dello stesso
riverbero, non un comportamento diverso.

### Lo smorzamento e' agganciato alla frequenza, non al coefficiente

Un passa-basso a un polo `y[n] = (1-a)x[n] + a y[n-1]` ha taglio
`fc = -ln(a) * SR / (2*pi)`: a parita' di `a` il taglio **scala con SR**. Finche'
`SR` era una costante non era un problema; esponendolo come opzione, un
coefficiente fisso avrebbe reso lo smorzamento di echo e riverbero piu'
brillante dell'8,8% a 48 kHz (0,42 darebbe 6087 Hz a 44,1 kHz e 6625 Hz a
48 kHz). Il coefficiente viene quindi ricalcolato come `a**(SR_REF/SR)`, cosi'
la frequenza di taglio resta la stessa a qualunque `--sr`. Con `--sr 44100`
l'esponente vale esattamente 1 e i render restano identici al bit alle versioni
precedenti (verificato con `cmp`).

### Effetti collaterali sul resto

`--sr` non tocca il nome del file: due render a frequenze diverse con lo stesso
`--out` si sovrascrivono. Usa `--tag` o `--out` per distinguerli. La dimensione
del file scala con `SR`: 30 minuti stereo 16 bit sono 318 MB a 44,1 kHz e 346 MB
a 48 kHz. Il tempo di calcolo cresce nella stessa proporzione.

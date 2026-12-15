# v4 — Ambient Meditation (finale)

Traccia Ambient / Drone / Meditation / Relax da **20 minuti esatti**, costruita per avvicinarsi al riferimento `Meditation_-_Music_-_Envato.mp3` rispettando il vincolo originale: **solo sinusoidi**, nessun campione, nessuno strumento reale, nessuna percussione.

File: `ambient_drone_20min_v4.mp3` (320 kbps) · `ambient_drone_20min_v4_master.wav` (44.1 kHz, 16 bit, stereo) · `anteprima_v4_3min.mp3`

---

## Le correzioni di questa revisione

### 1. Il rumore che sembrava il mare

Avevi ragione: c'era un problema strutturale. Il "velo d'aria" che avevo aggiunto per riempire gli spazi tra le armoniche era **rumore a banda larga da 100 Hz a 2 kHz a livello alto**. È esattamente la ricetta della risacca: banda larga, nessuna altezza definita, modulata lentamente. Il cervello lo legge come mare, non come strumento.

La diagnosi è misurabile. Ho calcolato la **flatness spettrale** (rapporto tra media geometrica e aritmetica dello spettro: vale 1 per il rumore bianco, tende a 0 per un suono intonato) nella banda 200 Hz–2 kHz, e il **pavimento tra le armoniche** (quanta energia c'è *fuori* dalle righe armoniche rispetto a quella *sulle* righe):

| | flatness 200–2 kHz | pavimento tra armoniche |
|---|---|---|
| riferimento Envato | 0.0051 | −2.0 dB |
| **v4 attuale** | **0.0007** | **−6.9 dB** |

Ora il brano è **sette volte più tonale del riferimento stesso** e il pavimento tra le armoniche è 5 dB più basso. Il mare non c'è più.

Come l'ho sostituito, invece di limitarmi ad abbassare il volume del rumore:

Il rumore residuo è stato ridotto di circa **nove volte** (da 0.075/0.115 a 0.0085/0.016) e **ristretto** a due bande calde: 200–900 Hz e 70–380 Hz. Non è più un tappeto largo, è un soffio discreto.

L'energia tolta è stata rimpiazzata con **contenuto intonato**, che è la vera definizione di pad. Ho aggiunto uno **strato intermedio a 4 volte la nota base** (quindi C4, G3, A3, F3 — stessa classe di nota, nessun conflitto armonico), con attacco di 3.2 s, rilascio di 4.2 s, tre voci scordate di 11 centesimi e un pan molto largo. È questo strato che dà spessore e "coro" al posto della nebbia.

Ho inoltre portato le voci principali da 3 a **5**, allargando lo scordato da 5 a 9 centesimi: cinque sinusoidi leggermente diverse sullo stesso tono producono quel battimento lento e morbido che è la firma del pad.

Infine ho **esteso la serie armonica** da 20 a 44 armoniche con una coda dolce, così l'aria sopra i 1.2 kHz è fatta di armoniche vere (intonate) e non di hiss.

### 2. I glitch all'attacco e alla fine delle note

Questo era un bug vero, non una questione di gusti. L'inviluppo che modulava il rumore era:

```
a frac = 0.9999  ->  e = 0.25
a frac = 0.0001  ->  e = 0.00
```

Cioè **un gradino di ampiezza 0.25 esattamente al confine di ogni nota**. Con note ogni 5.75 secondi, significa **208 salti** in venti minuti. Un gradino di ampiezza su un segnale a banda larga è, per definizione, un click: energia impulsiva distribuita su tutto lo spettro. Ed era sincronizzato con l'attacco e la fine di ogni nota, esattamente come lo hai descritto.

L'ho sostituito con una finestra che **parte da zero e torna a zero** con due smoothstep (salita su 22% del periodo, discesa sull'ultimo 38%). Ora l'inviluppo è continuo con la sua derivata prima.

Ho anche eliminato un secondo possibile artefatto: la voce acuta entrava con un interruttore secco (`1.0 if t0 > 120 else 0.0`). Ora entra con una rampa morbida tra il minuto 1:58 e il 2:30.

**Verifica.** Ho scritto un rilevatore che cerca discontinuità con la derivata seconda, che su una sinusoide liscia resta bassissima e schizza solo in presenza di uno spigolo:

| | prima | dopo |
|---|---|---|
| picchi di discontinuità | 1660 | **10** |
| ampiezza massima del salto | 0.00699 | **0.00427** |

Un fattore 166 nella riduzione dei picchi. I dieci residui sono tutti nel primo secondo, dentro il fade-in, dove il segnale è ancora quasi silenzioso.

## Il mastering

Il riferimento è un master commerciale molto compresso: picco fermo a 0.90 e RMS intorno a −12 dBFS, cioè un crest factor di appena 6 dB. Il mio rendering grezzo aveva crest di 12-13 dB, quindi suonava più basso e più "arioso" a parità di picco.

Ho aggiunto un **limiter di picco con look-ahead** (`mastering.py`): pre-guadagno di 7.0 dB, soglia 0.89, finestra di minimo di 80 ms e smoothing di Hann di 40 ms. Il guadagno scende *prima* del picco, quindi non c'è mai un intervento a posteriori sul transitorio.

Due dettagli che ho dovuto correggere durante lo sviluppo, perché la prima versione introduceva proprio i click che volevamo togliere. Il primo tentativo usava un attacco istantaneo, che crea un gradino nel guadagno: 39.144 discontinuità. Il secondo tentativo smussava la curva con una finestra *più larga* di quella del minimo, e lo smoothing cancellava le tacche strette causando overshoot fino a 1.04 (clipping). La versione finale usa una finestra di minimo larga il doppio di quella di smoothing, più una rete di sicurezza con guadagno globale.

Risultato: picco **0.8950**, nessun clipping, guadagno medio **+6.25 dB** sul corpo del brano (la sezione 600–720 s passa da −21.65 a −15.39 dBFS), riduzione massima del limiter **−2.9 dB** e solo sui picchi. Il rapporto tra il salto massimo e il livello RMS è **0.271** nel master contro **0.304** nel grezzo: il limiter ha reso il segnale *relativamente più liscio*, non meno.

Ho provato anche 9 dB di pre-guadagno: il livello sale solo di 1.2 dB in più (a −16.40 dBFS) perché entra in gioco la rete di sicurezza, e la riduzione massima arriva a −4.9 dB. Il limite non è il pre-guadagno, è il crest factor del materiale: i primi due minuti e gli ultimi due stanno 25 dB sotto il corpo centrale, e questo è l'arco dinamico che il brano deve avere. Comprimere di più per alzare l'RMS complessivo significherebbe schiacciare proprio l'arco che rende il pezzo meditativo. Ho tenuto 7 dB.

## La domanda: «è normale che sembri lo-fi?»

La risposta breve è: **no, non era normale, ma il campionamento non c'entrava nulla.**

Ho fatto tre test separati per capire da dove venisse la sensazione di bassa qualità.

**Test 1 — aliasing.** Ho renderizzato una singola voce senza detune a 44.1 kHz e la stessa a 96 kHz, poi ho riportato la versione a 96 kHz a 44.1 kHz con `resample_poly` e ho misurato l'energia *inarmonica* dentro la banda armonica, cioè tutto ciò che non è multiplo della fondamentale e che quindi è spazzatura da aliasing o da distorsione. Risultato: **−77 e −83 dB** a 44.1 kHz, e a 96 kHz la differenza è **0.0 dB** per 43.65, 65.41 e 130.81 Hz, **−1.3 dB** per 261.63 Hz. Cioè: l'oscillatore è già pulito e portarlo a 96 kHz non cambia praticamente niente. Il campionamento non era il problema.

**Test 2 — quantizzazione.** Ho misurato l'errore di quantizzazione a 16 bit senza dither su un segnale a −33.5 dBFS: **−101.1 dBFS**. È 68 dB sotto il segnale, completamente inudibile. Anche qui, niente da guadagnare alzando i bit. Ho comunque aggiunto un **dither TPDF a 0.5 LSB** prima della quantizzazione, che è la prassi corretta e costa nulla: elimina la correlazione tra errore e segnale e la distorsione a bassi livelli.

**Test 3 — il riverbero, ed è qui che stava il colpevole.** Ho misurato il **«comb ripple»**, cioè quanto la risposta in frequenza della coda si discosta dall'essere piatta. Un riverbero fatto bene sta tra 2 e 3 dB. Il mio vecchio Schroeder a 8 comb con ritardi interi stava a **15.80 dB**. Quindici decibel di colorazione risonante sono esattamente ciò che si sente come «riverbero metallico da plugin economico», e quel tipo di colorazione è la firma acustica del lo-fi.

Ho misurato la relazione tra ripple e numero di comb: 4 comb → 20.37 dB, 8 → 15.80, 12 → 10.56, 16 → 7.60. Aggiungere comb aiuta ma da solo non basta. Allora ho riscritto il riverbero (`DampedComb` + `FracAllpass`): **24 comb a ritardo frazionario** (interpolazione a due punti, così i ritardi non sono più multipli del periodo di campionamento e le risonanze non si allineano), **damping passa-basso a un polo dentro l'anello** (che è anche fisicamente corretto: l'aria assorbe gli acuti prima dei bassi) e **8 allpass a ritardo frazionario** in serie come diffusori. Risultato: **6.30 dB** di ripple, cioè due volte e mezzo meglio. Ho anche prototipato una **FDN con matrice di Hadamard**, che dava una coda più naturale (decadimento lineare, R²=0.99, e scurimento progressivo degli acuti), ma stava a 19–21 dB di ripple: l'ho scartata.

Il terzo effetto collaterale è stato che, togliendo il rumore bianco della revisione precedente, si è svuotata la parte alta dello spettro e il nuovo riverbero, più ricco di medi, ha sbilanciato il timbro. L'ho corretto con contenuto **intonato** invece che rumoroso: la voce acuta a 16× è scesa da 12 a 8 armoniche con rolloff più ripido, lo strato intermedio è stato abbassato, il sub-ottava ridotto, e ho aggiunto un taglio di −5 dB a 800 Hz sul master.

In sintesi: il «lo-fi» veniva da un riverbero risonante, non dal campionamento. Alzare il sample rate a 96 kHz avrebbe raddoppiato la dimensione del file senza cambiare un solo decibel di ciò che senti.

## Acuti con timbro "flauto" e progressioni selezionabili

**Perché le sinusoidi acute suonavano metalliche.** Il detune era espresso in cent, e i cent sono relativi: a 1570 Hz uno scarto di 16 cent tra voci adiacenti dà battimenti di ~15 Hz (con gli estremi a ~59 Hz), cioè proprio la zona di massima rugosità percepita. Sotto i 100 Hz gli stessi cent danno battimenti lenti e piacevoli, in alto danno "ruvido e metallico". In più tutte le voci avevano lo stesso vibrato e un timbro fisso.

**Cosa fa `FluteNote`** (solo sinusoidi, nessun rumore): scarto tra voci fissato in **Hertz** (1,1 Hz a qualsiasi altezza, invece di 5-15 Hz); vibrato con frequenza, profondità e fase **diverse per ogni voce**, più una lenta deriva di intonazione indipendente; timbro che **si muove**, ricco all'attacco (armoniche 2a −7 dB, 3a −14 dB) e morbido a regime (2a −16 dB, 3a −28 dB), come un fiato che parte più forte e si ammorbidisce; piccolo glide d'attacco (parte 28 cent sotto e sale in 0,22 s); leggera modulazione d'ampiezza indipendente per voce. Misurato su una nota isolata: energia fuori dalle armoniche 76 dB sotto, cioè nessun rumore.

**Progressioni.** Il generatore ora prende `--preset`:

```
python3 drone_generator_v4.py --preset A    # melodia originale C2 G1 A1 F1
python3 drone_generator_v4.py --preset B    # La min / Fa maj7 / Do add9 / Sol sus2
```

Il preset **A** ha la stessa linea di basso di prima (C2 G1 A1 F1, ogni 5,75 s). Il preset **B** usa gli stessi quattro bassi in altro ordine (A1 F1 C2 G1) e accordi più colorati, con terze e settime in intonazione giusta (rapporti 9,6 / 10 / 15 / 18). Per crearne un terzo basta aggiungere una voce al dizionario `PRESETS`: quattro note di basso e quattro accordi come liste di (rapporto, peso). Il livello si normalizza da solo sul numero di note.

## Accompagnamento acuto: spegnerlo, regolarlo, test brevi

Il generatore ha ora tre opzioni, tutte reversibili (non cambiano nulla se omesse):

```
--no-high            toglie del tutto l'accompagnamento acuto
--high-level 0.5     lo porta alla meta' (1.0 = normale, 0 = spento)
--start 300 --seg 180   renderizza solo 180 s a partire dal secondo 300
```

Esempio del test da 3 minuti senza acuti: `python3 drone_generator_v4.py --preset A --no-high --start 300 --seg 180`. Per reinserirli basta omettere `--no-high` (oppure passare `--high-level 1`). Con `--no-high` le note acute non vengono nemmeno create. La finestra di test usa la stessa linea temporale del brano da 20 minuti (stessi accordi, stessa dinamica) con 40 s di pre-riscaldamento scartati, in modo che echo e riverbero partano con la coda già piena; ha una dissolvenza di 1,5 s ai bordi.

Nel test, tolti gli acuti, restano comunque righe sopra i 700 Hz: sono le armoniche alte del pad, che cadono sugli stessi multipli della nota base. Differenza di livello per banda con/senza acuti: nessuna sotto i 630 Hz, 0,6-0,7 dB tra 630 e 2500 Hz, 0,2 dB sopra.

## Verifica spettrale finale

Confronto tra i 60 secondi centrali (600–660 s) e i 60 secondi del riferimento dopo il silenzio iniziale (9–69 s).

| banda | riferimento | v4 | scarto |
|---|---|---|---|
| 20–40 Hz | −31.8 dB | −29.1 | +2.7 |
| 40–80 Hz | 0.0 | 0.0 | 0.0 |
| 80–160 Hz | −7.7 | −6.4 | +1.3 |
| 160–315 Hz | −7.0 | −6.5 | +0.5 |
| 315–630 Hz | −24.6 | −24.1 | +0.5 |
| 630–1250 Hz | −29.1 | −32.3 | −3.2 |
| 1250–2500 Hz | −39.6 | −42.9 | −3.3 |
| 2500–5000 Hz | −54.6 | −54.9 | −0.3 |
| 5000–10000 Hz | −77.3 | −62.5 | +14.7 |
| 10000–20000 Hz | −96.5 | −69.8 | +26.7 |

Nella banda **20 Hz – 5 kHz**, cioè dove sta tutto il contenuto musicale, lo scarto medio è **1.44 dB**. Le due bande 630-2500 stanno 3.2-3.3 dB sotto il riferimento: è la conseguenza diretta e voluta della rimozione del rumore, che lì aggiungeva energia. Ho preferito un brano 3 dB più scuro ma senza soffio, invece di un brano allineato al numero ma con il rumore che sentivi.

Le due bande più alte vanno lette con attenzione, perché i numeri assoluti ingannano. Il riferimento lì sta a **−77 e −96 dB** sotto il picco: è un MP3 a 128 kbps di un pad scuro, filtrato in modo brutale sopra i 5 kHz. La v4 sta a −62 e −70 dB. In entrambi i casi parliamo di livelli che stanno 60-70 dB sotto la musica, cioè **sotto la soglia di udibilità** in qualsiasi ascolto reale. Lo scarto di +15 e +27 dB è quindi uno scarto *tra due silenzi*, non un difetto timbrico. Se volessi allineare anche quelle due bande dovrei aggiungere un filtro passa-basso a 5 kHz, cioè peggiorare deliberatamente il brano per far tornare un numero: non lo faccio.

L'immagine stereo resta vicina al riferimento: mid/side **−4.31 dB** contro **−6.46**, correlazione **0.461** contro **0.649**. Il campo è leggermente più largo, coerente con lo strato intermedio a pan ampio.

## La struttura del brano

La melodia è la stessa del riferimento, misurata nota per nota: **C2 (65.41 Hz) → G1 (49.00) → A1 (55.00) → F1 (43.65)**, cambio ogni **5.75 s**, con una nota che resta ferma il doppio ogni sedici. L'accompagnamento acuto è a **16 volte** la nota base (C6, G5, A5, F5) e segue la stessa progressione, sfasato di 0.55 s.

L'arco dinamico misurato in RMS per minuto: **−45.3 dB** nel primo minuto, crescita continua e regolare fino al massimo di **−14.8 dB al minuto 14**, poi discesa graduale fino a **−23.5 dB** nell'ultimo minuto e fade a **−61.5 dBFS** negli ultimi due secondi. Il riverbero ha RT60 di **28 secondi**, quindi la coda continua a suonare ben oltre la fine del file.

## Controlli tecnici

Durata esattamente **1200.000 s**. Picco **0.8931**, nessun clipping, curvatura massima 0.155 (un click vero a 16 bit sarebbe nell'ordine di 1.0-2.0). Ho verificato specificamente i confini dei blocchi di render: la curvatura massima su tutti i 600 confini è 0.099, **inferiore** al massimo globale di 0.155, quindi i blocchi non lasciano artefatti. Melodia verificata: la nota base segue C2→G1→A1→F1 per tutta la durata. L'accompagnamento acuto traccia correttamente la progressione.

## Come rigenerarlo

```
python3 drone_generator_v4.py                              # ~90 s, WAV grezzo
python3 mastering.py ambient_drone_20min_v4.wav \
                    ambient_drone_20min_v4_master.wav 7.0  # limiter + livello
python3 verifica_v4.py                                     # durata, picco, melodia
python3 misura_v4.py                                       # bande d'ottava, stereo
python3 rapporto_rumore.py                                 # flatness / pavimento
python3 glitch.py ambient_drone_20min_v4_master.wav        # discontinuità
python3 confronto_v4.py                                    # immagine di confronto
```

I parametri che contano di più: `HIGH_GAIN` (il livello dell'accordo acuto, ora 0.016), `PRESETS` (basso e accordi), `NOTE_LEN` (velocità della melodia), `rt60` nel riverbero e il pre-guadagno in `mastering.py` (loudness). `AIR_GAIN` e `AIR2_GAIN` sono a zero e vanno lasciati a zero: qualunque rumore aggiunto si sente come soffio separato.

## Il compromesso da conoscere

Questo brano **non contiene rumore**, per scelta. La conseguenza è che la flatness spettrale è 0.0010 contro 0.0051 del riferimento: il nostro è più "pulito" di una registrazione vera, e questo è il motivo per cui un pad di sole sinusoidi può suonare sintetico. Il rimedio che ho adottato non è il rumore ma la **distribuzione**: invece di una nota acuta sola, un accordo di quattro note larghe e scordate, così nessuna singola altezza emerge dal corpo del suono. Se un domani volessi recuperare un po' di "aria", il parametro è `AIR_GAIN`, ma va tenuto sotto 0.01 e sopra i 900 Hz: sopra quella soglia è velo, sotto è risacca.

## Limiti, onestamente

Il riferimento è un brano prodotto con campioni reali, riverberi a convoluzione e una grana che nessuna somma di sinusoidi può replicare. La v4 ne riproduce struttura armonica, melodia, velocità di cambiamento, ampiezza stereo, bilancio spettrale e arco dinamico con uno scarto medio di 1.4 dB nella banda musicale. Quello che resta diverso è che nel riferimento le armoniche sono **larghe e instabili**, nella v4 sono righe più precise: è il motivo per cui il riferimento ha ancora una leggera foschia e la v4 no. In questa revisione quella foschia è stata volutamente eliminata perché la percepivi come rumore; se un giorno la volessi indietro, ma *intonata* invece che bianca, si può ottenere con rumore risonante accordato sulle armoniche della nota.

Una cosa che va detta con chiarezza, perché è il punto della tua domanda: **44.1 kHz / 16 bit è lo standard del CD, non un formato di serie B.** L'orecchio umano arriva a 20 kHz; a 44.1 kHz la banda riproducibile arriva a 22.05 kHz, quindi c'è margine. I 16 bit danno 96 dB di dinamica, e questo brano ne usa sì e no 40. Portare il file a 96 kHz / 24 bit non aggiungerebbe un solo evento sonoro udibile: aggiungerebbe solo byte. Se un domani il brano dovesse passare in un processo di post-produzione pesante (compressione multibanda spinta, pitch shift, time-stretch), allora lavorare a 96 kHz aiuterebbe a non accumulare errori di arrotondamento — ma per l'ascolto, quello che hai è già il massimo che serve.

Se invece il «lo-fi» che senti è un'altra cosa — per esempio un fruscio di fondo, un ronzio, una sensazione di «mp3 a basso bitrate» — dimmelo e lo cerco con lo stesso metodo: misura, non impressione.

## Fase 11 — il «rumore di interferenza metallica»: non era il riverbero

La tua ipotesi era che il disturbo stesse nel riverbero o nell'echo. L'ho presa sul serio e l'ho verificata prima di toccare qualsiasi altra cosa, perché era un'ipotesi ragionevole: un riverbero a pettine e un echo in retroazione sono le due sorgenti classiche di colorazione metallica. Il risultato della verifica è però netto, e vale la pena raccontarlo perché cambia la diagnosi.

**Primo passo: il riverbero e l'echo, misurati da soli.** Ho misurato la risposta all'impulso del riverbero e dell'echo separatamente, guardando tre cose: il tempo di decadimento per banda d'ottava, il *ripple* (quanto la risposta in frequenza della coda si discosta da una curva liscia, cioè quanto «pettina») e quanta energia resta sopra i 4 kHz nella coda. Il riverbero attuale, con `damp = 0.22`, ha il passa-basso del loop che taglia a 13.8 kHz: praticamente nessuno smorzamento, e infatti la coda resta brillante. Alzando `damp` a 0.45 il ripple scende da 13.0 a 10.3 dB e l'energia sopra 4 kHz nella coda crolla di 8.8 dB; a 0.60 il ripple è 9.0 dB e l'energia in alto è 17 dB più bassa. Sulla carta era il colpevole perfetto.

**Secondo passo: ho corretto un bug vero nell'echo.** Lo «smorzamento» dell'echo non era un filtro: era una media a blocchi, `lpL = damp*lpL_blocco_precedente + (1-damp)*dL`, che mescolava due blocchi da 2 secondi invece di filtrare campione per campione. Funzionava solo perché la dimensione del blocco è costante, e in pratica non smorzava nulla: ogni ripetizione tornava a piena banda. L'ho sostituito con un vero passa-basso a una polo con stato persistente. È una correzione giusta a prescindere, ma non era la causa del metallico.

**Terzo passo: quattro varianti da tre minuti, sulla stessa finestra.** Ho reso reversibili tutti i parametri (`--rev-damp`, `--rev-rt60`, `--rev-comb`, `--rev-wet`, `--ap-g`, `--echo-fb`, `--echo-damp`, `--echo-mix`, `--echo-delay`) e ho renderizzato quattro versioni della stessa finestra 300–480 s con gli acuti attivi: base, riverbero scuro, echo scuro, e combinata. Il confronto spettrale è stato deludente nel senso più utile: **le quattro versioni differiscono per meno di 0.5 dB in ogni banda d'ottava sopra i 125 Hz.** Cambiare riverbero ed echo, in questo brano, non cambia praticamente nulla di udibile.

**Quarto passo: ho isolato il contributo di riverbero ed echo sottraendolo.** Ho renderizzato la stessa finestra due volte, una con `--rev-wet 0 --echo-mix 0` e una normale, e ho sottratto. Il contributo di riverbero ed echo è **+2.39 dB** sul livello, ed è quasi tutto sotto i 500 Hz: sopra i 500 Hz sta 21 dB sotto, sopra i 2 kHz 35 dB sotto. In altre parole riverbero ed echo, in questo brano, sono un **rinforzo grave**, non una fonte di metallo. Non potevano essere la causa.

**La causa vera.** Ho allora misurato la *modulazione di ampiezza* per banda, che è la grandezza che corrisponde alla sensazione di «ruvidità» metallica: un tono che pulsa 10–20 volte al secondo suona come un ronzio metallico, mentre lo stesso tono che pulsa una o due volte al secondo suona come un respiro. Nella banda 2–4 kHz il nostro brano aveva un picco isolato a **13.3 Hz** di **67.5 dB** sopra il fondo di modulazione; il riferimento, nella stessa banda, ha il suo picco a **1.05 Hz**. Ecco il metallico.

L'aritmetica spiega tutto. Con un detune in cent, il battimento tra due voci adiacenti vale `f·(2^(c/1200) − 1)`: cresce con la frequenza. Il pad ha 9 cent, le voci medie 11. A 2600 Hz, 9 cent danno 13.55 Hz di battimento, che è esattamente il picco misurato. A 65 Hz gli stessi 9 cent danno 0.34 Hz, un battimento lento e piacevole: per questo il problema non si sentiva nel grave ed era tutto negli armonici alti.

Per attribuire la colpa allo strato giusto ho aggiunto `--only pad|mid|sub|high`, che isola uno strato alla volta con riverbero ed echo spenti. Il risultato è stato inequivocabile: il pad da solo ha il picco a 1.13 Hz (pulito), gli acuti a 1.90 Hz, il sub è trascurabile, e **lo strato medio a 4× ha il picco a 13.33 Hz per 76 dB**. È lo strato medio, non gli acuti e non il riverbero: il suo ottavo armonico, a 2088 Hz, batteva a 13.3 Hz.

**Il rimedio, e perché in Hz.** Ho dato allo strato medio un detune in Hz (`--detune-hz-mid`), cioè uno scostamento fisso in hertz invece che proporzionale. Con 0.15 Hz l'ottavo armonico batte a 1.2 Hz e il dodicesimo a 1.8 Hz. Ho poi aggiunto `--vib-rate-mid` perché, tolto il battimento, il picco dominante restava il vibrato dello strato medio a 3.9 Hz: portandolo a 1.3 Hz il movimento si calma e si allinea al riferimento.

**Il risultato finale.** Nella banda 2–4 kHz il picco di modulazione passa da 13.28 Hz a **1.00 Hz**, contro 1.05 Hz del riferimento; il componente a 13.3 Hz scende da 58.2 a **39.8 dB**, cioè 18.4 dB in meno, contro i 35.1 dB del riferimento. Il resto non cambia: le bande d'ottava restano entro 0.9 dB dalla versione precedente, il RMS è identico (−25.19 dBFS), la durata è 180.000 s, la curvatura massima 0.034 (un click darebbe 1–2), il picco 0.412. È lo stesso brano, senza il ronzio.

**Come ascoltare il confronto.** `prima_metallico_3min.mp3` è la versione precedente, `dopo_pulito_3min.mp3` è quella corretta: stessa finestra, stesso mastering (picco 0.890, RMS −17.1 dBFS), così l'unica differenza è il metallico. La correzione completa si ottiene con:

```
python3 drone_generator_v4.py --detune-hz-mid 0.15 --vib-rate-mid 1.3
```

Tutti i parametri restano opzionali e reversibili: senza di essi il generatore si comporta come prima, e `--only` serve solo alla diagnostica.

---

# Fase 12 — la causa vera: due bug di stato nel motore di riverbero e nel motore di note

La fase 11 si era chiusa con una diagnosi sbagliata. Avevo attribuito il «ronzio metallico» allo strato medio e consegnato due file di confronto, `prima_metallico_3min.mp3` e `dopo_pulito_3min.mp3`. La risposta dell'utente \u00e8 stata netta e ha cambiato tutto: **\u00abIl ronzio \u00e8 identico in entrambe i test. Si sente gi\u00e0 dall'inizio anche quando le altre armoniche sono pi\u00f9 tenui. C'\u00e8 sempre ma non \u00e8 continuo, aumenta e diminuisce ogni circa 1-2 secondi. Gli altri suoni sono molto pi\u00f9 allungati.\u00bb**

Tre informazioni, tutte decisive. Primo: il ronzio \u00e8 **identico** nei due file, quindi non era lo strato medio che avevo modificato. Secondo: c'\u00e8 **dall'inizio**, anche quando le altre armoniche sono ancora tenui, quindi non \u00e8 un battimento fra armoniche (che crescerebbe con il livello). Terzo, e pi\u00f9 importante: **non \u00e8 continuo, sale e scende ogni 1-2 secondi**, mentre il resto del brano \u00e8 molto pi\u00f9 allungato. Un periodo di 1-2 secondi non \u00e8 una frequenza musicale: \u00e8 una **periodicit\u00e0 strutturale**, cio\u00e8 un artefatto che si ripete a intervalli regolari.

## Il primo indizio: il render dipendeva dalla dimensione dei blocchi

Il generatore scrive il file a blocchi da 2.0 secondi. Se il motore \u00e8 lineare e senza stato nascosto, il risultato deve essere identico qualunque sia la dimensione del blocco. Ho reso il blocco configurabile (`--chunk`) e ho reso la stessa finestra di 20 secondi a 2.0, 4.0 e 8.0 secondi. I tre file avevano spettri identici entro 0.7 dB, ma **correlazione 0.0106** fra il render da 2 s e quello da 8 s, con picchi diversi (0.2710 / 0.2560 / 0.2621). Due segnali con lo stesso spettro e correlazione nulla differiscono solo per la **fase**: c'\u00e8 uno stato che viene inizializzato o avanzato in modo diverso a seconda di dove cadono i confini di blocco.

Il passo successivo \u00e8 stato misurare la **curvatura di secondo ordine** (`|x[i+1] \u2212 2x[i] + x[i\u22121]|`) ai confini di blocco da 2 secondi e confrontarla con il valore nel resto del file. Ai confini valeva **15.45 volte** il valore altrove. Un segnale continuo non ha motivo di avere una discontinuit\u00e0 ogni 2.000 secondi esatti: quella \u00e8 la firma di un artefatto introdotto dal codice.

## Bug 1 \u2014 la lettura «vecchia» nel delay frazionario

Isolando gli stadi con `--only` e con riverbero ed echo spenti uno alla volta, il conto \u00e8 stato: riverbero da solo **7.80\u00d7** di artefatto ai confini, echo da solo 1.50\u00d7, note da sole 1.0\u00d7. Il colpevole era il riverbero. Un test unitario ha chiuso la questione: lo stesso segnale passato in un blocco unico da 8 secondi e in quattro blocchi da 2 secondi dava una differenza massima di **0.1557 esattamente a t = 2.000 s**, con il campione al confine che valeva `\u22120.003564` in un caso e `+0.152172` nell'altro. Un singolo campione sbagliato, a ogni confine.

La causa \u00e8 nel modo in cui `DampedComb` e `FracAllpass` leggono il *tap* a ritardo frazionario. La versione precedente processava un blocco di `Di+1` campioni e leggeva il campione precedente al tap con `buf[idx-1]`, scrivendo per\u00f2 il buffer solo **dopo** aver letto tutto il blocco. Per ogni campione del blocco tranne il primo, `buf[idx-1]` \u00e8 una posizione che il blocco sta *per scrivere*: contiene quindi un valore **vecchio**, di un giro precedente. Non \u00e8 un errore di arrotondamento, \u00e8 una lettura di dati sbagliati, e dipende da come il blocco \u00e8 allineato. Blocchi di `Di`, `Di\u22121` o 64 campioni differivano tutti dal riferimento campione-per-campione di circa 0.286: l'errore \u00e8 intrinseco allo schema di indicizzazione, non alla dimensione del blocco.

La correzione \u00e8 leggere a un indice esplicito, `rd = (pos + arange(k) \u2212 D) mod M` con `M = 2\u00b7Di + 8` e blocchi di `k = min(Di, n\u2212i)`, cos\u00ec le posizioni lette sono sempre `D` campioni indietro rispetto a quelle scritte e non si sovrappongono mai. Verificata contro un riferimento puramente campione-per-campione: differenza massima **0.000e+00 / 5.0e\u221216 / 8.3e\u221215** per gli allpass e **0.000e+00 / 5.0e\u221214 / 2.7e\u221214** per i comb. Corrispondenza esatta.

Vale la pena notare *perch\u00e9* questo produce un ronzio e non un click isolato. I ventiquattro comb hanno ritardi fra 29 e 93 ms, cio\u00e8 **da 10.7 a 34.5 Hz**. Un errore periodico iniettato in un anello di retroazione a quel ritardo produce una modulazione di ampiezza proprio in banda di roughness, dove l'orecchio sente \u00abmetallo\u00bb. E siccome l'errore si ripete a ogni blocco, il ronzio **si gonfia e si sgonfia ogni 2 secondi**. \u00c8 letteralmente la descrizione dell'utente.

## Bug 2 \u2014 il riferimento di fase era il bordo del blocco, non l'attacco della nota

Corretto il riverbero, il render dipendeva ancora dai blocchi. Con `--start 0` i render a 2, 4 e 8 secondi erano **bit-identici** (differenza 0.000e+00); con la finestra di test (che parte 40 secondi prima per riempire la coda del riverbero) tornavano a divergere. La differenza stava quindi nell'**inizio** del render, non nella fine.

`Note.render` accumula la fase con `ph = self.phases[k] + cumsum(2\u03c0\u00b7inst/SR)` e poi salva `self.phases[k] = ph[-1] mod 2\u03c0`. La fase avanza **solo nei blocchi in cui la nota viene effettivamente resa**. Se una nota comincia a `t0 = 259.95` e il primo blocco che la tocca parte da 258.0 (blocchi da 2 s) oppure da 256.0 (blocchi da 4 s), la nota viene resa a partire da quel bordo con fase zero: il suo riferimento di fase \u00e8 il bordo del blocco, non `t0`. Risultato: la stessa nota parte con una fase diversa a seconda della dimensione dei blocchi, e due sinusoidi gravi sfasate di poco si sommano in modo completamente diverso. Era esattamente il sintomo misurato: RMS identico a sei cifre, forme d'onda in controfase (correlazione \u22120.74), spettro invariato.

La correzione \u00e8 rendere solo i campioni che cadono dentro la vita della nota, `m = (t >= t0) & (t < end)`, e passare `t[m]` a `render`. La fase parte sempre dal primo campione \u2265 `t0`, quindi il riferimento \u00e8 `t0` e non dipende pi\u00f9 da dove cadono i confini.

## Verifica

Dopo le due correzioni, la catena completa (note, echo, riverbero, equalizzatore, limiter, dither) resa a 2, 4 e 8 secondi d\u00e0 **correlazione 0.99999996** e differenza massima **3.052e\u221205**, che \u00e8 esattamente l'ampiezza del dither TPDF (due estrazioni indipendenti da \u00b10.5 LSB). Non resta nessuna dipendenza dai blocchi.

La curvatura ai confini da 2 secondi passa da **15.45\u00d7** a **1.20\u00d7**. Il rilevatore di click sulla finestra di 3 minuti passa da **48.664 finestre candidate su 60.136 (81%)**, mediana del rapporto 12.1 e 99\u00b0 percentile 47.8, a **6.901 su 60.136 (11%)**, mediana 6.2 e 99\u00b0 percentile 11.0. La periodicit\u00e0 a 0.5 Hz (cio\u00e8 il periodo di 2 secondi) misurata sull'inviluppo passa da **11.57 dB** a **\u22121.40 dB**, cio\u00e8 13 dB in meno, e ora sta **sotto** il riferimento, che vale 6.24 dB.

Il confronto controllato \u00e8 fra due render della stessa finestra 300\u2013480 s con le stesse opzioni, prodotti dal codice prima e dopo la correzione: `prima_fix_3min.mp3` e `dopo_fix_3min.mp3`. Stesso mastering (pre-guadagno 4 dB, limiter a 0.89), cos\u00ec l'unica differenza \u00e8 il motore.

| grandezza | prima (bug) | dopo (corretto) | riferimento |
|---|---|---|---|
| periodicit\u00e0 a 0.5 Hz (2 s) | 11.57 dB | **\u22121.40 dB** | 6.24 dB |
| curvatura ai confini 2 s | 15.45\u00d7 | **1.20\u00d7** | \u2014 |
| finestre con click candidati | 81% | **11%** | \u2014 |
| mediana rapporto impulso/mediana | 12.1 | **6.2** | \u2014 |
| correlazione 2 s vs 8 s | 0.0106 | **0.99999996** | \u2014 |
| roughness 125\u2013500 Hz | 21.6 / 16.1 dB | 21.0 / 16.3 dB | 21.9 / 17.7 dB |
| RMS master | \u221219.91 dBFS | \u221220.48 dBFS | \u2014 |
| crest factor | 16.3 dB | 17.3 dB | \u2014 |

Il crest factor che *sale* di 1 dB \u00e8 un'altra conferma indiretta: togliendo gli impulsi periodici, il picco scende pi\u00f9 del RMS.

## Nota sulla fase 11

La modifica allo strato medio (`--detune-hz-mid 0.15 --vib-rate-mid 1.3`) **non \u00e8 stata applicata** alla versione consegnata: era un test, l'utente ha confermato che non cambiava il ronzio, e cambiava invece il carattere del suono. Il generatore \u00e8 quindi tornato ai valori di default per quello strato. Le due correzioni di questa fase sono invece **sempre attive**, perch\u00e9 non sono una scelta timbrica ma la rimozione di un errore di calcolo. Le opzioni `--chunk`, `--only`, `--start`, `--seg` restano disponibili per la diagnostica.

Comando per il brano completo, identico a prima ma senza il ronzio:

```
python3 drone_generator_v4.py
```

---

# Fase 13 — i click: l'unisono partiva tutto a fase zero

Il rumore metallico era risolto, ma restavano dei click, presenti **sia nel file «prima» sia nel «dopo»**: quindi non venivano dalle due correzioni precedenti, erano piu' a monte.

## Cosa dice la misura

Ho cercato i click come li sente l'orecchio, cioe' come **transienti a banda larga**: energia nuova che compare *simultaneamente* in tutte le bande. Su frame da 2 ms, il massimo scarto dalla mediana locale e' **+12 dB**, e non c'e' nessun evento coincidente fra le bande. Il riferimento Envato, nella stessa misura, ha un click vero a 8.32 s da **+46 dB** in tutte e cinque le bande. Ho anche guardato lo spettrogramma ad alta risoluzione: nessuna riga verticale. E il secondo-differenziale massimo e' 2.2e-3, mentre un click darebbe 0.05-0.5.

Conclusione: **non ci sono click in senso stretto.** Ma la misura ha trovato una cosa che spiega benissimo la sensazione.

## La causa: tutte le voci dell'unisono partivano con fase zero

Nel costruttore di `Note` c'era `self.phases = [0.0] * voices`. Tutte e cinque le voci del pad (e le tre dello strato medio, e le quattro degli acuti) partivano **perfettamente in fase**. Conseguenza: all'attacco la somma delle voci e' al massimo, poi le voci si sfaldano e l'inviluppo crolla. Misurato su una singola nota di pad, detune 9 cent, inviluppo analitico di Hilbert:

| | profondita' del tremolo | picco d'attacco rispetto al regime |
|---|---|---|
| voci a fase 0 | 34.0 dB | **+7.0 dB** |
| voci a fase casuale | 16.4 dB | **+5.5 dB** |

Un +7 dB sull'attacco che poi si sgonfia, ripetuto a ogni nota (ogni 5.75 s), e' esattamente il «bump seguito da un vuoto» che si percepisce come un click. Nel mix completo la profondita' di modulazione della banda 30-80 Hz scende da **47.3 a 32.2 dB**, e nella banda 200-600 Hz da **47.7 a 33.7 dB**; il riferimento sta a 24.7 e 31.2 dB.

## La correzione

Ogni voce riceve una **fase iniziale casuale**, con seme deterministico derivato da frequenza e istante d'attacco, cosi' il render resta riproducibile:

```python
_rs = np.random.default_rng((int(abs(freq) * 1000.0) + int(t0 * 7919)) % (2 ** 31))
self.phases = [float(_rs.uniform(0.0, 2.0 * np.pi)) for _ in range(voices)]
```

Vale per tutte le classi che ereditano da `Note`, quindi anche per `FluteNote`. Non cambia il timbro, non cambia lo spettro, non cambia il livello: cambia solo il modo in cui le voci si sommano.

## Verifica

I transienti restano identici (+12.5 / +11.0 / +9.5 / +11.9 / +7.4 dB nelle cinque bande), cioe' **nessun click introdotto**. La profondita' di modulazione scende come sopra. Il picco del file e' 0.368, il master 0.583 con crest 15.9 dB. Il confronto da ascoltare e' `dopo_fix_3min.mp3` (fase 12) contro `dopo_fase13.mp3` (questa fase).

---

# Fase 14 — i "tick brevi": un flutter a 16-22 Hz nel registro grave

Il messaggio dell'utente era: «Sono dei tick brevi e si sentono ancora anche dopo fase 13». La fase 13 aveva corretto il rigonfiamento d'attacco dell'unisono, ma i tick restavano. Questa fase e' stata soprattutto un lavoro di **misura**: per tre versioni ho cercato click dove non c'erano.

## Cosa ho escluso, e con quale misura

Prima di trovare la causa ho dovuto eliminare tutte le ipotesi sbagliate. Vale la pena elencarle, perche' ognuna e' un test riproducibile:

| ipotesi | test | esito |
|---|---|---|
| click/discontinuita' nel waveform | residuo di predizione lineare, LPC ordine 24, finestre 5 ms | max **2,7x** la mediana locale. Un click vero esplode di 10-100x |
| click impulsivi | derivata seconda `d2` | max **4,9e-3**; un click vale 0,05-0,5 |
| offset DC | media del segnale | **0,000000** su entrambi i canali |
| subsoniche (fanno "sbuffare" i driver) | banda 1-20 Hz | **-112 dBFS**, inesistente |
| bordi del file | primi/ultimi 50 ms | primo e ultimo campione esattamente 0 |
| eccesso di acuti ("metallico") | livelli per ottava contro il riferimento | siamo **20-28 dB piu' scuri** del riferimento |
| roughness a banda larga | profondita' AM per fetta di 1/6 d'ottava, 5-40 Hz | mediana **0,91 dB** contro **0,93 dB** del riferimento |
| pre-echo dell'MP3 | differenza MP3 vs WAV | RMS 0,00003, nessun pre-echo prima degli attacchi |

Il punto chiave e' l'ultima riga della tabella: su tutte le misure *a banda larga* il file era identico al riferimento. Il difetto era **strettissimo in frequenza e intermittente nel tempo**, e le misure mediate su tutto il file lo diluivano.

## La misura che ha trovato il difetto

Ho cambiato due cose nel modo di misurare:

1. **Profondita' vera, non contrasto.** L'inviluppo di Hilbert di una banda modulata e' `E(t) = A·(1 + m·cos(2π·fm·t))`, quindi `m = 2·|E_env(fm)| / DC` e la profondita' in dB e' `20·log10((1+m)/(1-m))`. Il "contrasto sulla mediana" che avevo usato prima e' ingannevole: un drone puro ha uno spettro di inviluppo quasi piatto, quindi anche un ripple minuscolo sembra un picco isolato. Per questo nella fase 14 avevo inseguito un picco a 13,3 Hz che aveva una profondita' di **0,5 dB**, cioe' era **inudibile**.
2. **Finestre da 2 secondi.** Se il difetto compare solo durante certe sovrapposizioni di note, la profondita' mediata su 58 s lo cancella. Misurando in finestre da 2 s e riportando mediana, p90 e massimo, il difetto e' saltato fuori subito.

Il risultato, sulla banda **30-120 Hz**:

| file | profondita' mediana | p90 | massimo | frequenza |
|---|---|---|---|---|
| prima (fase 13) | **5,22 dB** | 6,98 | 7,93 | 21 Hz |
| riferimento Envato | **0,30 dB** | 0,61 | 0,99 | 17 Hz |

Cinque dB di modulazione al 100% a 21 Hz, per giunta **mediana**, cioe' presente piu' della meta' del tempo. Ventun impulsi al secondo nel registro grave: e' esattamente la descrizione «tick brevi».

## Isolamento: non sono le note, sono gli effetti

Rendendo i singoli strati con `--only`:

| strato | profondita' mediana 30-120 Hz |
|---|---|
| sub | **8,11 dB** |
| pad | 5,10 dB |
| mid | 2,54 dB |
| high | 1,14 dB |

Poi il test decisivo: lo stesso strato sub **senza echo e senza riverbero** (`--rev-wet 0 --echo-mix 0`) sta a **0,34 dB**, cioe' come il riferimento. Quindi le note in se' sono pulite: l'artefatto lo aggiungono gli effetti.

Ho anche scritto un test unitario del riverbero (`test_rev_tone.py`): una sinusoide pura in ingresso, 90 s, misura dell'inviluppo in uscita. Risultato: `std/media = 0,005`, cioe' **0,00 dB** di modulazione. Un riverbero lineare e tempo-invariante non puo' modulare un tono stazionario, e infatti non lo fa.

## La causa

Il riverbero ha **RT60 = 28 s**, ma l'altezza del basso cambia **ogni 5,75 s**. Nella coda convivono quindi quattro o cinque altezze diverse contemporaneamente. A 50 Hz la banda critica e' larga 30-100 Hz, quindi due note a 16-22 Hz di distanza non vengono risolte come altezze separate: si sommano dentro lo stesso filtro cocleare e producono una modulazione di ampiezza alla loro differenza. Le coppie colpevoli sono, per esempio, 65,41 - 49,00 = **16,4 Hz** e 110 - 87,3 = **22,7 Hz** (le seconde armoniche).

Misurato: riverbero soltanto **3,12 dB**, con l'echo **6,45 dB**. In piu' c'era un secondo contributo, a monte: la sovrapposizione classica delle note (durata 6,10 s + rilascio 2,6 s contro un intervallo di 5,75 s) lasciava **due altezze a livello pieno per circa 3 secondi** a ogni cambio. Da solo, questo valeva **2,02 dB**.

## Le due correzioni

**A — passa-alto sul send di riverbero ed echo** (`--rev-hp 160`, `--echo-hp 160`, 4o ordine). E' la pratica standard in missaggio: il basso non si manda nel riverbero, perche' il riverbero sul basso produce fango e battimenti. Il riverbero resta lungo e ampio su medio e acuto, dove serve a creare lo spazio; il registro grave resta asciutto e pulito. A 160 Hz il filtro esclude i fondamentali (43-65 Hz) e le seconde armoniche (87-131 Hz), che erano proprio le coppie che battevano, e lascia passare interamente il fondamentale dello strato medio (174-262 Hz).

**B — crossfade con somma esatta a 1** (`--xfade 1.6`). Attacco e rilascio valgono entrambi 1,6 s e la nota dura esattamente `NOTE_LEN`. Poiche' `smoothstep(u) + (1 - smoothstep(u)) = 1`, le due envelope di note consecutive sommano **esattamente a 1**: il livello totale e' costante, non c'e' nessun buco e nessun rigonfiamento al cambio, e la finestra in cui due altezze diverse convivono scende da circa 3 s a 1,6 s. L'attacco resta quello originale di 1,6 s, quindi il carattere "allungato" del suono non cambia: cambia solo il rilascio, che si accorcia da 2,6 a 1,6 s. La nota lunga (ogni 16) copre gia' il posto della successiva, quindi quella successiva viene saltata per pad e sub, altrimenti si rimetterebbero due altezze insieme per 5,75 s.

Le due correzioni servono **entrambe**: da sole valgono 2,02 dB e 4,60 dB, insieme 0,21 dB.

## Verifica

Profondita' AM mediana per banda, sul file finale consegnato (MP3 decodificato):

| banda | fase 13 | fase 14 | riferimento |
|---|---|---|---|
| 30-120 Hz | 5,16 dB | **0,21 dB** | 0,30 dB |
| 120-500 Hz | 2,19 dB | **1,12 dB** | 1,24 dB |
| 500-1000 Hz | 2,22 dB | 2,56 dB | 2,01 dB |
| 1000-2000 Hz | 1,56 dB | **1,38 dB** | 1,79 dB |
| 2000-4000 Hz | 1,42 dB | 1,48 dB | 1,40 dB |
| 4000-8000 Hz | 0,56 dB | **0,52 dB** | 0,94 dB |

Il registro grave e' passato da cinque volte il riferimento a **meno** del riferimento. Nessun click introdotto (residuo LPC 2,67x, invariato). Bilanciamento per ottava entro 2,2 dB dal file precedente, e la sola differenza e' nel 40-80 Hz, dove il basso e' semplicemente piu' pulito perche' non passa piu' nel riverbero.

## Nota su una pista sbagliata

Nella prima parte della fase 14 avevo trovato un picco di modulazione a **13,3 Hz nella banda 2-4 kHz** e avevo implementato un passa-basso per strato (`--lp-pad 1600 --lp-mid 1200`) per toglierlo. Misurando la profondita' vera quel picco valeva **0,5 dB**: inudibile. Il passa-basso e' stato quindi **scartato** (le opzioni restano, ma con default 0, spente), perche' costava 7,7 dB in 2-4 kHz senza risolvere niente. La lezione e' che il contrasto sulla mediana non e' una misura di udibilita': va sempre convertito in profondita' di modulazione.

Il confronto da ascoltare e' `dopo_fase13.mp3` (prima) contro `dopo_fase14.mp3` (dopo), allo stesso livello RMS (-20,6 dBFS).

---

# Fase 15 — durata parametrica (`--dur`)

Il generatore accetta ora la durata da riga di comando:

```bash
python3 drone_generator_v4.py --dur 1800 --out ambient_drone_30min.wav
```

`--dur` è in secondi (1200 = 20 min, il default storico; 1800 = 30 min; 2400 = 40 min), minimo 60.

## Perché non bastava cambiare `DUR`

Le automazioni erano scritte in secondi assoluti su un brano da 1200 s. Cambiando solo la costante `DUR`, il brano avrebbe raggiunto il minimo di dinamica a 20 minuti ed era rimasto piatto e basso per i 10 minuti successivi, con il fade-out a 29:46. La durata non era quindi davvero parametrica: era una costante che si poteva spostare solo rompendo l'arco musicale.

## Come è risolto

La durata di riferimento resta `DUR_REF = 1200.0`, e le tre tabelle di automazione restano scritte su quella. Una funzione `_sc()` le riscala sul fattore `DUR / DUR_REF`:

```python
_SCALE = DUR / DUR_REF

def _sc(points):
    return [(float(p[0]) * _SCALE, float(p[1])) for p in points]
```

Le tre tabelle riscalate sono la dinamica (crescendo → culmine → calo), il wet del riverbero e l'ingresso degli acuti. Poiché `_sc()` si applica anche al punto iniziale, che vale 0, la scalatura è esatta e non introduce offset.

Restano invece **assoluti**, perché sono gesti e non proporzioni del brano: il fade-in di 8 s, il fade-out di 14 s, il ritardo dell'echo (2,875 s) e l'RT60 del riverbero (28 s).

`NOTE_LEN` resta 5,75 s: un brano più lungo ha **più note**, non note più lente. A 30 minuti sono 313 note invece di 208, e il respiro del brano resta lo stesso.

## Verifica

`verifica_durata.py` valuta le tre automazioni allo stesso punto **relativo** del brano per durate di 600, 900, 1200, 1800 e 2400 secondi. I valori coincidono a meno di 1e-12, cioè l'arco musicale è esattamente lo stesso a qualsiasi durata. Lo script riporta anche la coerenza con `NOTE_LEN` (numero di note e resto dell'ultima nota per ogni durata).

Il percorso di codice è stato provato a 180 e 1800 secondi. Il comportamento di default non è cambiato: un render da 10 s con `--dur 1200` è **bit-identico** ai primi 8 s del render da 180 s fatto prima della modifica; la differenza che compare dopo gli 8 s è il fade di 1,5 s che `--seg` applica ai bordi dei segmenti di test, e che il render completo non ha.

## Istruzioni per l'uso locale

Sono in `ISTRUZIONI_30MIN.md`: requisiti, comando, tempi e spazio stimati, formula per il pre-guadagno del mastering, codifica MP3 e soluzione dei problemi più comuni.

---
# Fase 16 — i primi 240 secondi erano troppo bassi

## La segnalazione

> *"Il volume audio è molto basso per i primi 240 secondi, puoi accorciare il fade in a 10-20 secondi?"*

L'ipotesi dell'utente era il fade-in di 8 s. **Non era quello.** Il fade di 8 s
porta il brano a livello pieno entro 8 secondi: non può spiegare un problema che
dura quattro minuti. Il fade era già la parte *giusta*.

## La causa vera: la tabella di dinamica

La dinamica delle note era:

```python
dyn = smooth_env(np.array([t0]), _sc([(0, 0.0), (240, 0.55), (480, 0.85),
                                       (780, 1.0), (1020, 0.80), (1200, 0.35)]))[0]
```

Il brano partiva da **zero** e arrivava a 0,55 (circa −5 dB) solo dopo **quattro
minuti**. Il fade-in di 8 s non c'entrava: era la rampa di dinamica a tenere il
brano sottovoce per i primi 240 s, e nessun fade-in più corto poteva compensarla.

Misurato sul render precedente:

| istante | livello |
|---|---|
| primi 20 s | **−74,8 dBFS** |
| −30 dBFS raggiunti | solo dopo **~180 s** |
| escursione sui primi 240 s | **45 dB** |

Quarantacinque dB di escursione in quattro minuti: è questo che si sente come
"il volume è molto basso all'inizio". Non un fade.

## Primo tentativo, e il difetto che ha rivelato

La prima correzione divideva la tabella in due: livello di regime raggiunto in
`FADE_IN` secondi, poi l'arco del brano invariato.

```python
_DYN_TABLE = [(0.0, 0.0), (FADE_IN, 0.65)] + _sc(_DYN_ARC)
```

Sembrava giusto e le misure aggregate miglioravano. Invece, controllando il file
campione per campione, è emerso un difetto grave:

> **I primi 5,75 secondi erano silenzio digitale esatto**, campioni tutti a zero.

Il motivo è che `dyn` viene valutata **una volta per nota**, all'istante `t0`
della nota. Con `dyn(0) = 0` la prima nota usciva muta, e siccome le note sono
distanziate di `NOTE_LEN = 5,75 s` la prima nota udibile era la seconda, a
5,75 s. Il file cominciava quindi con 5,75 s di zero assoluto: un inizio che
sembra un file rotto, e che è esattamente il tipo di cosa che l'utente avrebbe
segnalato come "volume bassissimo all'inizio".

In più il fade-in veniva applicato **due volte**: la rampa di `dyn` (15 s) e il
fade del render (8 s) erano in cascata, quindi l'ingresso era più lento di
quanto `--fade-in` promettesse.

## La correzione definitiva: un solo fade-in

La dinamica ora parte **direttamente dal livello di regime**, e l'unico fade-in è
quello del render, lungo esattamente `FADE_IN`:

```python
_DYN_ARC = [(240, 0.72), (480, 0.85), (780, 1.0), (1020, 0.80), (1200, 0.35)]
_DYN_TABLE = [(0.0, 0.65)] + _sc(_DYN_ARC)
```

```python
_fi_dur = FADE_IN                      # non più min(8.0, FADE_IN)
fi = t < _fi_dur
fade[fi] = 0.5 - 0.5 * np.cos(np.pi * t[fi] / _fi_dur)
```

Un solo meccanismo, una sola durata, e la prima nota non va più persa. Il fade è
una coseno rialzata, quindi C1-continua ai due estremi: nessuno spigolo
all'inizio né alla fine della rampa.

L'arco del brano non è stato toccato: culmine a 2/3, calo finale intatto. È
cambiato solo il punto di partenza.

| t | dyn | dB dal culmine |
|---|---|---|
| 0 s | 0,650 | −3,7 |
| 240 s | 0,720 | −2,9 |
| 480 s | 0,850 | −1,4 |
| 780 s | 1,000 | **0** (culmine) |
| 1020 s | 0,800 | −1,9 |
| 1200 s | 0,350 | −9,1 |

Sopra `dyn` c'è il fade del render, che a 0 s vale 0 e a `FADE_IN` vale 1. Il
prodotto dei due è il livello che si sente.

## `--fade-in`

Nuova opzione, default **15 s**:

```bash
python3 drone_generator_v4.py --fade-in 15 --out brano.wav
```

È un tempo **assoluto**, non riscalato da `_sc()`, per lo stesso motivo del
fade-out e dell'RT60: è un gesto, non una proporzione del brano. Deve durare lo
stesso a 20 e a 30 minuti. Viene comunque limitato a `0,15 × DUR` (minimo 2 s),
così con durate molto corte non finisce oltre il primo punto della tabella.

## Verifica

Render di 180 s, `dopo_fase16b.wav`: `peak = 0.2598`, RMS −25,79 dBFS, crest
14,1 dB.

**Il silenzio iniziale è sparito:** primo campione non nullo a **0,164 s**
(era 5,821 s).

RMS per finestre di 20 s:

| finestra | RMS |
|---|---|
| 0–20 s | −30,66 dBFS |
| 20–40 s | −26,85 |
| 40–60 s | −26,86 |
| 60–80 s | −25,15 |
| 80–100 s | −24,61 |
| 100–120 s | −24,18 |
| 120–140 s | −23,68 |

Da −30,66 a −23,68: **7 dB di escursione**, contro i 45 dB di prima.

Confronto a **RMS allineato** (−20 dBFS per entrambi, così si giudica la forma e
non il volume):

| finestra | fase 14 | fase 16 | Δ |
|---|---|---|---|
| 0–20 s | −58,55 | −24,87 | **+33,7 dB** |
| 20–40 s | −41,09 | −21,06 | +20,0 |
| 40–60 s | −33,37 | −21,07 | +12,3 |
| 60–80 s | −26,80 | −19,36 | +7,4 |
| 80–100 s | −22,94 | −18,82 | +4,1 |
| 100–120 s | −20,46 | −18,39 | +2,1 |

Tempo per arrivare a −3 dB dal proprio regime: **142 s → 35 s**.

Il crest passa da 19,0 a 14,1 dB. È atteso e desiderabile: il picco è quasi
identico, ma il brano ora ha energia anche all'inizio, quindi la media sale. Il
riferimento Envato ha crest 12,7 dB e RMS −14,04 dBFS; la versione masterizzata
(RMS −14,80 dBFS, crest 13,8 dB) è la più vicina al riferimento come loudness di
tutte quelle prodotte finora.

## Nota sui render di prova da 3 minuti

Con `--dur 180` l'arco da 20 minuti viene compresso in 3 minuti: il culmine cade
a 117 s e il brano è già in calo a 180 s. Per questo, negli ultimi 20 s, il file
di fase 16 misura diversi dB *meno* del file di fase 14, che invece stava ancora
salendo verso il proprio 0,55. Non è una regressione: è la compressione dell'arco
su una durata di prova. Sul render vero da 20 minuti il culmine è a 780 s e il
confronto non si pone.

---

# Fase 17 — `--sr`: la frequenza di campionamento diventa un parametro

## La richiesta

> «Aggiungi il parametro SR esponendo la variabile. Fai un brevissimo test per
> verificare che non cambi il comportamento del generatore al cambiare di SR.»

Arriva dalla diagnosi dei click: il file è pulito (su Android non si sentono), il
problema è Windows in *shared mode*, che ricampiona da 44,1 a 48 kHz con un
rapporto esatto 160/147 e — con catene APO scadenti — introduce discontinuità di
fase irregolari. La soluzione pulita non è ricampionare dopo, è **renderizzare
direttamente alla frequenza del dispositivo**.

## L'implementazione

`SR` era una costante alla riga 21. Ora è un'opzione:

```python
_parser.add_argument("--sr", type=int, default=44100, help=...)
...
_args = _parser.parse_args()
SR = int(_args.sr)
if SR < 8000 or SR > 384000:
    _parser.error("--sr deve stare fra 8000 e 384000 Hz")
```

Il punto delicato non è la costante, è **l'ordine**: tutto ciò che dipende da
`SR` deve essere costruito dopo la riassegnazione. Nel file lo era già — i 24
ritardi frazionari dei comb (`d * SR`), gli 8 allpass diffusori, il ritardo
dell'echo (`round(delay_s * SR)`), le normalizzazioni dei passa-alto e
passa-basso su `SR/2`, i picchi di EQ del master, i periodi di drift e vibrato, la
lunghezza dei blocchi. Verificato leggendo il file: fra la riga 21 e il parsing
`SR` compare solo nella riga di `N_TOTAL`, che viene ricalcolata subito dopo.

## Il difetto che il test ha trovato

Il test non serviva solo a confermare: ha trovato una vera dipendenza da `SR` che
nessuno aveva mai visto, perché con la costante non poteva manifestarsi.

Lo smorzamento di echo e riverbero è un passa-basso a un polo,
`y[n] = (1-a)x[n] + a y[n-1]`, con `a` fissato a 0,42 (echo) e 0,22 (riverbero).
La frequenza di taglio di quel filtro è

    fc = -ln(a) * SR / (2*pi)

cioè **scala con `SR`**. A 48 kHz lo stesso coefficiente dà un taglio più alto
dell'8,8%: 6625 Hz invece di 6087 Hz per l'echo. Non è un errore percettibile, ma
è esattamente il tipo di cosa che «il comportamento non deve cambiare» vieta.

Correzione: il coefficiente viene ricalcolato come `a ** (SR_REF / SR)`, con
`SR_REF = 44100.0`. Così la frequenza di taglio resta identica a qualunque
frequenza di campionamento. Con `--sr 44100` l'esponente vale esattamente 1, il
coefficiente è quello di sempre e i render restano **identici al bit** alle
versioni precedenti.

## Verifica

Finestra di 8 s (da 100 s a 108 s, `--dur 120`), tre frequenze.

**Regressione.** `--sr 44100` contro il sorgente precedente, stessi argomenti:
`cmp` dice identico, byte per byte. La nuova opzione non ha spostato nulla del
comportamento storico.

**Determinismo.** Due render a 48 kHz con gli stessi argomenti: identici al bit.
La differenza fra frequenze non è instabilità.

**Spettro per bande d'ottava** (dB relativi al totale):

| banda | 44,1 kHz | 48 kHz | 96 kHz |
|---|---|---|---|
| 31,5–63 | −6,44 | −6,46 | −6,43 |
| 63–125 | −41,87 | −41,89 | −41,88 |
| 125–250 | −1,51 | −1,51 | −1,52 |
| 250–500 | −12,92 | −12,86 | −12,72 |
| 500–1k | −18,45 | −18,58 | −19,07 |
| 1k–2k | −28,79 | −28,90 | −28,83 |
| 2k–4k | −37,09 | −37,17 | −37,01 |
| 4k–8k | −49,59 | −49,73 | −50,11 |
| 8k–16k | −61,14 | −61,38 | −61,84 |

Scarto massimo 0,23 dB a 48 kHz, 0,70 dB a 96 kHz.

**Grandezze globali:**

| | 44,1 kHz | 48 kHz | 96 kHz |
|---|---|---|---|
| RMS | −26,870 dBFS | −26,852 | −26,885 |
| crest | 13,73 dB | 13,72 | 13,62 |
| AM 30–120 Hz, mediana | 0,34 dB | 0,34 | 0,35 |
| AM 30–120 Hz, max | 0,43 dB | 0,43 | 0,42 |
| scarto max inviluppo (50 ms) | — | 0,12 dB | 0,86 dB |

**Segnale asciutto** (`--rev-wet 0 --echo-mix 0`), 48 kHz ricampionato a 44,1 kHz
con soxr e allineato al campione frazionario contro il render nativo a 44,1 kHz:

| | null | diff max | correlazione |
|---|---|---|---|
| 48 kHz | −64,94 dB | 3,1 LSB | 0,99999984 |
| 96 kHz | −62,23 dB | 6,5 LSB | 0,99999971 |

Cioè: il generatore vero e proprio non dipende da `SR`. Il residuo è il dither,
che a 16 bit è l'ultimo bit.

**Catena completa**: null −34,9 dB, differenza media 20 LSB. Non è un errore, è
la coda degli effetti. I ritardi dei comb e degli allpass cadono su una griglia di
campioni diversa: un comb da 29 ms vale 1278,9 campioni a 44,1 kHz e 1392,0 a
48 kHz — stesso tempo, parte frazionaria diversa, e l'interpolazione lineare del
ritardo frazionario ha una risposta che dipende da quella parte. Il risultato è la
stessa riverberazione con la stessa energia per banda (0,23 dB) e la stessa
modulazione, ma con le fasi modali disposte diversamente. Una diversa
*realizzazione* dello stesso riverbero, non un comportamento diverso. Isolando i
due effetti: riverbero da solo −39,4 dB, echo da solo −40,5 dB, insieme −34,9 dB,
esattamente la somma in energia.

**Durata.** Render completo da 60 s a 48 kHz: 2 880 000 campioni, 60,0000 s
esatti, 18 s di calcolo.

## Cosa resta da sapere

`--sr` non entra nel nome del file: due render a frequenze diverse con lo stesso
`--out` si sovrascrivono. Il default resta 44100, così i render storici sono
riproducibili al bit e il passaggio a 48 kHz è una decisione scritta nel comando,
non un effetto collaterale. La dimensione del file scala con `SR`: 30 minuti
stereo 16 bit sono 317 MB a 44,1 kHz e 346 MB a 48 kHz.

# drone_music

Generatore di **ambient / drone / meditation** costruito con **sole sinusoidi pure**:
nessun pianoforte, chitarra, archi, flauto, campana, percussione, voce, melodia o ritmo.
Un brano continuo, senza cuciture, di durata arbitraria (default 20 minuti).

Il progetto nasce da una richiesta precisa — *«Continuous meditative ambient, seamless,
20 minutes»* — e si è evoluto in diciassette fasi, ognuna delle quali ha aggiunto una
capacità o corretto un difetto misurato. Questo repository contiene il codice, la
documentazione tecnica, i report diagnostici e lo storico delle versioni. **Non contiene
audio**: i WAV e gli MP3 sono rigenerabili e troppo pesanti per il versionamento.

---

## Contenuto

| cartella | cosa c'è |
|---|---|
| [`src/`](src/) | il generatore, dalla prima versione alla v4, più il mastering |
| [`docs/`](docs/) | documentazione tecnica, manuale dei parametri, istruzioni d'uso, diario di progetto |
| [`versions/`](versions/) | otto snapshot progressivi della v4, fase per fase |
| [`diagnostics/`](diagnostics/) | 34 script di misura usati per diagnosticare i difetti |
| [`images/`](images/) | spettri e confronti grafici prodotti dalle diagnosi |

---

## Il generatore

`src/drone_generator_v4.py` — 1073 righe, 32 opzioni da riga di comando.

```bash
python3 src/drone_generator_v4.py --dur 1200 --out brano_20min.wav
```

### Come è fatto il suono

Quattro strati sovrapposti, tutti di sinusoidi:

- **pad** — la nota base, cinque voci per nota con detune di 9 cent e un vibrato lento
  (4,6 Hz) con attacco ritardato. È lo strato che porta l'armonia.
- **sub** — la fondamentale e l'ottava sotto, una voce sola, senza vibrato. Dà il corpo.
- **mid** — la stessa nota quattro volte sopra (due ottave), tre voci, vibrato più
  veloce. Riempie il medio senza diventare melodia.
- **high** — l'accordo acuto, quattro voci per nota distanziate di 1,1 Hz, così il
  battimento produce una pulsazione ogni 0,91 s. È il "respiro" del brano.

La progressione armonica cicla ogni 5,75 secondi (misurato sul riferimento): in preset A
è C2 → G1 → A1 → F1, in preset B è Am → Fmaj7 → Cadd9 → Gsus2.

Sul segnale si applicano due effetti, entrambi con il **send filtrato passa-alto a 160 Hz**:

- **riverbero** — banco di 24 comb a ritardo frazionario con passa-basso nel loop, otto
  allpass di diffusione, RT60 di 28 secondi, pre-delay asimmetrico fra i canali.
- **echo ping-pong** — ritardo di 2,875 s (metà nota), retroazione 0,44, smorzamento
  progressivo degli acuti.

Il tutto è renderizzato a blocchi da 2 secondi, con un limiter di picco in look-ahead e
dither TPDF a mezzo LSB in uscita.

### Le opzioni

Il riferimento completo — 32 opzioni, tipo, default, valori sensati, interazioni e
trappole — è in **[`docs/PARAMETRI.md`](docs/PARAMETRI.md)**. Le più importanti:

| opzione | default | cosa fa |
|---|---|---|
| `--dur` | `1200` | durata in secondi (minimo 60) |
| `--sr` | `44100` | frequenza di campionamento |
| `--preset` | `A` | progressione armonica: `A` o `B` |
| `--fade-in` | `15` | secondi per raggiungere il livello di regime |
| `--no-high` | — | toglie l'accompagnamento acuto |
| `--rev-hp` / `--echo-hp` | `160` | passa-alto sul send degli effetti |
| `--xfade` | `1.6` | sovrapposizione fra note consecutive |
| `--seg` / `--start` | — | finestra di ascolto per i test |

### Il mastering

`src/mastering.py` alza il livello e limita i picchi senza clipping. Tre argomenti
posizionali: sorgente, destinazione, pre-guadagno in dB.

```bash
python3 src/mastering.py brano.wav brano_master.wav 17.2
```

Il pre-guadagno si calcola sul picco stampato dal generatore:
`PRE_DB = 20 * log10(0.95 / peak)`.

---

## Le diciassette fasi

Il diario completo, con le misure e i ragionamenti, è in
**[`docs/README_v4.md`](docs/README_v4.md)**. In sintesi:

| fase | richiesta o problema | esito |
|---|---|---|
| 1 | *«20 minuti, sole sinusoidi»* | prima versione, un solo tono |
| 2 | armonia, battimenti, riverbero, automazioni | quattro strati, pad con detune |
| 3 | *«un effetto come questo»* (riferimento Envato) | analisi del riferimento, 5,75 s per nota |
| 4 | più echo, più riverbero, meno organo, più flauto | timbro ibrido, accompagnamento acuto |
| 5 | *«sembra il mare»*, glitch all'attacco | soffio ridotto, inviluppi C1 |
| 6 | *«è normale che sembri lo-fi?»* | aliasing escluso, campionamento verificato |
| 7 | frequenza alta metallica | accordo al posto del tono singolo |
| 8 | *«non va per niente bene, era meglio prima»* | rollback, accordo semplificato |
| 9 | timbro flauto per gli acuti | voce dedicata, preset A/B |
| 10 | *«togli del tutto gli acuti, test da 3 min»* | `--no-high`, `--only` |
| 11 | *«rumore di interferenza metallica»* | isolato: era il riverbero |
| 12 | la causa vera | **bug di fase e di delay frazionario**: il comb leggeva una posizione che il blocco stava per scrivere |
| 13 | *«sento dei click»* | unisono a fase zero → fasi casuali |
| 14 | *«sono tick brevi, ancora presenti»* | **flutter a 16–22 Hz nel basso**: 5,22 dB di modulazione. Risolto con `--rev-hp 160 --echo-hp 160 --xfade 1.6` → 0,21 dB |
| 15 | *«come genero 30 minuti?»* | `--dur` parametrico, automazioni riscalate, invarianza verificata a 1e−12 |
| 16 | *«il volume è basso nei primi 240 s»* | **non era il fade-in**: era la tabella di dinamica. Corretto, e scoperto un difetto peggiore — 5,75 s di silenzio digitale esatto all'inizio |
| 17 | *«aggiungi il parametro SR»* | `--sr`, e corretto lo smorzamento a un polo che dipendeva dalla frequenza di campionamento |

### Due diagnosi che vale la pena raccontare

**I tick brevi (fase 14).** Sembravano click. Non lo erano: l'analisi del residuo LPC
diede un massimo di 2,7×, cioè il fondo di rumore. Il difetto vero era una modulazione
di ampiezza a 21 Hz: a 50 Hz la banda critica è larga 30–100 Hz, quindi due note distanti
16–22 Hz non vengono risolte separatamente dall'orecchio, si sommano nello stesso filtro
cocleare e producono AM alla loro frequenza di differenza. Con RT60 di 28 s e un cambio
di altezza ogni 5,75 s, nella coda convivevano quattro o cinque altezze diverse. La
misura chiave è stata la **profondità di AM in finestre da 2 secondi**: 5,22 dB di
mediana contro 0,30 dB del riferimento.

**Il silenzio iniziale (fase 16).** La correzione sembrava ovvia: far partire la dinamica
da zero. Ma la dinamica viene valutata **una volta per nota, all'istante `t0`**: con
`dyn(0) = 0` la prima nota usciva muta, e siccome le note distano 5,75 s il file
cominciava con 5,75 secondi di silenzio digitale esatto. Il primo campione non nullo era
a 11,525 s. L'RMS aggregato migliorava lo stesso — è stato necessario guardare i campioni
uno per uno per accorgersene.

---

## Gli strumenti diagnostici

I 34 script in `diagnostics/` non sono un framework: sono le misure fatte, una per una,
mentre si cercava la causa di un difetto. Ognuno legge un WAV renderizzato e stampa
numeri. I più utili:

| script | cosa misura |
|---|---|
| `depth_finestre.py` | profondità di modulazione di ampiezza in finestre da 2 s — **lo strumento che ha trovato i tick** |
| `cerca_discontinuita.py` | residuo LPC di ordine 24 come rilevatore di click |
| `bande_ottava.py` | energia per banda d'ottava, per confrontare due render |
| `cerca_roughness.py` | rugosità spettrale a banda larga |
| `confronto_sr.py` | confronto fra frequenze di campionamento diverse |
| `align2.py` | allineamento al campione frazionario e null di confronto fra due WAV |
| `verifica_durata.py` | invarianza dell'arco del brano al variare di `--dur` |
| `diag_riverbero.py` | risposta del riverbero isolato, RT60 misurato |

Richiedono `numpy` e `scipy`, e un WAV prodotto dal generatore.

---

## Installazione

```bash
pip install numpy scipy
```

Serve anche `ffmpeg` per la conversione in MP3 e per il ricampionamento di qualità:

```bash
ffmpeg -i brano.wav -c:a libmp3lame -b:a 320k brano.mp3
```

---

## Nota sulla frequenza di campionamento

Su Windows l'audio in *shared mode* passa da un ricampionatore di sistema. Un file a
44,1 kHz riprodotto su un'uscita a 48 kHz attraversa un ricampionatore con rapporto
esatto 160/147 che, con catene di effetti audio scadenti, introduce discontinuità di fase
udibili come click irregolari — non nel file, ma nel percorso di riproduzione. La
soluzione pulita è renderizzare alla frequenza del dispositivo:

```bash
python3 src/drone_generator_v4.py --dur 1200 --sr 48000 --out brano_48k.wav
```

Il brano non cambia: cambia solo la griglia di campionamento. Verificato per misura su
44100, 48000 e 96000 Hz — stesse bande d'ottava entro 0,23 dB, stesso RMS entro 0,02 dB,
stessa modulazione. Il segnale asciutto è identico fino al dither (null −64,9 dB).

---

## Licenza

MIT — vedi [LICENSE](LICENSE).

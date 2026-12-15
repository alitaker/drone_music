# Ambient Drone — todo

## v1
- [x] Drone di sole sinusoidi, 20 min, WAV + MP3 + analisi

## v2
- [x] 15 parziali, 6 battimenti, riverbero 14 s, automazioni

## v3 — effetto riferimento Envato
- [x] Analisi del riferimento (spettro, pulsazione, stereo, armonici)
- [x] Wavetable armonica + unisono scordato
- [x] Riverbero 18 s, wet alto, fade 9/12 s
- [x] Taratura del bilancio spettrale (errore medio 2,0 dB)
- [x] Render, MP3 320, anteprima, spettrogrammi affiancati
- [x] README_v3

## v4 — melodia + accompagnamento acuto
- [x] Misura del riferimento in stereo (S/M −6,46 dB, corr 0,649)
- [x] Tracciamento nota base: C2→G1→A1→F1 ogni 5,75 s
- [x] Motore a note (attacco 1,6 s, rilascio 2,6 s, legato continuo)
- [x] Accompagnamento acuto a 16× la nota base (C6/G5/A5/F5)
- [x] Tabella armonica TAB_MAIN dalla serie misurata (2ª quasi assente)
- [x] Fix bug inviluppo Note.env + ricalibro MASTER
- [x] Riverbero RT60 28 s + echo ping-pong 2,875 s
- [x] Correzione EQ master

## v4 — revisione: niente "mare", niente glitch
- [x] Diagnosi del rumore: flatness 200-2k + pavimento tra armoniche
- [x] Riduzione del rumore a banda larga (~9×) e restringimento a 200-900 / 70-380 Hz
- [x] Sostituzione con contenuto intonato: strato mid a 4×, voci 3→5, scordato 5→9 cent
- [x] Estensione serie armonica 20→44 armoniche (aria intonata, non hiss)
- [x] Fix del gradino 0,25 nell'inviluppo del soffio (208 click → 10 picchi residui)
- [x] Ingresso graduale della voce acuta (rampa 1:58-2:30) invece di interruttore secco
- [x] Mastering: limiter look-ahead, pre-gain 5,5 dB, soglia 0,89
- [x] Fix dei due bug del limiter (attacco istantaneo, finestra di smoothing troppo larga)
- [x] Verifica: errore medio 1,99 dB, flatness 0,0007 (7× più tonale del riferimento)
- [x] Verifica: picco 0,8932, diff/RMS 0,271 (più liscio del grezzo), 1200,000 s
- [x] MP3 320 kbps + anteprima 3 min + immagine di confronto
- [x] README_v4 aggiornato

## v4 — fase 6: la domanda "sembra lo-fi?"
- [x] Test di aliasing: 44,1 kHz vs 96 kHz (contenuto inarmonico) -> 96 kHz = 0,0 dB
- [x] Verifica del contributo della quantizzazione 16 bit e del dither -> -101 dBFS
- [x] Diagnosi del "comb ripple" del riverbero (colpevole principale) -> 15,80 dB
- [x] Riverbero nuovo: 24 comb a ritardo frazionario + damping + 8 allpass -> 6,30 dB
- [x] Bilanciamento timbrico dopo la rimozione del rumore (TAB_HIGH, mid, EQ6)
- [x] Render + misura bande d'ottava, stereo, armoniche -> 1,20 dB su 20 Hz-5 kHz
- [x] Verifica click ai confini di blocco -> nessun artefatto
- [x] Mastering + MP3 320 kbps + anteprima
- [x] README aggiornato con la diagnosi lo-fi

## v4 — fase 7: la frequenza metallica
- [x] Localizzare il picco: 784 Hz a 68 dB di prominenza, 1046 Hz a 56 dB
- [x] Diagnosi: voce acuta = sinusoide nuda + segnale troppo tonale (flatness 0,0009)
- [x] Voce acuta: 9 voci scordate +-17 cent, 5 armoniche rolloff 3,6, gain 0,018
- [x] Passa-basso dedicato a 2,2 kHz sul solo gruppo acuto
- [x] Velo d'aria 900-2000 / 2000-3500 Hz con pendenza (non 100-900 Hz = mare)
- [x] EQ6 da -5 a -1,5 dB a 800 Hz (stava svuotando la banda 630-1250)
- [x] Verifica: prominenza 68->44,7 dB e 56->37,7 dB
- [x] Verifica: flatness 0,0009 -> 0,0053 (riferimento 0,0051)
- [x] Verifica: bande 20 Hz-5 kHz tutte entro 2,7 dB (media 1,30)
- [x] Nessun click (curvatura 0,160), nessun artefatto ai confini di blocco
- [x] Mastering, MP3 320 kbps, anteprima, immagine di confronto
- [x] README aggiornato

## v4 — fase 8: rimozione del rumore, accordo al posto del tono
- [x] Rimozione totale delle due bande di rumore (AIR_GAIN e AIR2_GAIN a 0)
- [x] Rimozione del codice del letto d'aria dal ciclo di render
- [x] Voce acuta -> accordo di 4 note (8x, 12x, 16x, 24x) = fondamentale, quinta, ottava, 12a
- [x] 5 voci scordate +-8 cent per nota, pan diversi, passa-basso 2,2 kHz sul gruppo
- [x] EQ6 da -5 a -3,5 dB per non svuotare la banda 630-1250
- [x] Verifica: picco piu' forte 400-3000 Hz da -14,4 a -21,5 dB
- [x] Verifica: nessun rumore residuo (flatness 0,0010)
- [x] Verifica: nessun click (curvatura 0,155), nessun artefatto ai confini
- [x] Mastering, MP3 320 kbps, anteprima, immagine
- [x] README aggiornato

## v4 — fase 9: timbro flauto per gli acuti + progressioni selezionabili
- [ ] Analizzare perche' le sinusoidi acute suonano metalliche (vibrato coerente, battimenti)
- [ ] Timbro "flauto" additivo (solo sinusoidi, niente rumore): morphing armonico, vibrato per-voce, glide d'attacco
- [ ] Progressioni selezionabili (--preset A/B, qualita' di accordo in intonazione giusta)
- [ ] Preset A = melodia attuale invariata; preset B = accordi diversi
- [ ] Render + misura (prominenza, armoniche del timbro, nessun rumore, nessun click)
- [ ] Mastering, MP3, anteprima, README
- [x] (fase 9) FluteNote: battimenti in Hz, vibrato per voce, timbro mobile, glide
- [x] (fase 9) PRESETS A/B con --preset; A = melodia invariata
- [x] (fase 9) Render A e B, mastering, MP3, anteprime, README

## v4 — fase 10: test da 3 min senza acuti
- [x] Opzioni --no-high, --high-level, --start, --seg (reversibili)
- [x] Test 3 min senza acuti + confronto 3 min con acuti (stessa finestra 300-480 s)
- [x] Verifica: durata 180,000 s, nessun click (curvatura 0,057), file temporanei rimossi

## v4 — fase 11: il "rumore di interferenza metallica" (riverbero? echo?)
- [x] Liberare spazio: eliminati i file del preset B (WAV master, MP3, anteprima)
- [x] Diagnostica del riverbero sull'impulso: T60 per banda, ripple di pettine, energia >4 kHz
- [x] Scoperto un bug reale nell'echo: lo "smorzamento" era un blend a blocchi, non un filtro
- [x] Echo corretto con un vero passa-basso a una polo e stato persistente
- [x] Opzioni reversibili: --rev-damp, --rev-rt60, --rev-comb, --rev-wet, --ap-g,
      --echo-fb, --echo-damp, --echo-mix, --echo-delay, --tag, --detune-scale, --detune-hz
- [x] Render di 4 varianti da 3 min sulla stessa finestra (300-480 s), acuti attivi:
      R0 base, R1 riverbero scuro, R2 echo scuro, R3 combinata
- [x] Misura: le varianti di riverbero/echo cambiano lo spettro di meno di 0,5 dB
- [x] Isolare il contributo riverbero+echo: +2,39 dB, quasi tutto sotto 500 Hz
      (sopra 500 Hz e' 21 dB sotto) => NON possono essere la causa del metallico
- [x] Trovata la causa vera: modulazione di ampiezza a 13,5 Hz nella banda 2-4 kHz
      (roughness) prodotta dal detune in cent del pad e delle voci medie
- [x] Confermato con l'aritmetica: 9 cent a 2600 Hz = 13,55 Hz di battimento
- [x] Confronto con il riferimento: 13,5 Hz a 66,0 dB contro 50,4 dB del riferimento
- [x] Primo tentativo: detune in Hz sul pad (0,55) => solo -3/-7 dB (il pad non era il colpevole)
- [x] Render dei due candidati da 3 min (T1 detune Hz, T2 detune cent ridotto)
- [x] Isolamento per strato (--only pad|mid|sub|high): il colpevole e' lo strato MEDIO
- [x] Strato medio: picco a 13,33 Hz per 76 dB (pad 1,13 Hz, acuti 1,90 Hz, sub trascurabile)
- [x] Rimedio: --detune-hz-mid 0.15 (l'8o armonico batte a 1,2 Hz) + --vib-rate-mid 1.3
- [x] Verifica finale: picco 2-4 kHz da 13,28 a 1,00 Hz (riferimento 1,05 Hz)
- [x] Componente a 13,3 Hz: da 58,2 a 39,8 dB (-18,4 dB)
- [x] Spettro invariato (bande entro 0,9 dB), RMS identico, nessun click (curvatura 0,034)
- [x] Mastering, MP3 (prima_metallico_3min.mp3 / dopo_pulito_3min.mp3), README

## v4 — fase 12: la causa vera (bug di fase e di delay frazionario)
- [x] Il ronzio e' identico nei due test: lo strato medio NON era la causa (ipotesi fase 11 sbagliata)
- [x] Misurata la pulsazione: contrasto mediano 20,9 dB contro 11,1 dB del riferimento
- [x] Scoperto l'artefatto ai confini di blocco: curvatura 15,45x ai bordi da 2 s
- [x] Il render cambia con --chunk (correlazione 0,0106 fra 2 s e 8 s) => bug di stato/fase
- [x] Isolato: riverbero 7,80x, echo 1,50x => il riverbero e' il colpevole
- [x] Causa 1: DampedComb/FracAllpass leggevano il tap frazionario con buf[idx-1]
      mentre il blocco stava per scrivere quelle posizioni => lettura di dati vecchi
- [x] Correzione 1: lettura a indice esplicito rd=(pos+arange(k)-D)%M, M=2*Di+8, k=min(Di,n-i)
- [x] Verifica 1: corrispondenza esatta con il riferimento campione-per-campione (0,0 / 5e-16)
- [x] Causa 2: la fase di ogni nota era accumulata solo nei blocchi in cui la nota veniva
      resa, quindi il riferimento di fase era il bordo del blocco, non t0
- [x] Correzione 2: si rendono solo i campioni con t0 <= t < end; la fase parte sempre da t0
- [x] Verifica 2: catena completa 2 s vs 4 s vs 8 s => corr 0,99999996, diff = solo dither (3,05e-5)
- [x] Verifica 3: curvatura ai confini da 15,45x a 1,20x
- [x] Render test 3 min con le correzioni, misura pulsazione contro il riferimento
      (0,5 Hz: 11,57 -> -1,40 dB; click candidati 81% -> 11%; curvatura 11,56x -> 1,17x)
- [x] Mastering, MP3 (prima_fix_3min.mp3 / dopo_fix_3min.mp3), README
- [x] Fase 11 annullata: --detune-hz-mid non applicato (non era la causa)

## v4 — fase 13: i click (unisono a fase zero)
- [x] Verifica click a banda larga: max +12 dB, nessun evento coincidente fra bande
      (il riferimento ha un click vero a 8,32 s da +46 dB)
- [x] Spettrogramma ad alta risoluzione: nessuna riga verticale
- [x] d2 massimo 2,2e-3 (un click darebbe 0,05-0,5) => nessun click in senso stretto
- [x] Causa trovata: tutte le voci dell'unisono partivano con fase 0 => somma coerente
      all'attacco, poi crollo. Tremolo 34 dB, picco d'attacco +7,0 dB
- [x] Correzione: fase iniziale casuale per voce, seme deterministico (render riproducibile)
- [x] Verifica: tremolo 34 -> 16,4 dB, picco d'attacco +7,0 -> +5,5 dB
      mix completo 30-80 Hz: 47,3 -> 32,2 dB (riferimento 24,7)
- [x] Nessun click introdotto; mastering, MP3 (dopo_fase13.mp3), README

## v4 — fase 14: i "tick brevi" (flutter a 16-22 Hz nel basso)
- [x] Esclusi i click veri: residuo di predizione lineare (LPC ordine 24) max 2,7x
      la mediana; d2 globale 4,9e-3 (un click vale 0,05-0,5) => nessuna discontinuita'
- [x] Esclusi: DC (0,000000), sub-20 Hz (-112 dBFS), bordi del file, aliasing,
      eccesso di acuti (il nostro file e' 20-28 dB PIU' SCURO del riferimento)
- [x] Esclusa la roughness a banda larga: mediana 0,91 dB contro 0,93 dB del riferimento
- [x] Introdotta la misura giusta: profondita' AM (indice m) in finestre da 2 s
      => il valore mediato su 58 s diluiva un artefatto intermittente
- [x] Trovato: banda 30-120 Hz, profondita' MEDIANA 5,22 dB (max 7,93) a 21 Hz,
      contro 0,30 dB del riferimento. Cioe' un flutter continuo di 16-22 impulsi/s
- [x] Isolamento per strato: sub 8,11 dB, pad 5,10, mid 2,54, high 1,14
- [x] Il sub DRY (senza echo/riverbero) sta a 0,34 dB = come il riferimento
      => l'artefatto NON nasce dalle note, nasce dagli effetti
- [x] Test unitario del riverbero con una sine pura: inviluppo stabile (std/media 0,005)
      => il riverbero e' lineare e pulito su un tono stazionario
- [x] Causa: con RT60 28 s e un cambio di altezza ogni 5,75 s nella coda convivono
      4-5 altezze diverse, che battono fra loro a 16-22 Hz. Riverbero-only: 3,12 dB;
      con l'echo: 6,45 dB. In piu' la sovrapposizione classica delle note lasciava
      due altezze a livello pieno per ~3 s (dry: 2,02 dB)
- [x] Correzione A: passa-alto 160 Hz sul SEND di riverbero ed echo (--rev-hp/--echo-hp).
      Il basso resta asciutto e pulito, il riverbero resta lungo su medio/acuto
- [x] Correzione B: --xfade 1.6. Attacco e rilascio valgono 1,6 s e la nota dura
      NOTE_LEN, cosi' le due envelope (smoothstep + complemento) sommano a 1:
      livello costante, nessun buco, finestra di sovrapposizione da ~3 s a 1,6 s
- [x] Verifica: 30-120 Hz 5,22 -> 0,21 dB (riferimento 0,30); 120-500 2,19 -> 1,12
      (rif. 1,24); 500-1000 2,56 (rif. 2,01); 1-2k 1,38 (rif. 1,79);
      2-4k 1,48 (rif. 1,40); 4-8k 0,52 (rif. 0,94) => allineati o migliori
- [x] Nessun click introdotto (residuo LPC 2,67x invariato); bilanciamento per ottava
      entro 2,2 dB (solo il basso e' piu' pulito)
- [x] Scartato --lp-pad/--lp-mid: il rattle a 13,3 Hz in 2-4 kHz aveva profondita'
      0,5 dB, cioe' era inudibile. Le opzioni restano ma con default 0 (spente)
- [x] Mastering a livello allineato (RMS -20,64 contro -20,59), MP3, README

## v4 — fase 15: durata parametrica (--dur)
- [x] Individuati i punti con tempi assoluti: DUR, dinamica, wet del riverbero,
      ingresso degli acuti (le altre occorrenze di 1200 sono cent o frequenze, non tempi)
- [x] Aggiunta l'opzione --dur (secondi, default 1200, minimo 60) con validazione
- [x] Introdotte DUR_REF (1200) e _SCALE = DUR/DUR_REF; N_TOTAL ricalcolata dopo il parsing
- [x] Funzione _sc() che riscala le coordinate temporali delle tre tabelle di automazione
- [x] Applicata a dinamica, wet del riverbero e ingresso degli acuti
- [x] NOTE_LEN lasciata invariata: piu' note, non note piu' lente (313 note a 30 min)
- [x] Restano assoluti fade-in 8 s, fade-out 14 s, echo 2,875 s, RT60 28 s
- [x] verifica_durata.py: invarianza per scala OK a 600/900/1200/1800/2400 s (diff < 1e-12)
- [x] Test end-to-end a --dur 180 e --dur 1800: entrambi renderizzano correttamente
- [x] Nessuna regressione: --dur 1200 bit-identico al render precedente (primi 8 s,
      poi differenza spiegata dal fade di 1,5 s che --seg applica ai bordi dei test)
- [x] Scritte ISTRUZIONI_30MIN.md (requisiti, comando, tempi, spazio, mastering, MP3, problemi)
- [x] Aggiornati gli help di --start e --seg (non parlavano piu' di "brano da 20 min")

---

# Fase 16 — primi 240 s troppo bassi

## Diagnosi
- [x] Verificare se la causa e' il fade-in di 8 s (NO: porta a regime in 8 s)
- [x] Individuare la causa reale: tabella di dinamica che arriva a 0,55 solo a 240 s
- [x] Misurare il render precedente: primi 20 s a -74,8 dBFS, -30 dBFS solo dopo ~180 s, escursione 45 dB

## Correzione
- [x] Aggiungere `--fade-in` (default 15 s), tempo assoluto non riscalato da `_sc()`
- [x] Limitare FADE_IN a 0,15 x DUR (minimo 2 s) per non rompere la monotonia
- [x] Primo tentativo: rampa di `dyn` da 0 a 0,65 in FADE_IN
- [x] TROVATO DIFETTO: con `dyn(0)=0` la prima nota usciva muta -> 5,75 s di silenzio digitale esatto
- [x] TROVATO DIFETTO: fade-in applicato due volte (rampa dyn + fade del render in cascata)
- [x] Correzione definitiva: `_DYN_TABLE` parte da 0,65 e l'unico fade-in e' `_fi_dur = FADE_IN`
- [x] Verificare che il primo campione non nullo passi da 5,821 s a 0,164 s

## Verifica
- [x] Confronto a RMS allineato: primi 20 s +33,7 dB, tempo a -3 dB dal regime 142 s -> 35 s
- [x] Render 180 s (`dopo_fase16b.wav`, peak 0,2598, RMS -25,79, crest 14,1)
- [x] Mastering (`dopo_fase16b_master.wav`, peak 0,894, RMS -14,80, crest 13,8: vicino al riferimento Envato -14,04 / 12,7)
- [x] MP3 320 kbps (`dopo_fase16b.mp3`)
- [x] Coppia A/B a RMS allineato (`AB_prima_fase14.mp3`, `AB_dopo_fase16.mp3`)

## Documentazione
- [x] Sezione fase 16 in `README_v4.md`
- [x] Aggiornare `ISTRUZIONI_30MIN.md`: `--fade-in`, rimuovere il riferimento alla coppia `(240, 0.55)`
- [x] Sezione fase 16 in `todo.md`

## Da fare dopo l'ok dell'utente
- [ ] Rigenerare il brano completo da 20 minuti con la nuova dinamica
- [ ] Pulire i file temporanei (`fade_test.wav`, `dopo_fase16.wav`, `_master` intermedi)

---

# Documentazione — riferimento completo dei parametri

- [x] Leggere il blocco `argparse` completo (31 opzioni) e le costanti non esposte
- [x] Scrivere `PARAMETRI.md`: elenco alfabetico con tipo e default di tutte le 31 opzioni
- [x] Documentare per ogni opzione: cosa fa, valori sensati, interazioni
- [x] Documentare le costanti non esposte (SR, MASTER, NOTE_LEN, HIGH_GAIN, DUR_REF, TABLE, CHUNK) con la riga del codice
- [x] Documentare guadagni e attacchi/rilasci hardcoded dei quattro strati
- [x] Documentare `mastering.py`: 3 argomenti posizionali, formula del pre-guadagno, costanti del limiter
- [x] Ricette pronte e sezione "interazioni e trappole"
- [x] Verificare che l'insieme delle opzioni documentate coincida esattamente con quello del codice (31 = 31, nessuna mancante, nessuna in piu')
- [x] Rimando a `PARAMETRI.md` da `ISTRUZIONI_30MIN.md`

---

# Fase 17 — `--sr`: frequenza di campionamento come parametro

## Implementazione
- [x] Aggiungere `--sr` al blocco `argparse` (default 44100, guardia 8000-384000)
- [x] Riassegnare `SR` subito dopo il parsing, prima di `N_TOTAL`
- [x] Verificare che nulla fra la riga 21 e il parsing usi `SR` (solo `N_TOTAL`, ricalcolata)
- [x] Correggere la dipendenza da `SR` dello smorzamento a un polo: `a ** (SR_REF/SR)`
      (echo 0,42 e riverbero 0,22 davano un taglio piu' alto dell'8,8% a 48 kHz)
- [x] `py_compile` e `--help` (32 opzioni)

## Test
- [x] Regressione: `--sr 44100` contro il sorgente precedente, `cmp` -> identico al bit
- [x] Determinismo: due render a 48 kHz identici al bit
- [x] Spettro per bande d'ottava a 44100 / 48000 / 96000: scarto max 0,23 / 0,70 dB
- [x] RMS, crest, AM 30-120 Hz: identici entro 0,03 dB
- [x] Segnale asciutto 48k->44,1k contro nativo: null -64,94 dB, 3,1 LSB
- [x] Segnale asciutto 96k->44,1k: null -62,23 dB, 6,5 LSB
- [x] Localizzato il residuo della catena completa: riverbero -39,4 dB, echo -40,5 dB,
      insieme -34,9 dB = somma in energia (ritardi frazionari su griglia diversa)
- [x] Durata: render completo 60 s a 48 kHz -> 2 880 000 campioni, 60,0000 s

## Documentazione
- [x] `PARAMETRI.md`: `--sr` nella tabella (32 opzioni), `SR` tolto dalle costanti non esposte
- [x] `PARAMETRI.md`: nuova sezione 15 con misure, spiegazione del ricampionatore Windows
      e del polo agganciato alla frequenza
- [x] `ISTRUZIONI_30MIN.md`: sezione `--sr` con il comando pronto e i numeri delle misure
- [x] `ISTRUZIONI_30MIN.md`: blocco copia-incolla e tabella delle dimensioni aggiornati
- [x] `README_v4.md`: sezione fase 17 con tutte le tabelle di misura

## Da fare dopo l'ok dell'utente
- [ ] Rigenerare il brano completo (20 o 30 minuti) con la dinamica di fase 16, a 48 kHz

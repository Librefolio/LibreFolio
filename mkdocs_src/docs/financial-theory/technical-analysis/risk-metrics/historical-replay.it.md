# ⏮️ Replay storico

Il replay storico applica i movimenti di un episodio passato reale al portafoglio così come è composto oggi, chiedendosi che cosa farebbe quello stesso episodio oggi.

È la domanda *che cosa mi farebbe il 2008?* a cui si risponde aritmeticamente anziché a memoria — e il valore della risposta dipende interamente dalla comprensione di quale portafoglio viene sottoposto a quell'episodio.

---

## 🔢 Come viene calcolato il replay {: #how-the-replay-is-computed }

Scegli un episodio — un intervallo di date — e l'analisi prende i rendimenti effettivi di ciascuna posizione su quell'intervallo. A ogni asset viene assegnata un'unità di ricchezza all'inizio, che si compone per conto proprio:

$$
W_i(t) = W_i(t-1) \cdot \left(1 + r_i(t)\right), \qquad W_i(0) = 1
$$

La ricchezza del portafoglio a ogni passo è la somma ponderata di quegli indici di ricchezza degli asset, più la quota di liquidità:

$$
W_p(t) = c + \sum_i w_i \, W_i(t)
$$

e il rendimento del portafoglio per il periodo è la variazione di quella ricchezza:

$$
r_p(t) = \frac{W_p(t)}{W_p(t-1)} - 1
$$

La quota di liquidità $c$ assume per impostazione predefinita il valore lasciato libero dai pesi degli asset, $c = 1 - \sum_i w_i$, e i pesi più la liquidità devono sommare a $1$. Tutte le serie devono scorrere su un unico calendario comune; i rendimenti inferiori a $-100\%$ e i pesi negativi vengono rifiutati.

---

## 🧭 Nulla viene ribilanciato {: #nothing-is-rebalanced }

I pesi $w_i$ moltiplicano indici di ricchezza degli asset che crescono in modo divergente. Vengono imposti solo i pesi **iniziali**: dal secondo periodo in poi, la composizione effettiva è quella prodotta dalla capitalizzazione composta.

Ciò è deliberato ed è il significato di *buy and hold*. Durante un crollo, gli asset che scendono di più si riducono da soli come quota del portafoglio — nessuna regola li vende e nessuna regola li riporta al peso iniziale. Un replay ribilanciato sarebbe un esercizio diverso, perché il ribilanciamento acquista ciò che è sceso e riporterebbe un esito diverso per lo stesso episodio.

!!! info "La liquidità rende esattamente zero"

    La quota di liquidità contribuisce con una costante alla ricchezza del portafoglio in ogni periodo. Non è una scelta neutrale, è una scelta specifica con conseguenze in entrambe le direzioni: durante un crollo, la liquidità è la parte del portafoglio che mantiene il proprio valore e renderà la perdita riprodotta meno profonda di quanto suggerirebbero le sole posizioni investite. Su un arco lungo o inflazionistico, un rendimento nominale pari a zero è una perdita reale che il replay non mostra, perché il replay è espresso in termini nominali.

---

## ❓ Quale portafoglio viene riprodotto {: #whose-portfolio-is-being-replayed }

Questo è il punto su cui il risultato viene più spesso frainteso.

!!! warning "Non è così che si è comportato il tuo portafoglio"

    Il replay proietta all'indietro le posizioni **di oggi**. Risponde alla domanda *come se la sarebbe cavata il portafoglio che detengo ora in quell'episodio?* — non a *come me la sono cavata?* Le due cose coincidono solo se la composizione non è mai cambiata, e divergono ogni volta che una posizione è stata acquistata, venduta o ridimensionata. La performance passata effettiva è documentata ed è riportata altrove; questo valore è un'ipotesi su una composizione che, in molti casi, non esisteva in quelle date.

C'è una seconda conseguenza, più silenziosa. Il portafoglio detenuto oggi è quello che è **sopravvissuto** a ogni decisione presa da allora: le posizioni vendute, comprese quelle vendute perché andavano male, non ne fanno parte. Proiettarlo all'indietro porta con sé quella selezione, perciò il replay di un episodio negativo può sembrare più confortevole di quanto l'episodio sia stato davvero — non perché l'aritmetica sia sbagliata, ma perché l'aritmetica viene applicata a un insieme di posizioni scelto con il vantaggio di tutto ciò che è accaduto dopo.

---

## 🧩 Posizioni senza una storia sufficiente {: #holdings-without-enough-history }

Un episodio del 2008 non può essere riprodotto su un fondo lanciato nel 2019: non ci sono rendimenti da applicare. L'analisi non colma il vuoto con un'ipotesi né si ferma: esclude la posizione e riproduce le altre.

Ogni posizione viene giudicata sulle proprie quotazioni, non sul calendario condiviso. Partecipa solo se è quotata a entrambi gli estremi della finestra, con la tolleranza di sette giorni di calendario della [soglia di obsolescenza](data-quality.md#staleness-threshold): all'inizio, una quotazione nei sette giorni precedenti all'inizio della finestra — oppure, per una storia che inizia all'interno della finestra, una prima quotazione non oltre sette giorni dopo l'inizio della finestra; alla fine, un'ultima quotazione non oltre sette giorni prima della fine della finestra. Il controllo viene eseguito prima che le serie di rendimenti siano preparate, e l'ordine è importante. Le serie riprodotte condividono un unico calendario (vedi [Limitazioni](#limitations)): una posizione che inizia tardi, se mantenuta, sposterebbe l'inizio di quel calendario e abbrevierebbe il replay di ogni altra posizione per adeguarlo al proprio.

### 🏷️ Perché una posizione viene esclusa {: #why-a-holding-is-left-out }

Ogni posizione esclusa riporta esattamente un motivo:

| Motivo | Che cosa mostrano le quotazioni della posizione |
|---|---|
| Nessun prezzo nel periodo | Nessuna quotazione all'interno della finestra e nessuna nei sette giorni precedenti all'inizio. |
| Prima quotazione successiva all'inizio del periodo | La sua storia inizia all'interno della finestra, più di sette giorni dopo l'inizio. |
| Nessun prezzo recente all'inizio del periodo | Era quotata prima della finestra, ma non nei sette giorni precedenti all'inizio — un vuoto in una storia più vecchia, o un ritmo rado come un NAV mensile. |
| Nessun prezzo recente alla fine del periodo | Nessun prezzo negli ultimi sette giorni della finestra. Le quotazioni vengono lette solo fino alla fine della finestra, quindi un vuoto e un delisting appaiono uguali in quel punto e condividono questo motivo. |
| Nessun tasso di cambio verso la tua valuta | Nessun tasso di cambio dalla sua valuta verso la valuta in cui è espressa l'analisi. |
| Esclusa da te | Il lettore l'ha esclusa a mano, dove ciò è possibile — vedi [Proxy](#proxies). |

### ⚖️ Che cosa prende il suo posto {: #what-takes-its-place }

Che cosa succede a una posizione esclusa dipende dal fatto che il replay abbia dei pesi.

**Su un portafoglio** — la scheda Rischio della Dashboard o della pagina di un broker — la posizione esce dal replay, ma il suo peso no. Il peso escluso viene aggiunto alla quota di liquidità $c$, il che significa che viene riprodotta **con un rendimento esattamente pari a zero** per l'intero episodio. Quello zero appartiene al totale, non alla posizione: la posizione non ottiene un rendimento proprio, e i rendimenti per posizione elencano solo le posizioni riprodotte — uno zero tra loro indicherebbe un rendimento che nessuno ha misurato.

Vale la pena soffermarsi su questo trattamento, perché non è neutrale. Escludere una posizione non rende il portafoglio più piccolo; rende piatta quella frazione del portafoglio. In un episodio in cui tutto è sceso, una posizione al 10% mantenuta piatta è un'affermazione implicita che sarebbe stata la cosa migliore che possedevi. Nessuno fa quell'affermazione di proposito — il motore la applica da solo — ed è per questo che il risultato nomina ogni posizione esclusa, con il suo motivo e la sua quota di valore.

**Su una selezione di asset senza pesi** — la [scheda Correlazione](../../../user/assets/correlation/index.md) della pagina Asset — non c'è una quota di liquidità che possa mantenere qualcosa. L'asset viene semplicemente omesso: non ottiene alcun rendimento, non un rendimento pari a zero, e i valori parlano per gli asset che sono stati riprodotti. Una selezione non ha una composizione da sommare, quindi quei rendimenti per asset sono l'intera risposta.

### 🔎 Che cosa mostra il risultato {: #what-the-result-shows }

Su quelle tre schede, il replay dice che cosa ha escluso prima dei valori che riporta:

- un avviso **in cima a tutto** quando oltre metà del valore del portafoglio è escluso, che dichiara la quota ancora coperta dal risultato: oltre quel punto il totale rappresenta una minoranza del portafoglio, con il resto mantenuto piatto accanto ad essa;
- non appena una posizione viene esclusa, un riquadro **sopra il totale, quando esiste, e la tabella** elencano le posizioni escluse, **raggruppate per motivo**, ciascuna come un badge con la sua icona e il suo nome — su un portafoglio, con anche la sua quota di valore, sotto una riga che indica quanta parte del valore è conteggiata come liquidità a rendimento zero. Il [periodo comune](#the-common-period), quando esiste, è offerto nello stesso riquadro;
- la tabella elenca solo le posizioni che sono state **riprodotte**, prima le peggiori — un clic sul titolo di una colonna ordina per quella colonna — ciascuna in una riga: il suo **Peso**; il suo **Rendimento**, quello proprio nel periodo; il suo **Contributo**, il peso moltiplicato per quel rendimento, così che i contributi sommino al totale; il suo **Impatto**, l'importo guadagnato o perso; e il suo **Effetto**, una barra in una colonna che puoi allargare trascinando il bordo del suo titolo. La barra mostra il contributo su un portafoglio e il rendimento su una selezione. Cresce da una linea dello zero al centro della colonna — perdite a sinistra in rosso, guadagni a destra in verde — su un'unica scala condivisa da ogni riga, con l'ampiezza maggiore che raggiunge il bordo. Una posizione esclusa non ha [un rendimento proprio](#what-takes-its-place), quindi non ottiene una riga, non una riga a zero;
- una colonna senza nulla da mostrare viene esclusa, non riempita con trattini: una selezione di asset non ha pesi, né contributi, né denaro, quindi la sua tabella mostra solo il **Rendimento** e l'**Effetto**;
- quando ogni posizione è esclusa, nessun valore: il risultato dice che non c'è **nulla da riprodurre**, ed elenca i motivi.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-replay" alt="Che cosa succederebbe se…? nella scheda Correlazione dopo Esegui replay: il riquadro degli asset esclusi, come badge raggruppati per motivo, con il pulsante del periodo comune, sopra la tabella degli asset riprodotti, con Rendimento ed Effetto" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 📆 Il periodo comune {: #the-common-period }

Quando sono i bordi della finestra ad aver escluso delle posizioni — un inizio tardivo, un vuoto prima della finestra, nessun prezzo recente alla sua fine — l'analisi propone la parte della finestra in cui sono quotate anch'esse. Quella parte inizia il giorno successivo alla più recente delle prime quotazioni, all'interno della finestra, di una posizione priva di un prezzo all'inizio, così che questa quotazione diventi il suo prezzo iniziale; termina in corrispondenza della più precoce delle ultime quotazioni di una posizione priva di un prezzo recente alla fine. Prima di essere offerto, una seconda lettura delle quotazioni su quella finestra più breve lo conferma: ogni posizione che riporta indietro, e ogni posizione già coperta dalla finestra, deve essere quotata a entrambi i suoi estremi, altrimenti non viene proposto nulla. Una posizione esclusa per non avere prezzi nella finestra, o per non avere un tasso di cambio, non ne fa mai parte: nessuna finestra più breve la riporterebbe indietro.

Su quelle schede, la proposta è un pulsante all'interno del riquadro che elenca ciò che è stato escluso: mostra le sue date e quante posizioni riporta indietro, e un clic lo riproduce — anche quando non è stato possibile riprodurre nulla sulla finestra originale. Quando il replay è stato eseguito su una delle crisi predefinite — ancora selezionata nel menu, alle date proprie della crisi — e la proposta è più breve, viene contrassegnata come relativa a solo una parte della crisi. Questo è il compromesso: recuperi le posizioni, ma riproduci un tratto più breve dell'episodio, e qualunque cosa il mercato abbia fatto al di fuori di quel tratto non è più nella risposta. Scegliere **Nessun preset**, un intervallo rapido o una data personalizzata mette da parte la crisi: il replay successivo è di un periodo, non più della crisi, e non porta tale contrassegno.

### 🎭 Proxy {: #proxies }

Un proxy consente alla serie di rendimenti di un altro asset di sostituire una posizione priva della storia. Il replay lo supporta, ma nessuna schermata lo offre ancora: il backend accetta un proxy per una posizione, o la sua esclusione, come parametri della richiesta, mentre ogni replay nell'app non invia nessuno dei due. Una posizione con proxy viene riprodotta sui rendimenti del suo proxy invece di essere esclusa, e un proxy privo di rendimenti utilizzabili sulla finestra viene rifiutato come scelta non valida, mai scartato in silenzio. Nessun replay nell'app, sulle tre schede sopra o nella scheda **Rischio e scenari** della pagina di dettaglio di un asset, offre un proxy o un'esclusione manuale.

!!! warning "Un proxy è una scelta, non un fatto"

    Sostituire una posizione con un proxy cambia il significato del risultato. Non dice più che cosa sarebbe accaduto a quella posizione; dice che cosa sarebbe accaduto **se quella posizione si fosse comportata come il suo sostituto** in quell'episodio. Questa condizione fa parte della risposta, non è una nota a margine — un indice ampio che fa da proxy a una posizione concentrata sottostimerà come si sarebbe mossa quella posizione, e nessuna parte dell'aritmetica può rilevare la discrepanza. Il risultato registra quali posizioni sono state oggetto di proxy.

---

## 💡 Interpretazione {: #interpretation }

Il replay produce un rendimento composto per l'episodio e, al di sotto, un rendimento per ogni posizione riprodotta. Leggili come un'**affermazione condizionale**: *questa composizione, attraverso quelle date specifiche, senza ribilanciamento, liquidità piatta — e piatta con essa ogni posizione esclusa dal motore — e un proxy solo dove ne è stato scelto uno*. Su una selezione di asset non c'è una composizione da capitalizzare e nulla viene mantenuto piatto: i rendimenti per asset valgono da soli, per gli asset che è stato possibile riprodurre.

Il suo punto di forza è che ogni numero al suo interno è accaduto. La sequenza dei rendimenti è quella che il mercato ha consegnato — il percorso di drawdown, l'addensarsi delle giornate negative, la velocità della ripresa sono tutti reali, ed è esattamente ciò che un riepilogo distribuzionale non può riprodurre. Il suo punto debole è l'immagine speculare: è **un** episodio. È accaduto una volta, e il prossimo stress non ne sarà una copia.

Un replay, quindi, non è una previsione né una probabilità. È una misura dell'esposizione rispetto a un evento noto — utile perché l'evento è noto, e limitata per lo stesso motivo.

---

## ⚠️ Limitazioni {: #limitations }

!!! warning "Un episodio è un solo campione"

    Riprodurre un singolo tratto storico dice che cosa farebbe quel tratto. Non delimita che cosa potrebbe fare un tratto futuro, e scegliere l'episodio peggiore del record non rende il risultato un caso peggiore — lo rende il caso peggiore *nel record*.

!!! warning "La composizione è fissata a quella di oggi"

    Le posizioni aperte dopo l'episodio, le posizioni chiuse da allora e ogni variazione di dimensione nel mezzo sono assenti per costruzione. Più l'intervallo del replay è lontano da oggi, più il portafoglio riprodotto è una costruzione anziché una storia.

!!! warning "I rendimenti vengono presi come sono misurati"

    Il replay prepara le sue serie di rendimenti come fa il resto dell'analisi, ma sulla finestra del suo episodio e per gli asset che riproduce, con ogni proxy al posto della posizione che sostituisce. Quelle serie condividono un unico calendario, costruito come descritto in [Qualità dei dati](data-quality.md#alignment-what-missing-data-actually-costs): ogni data della finestra in cui almeno uno di quegli asset ha una quotazione propria, mantenuta ove ognuno di essi possa essere valorizzato, se necessario a un prezzo mantenuto da una data precedente. Vuoti, prezzi mantenuti e conversione di valuta raggiungono tutti il replay attraverso quelle serie. Vedi [Qualità dei dati](data-quality.md) per ciò che l'analisi riporta sulle serie utilizzate.

---

## 🔗 Correlati {: #related }

- ⚡ **[Shock ipotetico](hypothetical-shock.md)** — la stessa domanda con uno scenario scelto invece che storico
- 📉 **[Drawdown massimo](max-drawdown.md)** — il peggior calo lungo un percorso, e [quanto è durato il recupero](max-drawdown.md#recovery-time)
- 📍 **[Drawdown attuale](current-drawdown.md)** — dove si trova oggi il portafoglio, prima che venga applicato qualsiasi scenario
- 🧩 **[Contributo al rischio](risk-contribution.md)** — quali posizioni portano il rischio su cui agirebbe un episodio
- 🧪 **[Qualità dei dati](data-quality.md)** — le serie su cui è stato eseguito il replay

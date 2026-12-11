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

    Il replay prepara le sue serie di rendimenti come fa il resto dell'analisi, ma sulla finestra del suo episodio e per gli asset che riproduce, con ogni proxy al posto della posizione che sostituisce. Quelle serie condividono un unico calendario, costruito come descritto in [Qualità dei dati](../data-quality/alignment.md#alignment-what-missing-data-actually-costs): ogni data della finestra in cui almeno uno di quegli asset ha una quotazione propria, mantenuta ove ognuno di essi possa essere valorizzato, se necessario a un prezzo mantenuto da una data precedente. Vuoti, prezzi mantenuti e conversione di valuta raggiungono tutti il replay attraverso quelle serie. Vedi [Qualità dei dati](../data-quality/index.md) per ciò che l'analisi riporta sulle serie utilizzate.

---

## 🔗 Correlati {: #related }

- ⚡ **[Shock ipotetico](../hypothetical-shock.md)** — la stessa domanda con uno scenario scelto invece che storico
- 📉 **[Drawdown massimo](../max-drawdown.md)** — il peggior calo lungo un percorso, e [quanto è durato il recupero](../max-drawdown.md#recovery-time)
- 📍 **[Drawdown attuale](../current-drawdown.md)** — dove si trova oggi il portafoglio, prima che venga applicato qualsiasi scenario
- 🧩 **[Contributo al rischio](../risk-contribution.md)** — quali posizioni portano il rischio su cui agirebbe un episodio
- 🧪 **[Qualità dei dati](../data-quality/index.md)** — le serie su cui è stato eseguito il replay

# ⏮️ Replay storico

Il replay storico applica i movimenti di un episodio passato reale al portafoglio così come è composto oggi, chiedendosi che cosa farebbe quello stesso episodio oggi.

È la domanda *che cosa mi farebbe il 2008?* a cui si risponde aritmeticamente anziché a memoria. Il valore della risposta dipende interamente dalla comprensione di [quale portafoglio](#whose-portfolio-is-being-replayed) viene sottoposto a quell'episodio. Una posizione troppo giovane per l'episodio viene esclusa: vedi [Posizioni senza una storia sufficiente](missing-history.md).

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

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-whatif" alt="Il blocco Cosa succede se…? della Dashboard dopo un replay storico del preset Crisi finanziaria globale: un riquadro con un asset escluso perché privo di tasso di cambio, la cui quota di valore è contata come liquidità a rendimento zero; il rendimento totale e l'importo; e la tabella degli asset riprodotti con peso, rendimento, contributo, impatto ed effetto" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Nella schermata, il **Contributo** di ogni posizione è il suo peso per il suo rendimento nell'episodio, e i contributi sommano al totale: senza ribilanciamento, $W_p(T) - 1 = \sum_i w_i \, (W_i(T) - 1)$.

---

## 🧭 Nulla viene ribilanciato {: #nothing-is-rebalanced }

I pesi $w_i$ moltiplicano indici di ricchezza degli asset che crescono in modo divergente. Vengono imposti solo i pesi **iniziali**: dal secondo periodo in poi, la composizione effettiva è quella prodotta dalla capitalizzazione composta.

Ciò è deliberato ed è il significato di *buy and hold*. Durante un crollo, gli asset che scendono di più si riducono da soli come quota del portafoglio — nessuna regola li vende e nessuna regola li riporta al peso iniziale. Un replay ribilanciato acquisterebbe ciò che è sceso e riporterebbe un esito diverso per lo stesso episodio.

!!! example "Due posizioni attraverso un crollo"

    50% in un'azione che cala del 40% e 50% in un'obbligazione che sale del 10%. Dopo l'episodio l'azione vale 0,30 e l'obbligazione 0,55: il totale è −15%, e l'azione ora pesa $0.30 / 0.85 \approx 35\%$ del portafoglio senza alcuna vendita.

!!! info "La liquidità rende esattamente zero"

    La quota di liquidità contribuisce con una costante alla ricchezza del portafoglio in ogni periodo. Durante un crollo, la liquidità mantiene il proprio valore e rende la perdita riprodotta meno profonda di quanto suggerirebbero le sole posizioni investite.

    Su un arco lungo o inflazionistico, un rendimento nominale pari a zero è una perdita reale che il replay non mostra, perché il replay è espresso in termini nominali.

---

## ❓ Quale portafoglio viene riprodotto {: #whose-portfolio-is-being-replayed }

Questo è il punto su cui il risultato viene più spesso frainteso.

!!! warning "Non è così che si è comportato il tuo portafoglio"

    Il replay proietta all'indietro le posizioni **di oggi**. Risponde alla domanda *come se la sarebbe cavata il portafoglio che detengo ora in quell'episodio?* — non a *come me la sono cavata?* Le due cose coincidono solo se la composizione non è mai cambiata.

    La performance passata effettiva è documentata ed è riportata altrove; questo valore è un'ipotesi su una composizione che, in molti casi, non esisteva in quelle date.

C'è una seconda conseguenza, più silenziosa. Il portafoglio detenuto oggi è quello che è **sopravvissuto** a ogni decisione presa da allora: le posizioni vendute perché andavano male non ne fanno parte.

Proiettarlo all'indietro porta con sé quella selezione, perciò il replay di un episodio negativo può sembrare più confortevole di quanto l'episodio sia stato davvero. L'aritmetica è corretta; viene applicata a posizioni scelte con il vantaggio di tutto ciò che è accaduto dopo.

---

## 💡 Interpretazione {: #interpretation }

Il replay produce un rendimento composto per l'episodio e, al di sotto, un rendimento per ogni posizione riprodotta. Leggili come un'**affermazione condizionale**: *questa composizione, attraverso quelle date specifiche, senza ribilanciamento, liquidità piatta — e piatta con essa ogni posizione [esclusa](missing-history.md#what-takes-its-place) dal motore — e un proxy solo dove ne è stato scelto uno*.

Su una selezione di asset non c'è una composizione da capitalizzare e nulla viene mantenuto piatto: i rendimenti per asset valgono da soli, per gli asset che è stato possibile riprodurre.

Il suo punto di forza è che ogni numero al suo interno è accaduto: il percorso di drawdown, l'addensarsi delle giornate negative e la velocità della ripresa sono quelli che il mercato ha consegnato, ciò che un riepilogo distribuzionale non può riprodurre. Il suo punto debole è l'immagine speculare: è **un** episodio, e il prossimo stress non ne sarà una copia.

Un replay, quindi, non è una previsione né una probabilità. È una misura dell'esposizione rispetto a un evento noto — utile perché l'evento è noto, e limitata per lo stesso motivo.

---

## ⚠️ Limitazioni {: #limitations }

!!! warning "Un episodio è un solo campione"

    Riprodurre un singolo tratto storico dice che cosa farebbe quel tratto. Non delimita che cosa potrebbe fare un tratto futuro: l'episodio peggiore del record dà il caso peggiore *nel record*.

!!! warning "La composizione è fissata a quella di oggi"

    Le posizioni aperte dopo l'episodio, le posizioni chiuse da allora e ogni variazione di dimensione nel mezzo sono assenti per costruzione. Più l'intervallo del replay è lontano da oggi, più il portafoglio riprodotto è una costruzione anziché una storia.

!!! warning "I rendimenti vengono presi come sono misurati"

    Il replay prepara le sue serie di rendimenti come fa il resto dell'analisi, ma sulla finestra del suo episodio e per gli asset che riproduce, con ogni proxy al posto della posizione che sostituisce.

    Quelle serie condividono un unico calendario, costruito come descritto in [Qualità dei dati](../data-quality/alignment.md#alignment-what-missing-data-actually-costs): ogni data della finestra in cui almeno uno di quegli asset ha una quotazione propria, mantenuta ove ognuno di essi possa essere valorizzato, se necessario a un prezzo mantenuto da una data precedente. Vuoti, prezzi mantenuti e conversione di valuta raggiungono tutti il replay attraverso quelle serie.

---

## 🔗 Correlati {: #related }

- ⚡ **[Shock ipotetico](../hypothetical-shock.md)** — la stessa domanda con uno scenario scelto invece che storico
- 📉 **[Drawdown massimo](../max-drawdown.md)** — il peggior calo lungo un percorso, e [quanto è durato il recupero](../max-drawdown.md#recovery-time)
- 📍 **[Drawdown attuale](../current-drawdown.md)** — dove si trova oggi il portafoglio, prima che venga applicato qualsiasi scenario
- 🧩 **[Contributo al rischio](../risk-contribution.md)** — quali posizioni portano il rischio su cui agirebbe un episodio
- 🧩 **[Posizioni senza una storia sufficiente](missing-history.md)** — che cosa il replay lascia fuori, che cosa mantiene piatto al loro posto e il periodo comune che le riporta dentro
- 🧪 **[Qualità dei dati](../data-quality/index.md)** — le serie su cui è stato eseguito il replay e che cosa l'analisi riporta su di esse

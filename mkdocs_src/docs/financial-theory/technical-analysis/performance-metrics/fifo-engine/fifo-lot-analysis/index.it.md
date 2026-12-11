# 🔬 Analisi dei Lotti FIFO

L'analisi dei lotti FIFO è il complemento **per lotto** del [Prezzo Medio di Carico (PMC)](../../weighted-average-cost.md).

Il PMC risponde a: _"Qual è il mio costo medio ponderato per questa posizione?"_ L'analisi dei lotti FIFO risponde a una domanda diversa: _"Come si comporta nel tempo ciascun singolo lotto di acquisto?"_

Invece di fondere tutti gli acquisti in un unico insieme, LibreFolio traccia ogni lotto attraverso il proprio ciclo di vita — **aperto**, **parzialmente chiuso**, **completamente chiuso** — e abbina le vendite in ordine **FIFO** (first in, first out) o in ordine **LIFO** (last in, first out): il pannello dei lotti calcola entrambi e consente di passare dall'uno all'altro (vedi [FIFO o LIFO](#fifo-or-lifo)).

!!! info "Complemento, non sostituto"

    Il PMC è aggregato e a livello di posizione. L'analisi dei lotti FIFO è granulare e a livello di lotto. Entrambe le viste sono utili: una per il costo di carico ponderato, una per l'attribuzione economica lotto per lotto.

---

## 💡 Che cos'è l'Analisi dei Lotti FIFO?

Un **lotto** è un singolo blocco di acquisizione: ad esempio, un BUY di 100 azioni, o un trasferimento in entrata che preserva il costo di carico storico.

Quando avviene una SELL, i lotti ancora aperti vengono chiusi nell'ordine previsto dal metodo: in FIFO prima i più vecchi, in LIFO prima i più recenti. Questo crea una cronologia lotto per lotto:

- quanto di ciascun lotto è ancora aperto
- quanto è già stato venduto
- quanti proventi di vendita quel lotto ha generato
- quanto reddito è stato guadagnato mentre quel lotto era detenuto
- quanta parte del rendimento è derivata dalla variazione di prezzo rispetto al reddito in contanti

Ciò rende l'analisi dei lotti FIFO particolarmente utile quando due posizioni nello stesso asset sono state acquistate a prezzi o date molto diversi.

<div class="screenshot-container">
    <img class="gallery-img" data-category="dashboard" data-name="fifo-lots-gantt-chart" alt="Cronologia Vita e Custodia dei Lotti — ogni barra è un lotto, colorata in base al broker depositario, spessore proporzionale alla quantità detenuta">
</div>

La cronologia **Vita e Custodia dei Lotti** qui sopra rende visivo il ciclo di vita: ogni barra è un lotto, colorata in base al broker che lo detiene attualmente, con spessore proporzionale alla quantità ancora detenuta in quel segmento. Una barra che termina a metà del grafico è un lotto completamente chiuso; una barra che arriva a "oggi" è ancora aperta.

---

## 🔀 FIFO o LIFO { #fifo-or-lifo }

Un metodo di abbinamento decide **quale lotto aperto chiude un'uscita**: una vendita, una rettifica in uscita, l'acquisto che copre una posizione short, un trasferimento a un altro broker. Non decide mai quali lotti esistono.

| | FIFO | LIFO |
|---|---|---|
| Un'uscita chiude | prima il lotto aperto più vecchio | prima il lotto aperto più recente |
| Ordine della coda | data di apertura, poi id lotto, crescente | data di apertura, poi id lotto, decrescente |

**I lotti sono gli stessi in entrambi i metodi.** Un lotto nasce da un afflusso — un acquisto, una rettifica in entrata — quindi la sua data di apertura, quantità e costo non dipendono dal metodo. Ciò che cambia è quanto di ciascun lotto è ancora aperto, cosa realizza ciascuna chiusura e quando.

Una posizione chiusa per intero realizza lo stesso totale in entrambi i metodi; mentre è aperta, la quota realizzata e il costo aperto differiscono.

!!! example "Due lotti, una vendita"

    Con l'esempio di [Tassazione](../../../../fundamentals/taxation.md#italy) — 10 unità a 100, 10 a 120, 10 vendute a 130 — FIFO realizza $10 \times (130 - 100) = 300$ e mantiene aperto il lotto a 120. LIFO realizza
    $10 \times (130 - 120) = 100$ e mantiene il lotto a 100.

Tre regole valgono in entrambi i metodi:

- **La coda è per broker.** Una vendita chiude i lotti detenuti presso il broker che vende.
- **Nell'arco di un giorno, gli afflussi precedono i deflussi.** Le date delle transazioni non hanno un orario: un acquisto e una vendita dello stesso giorno vengono applicati con l'acquisto per primo, qualunque sia l'ordine in cui sono stati registrati.
- **Vendere e ricomprare nello stesso giorno** presso un broker che consente le vendite allo scoperto genera quindi un lotto long, aperto e chiuso quel giorno, con lo stesso risultato realizzato che avrebbe avuto una posizione short.
- **Un lotto trasferito conserva la sua data di acquisto** nella coda del broker a cui arriva, quando entrambi i broker sono inclusi nell'analisi. Visto da un solo broker, le unità arrivano senza una data di acquisto e il lotto nasce il giorno in cui arrivano, quindi la Dashboard e la pagina di un broker possono chiudere un lotto diverso.

La legge italiana indica il LIFO per il regime autodichiarato e il prezzo medio di carico per quello gestito; vedi [Tassazione](../../../../fundamentals/taxation.md#italy) per le fonti e i limiti dell'abbinamento di LibreFolio.

---

## 📚 Dai Lotti alle Metriche Aggregate

I rendimenti a livello di lotto possono essere consolidati in una serie di rendimenti aggregati, ma **le percentuali non devono essere sommate direttamente**.

LibreFolio utilizza questa esatta regola di aggregazione tra i lotti visualizzati:

$$
\text{AggregatePnL}(t) = \sum_i \left(\text{PnL}_i(t) + \text{Income}_i(t)\right)
$$

$$
\text{AggregateOpeningValue}(t) = \sum_i \text{OriginalCost}_i
$$

$$
\text{AggregateReturn}(t) = \frac{\text{AggregatePnL}(t)}{\text{AggregateOpeningValue}(t)}
$$

Questa vista a livello di lotto aiuta a spiegare **da dove** proviene il rendimento. Metriche di livello superiore come [ROI](../../portfolio-engine/roi.md) e [TWRR](../../portfolio-engine/twrr.md) rispondono a domande più ampie sul portafoglio:

- **ROI** si concentra sul guadagno relativo al capitale investito
- **TWRR** neutralizza la tempistica dei flussi di cassa esterni
- l'analisi dei lotti FIFO spiega il contributo e il percorso **all'interno** di una posizione

Il motore FIFO produce lotti e chiusure; ogni prezzo con cui li valuta proviene dal risolutore unificato ([Risoluzione dei Prezzi](../../portfolio-engine/price-resolution.md)), e così anche il fallback [stimato-al-costo](estimated-at-cost.md#estimated-at-cost).

<div class="screenshot-container">
    <img class="gallery-img" data-category="dashboard" data-name="fifo-lots-table" alt="Tabella Unificata dei Lotti — una riga per lotto con data di apertura, rendimento totale, valore corrente, custodia e stato, esattamente le righe per lotto che le formule di aggregazione sopra sommano">
</div>

La **Tabella Unificata dei Lotti** elenca esattamente le righe per lotto $i$ che le formule di aggregazione sopra sommano — data di apertura, rendimento totale, valore corrente, custodia e stato, tutte filtrabili sullo stesso insieme di lotti visibili usato dai grafici.

---

## 📝 Esempio Svolto

??? example "Esempio: due lotti, un dividendo, un prezzo di mercato"

    Assumi lo stesso titolo, la stessa valuta, `qbq = 1`.

    | Data | Evento | Q.tà Aperta Lotto A | Q.tà Aperta Lotto B | Note |
    |------|-------|----------------|----------------|-------|
    | 2 gen | BUY 100 @ $10 | 100 | 0 | Il lotto A si apre con costo originale $1,000 |
    | 10 feb | BUY 50 @ $14 | 100 | 50 | Il lotto B si apre con costo originale $700 |
    | 15 mar | DIVIDENDO $30 | 100 | 50 | Entrambi i lotti sono ancora aperti |
    | 1 apr | Prezzo di mercato = $16 | 100 | 50 | Valuta entrambi i lotti |

    **Passo 1 — Alloca il dividendo pro quota**

    $$
    w_A = \frac{100}{100 + 50} = \frac{2}{3}
    \qquad
    w_B = \frac{50}{100 + 50} = \frac{1}{3}
    $$

    $$
    \text{Income}_A = 30 \times \frac{2}{3} = 20
    \qquad
    \text{Income}_B = 30 \times \frac{1}{3} = 10
    $$

    **Passo 2 — Rendimento Aperto per ciascun lotto**

    $$
    \text{RelativeReturn}_A = \frac{16}{10} - 1 = 60.00\%
    $$

    $$
    \text{RelativeReturn}_B = \frac{16}{14} - 1 \approx 14.29\%
    $$

    **Passo 3 — Valore di mercato e Rendimento Totale**

    $$
    \text{OpenValue}_A = 100 \times 16 = 1,600
    \qquad
    \text{OpenValue}_B = 50 \times 16 = 800
    $$

    Poiché non sono ancora state vendute azioni, i proventi e il P&L realizzato sono entrambi zero.

    $$
    \text{TotalPnL}_A = (1,600 - 1,000) + 20 = 620
    $$

    $$
    \text{TotalReturn}_A = \frac{620}{1,000} = 62.00\%
    $$

    $$
    \text{TotalPnL}_B = (800 - 700) + 10 = 110
    $$

    $$
    \text{TotalReturn}_B = \frac{110}{700} \approx 15.71\%
    $$

    **Passo 4 — Rendimento aggregato tra i lotti visualizzati**

    $$
    \text{AggregateReturn} = \frac{620 + 110}{1,000 + 700} = \frac{730}{1,700} \approx 42.94\%
    $$

    Anche se entrambi i lotti appartengono allo stesso asset, i loro rendimenti differiscono perché sono stati aperti a prezzi diversi.

---

## 🔗 Correlati

- 🧮 **[Rendimento per Lotto](lot-returns.md)** — Rendimento Aperto, Rendimento Totale, scalatura `qbq`
- 💱 **[Lotti in un'Altra Valuta](lots-in-another-currency.md)** — ogni gamba al proprio tasso
- 🛟 **[Stimato al Costo](estimated-at-cost.md)** — giorni senza alcun prezzo
- 💸 **[Allocazione del Reddito](income-allocation.md)** — dividendi e interessi, lotto per lotto
- 🧾 **[Costi e Metriche Nette](costs.md)** — commissioni e tasse, lorde e nette
- 📊 **[Prezzo Medio di Carico (PMC)](../../weighted-average-cost.md)** — vista del costo di carico ponderato
- 🔁 **[Acquisto e Vendita](../../../../instruments/transaction-types/buy-sell.md#fifo-matching)** — breve panoramica dell'abbinamento FIFO
- 💸 **[Dividendi e Interessi](../../../../instruments/transaction-types/dividend-interest.md)** — fonte degli eventi di reddito collegati all'asset
- 💰 **[Tassazione](../../../../fundamentals/taxation.md)** — plusvalenze, metodi di abbinamento e la regola italiana (LIFO nel regime autodichiarato)
- ⚙️ **[Lots Analysis Service](../../../../../developer/backend/transactions/lots_analysis_service/index.md)** — approfondimento sull'implementazione per sviluppatori

# 🧬 Motore FIFO — Ciclo di vita dei lotti e modello di abbinamento

## 💡 Panoramica

Mentre [Prezzo medio di carico (PMC)](../weighted-average-cost.md) fonde ogni acquisizione di una posizione in un'unica media corrente, il motore FIFO di LibreFolio tiene traccia dei **singoli lotti** — uno per ogni operazione di acquisizione — lungo tutto il loro ciclo di vita: apertura, chiusure parziali, trasferimenti tra broker, split e infine chiusura completa.

Questa pagina descrive la **meccanica** di quel motore: come vengono creati, abbinati e chiusi i lotti. Per le **metriche** derivate da questo motore (Rendimento aperto/totale, scaling qbq, allocazione del reddito, un esempio pratico), consulta [Analisi dei lotti FIFO](fifo-lot-analysis/index.md).

Il motore FIFO è indipendente dal feed dei prezzi. Riproduce quantità, lotti, frammenti, trasferimenti e chiusure realizzate. I livelli di valutazione correnti restano al di fuori di esso: [Risoluzione dei prezzi](../portfolio-engine/price-resolution.md) e `LotsAnalysisService` forniscono prezzi di riferimento/correnti e il comportamento stimato al costo.

!!! info "Due motori, due domande"

    [Motore di portafoglio](../portfolio-engine/index.md) (basato su PMC) risponde: _"Qual è il mio costo di carico ponderato per questa posizione?"_

    Il motore FIFO risponde a una domanda strutturalmente diversa: _"Quale specifico lotto di unità sto vendendo, e come si è comportato esattamente quel lotto?"_

---

## 🧱 Che cos'è un lotto?

Un **lotto** è un'operazione economica di acquisizione relativa a un singolo asset: un singolo acquisto, il residuo aperto di una rettifica di inventario, o un trasferimento in entrata che conserva il suo costo di carico originale. Un lotto mantiene la propria identità per tutta la sua vita, anche quando passa tra broker o si suddivide in più parti.

| Proprietà | Significato |
|----------|---------|
| Direzione | `LONG` (acquistato per primo) o `SHORT` (venduto per primo, solo dove il broker consente le vendite allo scoperto) |
| Data di apertura e broker | Dove e quando il lotto è stato creato |
| Quantità e costo originali | Fissati all'apertura, successivamente riscalati solo dagli split — mai dai trasferimenti |
| Quantità aperta | Quanto del lotto **non** è ancora stato abbinato da una transazione di direzione opposta |
| Custodia | Quale broker (o quali broker, nel tempo) detiene attualmente la quantità aperta |
| Prezzo di riferimento | `reference_unit_price` più `reference_price_source` (`exact`, `fallback`, `unavailable`) per i confronti del rendimento aperto |

---

## 🔁 Stati del ciclo di vita del lotto

| Stato | Significato |
|-------|---------|
| **OPEN** | Non è ancora stato abbinato nulla — l'intera quantità originale è ancora detenuta |
| **PARTIALLY_CLOSED** | Una parte, ma non tutta, del lotto è stata abbinata da successive transazioni di direzione opposta |
| **CLOSED** | L'intero lotto è stato abbinato — non resta nulla di aperto |

```mermaid
stateDiagram-v2
    direction LR
    [*] --> OPEN
    OPEN --> PARTIALLY_CLOSED: parte abbinata
    OPEN --> CLOSED: tutto abbinato
    PARTIALLY_CLOSED --> CLOSED: il resto abbinato
    CLOSED --> [*]
```

Un lotto passa da OPEN → PARTIALLY_CLOSED → CLOSED rigorosamente in avanti nel tempo man mano che l'abbinamento lo consuma; non si riapre mai. Indipendentemente da questo ciclo di vita, un lotto può anche essere contrassegnato:

- **IN_TRANSIT** — parte della sua quantità aperta è attualmente in corso di trasferimento tra broker
- **DISTRIBUTED** — la sua quantità aperta è attualmente suddivisa tra più di una sede di custodia contemporaneamente
- **DEGRADED** — è stato registrato un problema di qualità dei dati su questo specifico lotto (vedi [Qualità dei dati](#data-quality-best-effort-not-all-or-nothing) di seguito)

---

## 📅 Elaborazione cronologica degli eventi

LibreFolio riproduce ogni transazione di un asset **in ordine cronologico**, classificando ciascuna in un tipo di evento:

| Evento | Effetto |
|-------|--------|
| Acquisto | Chiude prima eventuali lotti SHORT aperti presso quel broker; l'eventuale residuo apre un nuovo lotto LONG |
| Vendita | Chiude i lotti LONG aperti in ordine FIFO presso quel broker; l'eventuale residuo apre un nuovo lotto SHORT solo se il broker consente le vendite allo scoperto |
| Rettifica in entrata | Stessa logica di abbinamento dell'acquisto, al costo di carico per unità della rettifica (zero se assente): l'eventuale residuo apre un nuovo lotto LONG a quel costo — nella valuta del costo di carico, quando questo ne ha una |
| Rettifica in uscita | Chiude i lotti LONG aperti in ordine FIFO presso quel broker, come una vendita, a zero: non ha valore, quindi ogni lotto realizza un risultato pari al negativo del costo delle unità cedute; non apre mai un lotto SHORT |
| REWARD | Reddito in natura (unità ricevute senza movimenti di cassa): come un acquisto al valore delle unità al momento della ricezione, apre un lotto proprio, datato al momento della ricezione |
| REWARD (vista MERGED) | Nella vista MERGED le unità ricevute non costituiscono un lotto proprio: sono distribuite sui lotti che il broker deteneva il giorno precedente |
| Split | Riscala quantità e costo unitario per ogni lotto aperto dell'asset |
| Trasferimento (partenza / arrivo) | Sposta la custodia della quantità aperta di un lotto da un broker a un altro |

!!! info "Ordinamento nello stesso giorno"

    Quando più eventi cadono nella stessa data, LibreFolio li elabora sempre in un ordine fisso — partenze dei trasferimenti, poi arrivi dei trasferimenti, poi gli split, poi i REWARD della vista MERGED, poi i **flussi in entrata** (acquisto, REWARD, rettifica in entrata) e infine i **flussi in uscita** (vendita, rettifica in uscita) — in modo che trasferimenti e split dello stesso giorno vedano sempre uno stato di custodia coerente. Poiché ogni flusso in entrata di un giorno viene elaborato prima di ogni flusso in uscita, una vendita registrata prima di un acquisto dello stesso giorno chiude comunque quell'acquisto.

---

## ⛏️ Abbinamento FIFO

Quando un evento di chiusura (una vendita, o la gamba di direzione opposta di una rettifica) deve consumare una quantità $Q$, LibreFolio effettua l'abbinamento sui lotti aperti presso lo stesso broker, nell'ordine del **metodo di abbinamento** scelto per la riproduzione: **FIFO** (predefinito) prende per primo il **lotto aperto più vecchio**, **LIFO** prende per primo il **più recente**. L'analisi dei lotti può riprodurre la stessa cronologia con l'uno o l'altro metodo, o con entrambi. Per FIFO:

$$
\text{MatchOrder} = \text{sort by } (\text{OpeningDate}, \text{LotId})
$$

In LIFO lo stesso ordinamento è invertito. Il motore percorre questa lista ordinata, chiudendo quantità dal primo lotto finché $Q$ non è completamente abbinata, passando al lotto successivo solo quando quello corrente è esaurito. Il profitto o la perdita realizzati vengono calcolati **per ogni porzione abbinata**, usando il prezzo associato all'esatto frammento di lotto consumato:

$$
\text{RealizedPnL}_{\text{LONG}} = \text{MatchedQuantity} \times (\text{ClosePrice} - \text{LotUnitCost})
$$

$$
\text{RealizedPnL}_{\text{SHORT}} = \text{MatchedQuantity} \times (\text{LotUnitCost} - \text{ClosePrice})
$$

$\text{ClosePrice}$ è il prezzo unitario della negoziazione per una vendita, o per un acquisto che chiude un lotto SHORT. Una rettifica non negozia nulla: una rettifica in entrata chiude al suo **override del costo di carico** per unità, oppure a **zero** se non ne ha uno. Una rettifica in uscita non ha valore: chiude sempre a **zero**, quindi ogni lotto che consuma realizza un risultato pari al negativo del costo di quelle unità, qualunque sia il costo di carico indicato nella riga (vedi [Rettifiche in uscita](../../../instruments/transaction-types/adjustment.md#outgoing-adjustments)).

È per questo che due lotti dello stesso asset, acquistati in momenti e a prezzi diversi, possono mostrare risultati realizzati molto diversi anche se in seguito vengono abbinati lo stesso giorno allo stesso prezzo — vedi l'esempio pratico in [Analisi dei lotti FIFO](fifo-lot-analysis/index.md).

Entrambe le formule considerano i due prezzi nella valuta del lotto. Nella valuta di destinazione dell'analisi, ciascuna gamba della chiusura viene convertita alla propria data — il costo del lotto alla data di apertura, il prezzo di chiusura, nella sua valuta, alla data di chiusura — e il P&L realizzato è la loro differenza (vedi [Lotti in un'altra valuta](fifo-lot-analysis/lots-in-another-currency.md#lots-in-another-currency)).

---

## ✂️ Split — Riscalamento di quantità/prezzo

Uno split (o split inverso) con rapporto $r$ riscala ogni frammento **attualmente aperto** di ogni lotto interessato:

$$
\text{NewQuantity} = \text{Quantity} \times r
\qquad
\text{NewUnitCost} = \frac{\text{UnitCost}}{r}
$$

Il costo economico della posizione è invariante rispetto a uno split — cambiano solo la quantità e il costo unitario, in direzioni opposte, così $\text{Quantity} \times \text{UnitCost}$ resta costante per ogni lotto.

I prezzi di riferimento vengono riscalati insieme alla quantità aperta quando gli split modificano la quantità del lotto, preservando il confronto sull'asse unitario successivo allo split.

---

## 🚚 Trasferimenti — Movimento di custodia, non vendita

Un trasferimento tra broker è modellato come un **cambio di custodia**, mai come una dismissione:

- **Partenza** — LibreFolio preleva la quantità trasferita dal broker di origine in ordine FIFO. Se il trasferimento impiega più di un giorno a regolarsi, nel frattempo apre un frammento di custodia temporaneo **in transito**.
- **Arrivo** — All'arrivo, il frammento in transito si chiude e un frammento equivalente si riapre presso il broker di destinazione, mantenendo la **stessa quantità e lo stesso costo unitario**.

L'identità del lotto, la data di apertura e il costo originale non cambiano mai a causa di un trasferimento — cambia solo *dove* è attualmente detenuto. Nessun profitto o perdita viene mai realizzato con un trasferimento.

Questa cronologia di custodia — quale broker (o la custodia in transito) deteneva la quantità aperta di un lotto, e in che misura, in ogni momento — è esattamente ciò che alimenta la timeline **Vita e custodia del lotto** nel [pannello Analisi dei lotti FIFO](../../../../user/dashboard/positions/lots.md): ogni segmento della barra è colorato in base al broker di custodia che lo detiene, e il suo spessore riflette la quantità detenuta durante quel segmento.

---

## ⚠️ Qualità dei dati: best-effort, non tutto o niente {: #data-quality-best-effort-not-all-or-nothing }

Se la cronologia delle transazioni contiene qualcosa che il motore non riesce a risolvere completamente — ad esempio una transazione di chiusura senza alcun lotto aperto corrispondente presso quel broker, o un trasferimento a cui manca la gamba abbinata — LibreFolio **non** interrompe la riproduzione: registra il problema specifico, contrassegna i lotti interessati e continua a elaborare il resto della cronologia. Ciò che il risultato mostra dipende dal tipo di problema.

Il risultato complessivo assume uno dei tre stati: **complete**, **degraded** o **failed**. I problemi isolabili a un lotto o a un pool (ad esempio redditi o costi senza un lotto a cui essere attribuiti, un prezzo di riferimento o un tasso di cambio mancante) lasciano il risultato **degraded**: grafici e tabelle continuano a essere visualizzati normalmente per ogni lotto **non** interessato.

I problemi quantitativi, invece, rendono inaffidabile l'intera ricostruzione, quindi il risultato è **failed**: un trasferimento a cui manca la gamba abbinata, una transazione di chiusura (una vendita o una rettifica in uscita) senza alcun lotto aperto da consumare, oppure un trasferimento o una rettifica che richiederebbe una posizione short. Su un risultato failed non viene mostrata alcuna cifra di lotto: il servizio non restituisce alcun lotto e risponde solo alle analisi che non dipendono dalla riproduzione. Potresti vederlo riflesso in un banner di qualità dei dati nel [pannello Analisi dei lotti FIFO](../../../../user/dashboard/positions/lots.md).

---

## 🔗 Correlati

- 🔬 **[Analisi dei lotti FIFO](fifo-lot-analysis/index.md)** — Metriche derivate da questo motore: Rendimento aperto/totale per lotto, scaling qbq, allocazione del reddito, esempio pratico
- 🧭 **[Risoluzione dei prezzi](../portfolio-engine/price-resolution.md)** — Livelli di valutazione usati dal servizio dei lotti
- ⚙️ **[Motore di portafoglio](../portfolio-engine/index.md)** — Il motore complementare basato su aggregati/PMC, e come si relazionano i due
- 📊 **[Prezzo medio di carico (PMC)](../weighted-average-cost.md)** — Costo di carico ponderato a livello di posizione
- 🧬 **[Motore dei lotti FIFO (Manuale per sviluppatori)](../../../../developer/backend/transactions/fifo_lot_engine/index.md)** — Approfondimento sull'implementazione: classi, dispatch degli eventi, vincoli a livello di codice
- 📈 **[Panoramica delle metriche di performance](../index.md)** — Tutte le metriche di performance a colpo d'occhio

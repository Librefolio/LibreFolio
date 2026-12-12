# 🧮 Rendimento per lotto

Due rendimenti per lotto: il **Rendimento Aperto**, la sola variazione di prezzo, e il **Rendimento Totale**, tutto ciò che il lotto ha prodotto. Entrambi leggono il prezzo sull'asse di quotazione dell'asset, che è fissato dalla scalatura `qbq`.

## 🧮 Rendimento Aperto per Lotto

Il **Rendimento Aperto** isola la variazione **solo di prezzo** di un lotto rispetto al suo prezzo di riferimento di apertura.

$$
\text{RelativeReturn} = \frac{\text{MarketPrice}}{\text{ReferenceUnitPrice}} - 1
$$

$\text{MarketPrice}$ è la quotazione dell'asset fornita dal [risolutore unificato](../../portfolio-engine/price-resolution.md): alla data finale per il riepilogo del lotto, a ogni giorno per la cronologia dei rendimenti. Il riferimento dipende da ciò che ha aperto il lotto:

- **Un'operazione** — un BUY, o una SELL che apre un lotto short: il prezzo unitario del lotto stesso, anche quando l'asset ha una quotazione di mercato quel giorno. Un'operazione è un prezzo.
- **Una rettifica** — una posizione di apertura, una successione, un trasferimento da un broker non tracciato: il suo costo di carico è un costo, non un prezzo, quindi il riferimento è la quotazione dell'asset il giorno di apertura. Ovvero il prezzo dell'ultimo giorno, pari o precedente, che ne abbia uno — la sua quotazione di mercato o, in assenza di quotazione, il prezzo medio delle sue operazioni BUY e SELL, mai una rettifica — mantenuto.
- **Un trasferimento come primo prezzo** — per un asset ancora privo di altro, anche il costo di un trasferimento in entrata è un tale prezzo, come [stima](../../portfolio-engine/price-resolution.md#transfer-cost-estimate). Un trasferimento da un broker fuori dall'ambito, su un asset senza quotazione e senza altre operazioni in quel giorno o nei giorni precedenti, ottiene il proprio costo come riferimento, contrassegnato come fallback (`REFERENCE_PRICE_FALLBACK`).
- **Una rettifica prima di qualsiasi prezzo** — nessuna quotazione, BUY, SELL o stima del costo di trasferimento in quel giorno o nei giorni precedenti la sua data di apertura: il prezzo unitario del lotto stesso, il suo costo di carico unitario. Senza un costo di carico quel prezzo è zero, e il lotto non ha Rendimento Aperto.

`reference_price_source` è `exact` per una quotazione di mercato del giorno di apertura stesso e per il prezzo del lotto stesso, e `fallback` per una quotazione mantenuta da un giorno precedente o un prezzo derivato da operazioni. Il banner di qualità dei dati segnala tale fallback (`REFERENCE_PRICE_FALLBACK`), e una rettifica senza prezzo in quel giorno o nei giorni precedenti la sua data di apertura (`REFERENCE_PRICE_UNAVAILABLE`).

Ogni prezzo viene convertito nella valuta di destinazione al tasso del proprio giorno: $\text{MarketPrice}$ al tasso del giorno che valuta, il riferimento al tasso della data di apertura, anche quando deriva da una quotazione o un'operazione precedente.

Per un prezzo in una valuta diversa da quella di destinazione, il Rendimento Aperto include quindi la variazione del tasso di cambio dall'apertura.

Questa metrica esclude dividendi, interessi e proventi di vendita realizzati. Risponde a: _"Quanto si è mosso il prezzo di mercato da quando questo lotto è stato aperto?"_

!!! example "Un lotto ricevuto per successione"

    Un asset è quotato a 50 il 7 marzo e acquistato a 52 il 9 marzo, senza quotazioni da allora. Un lotto ricevuto per successione il 10 marzo ha un riferimento di **52**: il BUY è il prezzo più recente dell'asset in quel giorno o nei giorni precedenti, mantenuto.

    Il suo `reference_price_source` è `fallback`, poiché 52 non è una quotazione del 10 marzo; una quotazione del 10 marzo stesso sarebbe il riferimento, con `exact`.

!!! tip "Il prezzo del lotto stesso, sull'asse della quotazione"

    Quando il riferimento è il prezzo del lotto stesso, LibreFolio lo adegua alla convenzione di quotazione dell'asset. Ciò evita rendimenti percentuali fuorvianti su strumenti quotati per 100 unità nominali. Una quotazione fornita dal risolutore è già su quell'asse.

    Il riferimento diventa quindi $\text{OpeningUnitPrice}\times qbq$. Con `qbq = 100`, un'obbligazione acquistata a `0.992` si confronta con l'asse della quotazione di mercato come `99.20`, non `0.992`.

<div class="screenshot-container">
    <img class="gallery-img" data-category="dashboard" data-name="fifo-lots-wac-chart" alt="Grafico PMC / Prezzo di Mercato — una bolla per lotto, colorata in base al broker di apertura, dimensionata in base al valore di apertura, tracciata rispetto alla linea del prezzo di mercato">
</div>

Ogni bolla è un lotto, tracciato rispetto alla linea del prezzo di mercato: il suo colore indica il broker presso cui il lotto è stato aperto, la sua dimensione il valore di apertura del lotto. Un lotto il cui valore corrente è [stimato al costo](estimated-at-cost.md#estimated-at-cost) ha un contorno tratteggiato.

---

## 💰 Rendimento Totale per Lotto

Il **Rendimento Totale** è più ampio del Rendimento Aperto. Include il valore di mercato residuo del lotto, eventuali proventi di vendita già realizzati da quel lotto — una rettifica in uscita non ne aggiunge, non avendo valore — e qualsiasi reddito allocato ricevuto mentre il lotto era detenuto.

Il calcolo dei lotti di LibreFolio utilizza esattamente questi elementi costitutivi:

$$
\text{OpeningValue} = \text{OriginalCost}
$$

$$
\text{Proceeds}(t) = \sum \text{Closure Proceeds} \text{ up to } t
$$

$$
\text{TotalValue}(t) = \text{OpenValue}(t) + \text{Proceeds}(t)
$$

$$
\text{PnL}(t) = \text{TotalValue}(t) - \text{OriginalCost}
$$

$$
\text{MarketPnL} = \text{PnL} - \text{RealizedPnL}
$$

$$
\text{RealizedPnL} = \sum \text{Closure Realized PnL}
$$

$$
\text{AssetIncome} = \sum_t \text{Income}_i(t)
$$

$$
\text{TotalPnL} = \text{MarketPnL} + \text{RealizedPnL} + \text{AssetIncome}
$$

Ogni importo è nella valuta di destinazione dell'analisi. Per un lotto acquistato o venduto in un'altra valuta, ogni chiusura converte i suoi due lati alle rispettive date — vedi [Lotti in Un'Altra Valuta](lots-in-another-currency.md#lots-in-another-currency).

Per il riepilogo scalare del lotto, la percentuale di rendimento è:

$$
\text{TotalReturn} = \frac{\text{TotalPnL}}{\text{OpeningValue}}
$$

Per la cronologia dei rendimenti nel tempo, LibreFolio utilizza:

$$
\text{TotalReturn}(t) = \frac{\text{TotalValue}(t) + \text{Income}(t)}{\text{OriginalCost}} - 1
$$

Questa risponde a: _"Qual è il rendimento economico completo di questo lotto, includendo sia la variazione di prezzo sia il rendimento in contanti?"_

<div class="screenshot-container">
    <img class="gallery-img" data-category="dashboard" data-name="fifo-lots-comparison-chart-return" alt="Grafico di confronto Valore / Rendimento in modalità Rendimento — rendimento percentuale per lotto dalla data di apertura di ciascun lotto">
</div>

Il grafico di confronto **Valore / Rendimento**, impostato sulla modalità **Rendimento**, traccia esattamente questa percentuale — una linea per lotto, ciascuna misurata dalla propria data di apertura, sull'insieme di lotti attualmente selezionato.

## ⚙️ Scalatura qbq

Alcuni strumenti sono quotati **per quantità base**, non per singola unità. LibreFolio chiama questa quantità base `qbq` (`quote_base_quantity`).

- Per la maggior parte delle azioni, `qbq = 1`
- Per molte obbligazioni, `qbq = 100`

La regola di valutazione esatta è:

$$
\text{HoldingValue}(qty, price, qbq) = \left(\frac{qty}{qbq}\right)\cdot price
$$

$$
\text{OpenValue}(t) = \left(\frac{\text{OpenQuantity}(t)}{qbq}\right)\cdot \text{MarketPrice}(t)
$$

!!! warning "La scalatura qbq è importante"

    Supponiamo che un'obbligazione abbia quantità nominale 1,000 e sia quotata a **101.50 per 100 nominali**.

    - `qbq = 100`
    - quantità del lotto = `1,000`
    - valore di mercato = `(1,000 / 100) × 101.50 = 1,015.00`

    Se confronti `101.50` direttamente con un costo di carico per singola unità come `0.992`, ottieni un risultato privo di senso perché i due numeri vivono su scale diverse.

    Il confronto corretto riscala il costo del lotto sull'asse della quotazione di mercato:

    $$
    0.992 \times 100 = 99.20
    $$

    Quindi il confronto di prezzo significativo è **101.50 vs 99.20**, non **101.50 vs 0.992**.

Senza questa scalatura, i rendimenti e le valutazioni delle obbligazioni possono essere sbagliati di ordini di grandezza.


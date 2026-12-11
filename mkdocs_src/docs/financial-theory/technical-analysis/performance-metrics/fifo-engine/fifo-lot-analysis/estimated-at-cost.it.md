# 🛟 Stimato al Costo {: #estimated-at-cost }

Ogni giorno, un lotto viene valutato alla quotazione dell'asset fornita dal [risolutore unificato](../../portfolio-engine/price-resolution.md): una quotazione di mercato, oppure il prezzo medio delle operazioni BUY e SELL di un giorno, mantenuto. Una rettifica non è mai un prezzo, con o senza un costo di carico; il costo di un trasferimento in entrata lo è solo come [stima](../../portfolio-engine/price-resolution.md#transfer-cost-estimate), fintanto che l'asset non ha quotazione e nessun'altra operazione in quel giorno o nei giorni precedenti. Un giorno **senza alcun prezzo** — nessuna quotazione di mercato, nessun BUY o SELL e nessuna tale stima in quel giorno o nei giorni precedenti — **non** fa fallire l'analisi: LibreFolio valuta la porzione ancora aperta di un lotto LONG al costo in quel giorno, la regola giorno per giorno che la Dashboard applica a una posizione senza prezzo:

$$
\text{OpenValue}(t) = \text{OpeningValue}\cdot \frac{\text{OpenQuantity}(t)}{\text{OriginalQuantity}}
$$

$$
\text{MarketPnL}(t) = 0
$$

con $\text{OpeningValue}$ il costo originale del lotto convertito alla sua data di apertura. La scelta viene fatta giorno per giorno, senza look-ahead. Un prezzo, una volta osservato, viene mantenuto, quindi questi giorni precedono tutti la prima quotazione, BUY, SELL o stima del costo di trasferimento dell'asset: vanno dalla prima transazione dell'analisi al giorno precedente quel primo prezzo, oppure alla data finale quando l'asset non ne ha alcuno — e non ve ne sono quando l'asset ha già un prezzo il giorno della prima transazione.

- **Prima del primo prezzo.** Un lotto aperto prima del primo prezzo dell'asset — per esempio da una rettifica — viene valutato al costo dalla sua apertura al giorno precedente quel prezzo, anche quando l'asset viene prezzato più tardi: la sua linea di valore resta piatta al costo, senza guadagno o perdita di mercato, poi segue il prezzo.
- **Nessun prezzo del tutto.** Un asset senza quotazione, BUY, SELL o stima del costo di trasferimento fino alla data finale — detenuto solo tramite rettifiche, o tramite trasferimenti senza un costo di carico — viene valutato al costo in ogni giorno, e il riepilogo del lotto riporta `value_source = ESTIMATED_AT_COST`. Con un prezzo alla data finale o prima, il riepilogo valuta invece il lotto a quel prezzo: `value_source = MARKET_PRICE`, l'etichetta di qualsiasi quotazione, prezzo, operazione o stima del costo di trasferimento. Un asset arrivato solo tramite trasferimenti con un costo di carico non ha quindi alcun giorno al costo: dal suo primo trasferimento viene valutato a quel costo, convertito al tasso di cambio di ciascun giorno, e le serie dei prezzi hanno un punto per esso, contrassegnato come stimato.
- **Un prezzo senza un tasso.** Un giorno la cui quotazione non ha un tasso di cambio verso la valuta di destinazione non viene valutato al costo: un lotto ancora aperto non ha valore quel giorno, e alla data finale il riepilogo del lotto non ha valore e non ha `value_source`.
- **Una rettifica senza un costo di carico.** Una rettifica senza costo, come una donazione o uno spin-off, apre un lotto a costo zero, e quel lotto vale 0 nei giorni valutati al costo finché non arriva un prezzo. Viene contato a zero in quei giorni, mentre il costo medio della Dashboard tratta quel costo come sconosciuto e lascia la posizione non valutata. Una tale riga è rara: una [rettifica](../../../../instruments/transaction-types/adjustment.md) positiva può essere salvata senza un costo di carico solo mentre è collegata a uno split, e in tal caso non apre alcun lotto, quindi proviene da una versione precedente, o da una versione il cui evento di split è stato successivamente modificato in una rettifica di prezzo.

Implicazione pratica, nei giorni valutati al costo:

- il lotto mostra comunque un valore residuo
- i proventi già realizzati restano comunque visibili
- i dividendi o gli interessi allocati restano comunque visibili
- **la volatilità non realizzata è temporaneamente sottostimata**
- `market_pnl = 0`, e nessun Rendimento Aperto: non c'è un prezzo di mercato da confrontare con il riferimento
- nessun ROI o TWRR nella cronologia delle prestazioni dei lotti, che legge solo i giorni con un prezzo

!!! info "Interpretazione"

    Stimato al costo è un fallback operativo conservativo. Significa: _"Sappiamo quanto hai pagato, ma al momento non sappiamo quanto pagherebbe il mercato."_

Il banner di qualità dei dati `CURRENT_PRICE_ASSUMED_AT_COST` — *"Nessun prezzo di mercato disponibile tra {date_from} e {date_to} — valore aperto stimato al costo, P&L di mercato escluso"* — indica esattamente quei giorni: dalla prima transazione al giorno precedente il primo prezzo dell'asset, oppure alla data finale quando l'asset non ne ha alcuno. Viene mostrato ogni volta che tali giorni esistono e viene richiesto il riepilogo del lotto o la cronologia di valore, rendimento, prezzo o prestazioni.


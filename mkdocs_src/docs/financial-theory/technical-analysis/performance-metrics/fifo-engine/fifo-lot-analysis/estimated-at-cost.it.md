# 🛟 Stimato al costo {: #estimated-at-cost }

Ogni giorno, un lotto viene valutato al prezzo di riferimento dell'asset fornito dal [resolver unificato](../../portfolio-engine/price-resolution.md): una quotazione di mercato, oppure il prezzo medio delle operazioni di acquisto e vendita di una giornata, mantenuto.

Una rettifica non è mai un prezzo, con o senza un costo di carico. Il costo di un trasferimento in entrata vale come prezzo solo sotto forma di [stima](../../portfolio-engine/price-resolution.md#transfer-cost-estimate), quando l'asset non ha quotazioni né altre operazioni a quella data o in precedenza.

Un giorno **senza alcun prezzo** — nessuna quotazione di mercato, nessuna operazione di acquisto o vendita e nessuna stima del genere a quella data o in precedenza — **non** fa fallire l'analisi. LibreFolio valuta al costo la porzione ancora aperta di un lotto LONG in quel giorno, la regola giorno per giorno che la dashboard applica a una posizione senza prezzo:

$$
\text{OpenValue}(t) = \text{OpeningValue}\cdot \frac{\text{OpenQuantity}(t)}{\text{OriginalQuantity}}
$$

$$
\text{MarketPnL}(t) = 0
$$

con $\text{OpeningValue}$ il costo originale del lotto convertito alla sua data di apertura.

```mermaid
flowchart LR
    F["Prima transazione<br>dell'analisi"] --> C["Giorni valutati al costo:<br>MarketPnL = 0"]
    C --> P["Primo prezzo: quotazione, acquisto, vendita<br>o stima del costo di trasferimento"]
    P --> M["Valutato al prezzo,<br>mantenuto"]
```

La scelta viene fatta giorno per giorno, senza look-ahead. Un prezzo, una volta osservato, viene mantenuto, quindi i giorni al costo precedono tutti il primo prezzo dell'asset.

Vanno dalla prima transazione dell'analisi al giorno precedente a quel primo prezzo, oppure alla data finale quando l'asset non ne ha alcuno; non ce ne sono quando l'asset ha già un prezzo il giorno della prima transazione.

---

## 🗂️ I casi

- **Prima del primo prezzo.** Un lotto aperto prima del primo prezzo dell'asset — per esempio tramite una rettifica — viene valutato al costo dalla sua apertura al giorno precedente a quel prezzo, anche quando all'asset viene assegnato un prezzo più tardi. La sua linea di valore resta piatta al costo, senza guadagni o perdite di mercato, per poi seguire il prezzo.
- **Nessun prezzo disponibile.** Un asset senza quotazione, acquisto, vendita o stima del costo di trasferimento fino alla data finale — detenuto solo tramite rettifiche o tramite trasferimenti senza costo di carico — viene valutato al costo ogni giorno. Il riepilogo del lotto riporta `value_source = ESTIMATED_AT_COST`.
- **Un prezzo entro la data finale.** Con un prezzo alla data finale o prima, il riepilogo valuta invece il lotto a quel prezzo: `value_source = MARKET_PRICE`, l'etichetta di qualsiasi prezzo di riferimento, quotazione, operazione o stima del costo di trasferimento.
- **Trasferimenti solo con costo di carico.** Un asset pervenuto solo tramite tali trasferimenti non ha alcun giorno al costo: dal suo primo trasferimento viene valutato a quel costo, convertito al tasso di cambio di ogni giorno, e le serie dei prezzi hanno un punto per esso, contrassegnato come stimato.
- **Un prezzo senza tasso.** Un giorno il cui prezzo di riferimento non ha un tasso di cambio verso la valuta di destinazione non viene valutato al costo: un lotto ancora aperto non ha valore in quel giorno e, alla data finale, il riepilogo del lotto non ha valore né `value_source`.
- **Una rettifica senza costo di carico.** Una rettifica senza costo, come una donazione o uno spin-off, apre un lotto a costo zero, che vale 0 nei giorni valutati al costo finché non arriva un prezzo. Il costo medio della dashboard tratta invece quel costo come sconosciuto e lascia la posizione non valorizzata.

??? info "Da dove viene un lotto a costo zero"

    Una [rettifica](../../../../instruments/transaction-types/adjustment.md) positiva può essere salvata senza costo di carico solo quando è collegata a uno split, e in tal caso non apre alcun lotto. Un lotto a costo zero deriva quindi da una riga salvata da una versione precedente, oppure da una riga il cui evento di split è stato successivamente modificato in una rettifica prezzo.

---

## 👁️ Cosa mostra il lotto in quei giorni

- il lotto mostra comunque un valore residuo
- i proventi già realizzati restano comunque visibili
- i dividendi o gli interessi allocati restano comunque visibili
- **la volatilità non realizzata è temporaneamente sottostimata**
- `market_pnl = 0`, e nessun Rendimento aperto: non esiste un prezzo di mercato con cui confrontare il riferimento
- nessun ROI o TWRR nella cronologia delle performance dei lotti, che legge solo i giorni con un prezzo

!!! info "Interpretazione"

    La valutazione stimata al costo è un fallback operativo conservativo. Significa: _"Sappiamo quanto hai pagato, ma al momento non sappiamo quanto pagherebbe il mercato."_

L'avviso sulla qualità dei dati `CURRENT_PRICE_ASSUMED_AT_COST` — *"Nessun prezzo di mercato disponibile tra {date_from} e {date_to} — valore aperto stimato al costo, P&L di mercato escluso"* — indica esattamente quei giorni. Viene emesso ogni volta che tali giorni esistono e viene richiesto il riepilogo del lotto oppure la cronologia del valore, del rendimento, del prezzo o delle performance.

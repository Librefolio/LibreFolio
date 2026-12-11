# 📐 Aggregazione del Portafoglio {: #5-portfolio-aggregation }

*§5 del modello del [Motore del Portafoglio](index.md).*

$$
\mathrm{MV}(t) = \sum_{(a,b) \in S} \mathrm{MV}(a,b,t)
$$

$$
\mathrm{NAV}(t) = \mathrm{MV}(t) + \mathrm{Cash}(t) + \mathrm{InTransit}(t)
$$

$$
\mathrm{Book}(t) = \mathrm{OCB}(t) + \mathrm{Cash}(t) + \mathrm{InTransitBook}(t)
$$

$$
\mathrm{UGL}(t) = \mathrm{NAV}(t) - \mathrm{Book}(t)
$$

$\mathrm{MV}(t)$ e $\mathrm{OCB}(t)$ considerano le posizioni detenute a $t$ ([§3](position-state.md#3-position-state)): il residuo, pari o inferiore alla soglia, non è in nessuno dei due, quindi né nel NAV né nel valore contabile.

$\mathrm{Cash}(t)$ è la liquidità di ciascun broker, mantenuta nelle valute in cui è stata registrata e valorizzata al tasso di $t$:

$$
\mathrm{Cash}(t) = \sum_{b \in S} \sum_{c} N_{b,c}(t) \cdot \mathrm{fx}(c, C^*, t)
$$

dove $N_{b,c}(t)$ è il saldo di cassa del broker $b$ nella valuta $c$ dopo i suoi movimenti datati alla data $t$ o prima, scalato per la [quota di proprietà](../../../../user/brokers/sharing.md) del broker. $\mathrm{fx}(c, C^*, t)$ è il tasso più recente alla data $t$ o prima ($1$ per $c = C^*$).

Lo stesso termine è nel NAV e nel valore contabile, quindi l'effetto del tasso di cambio sulla liquidità si annulla nell'UGL: viene registrato come risultato di cambio ([§6](cash-pools.md#6-three-pool-cash-model-per-broker-k_b-r_b-w)) e appartiene al P&L totale.

## 🔀 Due Valori di P&L Latente {: #two-unrealized-figures }

$\mathrm{InTransit}(t)$ e $\mathrm{InTransitBook}(t)$ contengono la stessa liquidità in transito e, rispettivamente, i titoli in viaggio tra due broker di $S$ al valore di mercato, $\mathrm{MV}^{\mathrm{tr}}(t)$, nel primo e al costo storico, $\mathrm{CB}^{\mathrm{tr}}(t)$, nel secondo. La liquidità si annulla, quindi con $\mathrm{OCB}(t)$ il costo di carico delle posizioni detenute ([§3](position-state.md#3-position-state)):

$$
\mathrm{UGL}(t) = \bigl[\mathrm{MV}(t) - \mathrm{OCB}(t)\bigr] + \bigl[\mathrm{MV}^{\mathrm{tr}}(t) - \mathrm{CB}^{\mathrm{tr}}(t)\bigr]
$$

Il motore riporta due valori di P&L latente:

| Valore | Definizione | Dove compare |
|--------|-----------|----------------|
| P&L latente di portafoglio | $\mathrm{UGL}(t) = \mathrm{NAV}(t) - \mathrm{Book}(t)$, titoli in transito inclusi | `unrealized_gain_loss` del riepilogo e dei punti di storico del report di portafoglio (`POST /portfolio/report`) e dei riepiloghi di portafoglio e broker dell'AI Export; [Valore contabile — P&L latente](book-value.md) |
| P&L latente di periodo | $\mathrm{MV}(t) - \mathrm{OCB}(t)$ a ogni confine di periodo, solo posizioni detenute | `period_unrealized_gain_loss_start`, `_end`, `_delta` e la loro suddivisione per valuta; la **Variazione non realizzata** della Dashboard; il $\Delta\mathrm{UGL}$ del [P&L periodo](period-pnl/index.md) e le righe per posizione del [§7](period-contribution.md#7-period-contribution) |

Differiscono solo per i titoli in transito: in un giorno in cui nessuno è in viaggio, sono uguali. Un titolo in transito a un confine di periodo è nel NAV, quindi nel P&L periodo, ma nello stato di nessuna posizione: la sua parte del risultato è nel residuo del [§7](period-contribution.md#7-period-contribution), non nel $\Delta\mathrm{UGL}$.

## 🏦 L'Intero Broker {: #whole-broker }

Ogni importo del broker $b$ — le sue quantità, la liquidità e i flussi — conta alla [quota di proprietà](../../../../user/brokers/sharing.md) $s_b$ del broker: la quota di un proprietario, $1$ per un editor o un visualizzatore.

La vista **intero broker**, pensata per la pagina del broker, imposta $s_b = 1$ per ogni broker, come la vede un editor, qualunque sia la quota dell'utente. La Dashboard mantiene la quota del proprietario.

!!! example "Un broker posseduto al 30 %"

    Un broker del valore di 10 000 € posseduto al 30 % vale 3 000 € nella Dashboard e 10 000 € intero. Posseduto allo 0 %, vale 0 € e 10 000 €.

Per un singolo broker i rapporti sono gli stessi in entrambe le viste: ogni flusso e ogni valore è moltiplicato per la stessa costante $s_b$, che si annulla in TWRR, MWRR, ROI semplice, nei pesi e nelle percentuali di periodo. Cambiano solo gli importi.


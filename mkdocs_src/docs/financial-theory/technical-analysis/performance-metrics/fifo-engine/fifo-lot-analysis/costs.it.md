# 💸 Costi e Metriche Nette {: #costs-and-net-metrics }

Le `FEE` e `TAX` collegate all'asset sono allocate ai lotti con una **scala deterministica di abbinamento delle operazioni**, poi sottratte per produrre cifre **nette** accanto a quelle lorde.

## 🧭 Allocazione deterministica dei costi

```mermaid
flowchart TD
    C["Una FEE o TAX dell'asset"] --> L{"Collegata a una riga?"}
    L -->|"a un BUY o SELL"| T["I lotti che l'operazione<br>ha aperto o chiuso"]
    L -->|"a un dividendo o interesse"| I["I lotti che hanno guadagnato<br>il reddito, pro-rata"]
    L -->|"no"| P["Pool di costi del giorno:<br>scala di abbinamento sotto"]
```

Un **onere collegato** — una commissione o un'imposta che hai collegato all'acquisto o alla vendita per cui è stata pagata — va direttamente ai
lotti che quell'operazione ha aperto o chiuso, qualunque sia la sua data. Una commissione sull'acquisto del mattino resta sul lotto del mattino;
un'imposta sulle plusvalenze registrata tre giorni dopo una vendita ricade sui lotti che quella vendita ha chiuso.

Il collegamento rende certo l'obiettivo: l'onere non viene mai condiviso con le altre operazioni del suo giorno. Un onere collegato
la cui operazione è fuori dall'analisi (dopo la sua data finale) resta non allocato, come costo orfano con il proprio avviso, finché
l'operazione non vi entra.

Una commissione o un'imposta collegata a un **dividendo o a un interesse** — una commissione di incasso, una ritenuta fiscale — segue quel reddito.
Viene suddivisa tra i lotti che l'hanno guadagnato, i lotti aperti il giorno precedente il reddito, in proporzione alle loro
quantità, esattamente come il [reddito stesso](income-allocation.md#income-allocation-across-lots).

- Quando nessun lotto ha guadagnato il reddito, l'onere collegato resta un costo orfano con esso, con il proprio avviso.
- Quando il reddito è successivo alla fine dell'analisi, l'onere attende, come per un'operazione.

!!! example "Un dividendo e la sua commissione di incasso"

    Un dividendo di 50 € con il lotto A che detiene 10 unità e il lotto B 30 il giorno prima assegna ad A 12.50 € e a B 37.50 €. Una commissione
    di incasso di 1 € a esso collegata assegna ad A 0.25 € e a B 0.75 €, anche quando un acquisto nello stesso giorno ha aperto un terzo lotto.

Un onere collegato non entra mai nel costo di carico dell'acquisto per cui è stato pagato. Il costo del lotto, il prezzo medio e il P&L lordo restano quelli di ciò che è stato acquistato; l'onere è elencato tra le commissioni o le imposte del lotto ($\text{Fees}_i$, $\text{Taxes}_i$ in
[Lordo vs netto](#gross-vs-net)), quindi cambiano solo le cifre nette.

Una commissione di 9 € su un acquisto di 10 unità per 500 € dà un lotto che è costato 500 € (50 € per unità) e sostiene 9 € di
commissioni.

Gli altri oneri formano un pool di costi (stesso broker, stesso giorno, stesso tipo, stessa valuta), abbinato al primo obiettivo non vuoto in questo ordine:

| Costo | Ordine di abbinamento |
|------|----------------|
| `FEE` | operazioni dello stesso giorno → operazioni del giorno precedente → posizioni aperte → orfano dell'asset |
| `TAX` | reddito dello stesso giorno → operazioni dello stesso giorno → reddito del giorno precedente → operazioni del giorno precedente → posizioni aperte → orfano dell'asset |

All'interno di un'operazione abbinata il costo **passa esattamente ai lotti che quell'operazione ha toccato** — il costo di un BUY ricade sul lotto che ha aperto, il costo di una SELL ricade sui lotti che ha consumato nel metodo visualizzato — così l'attribuzione dei costi non contraddice mai l'abbinamento stesso. Gli importi vengono convertiti nella valuta di destinazione e memorizzati come grandezze positive.

!!! tip "Conservazione"

    Per pool, $\sum_i \text{Cost}_i + \text{Orphan} = \text{Convert}(\text{pool}, ccy, D)$. Un costo che non trova
    alcun lotto ammissibile (ad es. una commissione registrata dopo che la posizione è completamente chiusa) diventa **costo orfano a livello di asset**
    anziché essere scartato o forzato su un lotto non correlato.

## ⚖️ Lordo vs netto {: #gross-vs-net }

Con i costi attribuiti per lotto, LibreFolio riporta sia la performance lorda sia quella netta:

$$
\text{NetTotalPnL}_i = \text{TotalPnL}_i - \text{Fees}_i - \text{Taxes}_i
$$

$$
\text{NetTotalReturn}_i = \frac{\text{NetTotalPnL}_i}{\text{OpeningValue}_i}
$$

dove $\text{TotalPnL}_i$ **include** già il reddito (P&L di mercato + P&L realizzato + reddito dell'asset). La serie della cronologia del valore per lotto riporta invece un P&L netto *solo capitale*, $\text{pnl}_i - \text{Fees}_i - \text{Taxes}_i$, che **esclude** il reddito — ciascuna linea netta rispecchia la propria controparte lorda meno i costi.

Il rendimento annualizzato del lotto utilizza il rendimento **netto**, non quello lordo:

$$
\mathrm{AnnualizedReturn}_i =
\left(1+\mathrm{NetTotalReturn}_i\right)^{365/d_i}-1
$$

con $d_i$ dalla data di apertura alla data di chiusura per i lotti chiusi, o alla data finale dell'analisi per i lotti aperti. Le finestre inferiori a 30 giorni non restituiscono alcun valore annualizzato; vedi [Rendimento Annualizzato Netto](../../portfolio-engine/net-annualized-return.md).

!!! example "Numeri canonici"

    BUY 10×100, SELL 4×120, prezzo corrente 110, dividendo 50, commissioni 8, imposte 5:
    P&L Totale Lordo $= 60 + 80 + 50 = 190$; P&L Totale Netto $= 190 - 13 = 177$; su un valore di apertura di 1000 ciò corrisponde a un
    rendimento totale **19%** lordo vs **17.7%** netto.

I costi con `asset_id = null` **non** fanno parte di questa vista a livello di lotto — sono a livello di portafoglio e gestiti dal [Motore di Portafoglio](../../portfolio-engine/roi.md). Vedi [Commissioni e Imposte](../../../../instruments/transaction-types/fee.md) per la teoria a livello di strumento.


# 📐 Valorizzazione e stato della posizione

## 📐 Prezzo di Valorizzazione {: #2-valuation-price }

*§2 del modello del [Motore del Portafoglio](index.md).*

$$
\operatorname{mark}(a,t)=
\begin{cases}
\text{MARKET}(a,t) & \text{quotazione dell'asset nel sistema dello stesso giorno}\\
\operatorname{avg}(\text{TRADE}(a,t)) & \text{osservazioni di acquisto/vendita dello stesso giorno, o stime del costo di trasferimento}\\
\text{ultima osservazione precedente a }t & \text{mantenuta (LOCF)}\\
\varnothing & \text{nessuna osservazione alla data }t\text{ o prima}
\end{cases}
$$

- Il resolver unificato è l'unico motore di valorizzazione: `MARKET → TRADE_AVG → CARRIED → MISSING`.
- Le quotazioni di mercato e le operazioni di acquisto/vendita sono osservazioni. Una rettifica non lo è mai, in entrata o in uscita, con o senza un costo di carico: il suo costo di carico è un costo, non il valore che l'asset aveva quel giorno.
- Il costo di un trasferimento in entrata (il suo costo di carico per unità, nella valuta del costo di carico) è un'osservazione di tipo operazione, stimata. Conta solo finché l'asset non ha, alla data di quel giorno o prima, alcuna quotazione di mercato e nessun'altra operazione: nessun acquisto o vendita, nessuna rettifica, nessun trasferimento in uscita. Altri trasferimenti in entrata non lo interrompono.
- Quella stima viene mantenuta finché una quotazione o un'operazione reale non la sostituisce, e non ne sovrascrive mai una: un titolo quotato spostato tra broker mantiene la propria quotazione mantenuta ([Costo di trasferimento come stima](price-resolution.md#transfer-cost-estimate)).
- `CARRIED` è l'ultima osservazione mantenuta. Porta con sé i metadati di obsolescenza `days_back`.
- `estimated=True` significa origine da operazione. Una quotazione MARKET mantenuta e obsoleta è obsoleta, non stimata.
- I mark restano nella valuta nativa; ogni consumatore li converte in $C^*$ alla data di valorizzazione $t$.
- L'FX del costo di carico resta ancorato alla data della transazione.
- La liquidità resta nella valuta in cui è stata registrata, broker per broker, ed è valorizzata al tasso di $t$ ([§5](portfolio-aggregation.md#5-portfolio-aggregation)); ogni movimento di liquidità viene comunque registrato, e ogni flusso di liquidità esterno entra nel capitale, al tasso della propria data.
- Il PMC non viene **mai** usato come prezzo di valorizzazione. Una posizione il cui asset non ha alcun mark ($\varnothing$) viene invece conteggiata al suo costo di carico, come stima dichiarata, non come prezzo ([§3](#3-position-state)).

Vedi [Risoluzione dei prezzi](price-resolution.md) per il contratto del resolver e la semantica della qualità dei dati.

---

## 📐 Stato della Posizione {: #3-position-state }

*§3 del modello del [Motore del Portafoglio](index.md).*

Una posizione $(a, b)$ è **detenuta** a $t$ quando la sua quantità supera la soglia del residuo $\varepsilon = 10^{-5}$ unità: $q(a,b,t) > \varepsilon$. Per ogni posizione detenuta:

$$
\mathrm{MV}(a,b,t) =
\begin{cases}
\dfrac{q(a,b,t)}{qbq(a)}\cdot \operatorname{mark}(a,t)\cdot \mathrm{fx}\bigl(\mathrm{ccy}_{mark}, C^*, t\bigr) & \operatorname{mark}(a,t) \neq \varnothing\\
\mathrm{CB}(a,b,t) & \operatorname{mark}(a,t) = \varnothing \text{ e il costo di carico di } (a,b) \text{ è completo}
\end{cases}
$$

$$
\mathrm{CB}(a,b,t) = q(a,b,t) \cdot w(a,b,t)
$$

$$
\mathrm{UGL}(a,b,t) = \mathrm{MV}(a,b,t) - \mathrm{CB}(a,b,t)
$$

Dove $w(a,b,t)$ è il [Prezzo medio di carico (PMC)](../weighted-average-cost.md) per la posizione $(a,b)$ alla data $t$, mantenuto in $C^*$ ai tassi storici ([§4](#4-wac-iterative-update)): il costo di carico non applica alcun tasso di cambio a $t$, quindi per un asset estero l'effetto del tasso di cambio fa parte di $\mathrm{UGL}$.

Il secondo caso copre un asset senza ancora alcuna osservazione: nessuna quotazione, nessun acquisto o vendita e nessuna stima del costo di trasferimento alla data $t$ o prima. Una posizione ricevuta tramite rettifiche, o tramite trasferimenti senza un costo di carico, è il caso più comune.

- **Valorizzata al costo.** L'origine di valorizzazione è `ESTIMATED_AT_COST`: una stima dichiarata, non un prezzo. Non riporta alcun prezzo unitario e non si muove con i tassi di cambio, quindi il suo $\mathrm{UGL}$ è zero, senza né un effetto prezzo né un effetto tasso di cambio.
- **Giorno per giorno, senza look-ahead.** Dalla prima osservazione in poi, prevale il mark, anche se vecchio e mantenuto.
- **Costo incompleto.** Una posizione il cui costo è incompleto ([§4](#4-wac-iterative-update)) non ha valore di mercato in un giorno del genere (`MISSING`) ed è esclusa da $\mathrm{MV}(t)$.

Le origini di valorizzazione si classificano quindi `MARKET_PRICE` > `LAST_TRADE_PRICE` > `ESTIMATED_AT_COST` > `MISSING` ([Risoluzione dei prezzi](price-resolution.md)).

Una quantità pari o inferiore a $\varepsilon$ unità è un **residuo** (dust), ciò che una vendita di quasi tutte le unità può lasciare dietro di sé. Non è detenuta: nessuno stato della posizione, quindi nessun valore di mercato, nessun costo di carico, nessuna quota di allocazione e nessuno snapshot. Un residuo senza mark non rende il giorno incompleto.

La stessa soglia decide quali posizioni sono incluse nelle righe Performance ([§7](period-contribution.md#7-period-contribution)), così il portafoglio e le sue righe contano le stesse posizioni. Dove finisce il costo del residuo è nel [§7](period-contribution.md#7-period-contribution).

---

## 📐 Aggiornamento Iterativo del PMC {: #4-wac-iterative-update }

*§4 del modello del [Motore del Portafoglio](index.md).*

Mantenuto per posizione $(a,b)$ con stato del pool $(\hat{q}, \hat{c})$, il costo $\hat{c}$ mantenuto in $C^*$:

**Acquisizione** (quantità $> 0$, importo $P$ pagato nella valuta $c$ alla data $d$):

$$
\hat{q}_{\text{new}} = \hat{q} + q_{\text{tx}}, \quad
\hat{c}_{\text{new}} = \hat{c} + P \cdot \mathrm{fx}(c, C^*, d), \quad
w = \frac{\hat{c}_{\text{new}}}{\hat{q}_{\text{new}}}
$$

$P$ è la liquidità pagata per un acquisto, oppure l'override del costo di carico per unità moltiplicato per $q_{\text{tx}}$ per un trasferimento o una rettifica; $\mathrm{fx}(C^*, C^*, d) = 1$.

Quando non esiste alcun tasso alla data $d$ o prima, oppure l'acquisizione non ha un costo di carico, la quantità entra e il costo no. Il costo della posizione viene contrassegnato come incompleto invece di essere conteggiato come zero.

**Riduzione** (quantità $< 0$):

$$
w_{\text{pre}} = \frac{\hat{c}}{\hat{q}}, \quad
\hat{q}_{\text{new}} = \hat{q} - |q_{\text{tx}}|, \quad
\hat{c}_{\text{new}} = \hat{q}_{\text{new}} \cdot w_{\text{pre}}
$$

**Split** (collegato a un evento di split): $\hat{q}$ cambia, $\hat{c}$ no.

!!! info "Ordinamento"

    All'interno della stessa data: le aggiunte vengono elaborate prima delle riduzioni. Questo garantisce che la vendita legga il PMC corretto, inclusi gli acquisti dello stesso giorno.
    Il reddito in liquidità della data (dividendi, interessi) viene prima di entrambi, così un reddito reinvestito lo stesso giorno — un
    reinvestimento automatico del broker — raggiunge il pool dei rendimenti $R$ prima dell'acquisto che lo spende.


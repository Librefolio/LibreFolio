# 🎯 Contributo per asset {: #per-asset-contribution }

<span id="contributo-per-asset"></span>

Per ciascuna posizione $(a,b)$:

$$
\mathrm{PnL}(a,b) = \Delta\mathrm{UGL}(a,b) + \mathrm{Realized}(a,b) + \mathrm{Income}(a,b) - \mathrm{FeesTaxes}(a,b)
$$

L'insieme delle posizioni include **tutta l'attività** del periodo:

$$
\mathcal{P} = \text{posizioni con attività BUY/SELL/ADJUSTMENT/TRANSFER/REWARD o quantità di confine}
$$

I valori iniziale e finale di una posizione sono la valutazione che il portafoglio stesso ne dà alla fine di $t_0$ e di $t_1$, i due stati di $\Delta\mathrm{UGL}$ ([Portfolio Engine — §3](../position-state.md#3-position-state)):

- la sua quotazione ([§2](../position-state.md#2-valuation-price)): una quotazione di mercato, oppure un prezzo di acquisto/vendita — o, per un asset che non ha ancora nient'altro, il costo di un trasferimento in entrata come stima —, con un prezzo di negoziazione rideterminato attraverso ogni successivo split;
- il suo costo di carico, per una posizione il cui asset non ha alcuna quotazione (`ESTIMATED_AT_COST`);
- convertito al tasso di cambio del giorno di confine stesso.

Le righe quindi sommano al portafoglio: quando ogni riga è nota, $\sum_{(a,b)} \Delta\mathrm{UGL}(a,b) = \Delta\mathrm{UGL}$, e le righe più gli altri effetti del periodo — redditi e costi non allocati, effetto cambio sulla liquidità, trasferimenti a valore di mercato, il residuo — chiudono $\mathrm{PnL}_{\text{period}}$. La componente Altro non contiene alcuna differenza di valutazione. Una posizione rimasta con $10^{-5}$ unità o meno — dust — non è detenuta né da una riga né dal portafoglio, quindi non cambia nulla nell'identità ([§3](../position-state.md#3-position-state)); il suo costo è nel residuo (sopra).

- **Trasferimento interno.** Un titolo spostato tra due dei tuoi broker all'interno del periodo divide il suo risultato: la riga del broker mittente risponde delle unità fino al loro arrivo, quella del broker ricevente dal loro arrivo, e il totale resta invariato. Un trasferimento già in transito a $t_0$, o ancora in transito a $t_1$, mantiene i valori di confine ordinari ([§7](../period-contribution.md#7-period-contribution)).
- **Valori sconosciuti.** Una posizione detenuta a un confine la cui plusvalenza/minusvalenza non realizzata è sconosciuta in quel punto — un tasso di cambio mancante, un costo incompleto — ha un $\Delta\mathrm{UGL}(a,b)$ sconosciuto, mai il lato noto meno zero.

Il rendimento annualizzato di periodo fissa l'inizio della sua finestra alla più recente tra la data di inizio richiesta e la data del lotto aperto più vecchio. Usa $|\mathrm{StartValue}|$ come base di annualizzazione, ricorrendo al costo di carico finale per le posizioni aperte a metà periodo. Vedi [Rendimento netto annualizzato](../net-annualized-return.md).

Una posizione chiusa nel periodo — nulla rimasto a $t_1$ — si annualizza diversamente: rapportando il costo storico delle unità che l'hanno lasciata nel periodo — vendute, o spostate verso un altro broker dell'ambito — al tempo in cui è stata detenuta al suo interno, dalla più recente tra $t_0$ e la sua prima apertura fino al giorno in cui le sue ultime unità sono uscite. La sua percentuale di periodo mantiene $|\mathrm{StartValue}|$ come base. Vedi [Rendimento netto annualizzato — Posizioni chiuse nel periodo](../net-annualized-return.md#closed-in-period).

🔗 Vedi **[Portfolio Engine — §7 Contributo di periodo](../period-contribution.md#7-period-contribution)** per i dettagli.


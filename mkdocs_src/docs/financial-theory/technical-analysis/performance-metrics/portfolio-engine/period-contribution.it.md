# 📐 Contributo di periodo e plusvalenza/minusvalenza realizzata

## 📐 Contributo di periodo {: #7-period-contribution }

*§7 del modello [Portfolio Engine](index.md).*

Per il periodo $[t_0, t_1]$, per ciascuna posizione $(a,b)$:

$$
\Delta\mathrm{UGL}(a,b) = \mathrm{UGL}(a,b,t_1) - \mathrm{UGL}(a,b,t_0) + T(a,b)
$$

$$
\mathrm{PnL}(a,b) = \Delta\mathrm{UGL}(a,b) + \mathrm{Realized}(a,b) + \mathrm{Income}(a,b) - \mathrm{FeesTaxes}(a,b)
$$

Insieme delle posizioni che contribuiscono:

$$
\mathcal{P} = \text{posizioni con movimenti BUY/SELL/ADJUSTMENT/TRANSFER/REWARD o quantità di confine}
$$

$\mathrm{UGL}(a,b,t)$ è lo stato della posizione della [§3](position-state.md#3-position-state) alla fine del giorno $t$, quello che il portafoglio aggrega ([§5](portfolio-aggregation.md#5-portfolio-aggregation)). Utilizza il prezzo di riferimento della [§2](position-state.md#2-valuation-price) (un prezzo derivato da una negoziazione, rideterminato in seguito a ogni successivo split), il costo di carico quando l'asset non ha alcun prezzo di riferimento e il tasso di cambio di $t$ stesso.

- Una posizione non detenuta al giorno $t$ conta 0.
- Una posizione detenuta al giorno $t$ per cui $\mathrm{UGL}(a,b,t)$ è sconosciuto — nessun tasso, un costo incompleto — rende $\Delta\mathrm{UGL}(a,b)$ sconosciuto, e non il lato noto meno zero.

Quando ogni riga è nota, la somma delle righe è pari alla variazione delle posizioni detenute: la variazione non realizzata di periodo della [§5](portfolio-aggregation.md#two-unrealized-figures), esclusi i titoli in transito:

$$
\sum_{(a,b) \in \mathcal{P}} \Delta\mathrm{UGL}(a,b) = \Delta\mathrm{UGL} = \bigl[\mathrm{MV}(t_1) - \mathrm{OCB}(t_1)\bigr] - \bigl[\mathrm{MV}(t_0) - \mathrm{OCB}(t_0)\bigr]
$$

L'identità vale anche in presenza di dust. Una riga e lo stato del portafoglio della [§3](position-state.md#3-position-state) usano la stessa soglia, quindi una posizione rimasta con $10^{-5}$ unità o meno non è detenuta su nessuno dei due lati: nessun valore, nessun P&L latente, non compare in nessuna riga né in $\Delta\mathrm{UGL}$.

Il suo costo esce dal costo di carico aperto senza che sia avvenuta una vendita, quindi finisce nel residuo del periodo (sotto).

**Trasferimenti interni.** $T(a,b)$ suddivide il risultato di un titolo spostato tra due broker di $S$: ciascun broker risponde per il proprio tratto.

Conta ciascun TRANSFER collegato di $a$ dal broker $s$ al broker $d$ che parte dopo $t_0$ e arriva entro $t_1$. $V$ è il valore delle unità spostate il giorno di arrivo ([§3](position-state.md#3-position-state)), $C$ il costo storico a cui il pool del mittente ha rinunciato per esse ([§4](position-state.md#4-wac-iterative-update)):

$$
T(a,s) \mathrel{+}= V - C, \qquad T(a,d) \mathrel{-}= V - C
$$

Il mittente risponde per le unità fino al loro arrivo, transito incluso; il destinatario dal loro arrivo; i termini si annullano, quindi il totale resta invariato. Un trasferimento già in transito a $t_0$, ancora in transito a $t_1$, oppure con $V$ o $C$ sconosciuti non aggiunge nulla: i valori di confine restano invariati.

??? example "Esempio: 10 unità spostate dal broker A al broker B"

    A detiene 10 unità acquistate a 80 ($C = 800$). Il prezzo è 100 a $t_0$, 120 il giorno in cui vengono spostate a B ($V = 1\,200$), 150 a $t_1$:

    $$
    \Delta\mathrm{UGL}(a,A) = 0 - (1\,000 - 800) + (1\,200 - 800) = +200
    $$

    $$
    \Delta\mathrm{UGL}(a,B) = (1\,500 - 800) - 0 - (1\,200 - 800) = +300
    $$

    A risponde per 100 → 120, B per 120 → 150: +500 in totale, il $\Delta\mathrm{UGL}$ del portafoglio ($700 - 200$). Senza $T$, A mostrerebbe −200 e B +700.

Il P&L periodo a livello di portafoglio espone anche un residuo:

$$
\mathrm{Other} =
\mathrm{PnL}_{period} - \Delta\mathrm{UGL} - \mathrm{Realized} - \mathrm{Income} + \mathrm{FeesTaxes}
$$

L'UGL non può contenere il risultato di cambio sulla liquidità ([§5](portfolio-aggregation.md#5-portfolio-aggregation)), né il guadagno dei titoli che hanno attraversato il confine della vista a valore di mercato. Other si scompone quindi nel risultato di cambio sulla liquidità di ciascun broker, nei trasferimenti a valore di mercato di ciascun broker e in ciò che resta:

$$
\mathrm{Other} = \sum_{b \in S} \mathrm{FXonCash}_b + \sum_{b \in S} \mathrm{TMV}_b + \mathrm{Residual}
$$

Entrambi sono mostrati per broker tra gli [altri effetti di periodo](period-pnl/other-effects.md), con le commissioni e i redditi che non hanno `asset_id`; la riga di un broker compare quando il suo risultato non è zero.

Quando ogni riga è nota, le righe e gli altri effetti di periodo chiudono insieme $\mathrm{PnL}_{period}$.

Le righe sono valorizzate allo stesso modo del portafoglio, quindi il residuo non contiene alcuna differenza di valorizzazione tra esse. Contiene solo ciò che nessuna posizione contiene: ciò che viaggia tra due broker, il costo di un cambio valuta, una cessione esclusa da Realized, il costo del dust.

??? example "Esempio: una vendita che lascia 0,00001 unità"

    10 unità vengono acquistate a 100.000 prima del periodo, e il prezzo è 100.000 a $t_0$: il NAV è 1.000.000 e il P&L latente è 0.

    All'interno del periodo, 9,99999 unità vengono vendute a 120.000 per 1.199.998,80: Realized è $9{,}99999 \times 20\,000 = 199\,999{,}80$. Le 0,00001 unità rimaste valgono 1,20 a $t_1$, a un costo di 1,00.

    Sono dust: non compaiono in nessuna riga e non sono nel NAV, quindi il $\Delta\mathrm{UGL}$ della riga e quello del portafoglio sono entrambi 0, e il NAV a $t_1$ è la liquidità incassata dalla vendita. $\mathrm{PnL}_{period} = 1\,199\,998{,}80 - 1\,000\,000 = 199\,998{,}80$, e

    $$
    \mathrm{Other} = 199\,998{,}80 - 0 - 199\,999{,}80 = -1{,}00
    $$

    il costo del dust. Se valorizzato nel NAV, il dust avrebbe aggiunto $1{,}20 - 1{,}00 = 0{,}20$ al $\Delta\mathrm{UGL}$ del portafoglio che nessuna riga aveva.

---

## 📐 Plusvalenza/minusvalenza realizzata {: #8-realized-gain-loss }

*§8 del modello [Portfolio Engine](index.md).*

In caso di cessione di $|q_s|$ unità dalla posizione $(a,b)$ alla data $t$ — un SELL, oppure un ADJUSTMENT in uscita non collegato a uno split:

$$
C = |q_s| \cdot w_{\text{pre}}(a,b)
$$

$$
\mathrm{Realized} = P \cdot \mathrm{fx}(c_P, C^*, t) - C
$$

- $P$ è il corrispettivo dell'uscita delle unità, nella sua valuta $c_P$: il ricavato di un SELL, nella valuta della liquidità incassata. Un ADJUSTMENT in uscita non ha valore qualunque sia il costo di carico registrato nella riga, quindi $P = 0$ e realizza $-C$ ([Rettifiche in uscita](../../../instruments/transaction-types/adjustment.md#outgoing-adjustments)).
- $w_{\text{pre}}$ è il PMC in $C^*$ **prima** della riduzione del pool, lo stesso valore utilizzato dalla [regola SELL dei pool di liquidità](cash-pools.md#6-three-pool-cash-model-per-broker-k_b-r_b-w). Le unità escono al loro costo storico, senza conversione a $t$, mentre $P$ viene convertito a $t$.
- Una cessione il cui $P$ non può essere convertito, o effettuata da una posizione il cui costo è incompleto, è esclusa da Realized.

Un ADJUSTMENT in uscita non muove liquidità, quindi nessun pool della [§6](cash-pools.md#6-three-pool-cash-model-per-broker-k_b-r_b-w) cambia, e neppure il capitale: la base del capitale non si muove ([Capitale versato — Rettifiche in uscita](deposited-capital/outgoing-adjustments.md#outgoing-adjustments)).

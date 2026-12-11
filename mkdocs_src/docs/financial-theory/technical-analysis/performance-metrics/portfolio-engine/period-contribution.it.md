# 📐 Contributo di periodo e P&L realizzato

## 📐 7. Contributo di Periodo {: #7-period-contribution }

Per il periodo $[t_0, t_1]$, per posizione $(a,b)$:

$$
\Delta\mathrm{UGL}(a,b) = \mathrm{UGL}(a,b,t_1) - \mathrm{UGL}(a,b,t_0) + T(a,b)
$$

$$
\mathrm{PnL}(a,b) = \Delta\mathrm{UGL}(a,b) + \mathrm{Realized}(a,b) + \mathrm{Income}(a,b) - \mathrm{FeesTaxes}(a,b)
$$

Insieme delle posizioni del contributo:

$$
\mathcal{P} = \text{posizioni con attività di acquisto/vendita/rettifica/trasferimento/premio o quantità di confine}
$$

$\mathrm{UGL}(a,b,t)$ è lo stato della posizione del [§3](position-state.md#3-position-state) alla fine del giorno $t$, quello che il portafoglio aggrega ([§5](portfolio-aggregation.md#5-portfolio-aggregation)): il mark del [§2](position-state.md#2-valuation-price) — un mark derivato da un'operazione, riespresso attraverso qualsiasi split successivo —, il costo di carico quando l'asset non ha alcun mark, il tasso di cambio di $t$ stesso. Una posizione non detenuta a $t$ conta 0. Una posizione detenuta a $t$ il cui $\mathrm{UGL}(a,b,t)$ è sconosciuto — nessun tasso, un costo incompleto — rende sconosciuto $\Delta\mathrm{UGL}(a,b)$, mai il lato noto meno zero. Quando ogni riga è nota, le righe sommano alla variazione del portafoglio, quella delle posizioni detenute — il P&L latente di periodo del [§5](portfolio-aggregation.md#two-unrealized-figures), esclusi i titoli in transito:

$$
\sum_{(a,b) \in \mathcal{P}} \Delta\mathrm{UGL}(a,b) = \Delta\mathrm{UGL} = \bigl[\mathrm{MV}(t_1) - \mathrm{OCB}(t_1)\bigr] - \bigl[\mathrm{MV}(t_0) - \mathrm{OCB}(t_0)\bigr]
$$

L'identità vale anche con il residuo: una riga e lo stato del portafoglio del [§3](position-state.md#3-position-state) usano la stessa soglia, quindi una posizione rimasta con $10^{-5}$ unità o meno non è detenuta su nessuno dei due lati — nessun valore, nessun P&L latente, in nessuna riga e non nel $\Delta\mathrm{UGL}$. Il suo costo esce dal costo di carico aperto senza essere venduto, quindi non è né nel $\Delta\mathrm{UGL}$ né nel P&L realizzato: finisce nel residuo del periodo (sotto).

**Trasferimenti interni.** $T(a,b)$ ripartisce il risultato di un titolo spostato tra due broker di $S$: ogni broker risponde del proprio tratto. Per ogni trasferimento collegato di $a$ dal broker $s$ al broker $d$ che parte dopo $t_0$ e arriva alla data $t_1$ o prima, con $V$ il valore delle unità spostate il giorno dell'arrivo ([§3](position-state.md#3-position-state)) e $C$ il costo storico a cui il pool del mittente ha rinunciato per esse ([§4](position-state.md#4-wac-iterative-update)):

$$
T(a,s) \mathrel{+}= V - C, \qquad T(a,d) \mathrel{-}= V - C
$$

Il mittente risponde delle unità fino al loro arrivo, transito incluso, il ricevente dal loro arrivo; i termini si annullano, quindi il totale resta invariato. Un trasferimento già in transito a $t_0$, ancora in transito a $t_1$, o con $V$ o $C$ sconosciuti non aggiunge nulla: i valori di confine restano.

??? example "Esempio: 10 unità spostate dal broker A al broker B"

    A detiene 10 unità acquistate a 80 ($C = 800$). Il prezzo è 100 a $t_0$, 120 il giorno in cui si spostano a B ($V = 1{,}200$), 150 a $t_1$:

    $$
    \Delta\mathrm{UGL}(a,A) = 0 - (1{,}000 - 800) + (1{,}200 - 800) = +200
    $$

    $$
    \Delta\mathrm{UGL}(a,B) = (1{,}500 - 800) - 0 - (1{,}200 - 800) = +300
    $$

    A risponde per 100 → 120, B per 120 → 150: +500 in totale, il $\Delta\mathrm{UGL}$ del portafoglio ($700 - 200$). Senza $T$, A mostrerebbe −200 e B +700.

Il P&L periodo a livello di portafoglio espone anche un residuo:

$$
\mathrm{Other} =
\mathrm{PnL}_{period} - \Delta\mathrm{UGL} - \mathrm{Realized} - \mathrm{Income} + \mathrm{FeesTaxes}
$$

Poiché l'UGL non può contenere il risultato di cambio sulla liquidità ([§5](portfolio-aggregation.md#5-portfolio-aggregation)), Other si scompone nel risultato di cambio di ciascun broker nel periodo e in ciò che rimane:

$$
\mathrm{Other} = \sum_{b \in S} \mathrm{FXonCash}_b + \mathrm{Residual}
$$

Le commissioni/redditi non allocati senza `asset_id` sono raggruppati per broker come altri effetti di periodo, e lo stesso vale per $\mathrm{FXonCash}_b$: una riga per broker che detiene liquidità estera, mostrata quando il suo risultato non è zero. Vedi [P&L periodo — effetto cambio sulla liquidità](period-pnl/other-effects.md#fx-on-cash).

Quando ogni riga è nota, le righe e gli altri effetti di periodo chiudono insieme $\mathrm{PnL}_{period}$. Poiché le righe sono valorizzate come il portafoglio, il residuo non contiene alcuna differenza di valorizzazione tra esse, solo ciò che nessuna posizione detiene: ciò che viaggia tra due broker, il costo di un cambio valuta, una dismissione esclusa dal P&L realizzato, il costo del residuo.

??? example "Esempio: una vendita che lascia 0.00001 unità"

    10 unità vengono acquistate a 100,000 prima del periodo, e il prezzo è 100,000 a $t_0$: il NAV è 1,000,000 e il P&L latente 0. All'interno del periodo, 9.99999 unità vengono vendute a 120,000 per 1,199,998.80: il P&L realizzato è $9.99999 \times 20{,}000 = 199{,}999.80$, e restano 0.00001 unità; anche il prezzo è 120,000 a $t_1$, quindi valgono 1.20 a un costo di 1.00. Sono un residuo: non sono in nessuna riga e non nel NAV, quindi il $\Delta\mathrm{UGL}$ della riga e quello del portafoglio sono entrambi 0, e il NAV a $t_1$ è la liquidità della vendita. $\mathrm{PnL}_{period} = 1{,}199{,}998.80 - 1{,}000{,}000 = 199{,}998.80$, e

    $$
    \mathrm{Other} = 199{,}998.80 - 0 - 199{,}999.80 = -1.00
    $$

    il costo del residuo. Valorizzato nel NAV, il residuo avrebbe messo $1.20 - 1.00 = 0.20$ nel $\Delta\mathrm{UGL}$ del portafoglio che nessuna riga aveva.

---

## 📐 8. P&L Realizzato {: #8-realized-gain-loss }

In una dismissione di $|q_s|$ unità dalla posizione $(a,b)$ alla data $t$ — una vendita, o una rettifica in uscita non collegata a uno split:

$$
C = |q_s| \cdot w_{\text{pre}}(a,b)
$$

$$
\mathrm{Realized} = P \cdot \mathrm{fx}(c_P, C^*, t) - C
$$

$P$ è il corrispettivo delle unità, nella sua valuta $c_P$: il ricavo di una vendita, nella valuta della sua liquidità; $0$ per una rettifica in uscita, che non ha valore qualunque sia il costo di carico che la riga detiene ([Rettifiche in uscita](../../../instruments/transaction-types/adjustment.md#outgoing-adjustments)), quindi realizza $-C$. $w_{\text{pre}}$ è il PMC in $C^*$ **prima** della riduzione del pool (lo stesso valore usato dalla regola di vendita a 3 pool sopra): le unità escono al loro costo storico, senza conversione a $t$, mentre $P$ viene convertito a $t$. Una dismissione il cui $P$ non può essere convertito, o prelevata da una posizione il cui costo è incompleto, è esclusa dal P&L realizzato.

Una rettifica in uscita non muove liquidità, quindi nessun pool del [§6](cash-pools.md#6-three-pool-cash-model-per-broker-k_b-r_b-w) cambia, e nemmeno il capitale: la baseline del capitale non si muove ([Capitale versato — Rettifiche in uscita](deposited-capital/outgoing-adjustments.md#outgoing-adjustments)).


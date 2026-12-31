# 🎯 Contributo per posizione {: #per-asset-contribution }

Ogni riga della vista Periodo è una posizione $(a,b)$, un asset presso un broker, con la propria quota del P&L del periodo. Le regole formali sono in [§7 Contributo del periodo](../period-contribution.md#7-period-contribution).

<div class="screenshot-container" style="max-width: 900px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="positions-performance-table" alt="Vista tabella del periodo">
</div>

$$
\mathrm{PnL}(a,b) = \Delta\mathrm{UGL}(a,b) + \mathrm{Realized}(a,b) + \mathrm{Income}(a,b) - \mathrm{FeesTaxes}(a,b)
$$

Le righe includono **ogni posizione con movimenti** nel periodo — un acquisto, una vendita, una rettifica, un trasferimento o un premio — oppure con una quantità a uno dei due estremi:

$$
\mathcal{P} = \text{posizioni con movimenti di acquisto/vendita/rettifica/trasferimento/premio o quantità a uno dei due estremi}
$$

---

## 📏 Valori iniziali e finali

I valori iniziale e finale di una posizione sono la valutazione che il portafoglio stesso ne dà alla fine di $t_0$ e di $t_1$, i due stati di $\Delta\mathrm{UGL}$ ([§3](../position-state.md#3-position-state)):

- il suo prezzo di valorizzazione ([§2](../position-state.md#2-valuation-price)): una quotazione di mercato, oppure un prezzo di acquisto/vendita — o, per un asset che non ha ancora nient'altro, il costo di un trasferimento in entrata come stima —, con il prezzo di una negoziazione rideterminato in seguito a ogni split successivo;
- il suo costo di carico, per una posizione il cui asset non ha alcun prezzo di valorizzazione (`ESTIMATED_AT_COST`);
- convertiti al tasso di cambio del giorno estremo stesso.

Quando tutte le righe sono note, $\sum_{(a,b)} \Delta\mathrm{UGL}(a,b) = \Delta\mathrm{UGL}$. Le righe, insieme agli altri effetti del periodo — proventi e costi non allocati, effetto cambio sulla liquidità, trasferimenti a valore di mercato, il residuo — chiudono $\mathrm{PnL}_{\text{period}}$, e la voce Altro non contiene alcuna differenza di valorizzazione.

- **Dust.** Una posizione rimasta con $10^{-5}$ unità o meno non è detenuta né da una riga né dal portafoglio, quindi non cambia nulla nell'identità ([§3](../position-state.md#3-position-state)). Il suo costo è compreso nel [residuo](index.md#decomposition).
- **Trasferimento interno.** Un titolo spostato tra due dei tuoi broker all'interno del periodo divide il suo risultato: la riga del broker cedente risponde per le unità fino al loro arrivo, quella del broker ricevente dal loro arrivo. Il totale resta invariato; un trasferimento già in transito a $t_0$, o ancora in transito a $t_1$, mantiene i valori agli estremi non rettificati ([§7](../period-contribution.md#7-period-contribution)).
- **Valori sconosciuti.** Una posizione detenuta a un estremo il cui P&L latente è sconosciuto in quel punto — un tasso di cambio mancante, un costo incompleto — ha un $\Delta\mathrm{UGL}(a,b)$ sconosciuto, mai il lato noto meno zero.

---

## 📈 Rendimento annualizzato del periodo

La percentuale del periodo, le sue parti e il rendimento annualizzato poggiano su una sola base: il valore iniziale della
posizione, come dimensione, più tutto ciò che vi è entrato nel periodo. Una vendita non toglie nulla. Un acquisto di 900 su una
posizione che vale 100 fa una base di 1.000. Che cosa conta come entrata, e a quale valore:
[Rendimento netto annualizzato — Vista del periodo](../net-annualized-return.md#period-view).

Il rendimento annualizzato riporta quella percentuale a un anno sul tempo in cui la posizione è stata detenuta nel periodo:

- **detenuta a $t_1$**: dal momento più tardo tra $t_0$ e il suo lotto aperto più vecchio, fino a $t_1$;
- **chiusa nel periodo**: dal momento più tardo tra $t_0$ e la sua prima apertura, fino al giorno in cui sono uscite le sue
  ultime unità; l'intero periodo quando alcune sono uscite in un modo che il risultato non conta e la posizione
  c'era già a $t_0$
  ([Posizioni chiuse nel periodo](../net-annualized-return.md#closed-in-period)).

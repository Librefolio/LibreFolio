# ⏱️ Effetto timing

## 💡 Che cos'è?

L'**effetto timing** misura quanto la tempistica e l'entità dei tuoi depositi e prelievi (flussi di cassa) hanno inciso sul tuo rendimento personale come investitore rispetto al rendimento della strategia sottostante, neutralizzando l'effetto dei flussi di cassa esterni.

Viene calcolato come la differenza tra il rendimento cumulato ponderato per il denaro e il rendimento cumulato ponderato per il tempo:

$$
\text{Effetto timing} = \text{MWRR}_{\text{cumulato}} - \text{TWRR}_{\text{cumulato}}
$$

È espresso in **punti percentuali (pp)**.

---

## 🧮 Come interpretare l'effetto timing

Confrontando il [MWRR cumulato](mwrr.md#cumulative-mwrr) (che include la tempistica dei flussi di cassa) con il [TWRR cumulato](twrr.md) (che neutralizza la tempistica dei flussi di cassa), l'effetto timing evidenzia la differenza tra il rendimento personale dell'investitore e il rendimento della strategia, attribuibile alla tempistica e all'entità dei flussi di cassa:

- **Effetto timing positivo ($> 0$ pp):** I tuoi flussi di cassa si sono verificati in momenti favorevoli (ad es., acquisto di asset a sconto durante un calo di mercato). Il tuo rendimento personale (MWRR) è superiore al rendimento puro della strategia (TWRR).
- **Effetto timing negativo ($< 0$ pp):** I tuoi flussi di cassa si sono verificati in momenti sfavorevoli (ad es., deposito di ingenti somme sul picco del mercato subito prima di una correzione). Il tuo rendimento personale (MWRR) è inferiore al rendimento puro della strategia (TWRR).
- **Effetto timing quasi nullo ($\approx 0$ pp):** I tuoi flussi di cassa hanno avuto un impatto scarso o nullo sulla performance (ad es., se hai effettuato depositi molto piccoli o se il mercato è rimasto piatto durante le tue transazioni).

Entrambi i lati utilizzano lo stesso flusso NAV del motore di portafoglio e lo stesso modello dei flussi con capitale di riferimento. Le rettifiche di capitale in natura influenzano quindi in modo coerente sia i valori limite del MWRR sia quelli del TWRR.

---

## 🔢 Esempi numerici

### 📈 Esempio 1: Effetto timing positivo (afflussi favorevoli)
* **TWRR cumulato (performance della strategia):** $+20\%$
* **MWRR cumulato (performance dell'investitore):** $+28\%$

$$
\text{Effetto timing} = 28\% - 20\% = +8\text{ pp}
$$

* **Interpretazione:** La strategia sull'asset sottostante ha generato un rendimento di $+20\%$. Tuttavia, poiché hai aggiunto una quantità significativa di capitale al portafoglio prima che il mercato salisse, il tuo rendimento personale ponderato per il denaro è aumentato a $+28\%$. La tempistica e l'entità dei tuoi afflussi hanno contribuito per **$+8$ punti percentuali** di performance aggiuntiva.

### 📉 Esempio 2: Effetto timing negativo (afflussi sfavorevoli)
* **TWRR cumulato (performance della strategia):** $+20\%$
* **MWRR cumulato (performance dell'investitore):** $+12\%$

$$
\text{Effetto timing} = 12\% - 20\% = -8\text{ pp}
$$

* **Interpretazione:** La strategia sull'asset sottostante ha generato un rendimento di $+20\%$. Tuttavia, hai aggiunto capitale significativo vicino al picco del mercato subito prima di un calo. Ciò ha concentrato una quota maggiore del tuo denaro durante un periodo di scarsa performance, facendo scendere il tuo rendimento personale ponderato per il denaro a $+12\%$. La tua tempistica ha ridotto il rendimento di **$-8$ punti percentuali**.

---

## ⚖️ Cosa rileva e cosa non rileva

### 🎯 Cosa rileva
- **Impatto della tempistica di depositi/prelievi:** Se hai aggiunto liquidità durante i minimi di mercato (acquistando a prezzi bassi) o i picchi (acquistando a prezzi alti).
- **Impatto dell'entità dei flussi:** I flussi di cassa più consistenti hanno un peso maggiore e un impatto maggiore sul MWRR, che l'effetto timing riflette.
- **Il "gap dell'investitore":** la distanza tra il rendimento della strategia e il rendimento effettivamente ottenuto dall'investitore, dovuta alla tempistica e all'entità dei flussi di cassa.

### 🚫 Cosa non rileva
- **Profitto monetario assoluto:** Un effetto timing positivo di $+5$ pp può esistere anche se il portafoglio è in perdita netta (ad es., il TWRR è $-20\%$ e il MWRR è $-15\%$). Usa il [P&L periodo](period-pnl/index.md) per valutare i guadagni monetari.
- **Rischio e volatilità:** Non indica il profilo di rischio o la volatilità degli asset.
- **Impatto disaggregato di imposte e costi:** l'effetto timing non scompone imposte e costi; eventuali costi e imposte possono essere mostrati separatamente nel P&L periodo.
- **Qualità intrinseca degli asset:** Un effetto timing elevato può verificarsi su un asset scarso se acquisti subito prima di un rimbalzo temporaneo. Controlla sempre il [TWRR](twrr.md) per giudicare la qualità dell'asset.

---

## 🖥️ Integrazione nell'interfaccia e utilizzo della dashboard
LibreFolio mostra l'effetto timing nella scheda **Rendimenti** della dashboard. Questa scheda aggrega gli indicatori chiave della performance del tuo investimento:

- **Effetto timing:** Differenza tra MWRR cumulato e TWRR cumulato, che mostra come i tuoi flussi di cassa hanno influito sui tuoi rendimenti.
- **ROI semplice:** rendimento percentuale intuitivo per il periodo. È utile per un controllo rapido della performance, ma non tiene conto della tempistica dei flussi di cassa con la stessa precisione del MWRR.
- **TWRR cumulato:** Rendimento della strategia sottostante, che neutralizza gli impatti dei flussi di cassa.
- **MWRR cumulato:** Rendimento del tuo capitale effettivo, che tiene conto dei flussi di cassa.
- **MWRR annualizzato:** Il tasso di crescita composto annualizzato del tuo denaro.

!!! note "Suggerimento per il tooltip"

    Se positivo, i depositi e i prelievi sono avvenuti in momenti favorevoli e hanno migliorato il tuo rendimento rispetto alla strategia pura. Se negativo, sono avvenuti in momenti sfavorevoli.

---

## 🔗 Metriche di performance correlate

- **[ROI semplice](roi.md):** Misura il guadagno o la perdita percentuale assoluta rispetto al capitale investito.
- **[TWRR](twrr.md):** Misura il rendimento della strategia o degli asset sottostanti, ignorando la tempistica dei flussi di cassa dell'investitore.
- **[MWRR](mwrr.md):** Misura il rendimento del capitale dell'investitore, considerando sia la performance degli asset sia la tempistica dei flussi di cassa.
- **[P&L periodo](period-pnl/index.md):** Misura il profitto o la perdita assoluti in valuta fiat generati dal portafoglio nell'intervallo di tempo selezionato.
- **[Panoramica delle metriche di performance](../index.md):** Tutte le metriche di performance a colpo d'occhio.

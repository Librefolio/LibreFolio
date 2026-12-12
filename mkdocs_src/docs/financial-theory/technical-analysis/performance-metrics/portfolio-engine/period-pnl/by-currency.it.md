# 💱 Variazione non realizzata per valuta {: #unrealized-change-by-currency }

$\Delta\mathrm{UGL}$ è suddiviso per la valuta $A$ in cui gli asset sono valorizzati. Per le posizioni in valuta $A$ al giorno $t$, sia

| Simbolo | Significato |
|--------|---------|
| $\mathrm{MV}_A(t)$ | Il loro valore di mercato in $C^*$, al prezzo e al tasso del giorno |
| $\mathrm{Cost}^{A}_A(t)$ | Il loro costo storico in $A$ |
| $\mathrm{Cost}^{*}_A(t)$ | Il loro costo storico in $C^*$ |
| $r_A(t) = \mathrm{fx}(A, C^*, t)$ | Il tasso di cambio del giorno |

Il costo in $A$ di ciascun acquisto deriva dal suo costo in $C^*$ alla data di acquisto, $c^{A} = c^{*} \cdot \mathrm{fx}(C^*, A, d)$ (oppure dall'importo pagato, quando pagato in $A$). La plusvalenza/minusvalenza non realizzata si scompone allora esattamente in un **effetto asset** e in un **effetto cambio**:

$$
E^{\text{asset}}_A(t) = \mathrm{MV}_A(t) - \mathrm{Cost}^{A}_A(t)\, r_A(t)
$$

$$
E^{\text{fx}}_A(t) = \mathrm{Cost}^{A}_A(t)\, r_A(t) - \mathrm{Cost}^{*}_A(t)
$$

$$
E^{\text{asset}}_A(t) + E^{\text{fx}}_A(t) = \mathrm{MV}_A(t) - \mathrm{Cost}^{*}_A(t) = \mathrm{UGL}_A(t)
$$

Per una quotazione espressa in $A$, $\mathrm{MV}_A(t) = \frac{q}{qbq} \cdot \mathrm{mark}_A(t) \cdot r_A(t)$, quindi l'effetto asset è la variazione propria degli asset nella loro valuta, tradotta al tasso del giorno:

$$
E^{\text{asset}}_A(t) = \Bigl(\frac{q}{qbq} \cdot \mathrm{mark}_A(t) - \mathrm{Cost}^{A}_A(t)\Bigr)\, r_A(t)
$$

L'effetto cambio è zero il giorno di ciascun acquisto. Per $A = C^*$, $r = 1$ e $\mathrm{Cost}^{A} = \mathrm{Cost}^{*}$: l'effetto cambio svanisce, e gli asset già nella valuta di report hanno solo un effetto asset.

Una posizione in una valuta $A \neq C^*$ che non può essere scomposta al giorno $t$ — nessun valore di mercato, nessun tasso $r_A(t)$, o un costo incompleto in una delle due valute — aggiunge invece il suo intero $\mathrm{MV} - \mathrm{Cost}^{*}$ (con $\mathrm{MV} = 0$ quando non ha valore di mercato) a una parte **non scomposta** $E^{\text{unsplit}}_A(t)$. Le posizioni in $C^*$ contano sempre nell'effetto asset.

Una posizione valorizzata al suo costo perché il suo asset non ha alcuna quotazione ([Portfolio Engine — §3](../position-state.md#3-position-state)) ha $\mathrm{MV} = \mathrm{Cost}^{*}$ e non si aggiunge a nessuna parte: scomporla inventerebbe un effetto asset e un effetto cambio di segno opposto.

Le righe del periodo sono le variazioni tra i due stati di confine del periodo — l'ultimo stato alla data $t_0$ o a una data precedente (zero se non esiste) e lo stato a $t_1$ —, gli stessi due stati di $\Delta\mathrm{UGL}$:

$$
\Delta E^{k}_A = E^{k}_A(t_1) - E^{k}_A(t_0), \qquad k \in \{\text{asset}, \text{fx}, \text{unsplit}\}
$$

$$
\sum_{A}\ \sum_{k} \Delta E^{k}_A = \Delta\mathrm{UGL} \quad \text{esattamente}
$$

??? example "Esempio: un ETF USA su una dashboard in euro"

    10 unità acquistate per €400 quando valevano 500 USD, quindi $\mathrm{Cost}^{*} = 400$ EUR e $\mathrm{Cost}^{A} = 500$ USD.

    | Giorno | Valore in USD | $r_{USD}$ | MV in EUR | $E^{\text{asset}}$ | $E^{\text{fx}}$ | $\mathrm{UGL}$ |
    |-----|-------|-----------|---------------|--------------------|-----------------|----------------|
    | $t_0$ | 520 USD | 0.78 | 405.60 | $(520-500) \times 0.78 = 15.60$ | $500 \times 0.78 - 400 = -10.00$ | 5.60 |
    | $t_1$ | 550 USD | 0.75 | 412.50 | $(550-500) \times 0.75 = 37.50$ | $500 \times 0.75 - 400 = -25.00$ | 12.50 |

    $$
    \Delta E^{\text{asset}} = +21.90, \qquad \Delta E^{\text{fx}} = -15.00, \qquad \Delta\mathrm{UGL} = +6.90 \text{ EUR}
    $$

    L'ETF ha guadagnato in dollari (+€21,90), il dollaro ha perso terreno contro l'euro (−€15,00): insieme, i +€6,90 della variazione non realizzata del periodo.


# 📤 Ajustements sortants {: #outgoing-adjustments }

Un ADJUSTMENT qui retire $|q|$ unités de l'actif $a$ du courtier $b$ à la date $d$ **n'a pas de valeur**, quel que soit le coût de base porté par la ligne : il ne fait que réduire la quantité. Les unités peuvent être données, envoyées vers un compte que LibreFolio ne suit pas, ou supprimées par une correction.

La position abandonne le coût historique de ces unités, à son [prix de revient unitaire (PRU)](../../weighted-average-cost.md) avant l'ajustement, chaque achat étant valorisé au taux de sa propre date, et rien ne revient :

$$
C = s_b \cdot |q| \cdot w_{\text{pre}}(a,b)
$$

$$
\Delta\mathrm{CapitalBaseline}(d) = 0, \qquad \mathrm{Realized} = -C
$$

$s_b$ est la [quote-part de propriété](../../../../../user/brokers/sharing.md) du courtier.

- **Capital.** Rien ne quitte la base de capital, ni le capital de la ligne du courtier $b$. Aucune liquidité ne bouge, donc les [poches de trésorerie](../cash-pools.md#three-pool-cash-model) ne changent pas.
- **Réalisé.** $-C$ compte dans la plus-value ou moins-value réalisée de la période et dans la contribution de la position ([P&L période](../period-pnl/index.md)), et est exclu, comme pour une vente, lorsque le coût de la position est incomplet. Le PRU des unités restantes ne change pas.
- **Rendements.** TWRR et MWRR prennent leurs flux dans les variations de la base de capital, donc l'ajustement n'est pas un flux : la valeur des unités quitte la NAV, et le rendement du jour l'interprète comme une perte.

Un ADJUSTMENT lié à un fractionnement est l'exception ([Ce qui compte](index.md#what-counts)) : il ne fait que redimensionner la quantité. Les unités qui sortent contre de l'argent sont un SELL.

!!! example "Deux actions données"

    Devise de reporting EUR, quote-part 100 %. Un dépôt de €500 achète 10 actions à €50 ; le prix monte à €80. Un ADJUSTMENT de −2 actions en donne deux, le prix restant inchangé ce jour-là : $C = 2 \times 50 = 100$.

    | Moment | NAV | CapitalBaseline | TotalPnL | P&L réalisé |
    |--------|-----|-----------------|----------|----------|
    | Avant l'ajustement | 800 | 500 | +300 | 0 |
    | Après l'ajustement | 640 | 500 | +140 | −100 |

    Les 8 actions restantes conservent un PRU de 50 €, donc leur plus-value latente est $8 \times (80 - 50) = 240$, et $-100 + 240 = +140$. Le flux du jour est de 0, donc le TWRR donne $640 / 800 - 1 = -20\%$ ce jour-là.


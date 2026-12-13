# 💱 Lots dans une autre devise {: #lots-in-another-currency }

Les deux composantes d’une clôture sont converties dans la devise cible **chacune dans sa propre devise, à sa propre date** :

- le coût des unités, dans la devise du lot, à la date d’ouverture du lot — le taux d’achat ;
- le prix de clôture, dans la devise de la transaction de clôture, à la date de clôture — le taux de vente.

$\text{Convert}(x, ccy, D)$ est le montant $x$ dans la devise $ccy$ converti dans la devise cible au taux de la date $D$. Une clôture de $q$ unités d’un lot LONG ouvert le $D_{\text{open}}$ à $\text{LotUnitCost}$ dans $ccy_{\text{lot}}$, et clôturé le $D_{\text{close}}$ à $\text{ClosePrice}$ dans $ccy_{\text{close}}$, donne :

$$
\text{Closure Proceeds} = \text{Convert}\left(q \cdot \text{ClosePrice},\ ccy_{\text{close}},\ D_{\text{close}}\right)
$$

$$
\text{Closure Cost} = \text{Convert}\left(q \cdot \text{LotUnitCost},\ ccy_{\text{lot}},\ D_{\text{open}}\right)
$$

$$
\text{Closure Realized PnL} = \text{Closure Proceeds} - \text{Closure Cost}
$$

- $\text{ClosePrice}$ est le prix unitaire d’une vente, dans la devise de la vente, ou zéro, dans la devise du lot, pour un ajustement sortant, qui n’a pas de valeur (voir [Ajustements sortants](../../../../instruments/transaction-types/adjustment.md#outgoing-adjustments)).
- $ccy_{\text{close}}$ ne doit pas nécessairement être $ccy_{\text{lot}}$ : un lot déplacé vers un courtier d’une autre devise puis vendu chez celui-ci convertit la vente depuis cette devise.
- Un lot SHORT applique la règle en miroir : il réalise le produit de sa vente d’ouverture, $\text{Convert}(q \cdot \text{LotUnitCost}, ccy_{\text{lot}}, D_{\text{open}})$, moins le coût de l’achat qui le clôture, $\text{Convert}(q \cdot \text{ClosePrice}, ccy_{\text{close}}, D_{\text{close}})$.

Lorsqu’un lot est acheté et vendu dans une même devise, avec les taux $r_{\text{open}}$ et $r_{\text{close}}$ aux deux dates, son résultat réalisé se décompose en la plus-value de prix au taux de vente et en l’évolution du taux de change sur le coût des unités vendues :

$$
\text{Closure Realized PnL} = q\,(\text{ClosePrice} - \text{LotUnitCost})\,r_{\text{close}} + q\,\text{LotUnitCost}\,(r_{\text{close}} - r_{\text{open}})
$$

L’évolution du taux de change entre l’achat et la vente est donc réalisée avec les unités, comme dans le tableau de bord, où le produit d’une vente est converti à sa date et où les unités sortent à leur coût historique (voir [PRU](../../weighted-average-cost.md)).

Un taux manquant rend le résultat réalisé de la clôture inconnu, et avec lui le $\text{RealizedPnL}$ du lot : il n’est jamais calculé à partir des montants d’origine.

Le coût de chaque clôture est converti à la date d’ouverture, comme $\text{OriginalCost}$, de sorte que le P&L de marché d’un lot LONG est la valeur de ses unités ouvertes diminuée de leur coût au taux d’achat :

$$
\text{MarketPnL} = \text{PnL} - \text{RealizedPnL} = \text{OpenValue} - \left(\text{OriginalCost} - \sum \text{Closure Cost}\right)
$$

Un lot LONG entièrement clôturé n’a pas de P&L de marché : les coûts de ses clôtures s’additionnent jusqu’à son $\text{OriginalCost}$, et l’intégralité de son P&L est réalisée.

!!! example "Un lot en dollars, devise cible EUR"

    Achetez 1 unité à 100 USD lorsque 1 USD = 1,00 EUR ; vendez-la à 110 USD lorsque 1 USD = 0,90 EUR.

    $$
    \text{Closure Proceeds} = 110 \times 0.90 = 99 \text{ EUR}
    \qquad
    \text{Closure Cost} = 100 \times 1.00 = 100 \text{ EUR}
    $$

    $$
    \text{RealizedPnL} = 99 - 100 = -1 \text{ EUR}
    \qquad
    \text{MarketPnL} = \text{PnL} - \text{RealizedPnL} = (99 - 100) - (-1) = 0
    $$

    La plus-value de prix, $10 \times 0.90 = +9$ EUR, est plus que compensée par la baisse du dollar sur le coût, $100 \times (0.90 - 1.00) = -10$ EUR.

    Convertir le P&L réalisé d’origine, 10 USD, au taux de vente rapporterait au contraire $+9$ EUR réalisés et $-10$ EUR de P&L de marché sur un lot qui n’est plus détenu ; le total, $-1$ EUR, reste le même dans les deux cas.


# 🛟 Estimation au coût {: #estimated-at-cost }

Chaque jour, un lot est valorisé à la valorisation de l’actif issue du [résolveur unifié](../../portfolio-engine/price-resolution.md) : une cotation de marché, ou le prix moyen des achats et ventes d’un jour, reporté. Un ajustement n’est jamais un prix, qu’il ait ou non un coût de base ; le coût d’un transfert entrant n’en est un qu’à titre d’[estimation](../../portfolio-engine/price-resolution.md#transfer-cost-estimate), tant que l’actif n’a ni cotation ni autre opération à cette date ou avant. Un jour **sans aucun prix** — aucune cotation de marché, aucun achat ni vente et aucune telle estimation à cette date ou avant — ne fait **pas** échouer l’analyse : LibreFolio valorise au coût la partie encore ouverte d’un lot LONG ce jour-là, selon la règle jour par jour que le tableau de bord applique à une position sans prix :

$$
\text{OpenValue}(t) = \text{OpeningValue}\cdot \frac{\text{OpenQuantity}(t)}{\text{OriginalQuantity}}
$$

$$
\text{MarketPnL}(t) = 0
$$

avec $\text{OpeningValue}$ le coût d’origine du lot converti à sa date d’ouverture. Le choix est fait jour par jour, sans anticipation. Un prix, une fois observé, est reporté ; ces jours se situent donc tous avant la première cotation, le premier achat, la première vente ou la première estimation de coût de transfert de l’actif : ils vont de la première transaction de l’analyse au jour précédant ce premier prix, ou à la date de fin lorsque l’actif n’en a aucun — et il n’y en a aucun lorsque l’actif possède déjà un prix le jour de la première transaction.

- **Avant le premier prix.** Un lot ouvert avant le premier prix de l’actif — par un ajustement, par exemple — est valorisé au coût depuis son ouverture jusqu’au jour précédant ce prix, même lorsque l’actif est valorisé plus tard : sa courbe de valeur reste plate au coût, sans plus-value ni moins-value de marché, puis suit le prix.
- **Aucun prix du tout.** Un actif sans cotation, achat, vente ni estimation de coût de transfert jusqu’à la date de fin — détenu uniquement via des ajustements, ou via des transferts sans coût de base — est valorisé au coût chaque jour, et le résumé du lot indique `value_source = ESTIMATED_AT_COST`. Avec un prix à la date de fin ou avant, le résumé valorise le lot à ce prix à la place : `value_source = MARKET_PRICE`, l’étiquette de toute valorisation, cotation, transaction ou estimation de coût de transfert. Un actif arrivé uniquement par des transferts avec un coût de base n’a donc aucun jour au coût : dès son premier transfert, il est valorisé à ce coût, converti au taux de change de chaque jour, et les séries de prix comportent un point pour lui, signalé comme estimé.
- **Un prix sans taux.** Un jour dont la valorisation n’a pas de taux de change vers la devise cible n’est pas valorisé au coût : un lot encore ouvert n’a aucune valeur ce jour-là et, à la date de fin, le résumé du lot n’a ni valeur ni `value_source`.
- **Un ajustement sans coût de base.** Un ajustement sans coût, comme un don ou une scission, ouvre un lot à coût nul, et ce lot vaut 0 les jours valorisés au coût jusqu’à l’arrivée d’un prix. Il compte pour zéro ces jours-là, tandis que le coût moyen du tableau de bord traite ce coût comme inconnu et laisse la position non valorisée. Une telle ligne est rare : un [ajustement](../../../../instruments/transaction-types/adjustment.md) positif ne peut être enregistré sans coût de base que tant qu’il est lié à une division, et il n’ouvre alors aucun lot ; elle provient donc d’une version plus ancienne, ou d’une version dont l’événement de division a ensuite été remplacé par un ajustement de prix.

Conséquence pratique, les jours valorisés au coût :

- le lot affiche encore une valeur résiduelle
- les produits déjà réalisés restent visibles
- les dividendes ou intérêts alloués restent visibles
- **la volatilité non réalisée est temporairement sous-estimée**
- `market_pnl = 0`, et aucun rendement ouvert : il n’y a pas de prix de marché à comparer à la référence
- aucun ROI ni TWRR dans l’historique de performance des lots, qui ne lit que les jours dotés d’un prix

!!! info "Interprétation"

    L’estimation au coût est un fallback opérationnel prudent. Elle signifie : _« Nous savons ce que vous avez payé, mais nous ne savons pas actuellement ce que le marché paierait. »_

L’avertissement de qualité des données `CURRENT_PRICE_ASSUMED_AT_COST` — *« Aucun prix de marché disponible entre {date_from} et {date_to} — valeur ouverte estimée au coût, P&L de marché exclu »* — désigne exactement ces jours : de la première transaction au jour précédant le premier prix de l’actif, ou à la date de fin lorsque l’actif n’en a aucun. Il est émis chaque fois que de tels jours existent et que le résumé du lot ou l’historique des valeurs, rendements, prix ou performances est demandé.


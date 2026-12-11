# 🛟 Estimation au coût {: #estimated-at-cost }

Chaque jour, un lot est valorisé au cours de référence de l'actif fourni par le [résolveur unifié](../../portfolio-engine/price-resolution.md) : une cotation de marché, ou le prix moyen des transactions d'achat et de vente d'une journée, reporté.

Un ajustement n'est jamais un prix, avec ou sans coût de base. Le coût d'un transfert entrant ne constitue un prix qu'à titre d'[estimation](../../portfolio-engine/price-resolution.md#transfer-cost-estimate), tant que l'actif n'a ni cotation ni autre opération à cette date ou avant celle-ci.

Un jour **sans aucun prix** — aucune cotation de marché, aucune transaction d'achat ou de vente et aucune telle estimation à cette date ou avant celle-ci — ne fait **pas** échouer l'analyse. LibreFolio valorise ce jour-là au coût la portion encore ouverte d'un lot LONG, la règle jour par jour que le tableau de bord applique à une position sans prix :

$$
\text{OpenValue}(t) = \text{OpeningValue}\cdot \frac{\text{OpenQuantity}(t)}{\text{OriginalQuantity}}
$$

$$
\text{MarketPnL}(t) = 0
$$

où $\text{OpeningValue}$ est le coût d'origine du lot, converti à sa date d'ouverture.

```mermaid
flowchart LR
    F["Première transaction<br>de l'analyse"] --> C["Jours valorisés au coût :<br>MarketPnL = 0"]
    C --> P["Premier prix : cotation, achat, vente<br>ou estimation du coût de transfert"]
    P --> M["Valorisé au prix,<br>reporté"]
```

Le choix est fait jour par jour, sans anticipation. Un prix, une fois observé, est reporté, de sorte que les jours valorisés au coût précèdent tous le premier prix de l'actif.

Ils s'étendent de la première transaction de l'analyse à la veille de ce premier prix, ou à la date de fin lorsque l'actif n'en a aucun ; il n'y en a aucun lorsque l'actif a déjà un prix le jour de la première transaction.

---

## 🗂️ Les cas

- **Avant le premier prix.** Un lot ouvert avant le premier prix de l'actif — par un ajustement, par exemple — est valorisé au coût depuis son ouverture jusqu'à la veille de ce prix, même lorsque l'actif reçoit un prix plus tard. Sa ligne de valeur reste plate au coût, sans gain ni perte de marché, puis suit le prix.
- **Aucun prix du tout.** Un actif sans cotation, sans transaction d'achat ou de vente et sans estimation du coût de transfert jusqu'à la date de fin — détenu uniquement via des ajustements, ou via des transferts sans coût de base — est valorisé au coût chaque jour. Le résumé du lot indique `value_source = ESTIMATED_AT_COST`.
- **Un prix d'ici la date de fin.** Avec un prix à la date de fin ou avant celle-ci, le résumé valorise alors le lot à ce prix : `value_source = MARKET_PRICE`, l'étiquette de tout cours de référence, cotation, transaction ou estimation du coût de transfert.
- **Transferts avec coût de base uniquement.** Un actif arrivé uniquement par de tels transferts n'a aucun jour valorisé au coût : dès son premier transfert, il est valorisé à ce coût, ce coût étant converti au taux de change de chaque jour, et les séries de prix comportent un point pour cet actif, signalé comme estimé.
- **Un prix sans taux de change.** Un jour dont le cours de référence n'a pas de taux de change vers la devise cible n'est pas valorisé au coût : un lot encore ouvert n'a aucune valeur ce jour-là, et à la date de fin, le résumé du lot n'a ni valeur ni `value_source`.
- **Un ajustement sans coût de base.** Un ajustement sans coût, comme un don ou une scission, ouvre un lot à coût nul, valant 0 les jours où le lot est valorisé au coût jusqu'à l'arrivée d'un prix. Le coût moyen du tableau de bord considère quant à lui ce coût comme inconnu et laisse la position non valorisée.

??? info "D'où vient un lot à coût nul"

    Un [ajustement](../../../../instruments/transaction-types/adjustment.md) positif ne peut être enregistré sans coût de base que s'il est lié à une division, et il n'ouvre alors aucun lot. Un lot à coût nul provient donc d'une ligne enregistrée par une version antérieure, ou d'une ligne dont l'événement de division a été modifié ultérieurement en ajustement de prix.

---

## 👁️ Ce que le lot affiche ces jours-là

- le lot affiche toujours une valeur résiduelle
- les produits déjà réalisés restent toujours visibles
- les dividendes ou intérêts alloués restent toujours visibles
- **la volatilité non réalisée est temporairement sous-estimée**
- `market_pnl = 0`, et aucun Rendement ouvert : il n'y a pas de prix de marché à comparer à la référence
- aucun ROI ni TWRR dans l'historique de performance des lots, qui ne prend en compte que les jours avec un prix

!!! info "Interprétation"

    L'estimation au coût est un fallback opérationnel prudent. Elle signifie : _« Nous savons ce que vous avez payé, mais nous ne savons pas actuellement ce que le marché paierait. »_

L'avertissement de qualité des données `CURRENT_PRICE_ASSUMED_AT_COST` — *« Aucun prix de marché disponible entre {date_from} et {date_to} — valeur ouverte estimée au coût, P&L de marché exclu »* — désigne exactement ces jours. Il est déclenché chaque fois que de tels jours existent et que le résumé du lot ou l'historique de valeur, de rendement, de prix ou de performance est demandé.

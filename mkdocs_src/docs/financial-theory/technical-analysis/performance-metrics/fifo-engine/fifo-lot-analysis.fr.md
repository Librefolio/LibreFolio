# 🔬 Analyse des lots FIFO

L’analyse des lots FIFO est le complément **par lot** du [prix de revient unitaire (PRU)](../weighted-average-cost.md).

Le PRU répond à la question : _« Quel est mon prix de revient unitaire pour cette position ? »_ L’analyse des lots FIFO répond à une autre question : _« Comment chaque lot d’achat individuel évolue-t-il dans le temps ? »_

Au lieu de fusionner toutes les acquisitions en un seul pool, LibreFolio suit chaque lot au long de son propre cycle de vie — **ouvert**, **partiellement clôturé**, **entièrement clôturé** — et associe les ventes dans l’ordre **FIFO** (premier entré, premier sorti) ou dans l’ordre **LIFO** (dernier entré, premier sorti) : le panneau des lots calcule les deux et permet de basculer entre eux (voir [FIFO ou LIFO](#fifo-or-lifo)).

!!! info "Un complément, pas un remplacement"

    Le PRU est agrégé et au niveau de la position. L’analyse des lots FIFO est granulaire et au niveau du lot. Les deux vues sont utiles : l’une pour le coût de base pondéré, l’autre pour l’attribution économique lot par lot.

---

## 💡 Qu’est-ce que l’analyse des lots FIFO ?

Un **lot** correspond à une acquisition : par exemple, un achat de 100 actions, ou un transfert entrant qui préserve le coût de base historique.

Lorsqu’une vente survient, les lots encore ouverts sont clôturés selon l’ordre de la méthode : en FIFO, les plus anciens d’abord ; en LIFO, les plus récents d’abord. Cela crée un historique lot par lot :

- quelle part de chaque lot est encore ouverte
- quelle part a déjà été vendue
- quel produit de vente ce lot a généré
- quel revenu a été perçu pendant la détention de ce lot
- quelle part du rendement provient de la variation de prix par rapport aux revenus en espèces

L’analyse des lots FIFO est donc particulièrement utile lorsque deux positions sur le même actif ont été achetées à des prix ou à des dates très différents.

<div class="screenshot-container">
    <img class="gallery-img" data-category="dashboard" data-name="fifo-lots-gantt-chart" alt="Chronologie du cycle de vie et de la conservation des lots — chaque barre représente un lot, colorée selon le courtier dépositaire, avec une épaisseur proportionnelle à la quantité détenue">
</div>

La chronologie **Cycle de vie et conservation des lots** ci-dessus rend le cycle de vie visuel : chaque barre représente un lot, colorée selon le courtier qui le détient actuellement, avec une épaisseur proportionnelle à la quantité encore détenue dans ce segment. Une barre qui se termine au milieu du graphique correspond à un lot entièrement clôturé ; une barre qui atteint « aujourd’hui » est encore ouverte.

---

## 🔀 FIFO ou LIFO { #fifo-or-lifo }

Une méthode d’appariement décide **quel lot ouvert un flux sortant clôture** : une vente, un ajustement sortant, l’achat qui couvre une position courte, un transfert vers un autre courtier. Elle ne décide jamais quels lots existent.

| | FIFO | LIFO |
|---|---|---|
| Un flux sortant clôture | le lot ouvert le plus ancien d’abord | le lot ouvert le plus récent d’abord |
| Ordre de la file | date d’ouverture, puis id de lot, croissant | date d’ouverture, puis id de lot, décroissant |

**Les lots sont les mêmes dans les deux méthodes.** Un lot naît d’un flux entrant — un achat, un ajustement entrant — de sorte que sa date d’ouverture, sa quantité et son coût ne dépendent pas de la méthode. Ce qui change, c’est la part de chaque lot encore ouverte, ce que chaque clôture réalise, et quand. Une position entièrement clôturée réalise le même total dans les deux méthodes ; tant qu’elle est ouverte, la part réalisée et le coût de la partie encore ouverte diffèrent. Avec l’exemple de [Fiscalité](../../../fundamentals/taxation.md#italy) — 10 unités à 100, 10 à 120, 10 vendues à 130 — le FIFO réalise $10 \times (130 - 100) = 300$ et conserve le lot à 120 ouvert ; le LIFO réalise $10 \times (130 - 120) = 100$ et conserve le lot à 100.

Trois règles s’appliquent dans les deux méthodes :

- **La file est propre à chaque courtier.** Une vente clôture les lots détenus chez le courtier qui vend.
- **Au sein d’une même journée, les flux entrants précèdent les flux sortants.** Les dates de transaction ne comportent pas d’heure : un achat et une vente du même jour sont appliqués en commençant par l’achat, quel que soit l’ordre dans lequel ils ont été enregistrés. Vendre puis racheter le même jour chez un courtier autorisant la vente à découvert fait donc intervenir un lot long, ouvert et clôturé ce jour-là, avec le même résultat réalisé qu’aurait produit une position courte.
- **Un lot transféré conserve sa date d’achat** dans la file du courtier qu’il rejoint, lorsque les deux courtiers font partie de l’analyse. Vu depuis un seul courtier, les unités arrivent sans date d’achat et le lot naît le jour de leur arrivée ; le tableau de bord et la page d’un courtier peuvent donc clôturer un lot différent.

La loi italienne retient le LIFO pour le régime déclaré et le prix de revient unitaire (PRU) pour le régime géré ; voir [Fiscalité](../../../fundamentals/taxation.md#italy) pour les sources et les limites de l’appariement de LibreFolio.

---

## 🧮 Rendement ouvert par lot

**Le rendement ouvert** isole la variation **de prix uniquement** d’un lot par rapport à son prix de référence d’ouverture.

$$
\text{RelativeReturn} = \frac{\text{MarketPrice}}{\text{ReferenceUnitPrice}} - 1
$$

$\text{MarketPrice}$ est la valorisation de l’actif issue du [résolveur unifié](../portfolio-engine/price-resolution.md) : à la date de fin pour le résumé du lot, à chaque jour pour l’historique du rendement. La référence dépend de ce qui a ouvert le lot :

- **Une transaction** — un achat, ou une vente qui ouvre un lot short : le prix unitaire propre au lot, même lorsque l’actif a une cotation de marché ce jour-là. Une transaction est un prix.
- **Un ajustement** — une position d’ouverture, une succession, un transfert depuis un courtier non suivi : son coût de base est un coût, pas un prix ; la référence est donc la valorisation de l’actif le jour de l’ouverture. Il s’agit du prix du dernier jour, au plus tard le jour d’ouverture, qui en possède un — sa cotation de marché ou, à défaut de cotation, le prix moyen de ses transactions d’achat et de vente, jamais un ajustement — reporté. Pour un actif qui n’a encore rien d’autre, le coût d’un transfert entrant constitue aussi un tel prix, à titre d’[estimation](../portfolio-engine/price-resolution.md#transfer-cost-estimate) : un transfert depuis un courtier hors périmètre, sur un actif sans cotation et sans autre opération à sa date ou avant, reçoit son propre coût comme référence, marqué comme fallback (`REFERENCE_PRICE_FALLBACK`).
- **Un ajustement avant tout prix** — aucune cotation, aucun achat, aucune vente ni estimation de coût de transfert à sa date d’ouverture ou avant : le prix unitaire propre au lot, son coût de base par unité. Sans coût de base, ce prix est nul et le lot n’a pas de rendement ouvert.

`reference_price_source` vaut `exact` pour une cotation de marché du jour d’ouverture lui-même et pour le prix propre au lot, et `fallback` pour une cotation reportée d’un jour antérieur ou un prix dérivé de transactions. La bannière de qualité des données signale un tel fallback (`REFERENCE_PRICE_FALLBACK`), ainsi qu’un ajustement sans prix à sa date d’ouverture ou avant (`REFERENCE_PRICE_UNAVAILABLE`).

Chaque prix est converti dans la devise cible au taux de son propre jour : $\text{MarketPrice}$ au taux du jour qu’il valorise, la référence au taux de la date d’ouverture, même lorsqu’elle a été reportée depuis une cotation ou une transaction antérieure. Pour un prix dans une autre devise que la cible, le rendement ouvert inclut donc l’évolution du taux de change depuis l’ouverture.

Cette métrique exclut les dividendes, les intérêts et les produits de vente réalisés. Elle répond à la question : _« De combien le prix du marché a-t-il évolué depuis l’ouverture de ce lot ? »_

!!! example "Un lot reçu par succession"

    Un actif est coté à 50 le 7 mars et acheté à 52 le 9 mars, sans cotation depuis. Un lot reçu par succession le 10 mars a une référence de **52** : l’achat est le prix le plus récent de l’actif à cette date ou avant, reporté. Son `reference_price_source` vaut `fallback`, puisque 52 n’est pas une cotation du 10 mars ; une cotation du 10 mars lui-même serait la référence, avec `exact`.

!!! tip "Le prix propre au lot, sur l’axe de cotation"

    Lorsque la référence est le prix propre au lot, LibreFolio le met à l’échelle de la convention de cotation de l’actif. Cela évite des rendements en pourcentage trompeurs sur les instruments cotés pour 100 unités nominales. Une valorisation issue du résolveur se trouve déjà sur cet axe.

    La référence est alors $\text{OpeningUnitPrice}\times qbq$. Pour `qbq = 100`, une obligation achetée à `0.992` se compare à l’axe de cotation du marché comme `99.20`, et non `0.992`.

<div class="screenshot-container">
    <img class="gallery-img" data-category="dashboard" data-name="fifo-lots-wac-chart" alt="Graphique PRU / Prix du marché — une bulle par lot, colorée selon le courtier d’ouverture, dimensionnée selon la valeur d’ouverture, tracée par rapport à la ligne du prix du marché">
</div>

Le graphique **PRU / Prix du marché** représente chaque lot sous forme de bulle par rapport à la ligne du prix du marché : la couleur de la bulle indique le courtier où le lot a été ouvert, la taille de la bulle est proportionnelle à la valeur d’ouverture du lot. Un lot dont la valeur actuelle est estimée au coût — son actif n’a aucun prix à la date de fin, voir [Estimation au coût](#estimated-at-cost) — est dessiné avec un contour en pointillés.

---

## 💰 Rendement total par lot

**Le rendement total** est plus large que le rendement ouvert. Il inclut la valeur de marché restante du lot, tout produit de vente déjà réalisé sur ce lot — un ajustement sortant n’en ajoute aucun, faute de valeur — et tout revenu alloué perçu pendant la détention du lot.

Le calcul des lots de LibreFolio repose exactement sur ces blocs de construction :

$$
\text{OpeningValue} = \text{OriginalCost}
$$

$$
\text{Proceeds}(t) = \sum \text{Closure Proceeds} \text{ jusqu’à } t
$$

$$
\text{TotalValue}(t) = \text{OpenValue}(t) + \text{Proceeds}(t)
$$

$$
\text{PnL}(t) = \text{TotalValue}(t) - \text{OriginalCost}
$$

$$
\text{MarketPnL} = \text{PnL} - \text{RealizedPnL}
$$

$$
\text{RealizedPnL} = \sum \text{Closure Realized PnL}
$$

$$
\text{AssetIncome} = \sum_t \text{Income}_i(t)
$$

$$
\text{TotalPnL} = \text{MarketPnL} + \text{RealizedPnL} + \text{AssetIncome}
$$

Chaque montant est exprimé dans la devise cible de l’analyse. Pour un lot acheté ou vendu dans une autre devise, chaque clôture convertit ses deux composantes à leurs propres dates — voir [Lots dans une autre devise](#lots-in-another-currency).

Pour le résumé scalaire du lot, le pourcentage de rendement est :

$$
\text{TotalReturn} = \frac{\text{TotalPnL}}{\text{OpeningValue}}
$$

Pour l’historique du rendement dans le temps, LibreFolio utilise :

$$
\text{TotalReturn}(t) = \frac{\text{TotalValue}(t) + \text{Income}(t)}{\text{OriginalCost}} - 1
$$

Cela répond à la question : _« Quel est le rendement économique complet de ce lot, incluant à la fois la variation de prix et le rendement en espèces ? »_

<div class="screenshot-container">
    <img class="gallery-img" data-category="dashboard" data-name="fifo-lots-comparison-chart-return" alt="Graphique de comparaison Valeur / Rendement en mode Rendement — pourcentage de rendement par lot depuis la date d’ouverture propre à chaque lot">
</div>

Le graphique de comparaison **Valeur / Rendement**, basculé en mode **Rendement**, trace exactement ce pourcentage — une ligne par lot, chacune mesurée depuis sa propre date d’ouverture, sur l’ensemble de lots actuellement sélectionné.

### 💱 Lots dans une autre devise {: #lots-in-another-currency }

Les deux composantes d’une clôture sont converties dans la devise cible **chacune dans sa propre devise, à sa propre date** : le coût des unités dans la devise du lot à la date d’ouverture du lot — le taux d’achat — et le prix de clôture dans la devise de la transaction de clôture à la date de clôture — le taux de vente. Avec $\text{Convert}(x, ccy, D)$ le montant $x$ dans la devise $ccy$ converti dans la devise cible au taux de la date $D$, une clôture de $q$ unités d’un lot LONG ouvert le $D_{\text{open}}$ à $\text{LotUnitCost}$ dans $ccy_{\text{lot}}$, et clôturé le $D_{\text{close}}$ à $\text{ClosePrice}$ dans $ccy_{\text{close}}$, donne :

$$
\text{Closure Proceeds} = \text{Convert}\left(q \cdot \text{ClosePrice},\ ccy_{\text{close}},\ D_{\text{close}}\right)
$$

$$
\text{Closure Cost} = \text{Convert}\left(q \cdot \text{LotUnitCost},\ ccy_{\text{lot}},\ D_{\text{open}}\right)
$$

$$
\text{Closure Realized PnL} = \text{Closure Proceeds} - \text{Closure Cost}
$$

$\text{ClosePrice}$ est le prix unitaire d’une vente, dans la devise de la vente, ou zéro, dans la devise du lot, pour un ajustement sortant, qui n’a pas de valeur (voir [Ajustements sortants](../../../instruments/transaction-types/adjustment.md#outgoing-adjustments)). $ccy_{\text{close}}$ ne doit pas nécessairement être $ccy_{\text{lot}}$ : un lot déplacé vers un courtier d’une autre devise puis vendu chez celui-ci convertit la vente depuis cette devise. Un lot SHORT applique la règle en miroir : il réalise le produit de sa vente d’ouverture, $\text{Convert}(q \cdot \text{LotUnitCost}, ccy_{\text{lot}}, D_{\text{open}})$, moins le coût de l’achat qui le clôture, $\text{Convert}(q \cdot \text{ClosePrice}, ccy_{\text{close}}, D_{\text{close}})$.

Lorsqu’un lot est acheté et vendu dans une même devise, avec les taux $r_{\text{open}}$ et $r_{\text{close}}$ aux deux dates, son résultat réalisé se décompose en la plus-value de prix au taux de vente et en l’évolution du taux de change sur le coût des unités vendues :

$$
\text{Closure Realized PnL} = q\,(\text{ClosePrice} - \text{LotUnitCost})\,r_{\text{close}} + q\,\text{LotUnitCost}\,(r_{\text{close}} - r_{\text{open}})
$$

L’évolution du taux de change entre l’achat et la vente est donc réalisée avec les unités, comme dans le tableau de bord, où le produit d’une vente est converti à sa date et où les unités sortent à leur coût historique (voir [PRU](../weighted-average-cost.md)). Un taux manquant rend le résultat réalisé de la clôture inconnu, et avec lui le $\text{RealizedPnL}$ du lot : il n’est jamais calculé à partir des montants d’origine.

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

    La plus-value de prix, $10 \times 0.90 = +9$ EUR, est plus que compensée par la baisse du dollar sur le coût, $100 \times (0.90 - 1.00) = -10$ EUR. Convertir le P&L réalisé d’origine, 10 USD, au taux de vente rapporterait au contraire $+9$ EUR réalisés et $-10$ EUR de P&L de marché sur un lot qui n’est plus détenu ; le total, $-1$ EUR, reste le même dans les deux cas.

---

## ⚙️ Mise à l’échelle qbq

Certains instruments sont cotés **par quantité de base**, et non par unité simple. LibreFolio appelle cette quantité de base `qbq` (`quote_base_quantity`).

- Pour la plupart des actions, `qbq = 1`
- Pour de nombreuses obligations, `qbq = 100`

La règle de valorisation exacte est :

$$
\text{HoldingValue}(qty, price, qbq) = \left(\frac{qty}{qbq}\right)\cdot price
$$

$$
\text{OpenValue}(t) = \left(\frac{\text{OpenQuantity}(t)}{qbq}\right)\cdot \text{MarketPrice}(t)
$$

!!! warning "La mise à l’échelle qbq est importante"

    Supposons qu’une obligation ait une quantité nominale de 1 000 et soit cotée à **101,50 pour 100 de nominal**.

    - `qbq = 100`
    - quantité du lot = `1,000`
    - valeur de marché = `(1,000 / 100) × 101.50 = 1,015.00`

    Si vous comparez `101.50` directement à un coût de base par unité simple tel que `0.992`, vous obtenez un non-sens, car les deux nombres ne sont pas sur la même échelle.

    La comparaison correcte remet le coût du lot à l’échelle de l’axe de cotation du marché :

    $$
    0.992 \times 100 = 99.20
    $$

    La comparaison de prix pertinente est donc **101,50 contre 99,20**, et non **101,50 contre 0,992**.

Sans cette mise à l’échelle, les rendements et valorisations des obligations peuvent être erronés de plusieurs ordres de grandeur.

---

## 🛟 Estimation au coût {: #estimated-at-cost }

Chaque jour, un lot est valorisé à la valorisation de l’actif issue du [résolveur unifié](../portfolio-engine/price-resolution.md) : une cotation de marché, ou le prix moyen des achats et ventes d’un jour, reporté. Un ajustement n’est jamais un prix, qu’il ait ou non un coût de base ; le coût d’un transfert entrant n’en est un qu’à titre d’[estimation](../portfolio-engine/price-resolution.md#transfer-cost-estimate), tant que l’actif n’a ni cotation ni autre opération à cette date ou avant. Un jour **sans aucun prix** — aucune cotation de marché, aucun achat ni vente et aucune telle estimation à cette date ou avant — ne fait **pas** échouer l’analyse : LibreFolio valorise au coût la partie encore ouverte d’un lot LONG ce jour-là, selon la règle jour par jour que le tableau de bord applique à une position sans prix :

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
- **Un ajustement sans coût de base.** Un ajustement sans coût, comme un don ou une scission, ouvre un lot à coût nul, et ce lot vaut 0 les jours valorisés au coût jusqu’à l’arrivée d’un prix. Il compte pour zéro ces jours-là, tandis que le coût moyen du tableau de bord traite ce coût comme inconnu et laisse la position non valorisée. Une telle ligne est rare : un [ajustement](../../../instruments/transaction-types/adjustment.md) positif ne peut être enregistré sans coût de base que tant qu’il est lié à une division, et il n’ouvre alors aucun lot ; elle provient donc d’une version plus ancienne, ou d’une version dont l’événement de division a ensuite été remplacé par un ajustement de prix.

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

---

## 💸 Allocation des revenus entre les lots {: #income-allocation-across-lots }

Les dividendes et intérêts liés à un actif (ainsi que la valeur d’un REWARD, revenu en nature, alloué comme un dividende) sont alloués **au prorata entre les lots LONG éligibles à la veille de la date du revenu (D-1)**, et uniquement entre les lots détenus **chez le courtier payeur**.

Règle d’allocation exacte :

$$
w_i(D) = \frac{\text{EligibleQty}_i(D)}{\sum_j \text{EligibleQty}_j(D)}, \qquad
\text{EligibleQty}_i(D) = \text{OpenQty}_i(D-1)
$$

$$
\text{Income}_i = \text{Convert}(I, ccy, D)\cdot w_i(D)
$$

Où :

- $I$ = montant du revenu reçu à la date $D$
- $\text{Convert}(I, ccy, D)$ = revenu converti dans la devise cible à la date $D$
- $\text{EligibleQty}_i(D)$ = quantité du lot $i$ ouverte chez le **courtier payeur** à $D-1$ (la quantité ayant quitté
  ce courtier en transit compte toujours comme y trouvant son origine)
- seuls les lots LONG participent au dénominateur

La règle **D-1** préserve la cohérence du jour de référence : un achat effectué *le jour* de la date du revenu ne donne pas droit à cette
distribution, et un lot vendu la veille non plus. Les lots éligibles plus importants reçoivent une part plus élevée ;
les lots détenus chez d’autres courtiers, ou pas encore (ou plus) éligibles, ne reçoivent rien.

Le revenu conserve son signe : une correction négative d’un dividende ou d’un paiement d’intérêts réduit le revenu du lot, comme
c’est le cas dans le tableau de bord.

!!! warning "Modifié dans FIFO v5"

    Les versions antérieures utilisaient la date du revenu elle-même avec **tous** les courtiers ($\text{OpenQty}_i(t)$ sur chaque lot).
    Le moteur actuel utilise l’éligibilité à D-1, limitée au courtier payeur. Si aucun lot n’est éligible, le revenu est
    conservé comme **revenu orphelin au niveau de l’actif** (jamais supprimé, jamais affecté au mauvais lot).

!!! tip "Règle de conservation"

    Les montants alloués aux lots se recomposent exactement en le total converti de l’événement de revenu. Le revenu est distribué, non créé.

<div class="screenshot-container">
    <img class="gallery-img" data-category="dashboard" data-name="fifo-lots-custody-modal" alt="Modale de détail du lot — la ligne Revenus de l’actif affiche le dividende ou l’intérêt au prorata alloué à ce lot précis, aux côtés du badge Estimation au coût lorsque la valeur actuelle du lot est estimée au coût">
</div>

La ligne **Revenus de l’actif** de la modale de détail du lot correspond exactement à $\text{Income}_i$ dans la formule ci-dessus — la part au prorata reçue par ce lot précis. Lorsque la valeur actuelle du lot est estimée au coût — son actif n’a aucun prix à la date de fin —, la même modale affiche également le badge **Estimation au coût** de la section précédente.

---

## 💸 Coûts et métriques nettes {: #costs-and-net-metrics }

Les `FEE` et `TAX` liés à l’actif sont alloués entre les lots selon une **cascade déterministe d’appariement des opérations**, puis
soustraits pour produire des chiffres **nets** parallèlement aux chiffres bruts.

### 🧭 Allocation déterministe des coûts

Une **charge liée** — des frais ou un impôt que vous avez rattaché à l’opération d’achat ou de vente qui en a occasionné le paiement — va directement aux
lots que cette transaction a ouverts ou clôturés, quelle que soit sa date : une commission sur l’achat du matin reste sur le lot du matin, un
impôt sur les plus-values enregistré trois jours après une vente est affecté aux lots que cette vente a clôturés. Le lien rend la cible
certaine : la charge n’est jamais partagée avec les autres opérations du jour. Une charge liée dont la transaction
est hors de l’analyse (après sa date de fin) reste non allouée, en tant que coût orphelin avec son propre avertissement, jusqu’à ce que la
transaction entre dans l’analyse.

Des frais ou un impôt liés à un **dividende ou à un intérêt** — des frais de recouvrement, une retenue à la source — suivent ce revenu :
ils sont alloués entre les lots qui l’ont produit, les lots ouverts la veille du revenu, proportionnellement à leurs
quantités, exactement comme le revenu lui-même. Un dividende de 50 € avec le lot A détenant 10 unités et le lot B 30 la veille
donne 12,50 € à A et 37,50 € à B ; des frais de recouvrement de 1 € qui y sont liés donnent 0,25 € à A et 0,75 € à B, même si un
achat le même jour a ouvert un troisième lot. Lorsqu’aucun lot n’a produit le revenu, la charge liée reste un coût orphelin avec
lui, avec son propre avertissement ; lorsque le revenu est postérieur à la fin de l’analyse, la charge attend, comme pour une transaction.

Une charge liée n’entre jamais dans le coût de base de l’achat pour lequel elle a été payée. Le coût du lot, le prix moyen et le P&L
brut restent ceux de ce qui a été acheté ; la charge figure parmi les frais ou impôts du lot ($\text{Fees}_i$, $\text{Taxes}_i$ dans
*Brut vs net* ci-dessous), de sorte que seuls les chiffres nets changent. Une commission de 9 € sur un achat de 10 unités pour 500 €
donne un lot qui a coûté 500 € (50 € par unité) et supporte 9 € de frais.

Les autres charges forment un pool de coûts (même courtier, même jour, même type, même devise), apparié à la première cible non vide
dans cet ordre :

| Coût | Ordre d’appariement |
|------|----------------|
| `FEE` | transactions du jour → transactions de la veille → positions ouvertes → orphelin de l’actif |
| `TAX` | revenus du jour → transactions du jour → revenus de la veille → transactions de la veille → positions ouvertes → orphelin de l’actif |

Au sein d’une transaction appariée, le coût **est reporté sur les lots précis touchés par cette transaction** — le coût d’un achat est affecté au
lot qu’il a ouvert, le coût d’une vente est affecté aux lots qu’elle a consommés selon la méthode affichée — de sorte que l’attribution des coûts ne
contredit jamais l’appariement lui-même. Les montants sont convertis dans la devise cible et stockés sous forme de valeurs positives.

!!! tip "Conservation"

    Pour chaque pool, $\sum_i \text{Cost}_i + \text{Orphan} = \text{Convert}(\text{pool}, ccy, D)$. Un coût qui ne trouve
    aucun lot éligible (par exemple des frais enregistrés après la clôture complète de la position) devient un **coût orphelin au niveau de l’actif**
    plutôt que d’être supprimé ou imposé à un lot sans rapport.

### ⚖️ Brut vs net

Une fois les coûts attribués par lot, LibreFolio présente à la fois la performance brute et la performance nette :

$$
\text{NetTotalPnL}_i = \text{TotalPnL}_i - \text{Fees}_i - \text{Taxes}_i
$$

$$
\text{NetTotalReturn}_i = \frac{\text{NetTotalPnL}_i}{\text{OpeningValue}_i}
$$

où $\text{TotalPnL}_i$ **inclut** déjà les revenus (P&L de marché + P&L réalisé + revenus de l’actif). La série d’historique
de valeur par lot indique quant à elle un P&L net *en capital uniquement*, $\text{pnl}_i - \text{Fees}_i - \text{Taxes}_i$,
qui **exclut** les revenus — chaque ligne nette reflète sa propre contrepartie brute diminuée des coûts.

Le rendement annualisé du lot utilise le rendement **net**, et non le rendement brut :

$$
\mathrm{AnnualizedReturn}_i =
\left(1+\mathrm{NetTotalReturn}_i\right)^{365/d_i}-1
$$

avec $d_i$ allant de la date d’ouverture à la date de clôture pour les lots clôturés, ou à la date de fin de l’analyse pour les lots ouverts. Les fenêtres de moins de 30 jours ne renvoient aucune valeur annualisée ; voir [Rendement annualisé net](../portfolio-engine/net-annualized-return.md).

!!! example "Chiffres de référence"

    ACHAT 10×100, VENTE 4×120, prix actuel 110, dividende 50, frais 8, impôts 5 :
    P&L total brut $= 60 + 80 + 50 = 190$ ; P&L total net $= 190 - 13 = 177$ ; sur une valeur d’ouverture de 1000, cela représente un
    rendement total de **19 %** brut contre **17,7 %** net.

Les coûts avec `asset_id = null` ne font **pas** partie de cette vue au niveau du lot — ils sont au niveau du portefeuille et traités
par le [moteur de portefeuille](../portfolio-engine/roi.md). Voir
[Frais et impôts](../../../instruments/transaction-types/fee.md) pour la théorie au niveau de l’instrument.

---

## 📝 Exemple détaillé

??? example "Exemple : deux lots, un dividende, un prix de marché"

    Supposons le même titre, la même devise, `qbq = 1`.

    | Date | Événement | Qté ouverte lot A | Qté ouverte lot B | Notes |
    |------|-------|----------------|----------------|-------|
    | 2 janv. | ACHAT 100 @ 10 $ | 100 | 0 | Le lot A s’ouvre avec un coût d’origine de 1 000 $ |
    | 10 févr. | ACHAT 50 @ 14 $ | 100 | 50 | Le lot B s’ouvre avec un coût d’origine de 700 $ |
    | 15 mars | DIVIDENDE 30 $ | 100 | 50 | Les deux lots sont encore ouverts |
    | 1 avr. | Prix du marché = 16 $ | 100 | 50 | Évaluer les deux lots |

    **Étape 1 — Allouer le dividende au prorata**

    $$
    w_A = \frac{100}{100 + 50} = \frac{2}{3}
    \qquad
    w_B = \frac{50}{100 + 50} = \frac{1}{3}
    $$

    $$
    \text{Income}_A = 30 \times \frac{2}{3} = 20
    \qquad
    \text{Income}_B = 30 \times \frac{1}{3} = 10
    $$

    **Étape 2 — Rendement ouvert pour chaque lot**

    $$
    \text{RelativeReturn}_A = \frac{16}{10} - 1 = 60.00\%
    $$

    $$
    \text{RelativeReturn}_B = \frac{16}{14} - 1 \approx 14.29\%
    $$

    **Étape 3 — Valeur de marché et rendement total**

    $$
    \text{OpenValue}_A = 100 \times 16 = 1,600
    \qquad
    \text{OpenValue}_B = 50 \times 16 = 800
    $$

    Comme aucune action n’a encore été vendue, les produits et le P&L réalisé sont tous deux nuls.

    $$
    \text{TotalPnL}_A = (1,600 - 1,000) + 20 = 620
    $$

    $$
    \text{TotalReturn}_A = \frac{620}{1,000} = 62.00\%
    $$

    $$
    \text{TotalPnL}_B = (800 - 700) + 10 = 110
    $$

    $$
    \text{TotalReturn}_B = \frac{110}{700} \approx 15.71\%
    $$

    **Étape 4 — Rendement agrégé sur les lots affichés**

    $$
    \text{AggregateReturn} = \frac{620 + 110}{1,000 + 700} = \frac{730}{1,700} \approx 42.94\%
    $$

    Même si les deux lots appartiennent au même actif, leurs rendements diffèrent parce qu’ils ont été ouverts à des prix différents.

---

## 📚 Des lots aux métriques agrégées

Les rendements au niveau des lots peuvent être agrégés en une série de rendements globale, mais **les pourcentages ne doivent pas être additionnés directement**.

LibreFolio utilise cette règle d’agrégation exacte sur les lots affichés :

$$
\text{AggregatePnL}(t) = \sum_i \left(\text{PnL}_i(t) + \text{Income}_i(t)\right)
$$

$$
\text{AggregateOpeningValue}(t) = \sum_i \text{OriginalCost}_i
$$

$$
\text{AggregateReturn}(t) = \frac{\text{AggregatePnL}(t)}{\text{AggregateOpeningValue}(t)}
$$

Cette vue au niveau des lots aide à expliquer **d’où** vient le rendement. Les métriques de plus haut niveau telles que le [ROI](../portfolio-engine/roi.md) et le [TWRR](../portfolio-engine/twrr.md) répondent à des questions plus larges sur le portefeuille :

- **ROI** se concentre sur le gain par rapport au capital investi
- **TWRR** neutralise l’effet de calendrier des flux de trésorerie externes
- l’analyse des lots FIFO explique la contribution et la trajectoire **à l’intérieur** d’une position

La recherche des prix est délibérément extérieure au moteur FIFO lui-même. Le moteur produit les lots et les clôtures, et ne demande un prix que pour donner sa référence à un lot ouvert par un ajustement ; `LotsAnalysisService` répond à partir du résolveur unifié ([Résolution des prix](../portfolio-engine/price-resolution.md)), puis applique le même résolveur et le fallback d’estimation au coût lors du calcul des métriques de valorisation.

<div class="screenshot-container">
    <img class="gallery-img" data-category="dashboard" data-name="fifo-lots-table" alt="Table unifiée des lots — une ligne par lot avec la date d’ouverture, le rendement total, la valeur actuelle, la conservation et le statut, exactement les lignes par lot sur lesquelles les formules agrégées ci-dessus effectuent la somme">
</div>

La **Table unifiée des lots** liste exactement les lignes par lot $i$ sur lesquelles les formules agrégées ci-dessus effectuent la somme — date d’ouverture, rendement total, valeur actuelle, conservation et statut, le tout filtrable vers le même ensemble de lots visible que celui utilisé par les graphiques.

---

## 🔗 Voir aussi

- 📊 **[Prix de revient unitaire (PRU)](../weighted-average-cost.md)** — vue du coût de base pondéré
- 🔁 **[Achat et vente](../../../instruments/transaction-types/buy-sell.md#fifo-matching)** — bref aperçu de l’appariement FIFO
- 💸 **[Dividendes et intérêts](../../../instruments/transaction-types/dividend-interest.md)** — source des événements de revenus liés à l’actif
- 💰 **[Fiscalité](../../../fundamentals/taxation.md)** — plus-values, méthodes d’appariement et règle italienne (LIFO dans le régime déclaré)
- ⚙️ **[Service d’analyse des lots](../../../../developer/backend/transactions/lots_analysis_service/index.md)** — analyse approfondie de l’implémentation pour les développeurs

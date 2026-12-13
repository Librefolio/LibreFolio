# 🧮 Rendement par lot

Deux rendements par lot : le **rendement ouvert**, la seule variation de prix, et le **rendement total**, tout ce que le lot a rapporté. Tous deux lisent le prix sur l’axe de cotation de l’actif, que fixe la mise à l’échelle `qbq`.

## 🧮 Rendement ouvert par lot

**Le rendement ouvert** isole la variation **de prix uniquement** d’un lot par rapport à son prix de référence d’ouverture.

$$
\text{RelativeReturn} = \frac{\text{MarketPrice}}{\text{ReferenceUnitPrice}} - 1
$$

$\text{MarketPrice}$ est la valorisation de l’actif issue du [résolveur unifié](../../portfolio-engine/price-resolution.md) : à la date de fin pour le résumé du lot, à chaque jour pour l’historique du rendement. La référence dépend de ce qui a ouvert le lot :

- **Une transaction** — un achat, ou une vente qui ouvre un lot short : le prix unitaire propre au lot, même lorsque l’actif a une cotation de marché ce jour-là. Une transaction est un prix.
- **Un ajustement** — une position d’ouverture, une succession, un transfert depuis un courtier non suivi : son coût de base est un coût, pas un prix ; la référence est donc la valorisation de l’actif le jour de l’ouverture. Il s’agit du prix du dernier jour, au plus tard le jour d’ouverture, qui en possède un — sa cotation de marché ou, à défaut de cotation, le prix moyen de ses transactions d’achat et de vente, jamais un ajustement — reporté.
- **Un transfert comme premier prix** — pour un actif qui n’a encore rien d’autre, le coût d’un transfert entrant constitue aussi un tel prix, à titre d’[estimation](../../portfolio-engine/price-resolution.md#transfer-cost-estimate). Un transfert depuis un courtier hors périmètre, sur un actif sans cotation et sans autre opération à sa date ou avant, reçoit son propre coût comme référence, marqué comme fallback (`REFERENCE_PRICE_FALLBACK`).
- **Un ajustement avant tout prix** — aucune cotation, aucun achat, aucune vente ni estimation de coût de transfert à sa date d’ouverture ou avant : le prix unitaire propre au lot, son coût de base par unité. Sans coût de base, ce prix est nul et le lot n’a pas de rendement ouvert.

`reference_price_source` vaut `exact` pour une cotation de marché du jour d’ouverture lui-même et pour le prix propre au lot, et `fallback` pour une cotation reportée d’un jour antérieur ou un prix dérivé de transactions. La bannière de qualité des données signale un tel fallback (`REFERENCE_PRICE_FALLBACK`), ainsi qu’un ajustement sans prix à sa date d’ouverture ou avant (`REFERENCE_PRICE_UNAVAILABLE`).

Chaque prix est converti dans la devise cible au taux de son propre jour : $\text{MarketPrice}$ au taux du jour qu’il valorise, la référence au taux de la date d’ouverture, même lorsqu’elle a été reportée depuis une cotation ou une transaction antérieure.

Pour un prix dans une autre devise que la cible, le rendement ouvert inclut donc l’évolution du taux de change depuis l’ouverture.

Cette métrique exclut les dividendes, les intérêts et les produits de vente réalisés. Elle répond à la question : _« De combien le prix du marché a-t-il évolué depuis l’ouverture de ce lot ? »_

!!! example "Un lot reçu par succession"

    Un actif est coté à 50 le 7 mars et acheté à 52 le 9 mars, sans cotation depuis. Un lot reçu par succession le 10 mars a une référence de **52** : l’achat est le prix le plus récent de l’actif à cette date ou avant, reporté.

    Son `reference_price_source` vaut `fallback`, puisque 52 n’est pas une cotation du 10 mars ; une cotation du 10 mars lui-même serait la référence, avec `exact`.

!!! tip "Le prix propre au lot, sur l’axe de cotation"

    Lorsque la référence est le prix propre au lot, LibreFolio le met à l’échelle de la convention de cotation de l’actif. Cela évite des rendements en pourcentage trompeurs sur les instruments cotés pour 100 unités nominales. Une valorisation issue du résolveur se trouve déjà sur cet axe.

    La référence est alors $\text{OpeningUnitPrice}\times qbq$. Pour `qbq = 100`, une obligation achetée à `0.992` se compare à l’axe de cotation du marché comme `99.20`, et non `0.992`.

<div class="screenshot-container">
    <img class="gallery-img" data-category="dashboard" data-name="fifo-lots-wac-chart" alt="Graphique PRU / Prix du marché — une bulle par lot, colorée selon le courtier d’ouverture, dimensionnée selon la valeur d’ouverture, tracée par rapport à la ligne du prix du marché">
</div>

Chaque bulle est un lot, tracé par rapport à la ligne du prix du marché : sa couleur indique le courtier où le lot a été ouvert, sa taille la valeur d’ouverture du lot. Un lot dont la valeur actuelle est [estimée au coût](estimated-at-cost.md#estimated-at-cost) a un contour en pointillés.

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

Chaque montant est exprimé dans la devise cible de l’analyse. Pour un lot acheté ou vendu dans une autre devise, chaque clôture convertit ses deux composantes à leurs propres dates — voir [Lots dans une autre devise](lots-in-another-currency.md#lots-in-another-currency).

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


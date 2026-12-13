# 🔬 Analyse des lots FIFO

L’analyse des lots FIFO est le complément **par lot** du [prix de revient unitaire (PRU)](../../weighted-average-cost.md).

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

**Les lots sont les mêmes dans les deux méthodes.** Un lot naît d’un flux entrant — un achat, un ajustement entrant — de sorte que sa date d’ouverture, sa quantité et son coût ne dépendent pas de la méthode. Ce qui change, c’est la part de chaque lot encore ouverte, ce que chaque clôture réalise, et quand.

Une position entièrement clôturée réalise le même total dans les deux méthodes ; tant qu’elle est ouverte, la part réalisée et le coût de la partie encore ouverte diffèrent.

!!! example "Deux lots, une vente"

    Avec l’exemple de [Fiscalité](../../../../fundamentals/taxation.md#italy) — 10 unités à 100, 10 à 120, 10 vendues à 130 — le FIFO réalise $10 \times (130 - 100) = 300$ et conserve le lot à 120 ouvert. Le LIFO réalise
    $10 \times (130 - 120) = 100$ et conserve le lot à 100.

Trois règles s’appliquent dans les deux méthodes :

- **La file est propre à chaque courtier.** Une vente clôture les lots détenus chez le courtier qui vend.
- **Au sein d’une même journée, les flux entrants précèdent les flux sortants.** Les dates de transaction ne comportent pas d’heure : un achat et une vente du même jour sont appliqués en commençant par l’achat, quel que soit l’ordre dans lequel ils ont été enregistrés.
- **Vendre puis racheter le même jour** chez un courtier autorisant la vente à découvert fait donc intervenir un lot long, ouvert et clôturé ce jour-là, avec le même résultat réalisé qu’aurait produit une position courte.
- **Un lot transféré conserve sa date d’achat** dans la file du courtier qu’il rejoint, lorsque les deux courtiers font partie de l’analyse. Vu depuis un seul courtier, les unités arrivent sans date d’achat et le lot naît le jour de leur arrivée ; le tableau de bord et la page d’un courtier peuvent donc clôturer un lot différent.

La loi italienne retient le LIFO pour le régime déclaré et le prix de revient unitaire (PRU) pour le régime géré ; voir [Fiscalité](../../../../fundamentals/taxation.md#italy) pour les sources et les limites de l’appariement de LibreFolio.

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

Cette vue au niveau des lots aide à expliquer **d’où** vient le rendement. Les métriques de plus haut niveau telles que le [ROI](../../portfolio-engine/roi.md) et le [TWRR](../../portfolio-engine/twrr.md) répondent à des questions plus larges sur le portefeuille :

- **ROI** se concentre sur le gain par rapport au capital investi
- **TWRR** neutralise l’effet de calendrier des flux de trésorerie externes
- l’analyse des lots FIFO explique la contribution et la trajectoire **à l’intérieur** d’une position

Le moteur FIFO produit les lots et les clôtures ; chaque prix avec lequel il les valorise provient du résolveur unifié ([Résolution des prix](../../portfolio-engine/price-resolution.md)), et il en va de même pour le fallback d’[estimation au coût](estimated-at-cost.md#estimated-at-cost).

<div class="screenshot-container">
    <img class="gallery-img" data-category="dashboard" data-name="fifo-lots-table" alt="Table unifiée des lots — une ligne par lot avec la date d’ouverture, le rendement total, la valeur actuelle, la conservation et le statut, exactement les lignes par lot sur lesquelles les formules agrégées ci-dessus effectuent la somme">
</div>

La **Table unifiée des lots** liste exactement les lignes par lot $i$ sur lesquelles les formules agrégées ci-dessus effectuent la somme — date d’ouverture, rendement total, valeur actuelle, conservation et statut, le tout filtrable vers le même ensemble de lots visible que celui utilisé par les graphiques.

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

## 🔗 Voir aussi

- 🧮 **[Rendement par lot](lot-returns.md)** — rendement ouvert, rendement total, mise à l’échelle `qbq`
- 💱 **[Lots dans une autre devise](lots-in-another-currency.md)** — chaque jambe à son propre taux
- 🛟 **[Estimation au coût](estimated-at-cost.md)** — jours sans aucun prix
- 💸 **[Allocation des revenus](income-allocation.md)** — dividendes et intérêts, lot par lot
- 🧾 **[Coûts et métriques nettes](costs.md)** — frais et taxes, bruts et nets
- 📊 **[Prix de revient unitaire (PRU)](../../weighted-average-cost.md)** — vue du coût de base pondéré
- 🔁 **[Achat et vente](../../../../instruments/transaction-types/buy-sell.md#fifo-matching)** — bref aperçu de l’appariement FIFO
- 💸 **[Dividendes et intérêts](../../../../instruments/transaction-types/dividend-interest.md)** — source des événements de revenus liés à l’actif
- 💰 **[Fiscalité](../../../../fundamentals/taxation.md)** — plus-values, méthodes d’appariement et règle italienne (LIFO dans le régime déclaré)
- ⚙️ **[Service d’analyse des lots](../../../../../developer/backend/transactions/lots_analysis_service/index.md)** — analyse approfondie de l’implémentation pour les développeurs

# 🧬 Moteur FIFO — Cycle de vie des lots et modèle d'appariement

## 💡 Vue d'ensemble

Alors que le [Prix de revient unitaire (PRU)](../weighted-average-cost.md) fusionne chaque acquisition d'une position en une seule moyenne courante, le moteur FIFO de LibreFolio suit des **lots individuels** — un par acquisition — tout au long de leur cycle de vie : ouverture, clôtures partielles, transferts entre courtiers, divisions et clôture totale éventuelle.

Cette page décrit la **mécanique** de ce moteur : comment les lots sont créés, appariés et clôturés. Pour les **indicateurs** dérivés de ce moteur (rendement sur position ouverte/total, mise à l'échelle qbq, allocation des revenus, exemple détaillé), voir [Analyse des lots FIFO](fifo-lot-analysis/index.md).

Le moteur FIFO est indépendant des flux de prix. Il rejoue les quantités, les lots, les fragments, les transferts et les clôtures réalisées. Les niveaux de valorisation actuels se situent en dehors de celui-ci : [Résolution des prix](../portfolio-engine/price-resolution.md) et `LotsAnalysisService` fournissent les valorisations de référence/actuelles et le comportement d'estimation au coût.

!!! info "Deux moteurs, deux questions"

    Le [Moteur de portefeuille](../portfolio-engine/index.md) (basé sur le PRU) répond à : _« Quel est mon coût de base pondéré pour cette position ? »_

    Le moteur FIFO répond à une question structurellement différente : _« Quel lot précis d'unités suis-je en train de vendre, et comment ce lot exact a-t-il performé ? »_

---

## 🧱 Qu'est-ce qu'un lot ?

Un **lot** correspond à une acquisition économique pour un actif : un seul ACHAT, le reste ouvert d'un ajustement d'inventaire, ou une entrée par transfert qui conserve son coût de base d'origine. Un lot conserve sa propre identité durant toute sa vie, même lorsqu'il passe d'un courtier à l'autre ou se divise en plusieurs fragments.

| Propriété | Signification |
|----------|---------|
| Sens | `LONG` (acheté en premier) ou `SHORT` (vendu en premier, uniquement là où le courtier autorise la vente à découvert) |
| Date d'ouverture et courtier | Où et quand le lot a vu le jour |
| Quantité et coût d'origine | Fixés à l'ouverture, ensuite remis à l'échelle uniquement par les divisions — jamais par les transferts |
| Quantité ouverte | La part du lot qui n'a **pas** encore été appariée par une transaction opposée |
| Conservation | Quel courtier (ou quels courtiers, au fil du temps) détient actuellement la quantité ouverte |
| Prix de référence | `reference_unit_price` plus `reference_price_source` (`exact`, `fallback`, `unavailable`) pour les comparaisons de rendement sur position ouverte |

---

## 🔁 États du cycle de vie d'un lot

| État | Signification |
|-------|---------|
| **OPEN** | Rien n'a encore été apparié — la quantité d'origine complète est toujours détenue |
| **PARTIALLY_CLOSED** | Une partie, mais pas la totalité, du lot a été appariée par des transactions opposées ultérieures |
| **CLOSED** | Le lot entier a été apparié — il ne reste rien d'ouvert |

```mermaid
stateDiagram-v2
    direction LR
    [*] --> OPEN
    OPEN --> PARTIALLY_CLOSED: une partie appariée
    OPEN --> CLOSED: tout apparié
    PARTIALLY_CLOSED --> CLOSED: le reste apparié
    CLOSED --> [*]
```

Un lot évolue strictement de OPEN → PARTIALLY_CLOSED → CLOSED dans le temps, à mesure que l'appariement le consomme ; il ne se rouvre jamais. Indépendamment de ce cycle de vie, un lot peut également être marqué :

- **IN_TRANSIT** — une partie de sa quantité ouverte est actuellement en cours de transfert entre courtiers
- **DISTRIBUTED** — sa quantité ouverte est actuellement répartie sur plus d'un lieu de conservation à la fois
- **DEGRADED** — un problème de qualité des données a été enregistré pour ce lot précis (voir [Qualité des données](#data-quality-best-effort-not-all-or-nothing) ci-dessous)

---

## 📅 Traitement chronologique des événements

LibreFolio rejoue chaque transaction d'un actif **dans l'ordre chronologique**, en classant chacune en un type d'événement :

| Événement | Effet |
|-------|--------|
| ACHAT | Clôt d'abord tout lot SHORT ouvert chez ce courtier ; tout reliquat ouvre un nouveau lot LONG |
| VENTE | Clôt les lots LONG ouverts selon l'ordre FIFO chez ce courtier ; tout reliquat ouvre un nouveau lot SHORT uniquement là où le courtier autorise la vente à découvert |
| Ajustement entrant | Même logique d'appariement qu'un ACHAT, au coût de base unitaire de l'ajustement (zéro sans celui-ci) : tout reliquat ouvre un nouveau lot LONG à ce coût — dans la devise du coût de base lorsqu'elle est disponible |
| Ajustement sortant | Clôt les lots LONG ouverts selon l'ordre FIFO chez ce courtier, comme une VENTE, à zéro : il n'a aucune valeur, donc chaque lot réalise un P&L égal à l'opposé du coût des unités qu'il cède ; il n'ouvre jamais de lot SHORT |
| RÉCOMPENSE | Revenu en nature (unités reçues sans numéraire) : comme un ACHAT à la valeur des unités à la réception, il ouvre son propre lot, daté à la réception |
| RÉCOMPENSE (vue fusionnée) | Dans la vue FUSIONNÉE, les unités reçues ne constituent pas un lot distinct : elles sont réparties sur les lots que le courtier détenait la veille |
| DIVISION | Remet à l'échelle la quantité et le coût unitaire de chaque lot ouvert de l'actif |
| Transfert (départ / arrivée) | Déplace la conservation de la quantité ouverte d'un lot d'un courtier à un autre |

!!! info "Ordre des événements le même jour"

    Lorsque plusieurs événements tombent à la même date, LibreFolio les traite toujours dans un ordre fixe — les départs de transfert, puis les arrivées de transfert, puis les divisions, puis les récompenses fusionnées, puis les **entrées** (ACHAT, RÉCOMPENSE, ajustement entrant), et enfin les **sorties** (VENTE, ajustement sortant) — afin que les transferts et divisions du même jour bénéficient d'un état de conservation cohérent. Comme chaque entrée d'une journée est traitée avant chaque sortie, une vente enregistrée avant un achat du même jour clôt tout de même cet achat.

---

## ⛏️ Appariement FIFO

Lorsqu'un événement de clôture (une VENTE, ou la jambe de sens opposé d'un ajustement) doit consommer une quantité $Q$, LibreFolio apparie avec les lots ouverts chez ce même courtier, dans l'ordre de la **méthode d'appariement** choisie pour le rejeu : **FIFO** (la valeur par défaut) prend le **lot encore ouvert le plus ancien en premier**, **LIFO** prend le **plus récent** en premier. L'analyse des lots peut rejouer le même historique avec l'une ou l'autre méthode, ou avec les deux. Pour FIFO :

$$
\text{MatchOrder} = \text{sort by } (\text{OpeningDate}, \text{LotId})
$$

En LIFO, le même tri est inversé. Le moteur parcourt cette liste ordonnée, en clôturant la quantité du premier lot jusqu'à ce que $Q$ soit entièrement appariée, en ne passant au lot suivant qu'une fois le lot courant épuisé. Le P&L réalisé est calculé **par fragment apparié**, en utilisant le prix porté par le fragment exact du lot consommé :

$$
\text{RealizedPnL}_{\text{LONG}} = \text{MatchedQuantity} \times (\text{ClosePrice} - \text{LotUnitCost})
$$

$$
\text{RealizedPnL}_{\text{SHORT}} = \text{MatchedQuantity} \times (\text{LotUnitCost} - \text{ClosePrice})
$$

$\text{ClosePrice}$ est le prix unitaire de la transaction pour une VENTE, ou pour un ACHAT clôturant un lot SHORT. Un ajustement ne négocie rien : un ajustement entrant clôt à son **coût de base unitaire** de substitution, ou à **zéro** sans celui-ci. Un ajustement sortant n'a aucune valeur : il clôt toujours à **zéro**, donc chaque lot qu'il consomme réalise un P&L égal à l'opposé du coût de ces unités, quel que soit le coût de base porté par la ligne (voir [Ajustements sortants](../../../instruments/transaction-types/adjustment.md#outgoing-adjustments)).

C'est pourquoi deux lots du même actif, achetés à des dates et des prix différents, peuvent afficher des résultats réalisés très différents même s'ils sont appariés plus tard le même jour au même prix — voir l'exemple détaillé dans [Analyse des lots FIFO](fifo-lot-analysis/index.md).

Les deux formules prennent les deux prix dans la devise propre du lot. Dans la devise cible de l'analyse, chaque jambe de la clôture est convertie à sa propre date — le coût du lot à la date d'ouverture, le prix de clôture, dans sa devise, à la date de clôture — et le P&L réalisé est leur différence (voir [Lots dans une autre devise](fifo-lot-analysis/lots-in-another-currency.md#lots-in-another-currency)).

---

## ✂️ Divisions — Remise à l'échelle des quantités et des prix

Une division d'actions (ou division inverse) de ratio $r$ remet à l'échelle chaque fragment **actuellement ouvert** de chaque lot concerné :

$$
\text{NewQuantity} = \text{Quantity} \times r
\qquad
\text{NewUnitCost} = \frac{\text{UnitCost}}{r}
$$

Le coût économique de la position est invariant lors d'une division — seules la quantité et le coût unitaire changent, en sens opposé, de sorte que $\text{Quantity} \times \text{UnitCost}$ reste constant pour chaque lot.

Les prix de référence sont remis à l'échelle avec la quantité ouverte lorsque les divisions modifient la quantité du lot, préservant la comparaison sur l'axe des unités post-division.

---

## 🚚 Transferts — Mouvement de conservation, pas une vente

Un transfert entre courtiers est modélisé comme un **changement de conservation**, jamais comme une cession :

- **Départ** — LibreFolio extrait la quantité transférée du courtier source selon l'ordre FIFO. Si le transfert prend plus d'un jour à se régler, il ouvre entre-temps un fragment de conservation temporaire **en transit**.
- **Arrivée** — À l'arrivée, le fragment en transit se clôt et un fragment équivalent se rouvre chez le courtier de destination, en conservant la **même quantité et le même coût unitaire**.

L'identité du lot, sa date d'ouverture et son coût d'origine ne changent jamais à cause d'un transfert — seul *le lieu* où il est actuellement détenu change. Aucun profit ni perte n'est jamais réalisé par un transfert.

Cet historique de conservation — quel courtier (ou l'état en transit) détenait la quantité ouverte d'un lot, et en quelle quantité, à chaque instant — est exactement ce qui alimente la chronologie **Cycle de vie et conservation des lots** dans le [panneau d'analyse des lots FIFO](../../../../user/dashboard/positions/lots.md) : chaque segment de barre est coloré selon le courtier de conservation qui le détient, et son épaisseur reflète la quantité détenue pendant ce segment.

---

## ⚠️ Qualité des données : au mieux, pas tout ou rien {: #data-quality-best-effort-not-all-or-nothing }

Si l'historique des transactions contient quelque chose que le moteur ne peut pas entièrement résoudre — par exemple une transaction de clôture sans lot ouvert correspondant chez ce courtier, ou un transfert dont la jambe appariée est manquante — LibreFolio **n'interrompt pas** le rejeu : il enregistre le problème précis, marque le(s) lot(s) concerné(s) et poursuit le traitement du reste de l'historique. Ce que le résultat affiche alors dépend du type de problème.

Le résultat global porte **l'un des trois statuts** : **complete**, **degraded** ou **failed**. Les problèmes isolables à un lot ou à un pool (par exemple des revenus ou des coûts sans lot auquel se rattacher, un prix de référence ou un taux de change manquant) laissent le résultat **degraded** : les graphiques et tableaux s'affichent toujours normalement pour chaque lot **non** concerné.

Les problèmes d'ordre quantitatif rendent au contraire toute la reconstruction non fiable, de sorte que le résultat est **failed** : un transfert dont la jambe appariée est manquante, une transaction de clôture (une vente ou un ajustement sortant) sans lot ouvert à consommer, ou un transfert ou ajustement qui nécessiterait une position courte. Sur un résultat **failed**, aucune donnée de lot n'est affichée : le service retient tous les lots et ne répond qu'aux analyses qui ne dépendent pas du rejeu. Vous pouvez voir cela se refléter sous la forme d'une bannière de qualité des données dans le [panneau d'analyse des lots FIFO](../../../../user/dashboard/positions/lots.md).

---

## 🔗 Voir aussi

- 🔬 **[Analyse des lots FIFO](fifo-lot-analysis/index.md)** — Indicateurs dérivés de ce moteur : rendement sur position ouverte/total par lot, mise à l'échelle qbq, allocation des revenus, exemple détaillé
- 🧭 **[Résolution des prix](../portfolio-engine/price-resolution.md)** — Niveaux de valorisation utilisés par le service des lots
- ⚙️ **[Moteur de portefeuille](../portfolio-engine/index.md)** — Le moteur complémentaire agrégé/basé sur le PRU, et comment les deux s'articulent
- 📊 **[Prix de revient unitaire (PRU)](../weighted-average-cost.md)** — Coût de base lissé au niveau de la position
- 🧬 **[Moteur de lots FIFO (manuel développeur)](../../../../developer/backend/transactions/fifo_lot_engine/index.md)** — Analyse approfondie de l'implémentation : classes, distribution des événements, contraintes au niveau du code
- 📈 **[Vue d'ensemble des indicateurs de performance](../index.md)** — Tous les indicateurs de performance en un coup d'œil

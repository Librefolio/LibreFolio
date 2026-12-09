# 📋 Détentions — ce que vous détenez {: #holdings }

Que détenez-vous à la date de fin, et comment se porte chaque position ? **Portefeuille** liste une ligne par actif et courtier, en commençant par la valeur la plus élevée. En bas, en italique, figurent les positions que vous avez **entièrement vendues au cours de la période** : elles n’ont ni valeur, ni poids, ni rendement, mais vous pouvez les cocher pour tracer leur ligne dans le [graphique](return-chart.md), et elles disposent des actions de ligne habituelles.

**Colonnes affichées**

| Colonne | Ce qu’elle affiche |
|:---|:---|
| **Actif** | L’actif, avec son icône de type |
| **Δ1** / **Δ1%** | Variation du jour du P&L latent à la quantité du jour, en montant et en % de la valeur d’hier |
| **P&L latent** / **P&L %** | Valeur actuelle moins ce que la position ouverte a coûté, en montant et en % de ce coût → [Valeur comptable](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/book-value.md) |
| **Annualisé** | Rendement annuel composé depuis la première transaction, revenus et frais inclus → [Rendement annualisé net](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/net-annualized-return.md) |
| **YOC** | Les dividendes et intérêts de l’année écoulée par unité, rapportés à son prix moyen → [Rendement sur coût](#yield-on-cost-yoc) |
| **Valeur** / **Poids** | Ce que vaut la position, et sa part de votre valeur nette, trésorerie incluse |
| **Qté** | Actions, unités ou pièces détenues |
| **Prix** *(masqué)* | Le prix unitaire utilisé : le prix de marché, ou le prix de votre dernier achat ou de votre dernière vente lorsqu’il n’y a pas de cotation ; `—` pour un actif valorisé à ce qu’il vous a coûté, qui n’a pas de prix du tout → [Résolution du prix](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/price-resolution.md) |
| **PRU** *(masqué)* | Prix d’achat moyen par unité, chaque achat au taux de change de sa propre date → [Prix de revient unitaire (PRU)](../../../financial-theory/technical-analysis/performance-metrics/weighted-average-cost.md) |
| **Plus ancien lot ouvert** *(masqué)* | Date d’ouverture du plus ancien lot encore ouvert chez ce courtier ; une division d’actions conserve les dates |
| **Courtiers** | Le courtier détenant la position |

**Comment le lire**

- **Le poids inclut la trésorerie**, donc les lignes totalisent moins de 100 % lorsque vous détenez de la trésorerie.
- **Le poids affiche `—` lorsque votre valeur nette est nulle ou négative**, par exemple lorsque vous avez emprunté plus de trésorerie que la valeur de vos positions : en donner une part n’aurait aucun sens.
- **Le PRU conserve le taux de change de chaque achat**, tandis que la valeur utilise celui de la date de fin : le P&L latent inclut l’évolution du taux depuis.
- **Δ1 compare deux prix à deux taux de change** : le prix du jour, celui auquel la position est valorisée, au taux du jour, contre le dernier prix de marché jusqu’à hier au taux d’hier. Pour un actif coté dans une autre devise dont le prix n’a pas bougé, Δ1 ne reflète que l’évolution du taux de change sur une journée, et `0` lorsque le taux n’a pas bougé non plus.
- **Dans la Carte**, les tuiles sont regroupées par courtier et type d’actif ; la taille représente la valeur, la couleur le P&L %. Faites défiler pour zoomer, faites glisser pour déplacer, et **Réinitialiser le zoom** (↺) réaffiche le tout.

??? info "➖ Cellules vides — lorsqu’une valeur manque"

    - **`—` dans P&L latent, P&L % ou PRU** : une partie de ce que vous avez payé est inconnue — un taux de change manquant à une date d’achat, ou un transfert ou ajustement sans coût de base —, ou, pour le P&L latent et le P&L % uniquement, le prix ne peut pas être converti car le taux de change de la date de fin manque. La [bannière de qualité des données](../index.md#data-quality-banner) indique ce qu’il faut corriger.
    - **`—` dans Prix, avec un P&L latent de `0`** : l’actif n’a aucun prix — ni prix de marché, ni achat ou vente, comme lorsque vous l’avez reçu par un ajustement ou un transfert —, donc sa Valeur correspond à ce qu’il vous a coûté.
    - **Δ1** et **Δ1%** exigent un prix de marché aujourd’hui et un prix hier ou avant ; le premier jour de votre portefeuille, il n’y a pas de jour précédent, ils restent donc vides. **Annualisé** exige une position suffisamment ancienne pour qu’un taux annuel ait un sens.

## 💸 Rendement sur coût (YOC) {: #yield-on-cost-yoc }

Combien de revenu chaque unité vous rapporte-t-elle, par rapport à ce qu’elle a coûté ? **YOC** compare les dividendes et intérêts reçus par chaque unité sur les **365 derniers jours** avec son prix d’achat moyen.

**Comment le lire**

- **Une valeur par actif et courtier**, sur l’année qui se termine à la date de fin : déplacer la date de début ne la change pas.
- **Brut, et non après impôt** : les opérations d’impôts et de frais distinctes ne sont pas soustraites.
- **Survolez une valeur** pour voir le revenu par unité, la période et les taux de change utilisés — chaque paiement au taux de sa propre date.
- **Survolez le titre YOC** (sur téléphone, maintenez-le enfoncé) pour savoir ce qu’il mesure ; **Guide ↗** à la fin de la bulle ouvre la page théorique. Un clic sur le titre trie la colonne.
- **`0.00%`** signifie un revenu enregistré à zéro, ou des corrections qui l’annulent exactement ; un simple **`-`** signifie aucun revenu sur l’année écoulée.

🔗 **Théorie** : [Rendement sur coût](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/yield-on-cost.md) — les règles exactes, et en quoi le YOC diffère du rendement du dividende ou du CAGR

??? info "🚦 Un tiret avec une icône ⓘ — lorsque le YOC n’est pas disponible"

    LibreFolio n’affiche pas de YOC partiel. Lorsqu’une donnée d’entrée échoue, survolez l’icône ⓘ ambre pour en connaître la raison : moins d’un an d’historique chez ce courtier et encore aucun revenu, un paiement sans unités détenues la veille, un historique d’achats, de ventes, de transferts ou de divisions qui ne s’additionne pas, un taux de change manquant, ou un prix moyen inconnu. Une fois le problème corrigé, le YOC est recalculé. Un tiret apparaît aussi lorsque les corrections enregistrées au cours de l’année écoulée — des lignes plus anciennes de dividendes ou d’intérêts négatifs — totalisent plus que le revenu lui-même : l’icône ⓘ indique alors *Les corrections dépassent le revenu de l’année écoulée.*

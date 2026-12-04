# 🔍 Positions et analyse

L’onglet **Positions** montre ce que vous détenez, ce que chaque position a gagné sur la période et, à un clic, les lots derrière n’importe quelle position, en FIFO ou LIFO. La page de chaque courtier dispose du même onglet pour ce courtier seul, avec les mêmes réglages de tableau.

- 📋 **[Détentions](#holdings)** — ce que vous possédez à la date de fin
- 📈 **[Période](#performance)** — ce que chaque position a gagné sur la période
- 🔬 **[Analyse des lots](#fifo-lots-analysis)** — les lots derrière une position, en FIFO ou LIFO

<div class="lf-screenshot-carousel" data-carousel="carousel-positions-views" data-carousel-interval="6000" data-show-titles="true" style="margin: 1.5rem 0 2.5rem 0;">
  <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="dashboard" data-name="positions-holdings-table" data-title="📋 Portefeuille (Tableau)" alt="Vue tableau du portefeuille">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="positions-holdings-map" data-title="🗺️ Portefeuille (Carte / Treemap)" alt="Vue carte du portefeuille">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="positions-performance-table" data-title="📈 Période (Tableau)" alt="Vue tableau de la période">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="positions-performance-map" data-title="📊 Période (Carte / Graphique)" alt="Vue carte de la période">
</div>

---

## 🎛️ Choisir une vue

- **[Portefeuille](#holdings) / [Période](#performance)** bascule entre ce que vous détenez et ce que chaque position a gagné ; **[Global / Courtier](#global-or-broker)** (le globe et la mallette) entre une ligne par actif et une ligne par actif et courtier ; **Tableau / Carte** (les deux icônes) entre un tableau et un graphique. Sur téléphone, les trois se placent sur une ligne à part, sous le titre.
- **L’icône en forme d’œil** (dans Tableau) affiche, masque ou réordonne les colonnes ; **Réinitialiser la disposition** les restaure. Le badge **Tout voir** ouvre la page Actifs.
- **Pour approfondir une position**, ouvrez son menu **⋮** dans un tableau, ou faites un clic droit dessus dans n’importe quelle vue (sur téléphone, maintenez sa ligne enfoncée dans un tableau) : **Analyser les lots** ouvre l’[Analyse des lots](#fifo-lots-analysis) sous les positions (sur le Tableau de bord comme sur la page d’un courtier), **Voir l’actif** la page de l’actif.

LibreFolio mémorise vos choix.

### 🌐 Global ou Courtier {: #global-or-broker }

Lorsqu’un même actif se trouve chez deux courtiers ou plus, **Courtier** (par défaut) affiche une ligne par courtier, et **Global** une ligne pour l’actif. Le commutateur n’apparaît que lorsque le Tableau de bord affiche deux courtiers ou plus ; la page d’un courtier ne l’a jamais, car les deux vues y sont identiques.

Une ligne **Global** est la **somme de ses courtiers**, jamais un recalcul comme si tout se trouvait chez un seul courtier : chaque courtier conserve son propre coût d’achat, ses lots et ses ventes.

- **Quantité, Valeur, P&L, Δ1, revenus et coûts** sont additionnés.
- **Les pourcentages sont calculés à partir des sommes**, jamais moyennés. Une position à +10 % sur 1 000 € chez un courtier et à −10 % sur 9 000 € chez un autre donne **−8 %** en Global (−800 € sur 10 000 €), et non 0 %.
- **PRU** est le coût total sur la quantité totale ; le **Rendement sur coût** correspond aux revenus des courtiers sur le coût total (`—` lorsqu’un courtier n’a rien à fournir) ; le rendement **Annualisé** est lui aussi calculé sur les sommes.
- **La colonne Courtier** affiche les icônes des courtiers qui détiennent l’actif ; survolez-les pour voir leurs noms.
- **Dans Période**, une vente conserve le coût du courtier qui a vendu : acheter 10 à 100 € chez un courtier et 10 à 200 € chez un autre, puis vendre 5 à 250 € chez le second, réalise +250 €, et non les +750 € qu’inventerait une file unique. Un transfert entre deux courtiers que vous voyez ne fait rien sortir de l’actif. Les **Autres effets de la période** du même type sont eux aussi additionnés, avec les icônes de leurs courtiers.
- **Le graphique Rendement des positions** trace une ligne par actif, la somme de ses courtiers, au lieu d’une ligne en trait plein et d’une ligne en tirets superposées. Vos cases cochées suivent le commutateur.

LibreFolio mémorise ce choix sur cet appareil, comme les colonnes.

---

## 📋 Détentions — ce que vous détenez {: #holdings }

Que détenez-vous à la date de fin, et comment se porte chaque position ? **Portefeuille** liste une ligne par actif et courtier, en commençant par la valeur la plus élevée. En bas, en italique, figurent les positions que vous avez **entièrement vendues au cours de la période** : elles n’ont ni valeur, ni poids, ni rendement, mais vous pouvez les cocher pour tracer leur ligne dans le [graphique](#return-of-the-positions), et elles disposent des actions de ligne habituelles.

**Colonnes affichées**

| Colonne | Ce qu’elle affiche |
|:---|:---|
| **Actif** | L’actif, avec son icône de type |
| **Δ1** / **Δ1%** | Variation du jour du P&L latent à la quantité du jour, en montant et en % de la valeur d’hier |
| **P&L latent** / **P&L %** | Valeur actuelle moins ce que la position ouverte a coûté, en montant et en % de ce coût → [Valeur comptable](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/book-value.md) |
| **Annualisé** | Rendement annuel composé depuis la première transaction, revenus et frais inclus → [Rendement annualisé net](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/net-annualized-return.md) |
| **YOC** | Les dividendes et intérêts de l’année écoulée par unité, rapportés à son prix moyen → [Rendement sur coût](#yield-on-cost-yoc) |
| **Valeur** / **Poids** | Ce que vaut la position, et sa part de votre valeur nette, trésorerie incluse |
| **Qté** | Actions, unités ou pièces détenues |
| **Prix** *(masqué)* | Le prix unitaire utilisé : le prix de marché, ou le prix de votre dernier achat ou de votre dernière vente lorsqu’il n’y a pas de cotation ; `—` pour un actif valorisé à ce qu’il vous a coûté, qui n’a pas de prix du tout → [Résolution du prix](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/price-resolution.md) |
| **PRU** *(masqué)* | Prix d’achat moyen par unité, chaque achat au taux de change de sa propre date → [Prix de revient unitaire (PRU)](../../financial-theory/technical-analysis/performance-metrics/weighted-average-cost.md) |
| **Plus ancien lot ouvert** *(masqué)* | Date d’ouverture du plus ancien lot encore ouvert chez ce courtier ; une division d’actions conserve les dates |
| **Courtiers** | Le courtier détenant la position |

**Comment le lire**

- **Le poids inclut la trésorerie**, donc les lignes totalisent moins de 100 % lorsque vous détenez de la trésorerie.
- **Le poids affiche `—` lorsque votre valeur nette est nulle ou négative**, par exemple lorsque vous avez emprunté plus de trésorerie que la valeur de vos positions : en donner une part n’aurait aucun sens.
- **Le PRU conserve le taux de change de chaque achat**, tandis que la valeur utilise celui de la date de fin : le P&L latent inclut l’évolution du taux depuis.
- **Δ1 compare deux prix à deux taux de change** : le prix du jour, celui auquel la position est valorisée, au taux du jour, contre le dernier prix de marché jusqu’à hier au taux d’hier. Pour un actif coté dans une autre devise dont le prix n’a pas bougé, Δ1 ne reflète que l’évolution du taux de change sur une journée, et `0` lorsque le taux n’a pas bougé non plus.
- **Dans la Carte**, les tuiles sont regroupées par courtier et type d’actif ; la taille représente la valeur, la couleur le P&L %. Faites défiler pour zoomer, faites glisser pour déplacer, et **Réinitialiser le zoom** (↺) réaffiche le tout.

??? info "➖ Cellules vides — lorsqu’une valeur manque"

    - **`—` dans P&L latent, P&L % ou PRU** : une partie de ce que vous avez payé est inconnue — un taux de change manquant à une date d’achat, ou un transfert ou ajustement sans coût de base —, ou, pour le P&L latent et le P&L % uniquement, le prix ne peut pas être converti car le taux de change de la date de fin manque. La [bannière de qualité des données](index.md#data-quality-banner) indique ce qu’il faut corriger.
    - **`—` dans Prix, avec un P&L latent de `0`** : l’actif n’a aucun prix — ni prix de marché, ni achat ou vente, comme lorsque vous l’avez reçu par un ajustement ou un transfert —, donc sa Valeur correspond à ce qu’il vous a coûté.
    - **Δ1** et **Δ1%** exigent un prix de marché aujourd’hui et un prix hier ou avant ; le premier jour de votre portefeuille, il n’y a pas de jour précédent, ils restent donc vides. **Annualisé** exige une position suffisamment ancienne pour qu’un taux annuel ait un sens.

### 📉 Rendement des positions {: #return-of-the-positions }

Quelles positions ont fait mieux que le portefeuille, et lesquelles moins bien ? Sur le Tableau de bord, la vue **Tableau** de **Portefeuille** comme de **Période** place une case à cocher sur chaque ligne et, sous le tableau, un graphique **Rendement des positions**. Il se trouve à côté de l’allocation par actif — le camembert du jour et la zone d’historique, avec deux boutons, dont le badge **Analyser** ouvre l’onglet [Allocation](allocation.md) sur la dimension **Actif** — à environ 3/5 et 2/5 de la ligne, comme le graphique Croissance et l’Allocation de la Vue d’ensemble. La vue **Carte** n’a pas de graphique.

- **Aucune case cochée** : le graphique n’affiche que la ligne du portefeuille. **Cochez une ligne**, dans l’un ou l’autre tableau, pour ajouter une ligne pour cette position, et cochez-en d’autres pour les comparer.
- **La légende** sous le titre comporte un bouton par ligne, nommé d’après le nom de l’actif (un nom trop long pour son bouton défile de lui-même) : cliquez dessus pour activer ou désactiver la ligne. Un **drapeau** signale une position clôturée, et un **symbole d’avertissement** une position dont un prix ou un taux de change manque, dont la ligne exclut ces jours-là.
- **Abs / % / Glissant** changent la vue ; les boutons se trouvent sur le graphique, en haut à droite, dessinés comme dans la liste des Actifs : l’icône **graphique en courbes** pour **Abs**, **%** pour le pourcentage, l’icône **calendrier avec flèches** pour **Glissant** (survolez un bouton pour lire son nom). **Abs** est le profit ou la perte de la position en montant, depuis le début de la période. **%** est son rendement en *base 100* : chaque ligne commence à 100 le premier jour de la période, donc 112 signifie +12 %. **Glissant** est décrit ci-dessous. LibreFolio mémorise la vue.
- **Les couleurs** sont celles de l’actif : une ligne porte la couleur que son actif a dans le camembert d’allocation et l’historique à côté, quelles que soient les cases cochées et leur ordre. Lorsque deux courtiers détiennent le même actif, leurs lignes partagent la couleur et se distinguent par le motif : la première est en trait plein, l’autre en tirets (puis en pointillés, puis en tirets-points) ; en [Global](#global-or-broker), l’actif n’a qu’une ligne.
- **L’encadré qui suit le curseur** liste chaque ligne tracée ce jour-là ; un nom trop long pour l’encadré défile de lui-même.
- **La ligne d’une position clôturée s’arrête le jour de sa clôture** ; survolez le bouton de légende pour voir la date.
- **Jusqu’à 50 positions** peuvent être tracées à la fois.

**Glissant — comparer les actifs entre eux.** Pour chaque position cochée, la ligne montre le pourcentage de variation du **prix** de l’actif sur une fenêtre qui glisse le long de la période, afin que des actifs achetés à des jours différents puissent être comparés sur la même base. La fenêtre est la plus grande parmi 1 semaine, 1 mois, 3 mois et 1 an qui tient dans la période, jusqu’à ce que vous en choisissiez une autre : la ligne **Fenêtre** au-dessus du graphique propose ces quatre options et **Personnalisée**, une durée de votre choix en semaines, mois ou années. Votre choix reste pendant que vous changez la période, et revient à la fenêtre automatique lorsque vous quittez la page. Il est **par actif** : deux courtiers détenant le même actif partagent une seule ligne. Il n’y a **aucune ligne de portefeuille** dans cette vue, car le portefeuille n’a pas de prix.

??? info "📐 Pourquoi la ligne du portefeuille peut différer des positions"

    La ligne du portefeuille est le rendement mesuré par le Tableau de bord, le [rendement pondéré par le temps](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md), et non le profit de vos positions sur le capital qu’elles ont employé. Les deux peuvent donc différer, même lorsque toutes les positions sont cochées ; une phrase sous le graphique le précise. Les jours où votre portefeuille vaut zéro ou moins, il n’y a pas de rendement pondéré par le temps, la ligne du portefeuille présente donc un trou en **%** ([Quand aucun TWRR n’est affiché](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md#when-no-twrr)).

### 💸 Rendement sur coût (YOC) {: #yield-on-cost-yoc }

Combien de revenu chaque unité vous rapporte-t-elle, par rapport à ce qu’elle a coûté ? **YOC** compare les dividendes et intérêts reçus par chaque unité sur les **365 derniers jours** avec son prix d’achat moyen.

**Comment le lire**

- **Une valeur par actif et courtier**, sur l’année qui se termine à la date de fin : déplacer la date de début ne la change pas.
- **Brut, et non après impôt** : les opérations d’impôts et de frais distinctes ne sont pas soustraites.
- **Survolez une valeur** pour voir le revenu par unité, la période et les taux de change utilisés — chaque paiement au taux de sa propre date.
- **Survolez le titre YOC** (sur téléphone, maintenez-le enfoncé) pour savoir ce qu’il mesure ; **Guide ↗** à la fin de la bulle ouvre la page théorique. Un clic sur le titre trie la colonne.
- **`0.00%`** signifie un revenu enregistré à zéro, ou des corrections qui l’annulent exactement ; un simple **`-`** signifie aucun revenu sur l’année écoulée.

🔗 **Théorie** : [Rendement sur coût](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/yield-on-cost.md) — les règles exactes, et en quoi le YOC diffère du rendement du dividende ou du CAGR

??? info "🚦 Un tiret avec une icône ⓘ — lorsque le YOC n’est pas disponible"

    LibreFolio n’affiche pas de YOC partiel. Lorsqu’une donnée d’entrée échoue, survolez l’icône ⓘ ambre pour en connaître la raison : moins d’un an d’historique chez ce courtier et encore aucun revenu, un paiement sans unités détenues la veille, un historique d’achats, de ventes, de transferts ou de divisions qui ne s’additionne pas, un taux de change manquant, ou un prix moyen inconnu. Une fois le problème corrigé, le YOC est recalculé. Un tiret apparaît aussi lorsque les corrections enregistrées au cours de l’année écoulée — des lignes plus anciennes de dividendes ou d’intérêts négatifs — totalisent plus que le revenu lui-même : l’icône ⓘ indique alors *Les corrections dépassent le revenu de l’année écoulée.*

---

## 📈 Période — ce que chaque position a rapporté {: #performance }

Quelles positions ont gagné ou perdu de l’argent sur la période, et comment ? **Période** liste toutes les positions de la période, ouvertes ou clôturées depuis, en commençant par les plus fortes variations. LibreFolio la calcule la première fois que vous l’ouvrez, cela peut donc prendre un instant.

**Indicateurs affichés**

- **P&L période**, décomposé comme sur la [carte P&L période](kpi-cards.md#card-1-period-pl) en **Variation non réalisée**, **Ventes**, **Revenus** et **Coûts** → [P&L période](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl.md)
- **Annualisé** — le résultat de la période en taux annuel, sur la durée pendant laquelle la position a été détenue dans la période ; `—` pour une position clôturée dans la période après moins de 30 jours de détention, trop court pour qu’un taux annuel ait un sens → [Rendement annualisé net](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/net-annualized-return.md)
- **Δ1** / **Δ1%** pour les positions ouvertes et, masqués par défaut, **Valeur de début**, **Valeur de fin**, **Plus ancien lot ouvert** et **Statut**
- **Autres effets de la période** — ce qui n’appartient à aucune position : **Revenus non alloués** et **Coûts non alloués**, enregistrés sans actif ; **Effet de change sur les liquidités**, ce que les taux de change ont fait pendant la période sur les liquidités que vous détenez dans une autre devise, avec une ligne uniquement pour un courtier dont les liquidités ont bougé ; **Transferts à la valeur de marché**, lorsque vous ne regardez qu’une partie de vos courtiers, le gain réalisé avant le franchissement de la limite par les titres transférés vers ou depuis un courtier hors de votre sélection, une ligne par courtier ([Transferts à la valeur de marché](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl.md#transfers-at-market-value)) ; et les **Autres / résidu de rapprochement**, ce qui reste — une devise échangée moyennant un coût, l’évolution du taux de change des liquidités en transit entre deux de vos courtiers, des titres en transit entre eux le premier ou le dernier jour de la période, une vente exclue des **Ventes** faute de taux ou de coût d’achat, ou le coût d’achat d’un minuscule reliquat — 0,00001 unité ou moins, qu’une vente de presque toutes les unités peut laisser et qui ne compte pas comme une position → [Effet de change sur les liquidités](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl.md#fx-on-cash)

**Comment le lire**

- **Les positions clôturées** sont en italique, ou portent un badge **Clôturée** dans le graphique ; pour n’en lister qu’un type, affichez **Statut** et filtrez-le.
- **Dans la Carte**, les gains s’empilent à droite de zéro et les pertes à gauche, le résultat net fermant la ligne ; chaque pourcentage se compare à la valeur de début de la position.
- **Le P&L période d’une position** peut différer de son gain depuis l’origine : seule la période compte.
- **Valeur de début** et **Valeur de fin** sont calculées comme la **Valeur** dans **Portefeuille** — mêmes prix, un actif sans prix à ce qu’il vous a coûté, le taux de change de chaque jour —, de sorte que les lignes plus les **Autres effets de la période** totalisent la [carte P&L période](kpi-cards.md#card-1-period-pl). Un **`—`** dans **Variation non réalisée** signifie qu’une valeur n’a pas pu être calculée, par exemple un taux de change ou un coût d’achat manquant : ce n’est pas un zéro.
- **Les titres déplacés entre deux de vos courtiers** pendant la période répartissent leur résultat : la ligne du courtier émetteur conserve ce qu’ils ont fait jusqu’à leur arrivée, celle du courtier récepteur ce qu’ils ont fait ensuite ; le total ne change pas.

??? tip "🙈 Masquer les montants — ce que le graphique montre encore"

    Lorsque **Masquer les montants** est activé (le bouton en forme d’œil dans la barre supérieure), les montants et l’axe du graphique deviennent `•••`, comme dans `+€•••`. Les signes, les devises, les pourcentages, les longueurs de barres et les couleurs restent, vous voyez donc toujours qui a gagné ou perdu, et combien par rapport aux autres. Voir [Mode confidentialité](../settings/preferences.md#privacy-mode).

---

## 🔬 Analyse des lots (FIFO / LIFO) {: #fifo-lots-analysis }

Quels achats composent une position, où sont-ils détenus, et comment chacun a-t-il évolué ? L’**Analyse des lots** répond lot par lot : chaque achat ouvre un *lot*, et chaque vente clôt les lots ouverts dans l’ordre de la méthode que vous choisissez dans l’en-tête du panneau :

- **FIFO** (First-In, First-Out) : le lot ouvert le **plus ancien** d’abord. Le panneau s’ouvre en FIFO.
- **LIFO** (Last-In, First-Out) : le lot ouvert le **plus récent** d’abord — la méthode que le droit italien nomme pour le régime fiscal auto-déclaré (voir [Fiscalité](../../financial-theory/fundamentals/taxation.md#italy)).

Le basculement est instantané et n’est pas enregistré : le panneau s’ouvre en FIFO la fois suivante. Les lots sont les mêmes dans les deux méthodes, donc les lots que vous avez sélectionnés le restent ; ce qui change, c’est le lot que chaque vente a clôturé, et les chiffres qui en découlent — quantité ouverte, P&L réalisé, valeur et rendement. Au sein d’une même journée, les achats comptent avant les ventes, dans les deux méthodes.

Lorsque la position comporte des [**Récompenses**](../../financial-theory/instruments/transaction-types/reward.md) (staking, airdrops), chacune ouvre un lot propre à sa valeur à la réception, et l’en-tête du panneau affiche un sélecteur, **Récompenses séparées** / **Récompenses dans les lots** : il n’apparaît que lorsque le périmètre du panneau contient au moins une Récompense. **Récompenses dans les lots** lit les mêmes transactions d’une autre façon : les unités de chaque récompense rejoignent, proportionnellement, les lots détenus la veille, sans coût et sans revenu comptabilisé, de sorte que chaque lot montre ce que ses unités vous ont réellement coûté en comptant les récompenses qu’elles ont produites. Une récompense sans lot à rejoindre conserve le sien, à un coût nul, avec une note d’information. Le sélecteur fonctionne avec FIFO comme avec LIFO, n’est pas enregistré, et revient à **Récompenses séparées** lorsque vous ouvrez un autre actif ou changez les courtiers.

Choisissez **Analyser les lots** sur une position et le panneau s’ouvre, pour les courtiers de la page : votre filtre de courtiers sur le Tableau de bord, le courtier lui-même sur sa propre page. Sur le Tableau de bord, comme sur la page d’un courtier, il s’ouvre **sous les positions** : le tableau des positions et le graphique de rendement restent à l’écran. **Voir l’actif** (↗) ouvre l’actif ; **✕** ferme le panneau, et le bouton Retour du navigateur aussi.

<div class="lf-screenshot-carousel" data-carousel="carousel-fifo-lots-analysis" data-carousel-interval="6000" data-show-titles="true" style="margin: 1.5rem 0 2.5rem 0;">
  <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="dashboard" data-name="fifo-lots-panel" data-title="🔍 Vue d’ensemble" alt="Vue d’ensemble de l’analyse des lots FIFO">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="fifo-lots-wac-chart" data-title="📈 PRU / Prix de marché" alt="Graphique PRU et prix de marché">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="fifo-lots-gantt-chart" data-title="🕒 Durée de vie et conservation des lots" alt="Diagramme de Gantt de la durée de vie et de la conservation des lots">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="fifo-lots-table" data-title="📋 Tableau unifié des lots" alt="Tableau unifié des lots">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="fifo-lots-comparison-chart" data-title="💰 Comparaison des valeurs" alt="Graphique de comparaison des valeurs">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="fifo-lots-comparison-chart-return" data-title="📊 Comparaison des rendements" alt="Graphique de comparaison des rendements">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="fifo-lots-custody-modal" data-title="🧾 Détail du lot (modale)" alt="Modale de détail du lot">
</div>

**Comment les blocs fonctionnent ensemble**

- **Une seule sélection** : cliquez sur les bulles, les barres ou les lignes du tableau pour sélectionner des lots ; si aucun n’est sélectionné, tous les lots visibles comptent. **Ouverts / Clôturés**, sur la chronologie, filtre chaque bloc. La sélection survit à un basculement entre **FIFO** et **LIFO**, même pour un lot que le filtre masque dans une méthode.
- **Double-cliquez pour naviguer** : d’un marqueur du graphique vers les lots de cette transaction, d’une barre de la chronologie vers sa ligne du tableau, et inversement.
- **Montants complets du courtier** : chez un courtier que vous détenez en copropriété, votre part n’est pas appliquée ici, contrairement aux cartes KPI et aux Détentions.

🔗 **Théorie** : [Moteur FIFO](../../financial-theory/technical-analysis/performance-metrics/fifo-engine/index.md) · [Analyse des lots FIFO](../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis.md) · [Appariement FIFO](../../financial-theory/instruments/transaction-types/buy-sell.md#fifo-matching) · [Fiscalité](../../financial-theory/fundamentals/taxation.md)

### 💹 1. PRU / Prix de marché

Comment le prix se compare-t-il à ce que vous avez payé, et où en est chaque lot ?

**Indicateurs affichés**

- **Prix de marché** — en tirets lorsque LibreFolio l’estime à partir de votre dernière transaction → [Chaîne de prix de valorisation](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/nav.md#valuation-price-chain)
- **PRU** — une ligne par courtier, et une ligne **Combinée** en tirets lorsque l’actif se trouve chez plusieurs → [Prix de revient unitaire (PRU)](../../financial-theory/technical-analysis/performance-metrics/weighted-average-cost.md)
- **Bulles** — une par lot long, à son rendement total, parmi les marqueurs de vos transactions et paiements → [Analyse des lots FIFO](../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis.md)

**Comment le lire**

- **Abs / %** affiche les prix ou leur variation depuis le premier point ; **Auto / Depuis 0** définit le point de départ de l’axe.
- **La couleur de la bulle** est celle du courtier d’ouverture, sa **taille** la quantité du lot (**Abs**) ou sa valeur d’ouverture (**%**) ; une **bordure en tirets** signifie une valorisation au coût.
- **Un trou dans une ligne de PRU** correspond à un jour dont le PRU est inconnu : aucune moyenne erronée n’est tracée.
- **La ligne du prix de marché** couvre toute la période, y compris les jours sans lot ouvert : après que vous avez tout vendu, elle continue jusqu’à la date de fin.

### 🕒 2. Durée de vie et conservation des lots

Quand chaque lot était-il ouvert, et quel courtier le détenait ?

**Indicateurs affichés**

- **Barres** — une par lot, colorée selon le courtier qui le détient et aussi épaisse que la quantité détenue ; en violet en tirets pendant le transit, avec une voie par courtier après un transfert → [Moteur FIFO](../../financial-theory/technical-analysis/performance-metrics/fifo-engine/index.md)

**Comment le lire**

- **Ouverts / Clôturés** ne conserve que les lots ouverts, que les lots clôturés, ou les deux.
- **Une barre plus fine** a perdu une partie de sa quantité, par exemple à cause d’une vente partielle.
- **Cliquez** sur une barre pour sélectionner son lot, **double-cliquez** dessus pour trouver sa ligne dans le tableau.
- **Les marqueurs sur une barre** sont les événements du lot : ▲ achat, ▼ vente, ◆ transfert, **+** ajustement entrant, **×** ajustement sortant et │ division. Survolez un marqueur, touchez-le ou atteignez-le au clavier pour voir ce qui s’est passé, la date, la quantité (masquée par ••• en mode confidentialité) et le courtier : un transfert entre vos courtiers indique **De** et **Vers**, un transfert avec un courtier hors du panneau ne nomme que le courtier que vous consultez, et un point où plusieurs événements tombent le même jour les liste tous. Cliquez ou double-cliquez sur un marqueur comme sur sa barre.

### 📋 3. Tableau des lots

Chaque lot avec ses chiffres, selon le filtre et la sélection du panneau.

**Indicateurs affichés**

- **Date d’ouverture**, **P&L total**, **Rendement total**, **Annualisé**, **Valeur actuelle**, **Quantité ouverte** et **Conservation**, avec une ligne **Totaux** → [Analyse des lots FIFO](../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis.md)
- **Revenus** lorsqu’un lot en a reçu, et **Frais**, **Impôts**, **P&L net** et **Rendement net** lorsqu’un lot supporte des coûts → [Coûts et indicateurs nets](../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis.md#costs-and-net-metrics)

**Comment le lire**

- **Cliquez** sur une ligne pour la sélectionner, **double-cliquez** pour la retrouver dans la chronologie ; la couleur de la ligne est celle du courtier d’ouverture.
- **Le menu ⋮** propose **Voir le détail du lot**, **Aller au lot dans le Gantt**, **Aller à la transaction d’ouverture** et **Copier l’identifiant du lot** — une référence stable, pratique pour le support.
- **D’autres colonnes**, comme **Valeur d’ouverture**, attendent derrière l’icône en forme d’œil.
- **Récompenses** regroupées sur une ligne : lorsque deux lots ou plus chez un courtier ont été ouverts par des [Récompenses](../../financial-theory/instruments/transaction-types/reward.md), ils s’affichent sur une seule ligne, **N récompenses**, avec la première et la dernière date et les sommes de leurs chiffres ; son rendement est la somme de leur P&L sur la somme de leur coût. Cliquez dessus pour l’ouvrir ou la fermer : ouverte, ses lots suivent un par un, juste en dessous, quel que soit le tri. Sa case à cocher sélectionne tous ses lots pour les graphiques, et affiche un état mixte lorsque seulement certains sont sélectionnés. Avec **Récompenses dans les lots**, seules les récompenses qui ont conservé un lot propre sont regroupées. Chaque lot ouvert par une Récompense, regroupé ou seul, affiche une étiquette **Récompense** à côté de sa date. Avec **Récompenses dans les lots**, un lot qui a intégré des récompenses indique combien sous sa date : cliquez pour les lister, chacune avec son jour, son étiquette et les unités que le lot a intégrées.

### 💰 4. Comparaison valeur / rendement

Que valent les lots sélectionnés, et qu’ont-ils rapporté depuis leur ouverture ? Si aucun n’est sélectionné, le graphique couvre tous les lots visibles.

**Indicateurs affichés**

- **Valeur** — **Valeur résiduelle**, **Produit des ventes** et **Revenus cumulés** empilés jusqu’à la **Valeur globale**, face à la **Valeur d’ouverture** → [Analyse des lots FIFO](../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis.md)
- **Rendement** — le résultat depuis l’ouverture, en montant (**Abs**) ou en pourcentage (**%**) : un **Rendement agrégé**, plus une ligne par lot lorsque vous en comparez plusieurs

**Comment le lire**

- **Valeur globale supérieure à la valeur d’ouverture** : les lots ont gagné, ventes et revenus compris.
- **Une ligne en tirets** dans **Valeur** signifie que la valeur actuelle d’un lot est estimée au coût : son actif n’a aucun prix — ni prix de marché, ni achat ou vente, ni transfert dont le coût fait office de prix jusqu’à la date de fin.
- **Un début plat** : jusqu’au premier prix de l’actif — prix de marché, achat ou vente, ou coût d’un transfert qui l’a fait entrer avant tout le reste —, un lot, par exemple celui que vous avez reçu par un ajustement, est valorisé à ce qu’il vous a coûté, sans gain ni perte. Un jour dont le prix n’a pas de taux de change est quant à lui exclu.

### 🧾 5. Détail du lot

Toute l’histoire d’un lot. Ouvrez-la avec **Voir le détail du lot** (⋮) ou en cliquant sur sa cellule **Conservation**.

**Indicateurs affichés**

- **Résumé** — valeur d’ouverture et valeur actuelle, produit, **P&L FIFO**, **P&L total**, **Rendement total**, et **Rendement en trésorerie** lorsque le lot a reçu des revenus → [Analyse des lots FIFO](../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis.md)
- **Décomposition nette** — le P&L total moins les frais et impôts alloués au lot → [Coûts et indicateurs nets](../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis.md#costs-and-net-metrics)
- **Conservation actuelle** et **Historique** — où se trouve le lot maintenant, et chaque événement depuis son ouverture. Un transfert entre deux de vos courtiers s’affiche sur deux lignes, *A → En transit* et *En transit → B*, même lorsque les unités partent et arrivent le même jour

**Comment le lire**

- **Les quantités correspondent à la position complète du courtier**, comme l’indique l’icône ⓘ à côté.
- **Un transfert avec un courtier hors du panneau** compte comme des unités entrantes ou sortantes. Les unités reçues ouvrent un nouveau lot le jour de leur arrivée, au coût que porte le transfert. Les unités envoyées clôturent leurs lots le jour de leur départ, au prix de marché de ce jour, de sorte que le gain réalisé chez ce courtier est comptabilisé ici comme réalisé. L’Historique du lot étiquette ces mouvements **TRANSFERT+** et **TRANSFERT-**, et les graphiques les marquent comme des transferts — ◆ sur Durée de vie et conservation des lots, **Transfert entrant** et **Transfert sortant** sur les marqueurs de PRU / Prix de marché — sans nommer l’autre courtier. Pour suivre les lots d’origine tout au long du mouvement, ouvrez le panneau avec les deux courtiers (aucun filtre de courtier sur le Tableau de bord). Un transfert encore en route au dernier jour du panneau affiche ses unités comme en transit.
- **Aller à la transaction** ouvre la transaction de la ligne d’Historique que vous avez choisie — par défaut, celle d’ouverture.

??? warning "⚠️ Lorsque le panneau vous avertit"

    - **Une bannière repliée** liste ce qui manque — un taux, un prix, un coût d’achat — avec une puce par lot concerné qui mène à sa bulle. Corrigez les données manquantes comme pour la [bannière de qualité des données](index.md#data-quality-banner) : pour un taux de change, la bannière du panneau propose les mêmes boutons que celle du Tableau de bord — **Ajouter la paire** lorsque la paire n’est pas configurée, **Synchroniser les taux** lorsque ses taux manquent ou sont obsolètes — et le panneau, ainsi que le Tableau de bord, se mettent à jour une fois les taux disponibles. Chaque méthode a sa propre bannière : avec des lots dans deux devises, un taux peut manquer dans une méthode et pas dans l’autre. La bannière repliée liste aussi les revenus et coûts qu’aucun lot n’a pu prendre — un dividende versé après la vente de tous les lots, par exemple —, chacun avec son propre montant et sa date.
    - **Un message rouge** signifie que les quantités ou les transferts de certaines transactions de l’actif ne s’additionnent pas, ses lots ne peuvent donc pas être reconstruits. Il liste chaque transaction à corriger avec son jour, son courtier, ce qui ne va pas et un bouton **Aller à la transaction**. Pendant ce temps, le panneau masque les lots, leur chronologie et la comparaison, et le premier graphique ne conserve que ses lignes de **PRU** et le **Prix de marché**. Corrigez ces transactions et les lots réapparaissent.
    - **Valorisé au coût** : les jours précédant le premier prix de l’actif — aucun prix de marché, aucun achat ou vente, aucun transfert dont le coût fait office de prix —, ses lots sont valorisés à ce qu’ils ont coûté, sans gain ni perte de marché, et la bannière nomme ces jours. Sans aucun prix jusqu’à la date de fin, la bulle du lot a une bordure en tirets.

---

## 🔗 Voir aussi

- 💰 **[Cartes KPI](kpi-cards.md)** — les mêmes résultats pour l’ensemble du portefeuille
- 💸 **[Transactions](../transactions/index.md)** — l’onglet **Transactions** du Tableau de bord liste les opérations de la plage et des courtiers sélectionnés
- 🛠️ **[Détails techniques](../../developer/frontend/pages/index.md#dashboard)** — pour les développeurs : le fonctionnement interne de l’onglet Positions et du panneau des lots

---

*[⬅️ Retour à la vue d’ensemble du Tableau de bord](index.md)*

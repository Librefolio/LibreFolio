# 📊 Métriques de risque

Les métriques de risque fournissent des **mesures quantitatives** du risque d'un portefeuille. Chaque métrique saisit un aspect différent de l'incertitude, et aucune métrique prise isolément ne raconte toute l'histoire. L'utilisation conjointe de plusieurs métriques donne une vue complète du risque d'un portefeuille.

---

## 🧭 Les quatre questions {: #the-four-questions }

Chaque page de cette section a pour but de répondre à l'une des quatre questions, ou de décrire l'autre face de la première question — comment une série évolue lorsqu'elle ne baisse pas. Une métrique justifie sa place en répondant à l'une d'elles ; deux pages transversales expliquent comment les réponses sont calculées et dans quelle mesure on peut leur faire confiance. Les deux tableaux ci-dessous comparent côte à côte les quatre métriques les plus connues de cette section et suggèrent quand recourir à chacune.

### 📉 Combien cela peut-il faire perdre ? {: #how-much-can-it-hurt }

| Métrique | Ce à quoi elle répond |
|--------|-----------------|
| **[Perte maximale](max-drawdown.md)** | La plus forte baisse entre un sommet et un creux de la courbe de rendement composé avant un nouveau sommet — la pire chute qu'un investisseur aurait réellement vécue. |
| **[Repli actuel](current-drawdown.md)** | Dans quelle mesure un portefeuille se situe actuellement sous son propre sommet historique, par opposition à la pire chute qu'il ait jamais subie. |
| **[Repli à risque](drawdown-at-risk.md)** | Le repli à risque applique l'idée de quantile aux replis plutôt qu'aux rendements : c'est la profondeur de repli qui ne devrait pas être dépassée à un niveau de confiance choisi. |
| **[Repli à risque conditionnel](conditional-drawdown-at-risk.md)** | Le repli à risque conditionnel fait la moyenne des replis qui ont effectivement franchi le seuil du repli à risque, répondant à la question de savoir jusqu'où va la chute une fois ce point dépassé. |
| **[Indice d'Ulcer](ulcer-index.md)** | L'indice d'Ulcer combine la profondeur de la chute d'un portefeuille et la durée pendant laquelle il reste bas, de sorte qu'une baisse modérée qui persiste peut obtenir un score pire qu'une baisse brutale qui se rétablit rapidement. |
| **[Valeur à risque](value-at-risk/index.md)** | Une question volontairement étroite : sur un horizon donné et à un niveau de confiance choisi, quelle est la perte qui ne devrait pas être dépassée ? |
| **[VaR conditionnelle](conditional-value-at-risk.md)** | Elle prend le relais exactement là où la valeur à risque s'arrête : la perte moyenne dans les cas où le seuil de la valeur à risque a effectivement été franchi. |
| **[Pire réalisation](worst-realization.md)** | Le rendement d'une seule période le plus défavorable effectivement observé dans l'historique disponible — un fait observé plutôt qu'une estimation. |

*Les cinq premières lisent le **chemin** réellement emprunté par le portefeuille ; les trois dernières lisent la **distribution** de ses rendements. Mélangez l'ordre de ces rendements et les trois dernières restent inchangées, tandis que les cinq premières peuvent changer complètement.*

L'onglet Risque du Tableau de bord pose la même question dans [un bloc à part](../../../user/dashboard/risk/hurt.md) :

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-hurt" alt="Le bloc « Quel mal cela peut-il faire ? » de l'onglet Risque du Tableau de bord"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 📈 Comment évolue-t-il ? {: #how-does-it-move }

Les pendants positifs des mesures ci-dessus, observés sur les mêmes jours : les meilleurs moments de la période et à quoi ressemblait une journée ordinaire.

| Métrique | Ce à quoi elle répond |
|--------|-----------------|
| **[La forme des jours](return-shape.md)** | Le meilleur jour, la meilleure période de 30 jours et la plus forte progression ; la part de jours positifs, la performance moyenne des jours de hausse et des jours de baisse, et la plus longue série positive ; de combien la série se situait en moyenne sous son sommet ; combien ses queues sont épaisses ; et dans quels cas chacun de ces éléments est vide. |
| **[Gains contre pertes (Oméga)](omega-ratio.md)** | Pour chaque euro perdu en dessous du taux sans risque, combien ont été gagnés au-dessus — le chiffre phare du bloc, à lire par rapport à 1×. |

L'onglet Risque du Tableau de bord pose la même question dans [un bloc à part](../../../user/dashboard/risk/move.md) :

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-move" alt="Le bloc « Comment évolue-t-il ? » de l'onglet Risque du Tableau de bord"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 🧩 Suis-je diversifié ? {: #am-i-diversified }

| Métrique | Ce à quoi elle répond |
|--------|-----------------|
| **[Corrélation](correlation.md)** | Comment les positions évoluent les unes par rapport aux autres, ce qui explique pourquoi la diversification dépend de la manière dont les positions se comportent ensemble plutôt que de leur nombre. |
| **[Contribution au risque](risk-contribution.md)** | Comment le risque total du portefeuille est imputé aux différentes positions — ce que chaque position apporte n'est généralement pas la même chose que la part du portefeuille qu'elle représente. |
| **[Concentration](concentration.md)** | Dans quelle mesure le poids d'un portefeuille est concentré sur quelques positions, ce qui donne une lecture qu'un simple décompte des positions ne peut pas fournir. |

L'onglet Risque du Tableau de bord pose la même question dans [un bloc à part](../../../user/dashboard/risk/diversification.md) :

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-diversification" alt="Le bloc « Suis-je aussi diversifié que je le crois ? » de l'onglet Risque du Tableau de bord"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### ⚖️ Suis-je rémunéré pour le risque ? {: #am-i-paid-for-the-risk }

| Métrique | Ce à quoi elle répond |
|--------|-----------------|
| **[Volatilité](volatility.md)** | La dispersion des rendements — l'ampleur des fluctuations de valeur, et la brique de base de presque toutes les autres métriques de risque. |
| **[Ratio de Sharpe](sharpe-ratio.md)** | Combien de rendement excédentaire a été obtenu par unité de volatilité totale. |
| **[Ratio de Sortino](sortino-ratio.md)** | La même comparaison, avec uniquement la volatilité à la baisse au dénominateur. |
| **[Bêta et rendement actif](beta-active-return.md)** | Dans quelle mesure un portefeuille tend à suivre son indice de référence, et quelle part du résultat l'indice de référence n'explique pas. |
| **[Sélection de l'indice de référence](benchmark-selection.md)** | Chaque chiffre relatif à un indice de référence hérite de l'indice par rapport auquel il a été mesuré ; le choix de la comparaison fait donc lui-même partie du verdict. |

L'onglet Risque du Tableau de bord pose la même question dans [un bloc à part](../../../user/dashboard/risk/paid.md) :

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-paid" alt="Le bloc « Suis-je payé pour ce risque ? » de l'onglet Risque du Tableau de bord"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 🎲 Et si… ? {: #what-if }

| Métrique | Ce à quoi elle répond |
|--------|-----------------|
| **[Rejeu historique](historical-replay/index.md)** | Ce que les mouvements d'un épisode réel du passé feraient au portefeuille tel qu'il est composé aujourd'hui. |
| **[Choc hypothétique](hypothetical-shock.md)** | Remplace l'épisode historique par un épisode choisi, ce qui permet de tester un scénario que l'historique disponible n'a jamais contenu. |
| **[Modes de simulation](simulation-modes/index.md)** | Chaque mode repose sur ses propres hypothèses, et ces hypothèses déterminent autant ce que ses résultats ne peuvent pas dire que ce qu'ils peuvent dire. |

L'onglet Risque du Tableau de bord pose la même question dans [un bloc à part](../../../user/dashboard/risk/what-if.md) :

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-whatif" alt="Le bloc « Que se passe-t-il si… ? » de l'onglet Risque du Tableau de bord"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 🔧 Méthode {: #method }

| Page | Ce à quoi elle répond |
|------|-----------------|
| **[Annualisation observée](observed-annualization.md)** | Comment un chiffre par période devient un chiffre annuel, le nombre de périodes dans une année étant mesuré à partir des données plutôt que supposé à l'avance. |
| **[Qualité des données](data-quality/index.md)** | Un chiffre de risque ne vaut que ce que valent les observations qui le sous-tendent ; la quantité et la fraîcheur des données sous-jacentes font donc partie de la lecture du résultat. |

---

## 📋 Vue d'ensemble comparative {: #comparative-overview }

| Métrique | Ce qu'elle mesure | Formule | Plage de valeurs | Détails |
|--------|-----------------|---------|-------|---------|
| **[Ratio de Sharpe](sharpe-ratio.md)** | Rendement ajusté du risque (vol. totale) | $\frac{R_p - R_f}{\sigma_p}$ | $(-\infty, +\infty)$ | [📖](sharpe-ratio.md) |
| **[Ratio de Sortino](sortino-ratio.md)** | Rendement ajusté du risque (baisse uniquement) | $\frac{R_p - R_f}{\sigma_d}$ | $(-\infty, +\infty)$ | [📖](sortino-ratio.md) |
| **[Perte maximale](max-drawdown.md)** | Pire baisse entre un sommet et un creux | $\frac{Trough - Peak}{Peak}$ | $[-100\%, 0\%]$ | [📖](max-drawdown.md) |
| **[Volatilité](volatility.md)** | Dispersion des rendements | $\sigma = \sqrt{\text{Var}(R)}$ | $[0, +\infty)$ | [📖](volatility.md) |

---

## 🔑 Quand utiliser chaque métrique {: #when-to-use-each-metric }

| Scénario | Métrique recommandée | Pourquoi |
|----------|-------------|-----|
| Comparer deux fonds | **Ratio de Sharpe** | Normalise le rendement par le risque total |
| Distributions de rendements asymétriques | **Ratio de Sortino** | Ne pénalise que la volatilité à la baisse |
| Planification du pire scénario | **Perte maximale** | Montre le point de douleur maximal |
| Évaluation générale du risque | **Volatilité** | Fondement de toutes les autres métriques |
| Optimisation de portefeuille | **Les quatre** | Chacune capture une dimension différente |

---

## ⚠️ Pièges courants {: #common-pitfalls }

!!! warning "Limites"

    - **Les métriques historiques ≠ le risque futur** : la volatilité passée peut ne pas prédire la volatilité future
    - **Hypothèse de distribution normale** : les ratios de Sharpe et de Sortino supposent que les rendements sont à peu près normaux ; les rendements financiers ont des queues épaisses
    - **Sensibilité à la fenêtre d'observation** : les métriques changent sensiblement selon la fenêtre temporelle
    - **Dépendance à l'indice de référence** : les ratios de Sharpe et de Sortino, le ratio Oméga et la semi-déviation dépendent du taux sans risque, qui évolue dans le temps alors que LibreFolio applique un taux fixe sur toute la fenêtre — voir [Le taux sans risque](sharpe-ratio.md#risk-free-rate)

---

## 🔗 Voir aussi {: #related }

- 🔀 **[Diversification](../../portfolio-theory/diversification.md)** — Comment la réduction du risque fonctionne mathématiquement
- ⚖️ **[Allocation d'actifs](../../portfolio-theory/asset-allocation.md)** — Utiliser les métriques de risque pour guider l'allocation
- 📈 **[Rendements et taux de croissance](../../fundamentals/returns.md)** — Le volet « rendement » du couple risque-rendement

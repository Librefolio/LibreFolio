# 🔍 Positions et analyse

L'onglet **Positions** montre ce que vous détenez, ce que chaque position a rapporté sur la période et, à un clic, les lots
derrière n'importe quelle position. La page de chaque courtier comporte le même onglet, pour ce courtier uniquement, avec
les mêmes paramètres du tableau.

---

## 🎛️ Choisir une vue

Trois interrupteurs se trouvent au-dessus du tableau ; sur un téléphone, ils occupent leur propre ligne, sous le titre.

- **Portefeuille / Période** : ce que vous détenez, ou ce que chaque position a rapporté sur la période.
- **Global / Courtier** (le globe et la mallette) : une ligne par actif, ou une ligne par actif et par courtier.
- **Tableau / Carte** (les deux icônes) : un tableau ou un graphique.

Dans un tableau, **l'icône en forme d'œil** affiche, masque ou réordonne les colonnes, et **Réinitialiser la disposition**
les rétablit. Le badge **Tout voir** ouvre la page Actifs. LibreFolio mémorise vos choix sur cet appareil.

Pour explorer une position, ouvrez son menu **⋮** dans un tableau, ou faites un clic droit dessus dans n'importe quelle vue
(sur un téléphone, appuyez longuement sur sa ligne) :

- **Analyser les Lots** ouvre l'[analyse des lots](lots.md) sous les positions ;
- **Voir l'Actif** ouvre la page de l'actif.

### 🌐 Global ou Courtier {: #global-or-broker }

Lorsqu'un même actif est détenu chez deux courtiers ou plus, **Courtier** (la valeur par défaut) affiche une ligne par
courtier, et **Global** une seule ligne pour l'actif. L'interrupteur n'apparaît que lorsque le tableau de bord affiche deux
courtiers ou plus.

Une ligne **Global** est la **somme de ses courtiers** : chaque courtier conserve son propre coût d'achat, ses lots et ses
ventes.

- **La quantité, la valeur, le P&L, le Δ1, les revenus et les coûts** sont additionnés.
- **Les pourcentages sont calculés à partir des sommes**, jamais par une moyenne.
- Le **PMC** est le coût total divisé par la quantité totale ; le **Rendement sur coût**, les revenus des courtiers divisés par
  le coût total.
- **La colonne Courtier** affiche les icônes des courtiers qui détiennent l'actif ; survolez-les pour voir leurs noms.
- **Le graphique Rendement des positions** trace une ligne par actif.

!!! example "Un pourcentage calculé à partir des sommes"

    Une position est à +10 % sur 1 000 € chez un courtier et à −10 % sur 9 000 € chez un autre. En **Global**, elle est
    à **−8 %** (−800 € sur 10 000 €), et non à 0 %.

!!! example "Une vente conserve le coût de son courtier"

    Vous achetez 10 à 100 € chez un courtier et 10 à 200 € chez un autre, puis vendez 5 à 250 € chez le second. En
    **Période**, la vente réalise +250 €, et non les +750 € qu'une file unique donnerait.

!!! note "Comptes imposables au Canada"

    Pour l'impôt canadien, le coût d'un placement (*prix de base rajusté*) est une moyenne unique sur tous vos comptes
    imposables, quel que soit le courtier. **Global** affiche cette moyenne seulement jusqu'à la première vente : ensuite,
    chaque vente utilise le coût de son propre courtier. Après la vente ci-dessus, il reste 2 000 € pour 15 unités dans
    **Global** ; la règle canadienne donne 2 250 €.

    LibreFolio ne calcule pas vos impôts. Consultez le guide officiel sur les gains en capital ([anglais](https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/t4037/capital-gains.html),
    [français](https://www.canada.ca/fr/agence-revenu/services/formulaires-publications/publications/t4037/gains-capital.html))
    et un [exemple détaillé avec deux courtiers](https://mycostbase.ca/blog/pooled-adjusted-cost-base-multiple-brokerages/) (en anglais).

Un transfert entre deux courtiers, lorsque vous le voyez, ne fait rien sortir de l'actif.

---

## 📋 Positions — ce que vous détenez {: #holdings }

Ce que vous détenez à la date de fin, sous forme de tableau ou de carte.

<div class="lf-screenshot-carousel" data-carousel="carousel-positions-holdings" data-carousel-interval="5000" data-show-titles="true" style="margin: 1.5rem 0 2.5rem 0;">
  <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="dashboard" data-name="positions-holdings-table" data-title="📋 Tableau" alt="L'onglet Positions sur Portefeuille, vue tableau : une ligne par actif et par courtier avec ses colonnes de valeur, de poids, de P&L et de rendement">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="positions-holdings-map" data-title="🗺️ Carte" alt="L'onglet Positions sur Portefeuille, vue carte">
</div>

Les colonnes, le rendement sur coût et comment les lire : [Positions](holdings.md). Le rendement de chaque position par
rapport au portefeuille : [Rendement des positions](return-chart.md).

## 📈 Période — ce que chaque position a rapporté {: #performance }

Ce que chaque position a rapporté sur la période, sous forme de tableau ou de graphique.

<div class="lf-screenshot-carousel" data-carousel="carousel-positions-period" data-carousel-interval="5000" data-show-titles="true" style="margin: 1.5rem 0 2.5rem 0;">
  <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="dashboard" data-name="positions-performance-table" data-title="📈 Tableau" alt="L'onglet Positions sur Période, vue tableau : une ligne par position de la période avec son P&L période réparti entre variation non réalisée, ventes, revenus et frais">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="positions-performance-map" data-title="📊 Carte" alt="L'onglet Positions sur Période, vue carte">
</div>

Les colonnes, et ce qui n'appartient à aucune position : [Période](period.md).

## 🔬 Analyse des lots (FIFO / LIFO) {: #fifo-lots-analysis }

Les lots derrière une position, en FIFO ou en LIFO.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="fifo-lots-panel" alt="Le panneau Analyse des lots d'un actif : ses avertissements repliés en haut, le graphique Coût moyen / Prix du marché avec une bulle par lot, et, en dessous, les barres de durée de vie et de conservation des lots" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Comment l'ouvrir et choisir la méthode : [Analyse des lots](lots.md) ; ce que montre chacun de ses
[cinq blocs](lot-blocks.md).

---

## 🔗 Voir aussi

- 💰 **[Cartes KPI](../kpi-cards.md)** — les mêmes résultats pour l'ensemble du portefeuille
- 💸 **[Transactions](../../transactions/index.md)** — l'onglet **Transactions** du tableau de bord liste les opérations de
  la plage sélectionnée et des courtiers sélectionnés
- 🛠️ **[Détails techniques](../../../developer/frontend/pages/index.md#dashboard)** — pour les développeurs : le
  fonctionnement interne de l'onglet Positions et du panneau des lots

---

*[⬅️ Retour à la vue d'ensemble du tableau de bord](../index.md)*

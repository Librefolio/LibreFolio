# 🔍 Positions et analyse

L’onglet **Positions** montre ce que vous détenez, ce que chaque position a gagné sur la période et, à un clic, les lots derrière n’importe quelle position, en FIFO ou LIFO. La page de chaque courtier dispose du même onglet pour ce courtier seul, avec les mêmes réglages de tableau.

- 📋 **[Détentions](holdings.md)** — ce que vous possédez à la date de fin
- 📈 **[Période](period.md)** — ce que chaque position a gagné sur la période
- 🔬 **[Analyse des lots](lots.md)** — les lots derrière une position, en FIFO ou LIFO

<div class="lf-screenshot-carousel" data-carousel="carousel-positions-views" data-carousel-interval="6000" data-show-titles="true" style="margin: 1.5rem 0 2.5rem 0;">
  <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="dashboard" data-name="positions-holdings-table" data-title="📋 Portefeuille (Tableau)" alt="Vue tableau du portefeuille">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="positions-holdings-map" data-title="🗺️ Portefeuille (Carte / Treemap)" alt="Vue carte du portefeuille">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="positions-performance-table" data-title="📈 Période (Tableau)" alt="Vue tableau de la période">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="positions-performance-map" data-title="📊 Période (Carte / Graphique)" alt="Vue carte de la période">
</div>

---

## 🎛️ Choisir une vue

- **[Portefeuille](holdings.md) / [Période](period.md)** bascule entre ce que vous détenez et ce que chaque position a gagné ; **[Global / Courtier](#global-or-broker)** (le globe et la mallette) entre une ligne par actif et une ligne par actif et courtier ; **Tableau / Carte** (les deux icônes) entre un tableau et un graphique. Sur téléphone, les trois se placent sur une ligne à part, sous le titre.
- **L’icône en forme d’œil** (dans Tableau) affiche, masque ou réordonne les colonnes ; **Réinitialiser la disposition** les restaure. Le badge **Tout voir** ouvre la page Actifs.
- **Pour approfondir une position**, ouvrez son menu **⋮** dans un tableau, ou faites un clic droit dessus dans n’importe quelle vue (sur téléphone, maintenez sa ligne enfoncée dans un tableau) : **Analyser les lots** ouvre l’[Analyse des lots](lots.md) sous les positions (sur le Tableau de bord comme sur la page d’un courtier), **Voir l’actif** la page de l’actif.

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

Ce que vous détenez à la date de fin, avec le rendement sur coût : [Détentions — ce que vous détenez](holdings.md). Le rendement de chaque position face au portefeuille : [Rendement des positions](return-chart.md).

## 📈 Période — ce que chaque position a rapporté {: #performance }

Ce que chaque position a gagné sur la période : [Période — ce que chaque position a rapporté](period.md).

## 🔬 Analyse des lots (FIFO / LIFO) {: #fifo-lots-analysis }

Les lots derrière une position, en FIFO ou LIFO : [Analyse des lots (FIFO / LIFO)](lots.md), et [ses cinq blocs](lot-blocks.md).

## 🔗 Voir aussi

- 💰 **[Cartes KPI](../kpi-cards.md)** — les mêmes résultats pour l’ensemble du portefeuille
- 💸 **[Transactions](../../transactions/index.md)** — l’onglet **Transactions** du Tableau de bord liste les opérations de la plage et des courtiers sélectionnés
- 🛠️ **[Détails techniques](../../../developer/frontend/pages/index.md#dashboard)** — pour les développeurs : le fonctionnement interne de l’onglet Positions et du panneau des lots

---

*[⬅️ Retour à la vue d’ensemble du Tableau de bord](../index.md)*

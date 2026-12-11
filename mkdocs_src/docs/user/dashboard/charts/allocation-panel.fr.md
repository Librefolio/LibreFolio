# 🥧 Panneau de l'allocation {: #allocation-panel }

Le panneau **Allocation des actifs** montre comment votre portefeuille se répartit, aujourd'hui et au fil du temps. Choisissez une dimension avec les boutons **Type**, **Secteur**, **Zone** et **Actif**, chacun accompagné de son icône (la même que dans l'[onglet Allocation](../allocation.md#dimensions-and-views)) : quand la carte est trop étroite pour les noms, seules les icônes restent, et s'arrêter sur l'une d'elles, ou un appui long, affiche son nom. Choisissez une vue avec les deux boutons du coin supérieur droit : le camembert pour **Maintenant**, le graphique en aires pour **Historique**.

<div class="lf-screenshot-carousel" data-carousel="carousel-alloc" data-carousel-interval="5000" data-show-titles="true" style="margin: 1.5rem 0 2.5rem 0;">
  <div class="lf-screenshot-carousel-item is-active alloc-crop-container" data-title="Type (actuel)" alt="Allocation par Type — Actuelle">
     <img class="gallery-img" data-category="dashboard" data-name="allocation-type-now" alt="Allocation par Type — Actuelle">
  </div>
  <div class="lf-screenshot-carousel-item alloc-crop-container" data-title="Secteur (actuel)" alt="Allocation par Secteur — Actuelle">
     <img class="gallery-img" data-category="dashboard" data-name="allocation-sector-now" alt="Allocation par Secteur — Actuelle">
  </div>
  <div class="lf-screenshot-carousel-item alloc-crop-container" data-title="Zone (actuelle)" alt="Allocation par zone géographique — Actuelle">
     <img class="gallery-img" data-category="dashboard" data-name="allocation-geo-now" alt="Allocation par zone géographique — Actuelle">
  </div>
  <div class="lf-screenshot-carousel-item alloc-crop-container" data-title="Type (historique)" alt="Historique de l'allocation par Type">
     <img class="gallery-img" data-category="dashboard" data-name="allocation-type-history" alt="Historique de l'allocation par Type">
  </div>
  <div class="lf-screenshot-carousel-item alloc-crop-container" data-title="Secteur (historique)" alt="Historique de l'allocation par Secteur">
     <img class="gallery-img" data-category="dashboard" data-name="allocation-sector-history" alt="Historique de l'allocation par Secteur">
  </div>
  <div class="lf-screenshot-carousel-item alloc-crop-container" data-title="Zone (historique)" alt="Historique de l'allocation par zone géographique">
     <img class="gallery-img" data-category="dashboard" data-name="allocation-geo-history" alt="Historique de l'allocation par zone géographique">
  </div>
</div>

## 🗂️ Quatre dimensions

| Dimension | Ce qu'elle montre |
|-----|--------------|
| **Type** | Ce qu'est chaque position détenue — son [type d'actif](../../../financial-theory/instruments/asset-types/index.md), comme Action, ETF, Obligation, Fonds ou Crypto — plus **Liquidités** pour votre trésorerie. Les sous-types comptent avec leur [famille](../../../financial-theory/instruments/asset-types/index.md#families-and-subtypes), comme un **ETF actions** avec vos autres ETF. |
| **Secteur** | Secteur d'activité : 💻 Technologie, 🏦 Finance, 💊 Santé, etc. |
| **Zone** | Où vos actifs sont investis, pays par pays, selon la distribution géographique de chaque actif |
| **Actif** | Le poids de chaque actif pris individuellement : une part par actif, avec **Liquidités** pour votre trésorerie. Voir [Actif](#allocation-by-asset). |

## 🕰️ Maintenant et Historique

- **Maintenant** — l'allocation au dernier jour de la plage sélectionnée : un diagramme en anneau pour **Type**, **Secteur** et **Actif**, une carte du monde pour **Zone**. Survolez une part ou un pays pour obtenir son pourcentage et son montant ; par type, l'infobulle affiche aussi le type d'actif sous forme de badge (Liquidités, votre trésorerie, n'en a pas). Par type, le diagramme peut comporter [deux anneaux](#allocation-type-rings).
- **Historique** — un graphique en aires empilées à 100 % montrant l'évolution de l'allocation au fil du temps, pratique pour voir le rééquilibrage. Par type, chaque famille forme une aire ; survoler une date liste ses sous-types, comme *ETF générique* et *ETF actions*.

Le panneau mémorise la vue et l'onglet dans ce navigateur, pour chaque utilisateur, et les partage avec les pages de courtier.

Pour n'examiner qu'une partie de votre portefeuille, avec des filtres, un tableau et une matrice des classes par dimension, cliquez sur le badge **Analyser** à droite du panneau : il termine la rangée des onglets quand le panneau est assez large, sinon il se place avant les boutons de vue. Il ouvre l'[onglet Allocation](../allocation.md).

## 🧩 Actif {: #allocation-by-asset }

Quels actifs individuels pèsent le plus ? **Actif** décompose le portefeuille actif par actif plutôt que par catégorie.

- **Maintenant** — un camembert avec le poids de chaque actif au dernier jour de la plage sélectionnée. Chaque part affiche l'icône de son actif — la sienne, ou celle de son type quand il n'en a pas ou qu'elle ne peut pas être chargée ; la trésorerie affiche celle des Liquidités. Il n'y a pas de légende : survolez une part pour lire le type d'actif, sous forme de badge, puis le nom, le pourcentage et le montant.
- **Historique** — l'évolution de la distribution par actif au fil du temps. **Les positions clôturées sont incluses**, un actif que vous avez vendu apparaît donc encore les jours où vous le déteniez.
- **Les couleurs** suivent le poids d'aujourd'hui : l'actif le plus lourd reçoit la première couleur, puis les autres par ordre de poids, puis les actifs clôturés, le plus récemment clôturé en premier. Le camembert, l'historique et les lignes du [Rendement des positions](../positions/return-chart.md) utilisent la même couleur pour le même actif.

## 🍩 Deux anneaux par type {: #allocation-type-rings }

Dès que vous détenez un actif doté d'un sous-type, comme un **ETF actions** ou un **Crowdfunding immobilier**, le diagramme en anneau **Maintenant** de **Type** dessine deux anneaux :

- **Anneau intérieur** — une part par famille, avec son icône quand la place le permet : tous vos ETF (l'**ETF** générique et tous ses sous-types) ensemble, **Crowdfund** avec **Crowdfunding immobilier**, et tous les autres types, y compris **Liquidités**, chacun de son côté. Ce sont les familles que le [menu Type](../../assets/create-edit/index.md#choosing-the-asset-type) de l'actif regroupe.
- **Anneau extérieur** — plus fin et détaché, il décompose chaque famille comportant un sous-type en ses membres, dans des nuances de la couleur de la famille, avec un libellé là où il y a de la place. Le membre générique s'appelle *ETF générique* ou *Crowdfund générique*.
- **Survolez** une part pour obtenir son pourcentage et son montant ; sur l'anneau extérieur, une dernière ligne commençant par **↳** donne le pourcentage de toute la famille.
- **La légende** ne liste que les familles : cliquer sur l'une d'elles masque ses parts sur les deux anneaux.

Sans aucun sous-type, le diagramme en anneau conserve un seul anneau.

## 💵 La trésorerie en tant que Liquidités

Votre trésorerie constitue la part **Liquidités** de **Type**, **Secteur** et **Actif** ; la carte **Zone** l'exclut, car la trésorerie n'appartient à aucun pays. Avec le filtre de courtier activé, le panneau n'affiche que les actifs et la trésorerie des courtiers sélectionnés.

## ➖ Trésorerie négative {: #allocation-negative-cash }

Le pourcentage de chaque part est son montant divisé par la somme de toutes les parts, trésorerie comprise ; une trésorerie négative modifie donc les pourcentages :

- **Trésorerie sous zéro, actifs au-dessus** — par exemple 1 500 € d'actions avec une trésorerie à −500 € en découvert : les parts totalisent 1 000 €, donc **Liquidités** affiche −50 % et les actions 150 %. Les pourcentages totalisent toujours 100 %.
- **Plus rien à répartir** — quand les parts totalisent zéro ou moins, aucune part n'a de pourcentage : 500 € d'actions achetées avec un découvert de −500 €, ou un portefeuille que vous avez vidé, dont l'unique part est **Liquidités** à zéro. Chaque part affiche `—` au lieu d'un pourcentage et conserve son montant, et le graphique n'a rien à tracer et le dit. Dans **Historique**, un jour où les parts totalisent zéro ou moins n'a pas de pourcentages non plus.
- **Un minuscule reliquat** de 0,00001 unité ou moins, qu'une vente de presque toutes les unités peut laisser, n'est pas une position : il n'a pas de part.

---

## 🔗 Voir aussi

- 💰 **[Cartes KPI](../kpi-cards.md)** — Valeur nette, P&L période, Rendements
- 💼 **[NAV / Valeur nette](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/nav.md)**
- 💸 **[Capital versé et P&L total](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital/index.md)**
- 📈 **[TWRR](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md)** · **[MWRR](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/mwrr.md)** · **[Effet timing](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/timing-effect.md)**
- 🛠️ **[Fonctionnement interne des graphiques](../../../developer/frontend/components/charts/index.md)** — pour les développeurs : comment ces graphiques sont construits

---

*[⬅️ Retour à la vue d'ensemble du tableau de bord](../index.md)*

# 📊 Graphiques

Sous les cartes KPI, le graphique **Croissance du portefeuille** et le panneau **Allocation des actifs** montrent le parcours de votre portefeuille et sa composition. Les deux suivent la plage temporelle et le filtre de courtier du tableau de bord, et la page d'un courtier les affiche pour ce courtier uniquement.

## 📈 Croissance du portefeuille {: #portfolio-growth-chart }

Comment le portefeuille a grandi, en argent (**Abs**) ou en taux de rendement (**%**).

<div class="lf-screenshot-carousel" data-carousel="carousel-charts-growth" data-carousel-interval="5000" data-show-titles="true" style="margin: 1.5rem 0 2.5rem 0;">
  <div class="lf-screenshot-carousel-item is-active chart-crop-container" data-title="📈 Mode absolu" alt="Graphique de croissance — Mode absolu">
     <img class="gallery-img" data-category="dashboard" data-name="main" alt="Graphique de croissance — Mode absolu : les aires Coût d'achat, Rendements et Capital, la ligne de la Valeur nette et la ligne pointillée du Capital versé">
  </div>
  <div class="lf-screenshot-carousel-item chart-crop-container" data-title="📈 Mode pourcentage" alt="Graphique de croissance — Mode pourcentage">
     <img class="gallery-img" data-category="dashboard" data-name="main-pct" alt="Graphique de croissance — Mode pourcentage : les lignes MWRR, TWRR et ROI à partir de 0 % au début de la période">
  </div>
</div>

Ce que signifie chaque aire et chaque ligne, et comment les lignes sont tracées : [Graphique de croissance](growth.md).

## 💰 P&L — l'argent que vous avez gagné {: #pnl-mode }

La troisième vue du même graphique : l'argent que le portefeuille a gagné, en ligne, en chandeliers ou en barres des liquidités qui ont circulé.

<div class="lf-screenshot-carousel" data-carousel="carousel-charts-pnl" data-carousel-interval="5000" data-show-titles="true" style="margin: 1.5rem 0 2.5rem 0;">
  <div class="lf-screenshot-carousel-item is-active chart-crop-container" data-title="Ligne" alt="Mode P&L, vue Ligne">
     <img class="gallery-img" data-category="dashboard" data-name="growth-pnl-line" alt="Le graphique Croissance du portefeuille en mode P&L, vue Ligne : la ligne du P&L total en vert, la ligne grise pointillée au P&L du premier jour de la vue, et une ligne pointillée par courtier">
  </div>
  <div class="lf-screenshot-carousel-item chart-crop-container" data-title="Chandeliers" alt="Mode P&L, vue Chandeliers">
     <img class="gallery-img" data-category="dashboard" data-name="growth-pnl-candles" alt="Le graphique Croissance du portefeuille en mode P&L, vue Chandeliers avec la largeur 3D : les chandeliers de P&L synthétiques, les boutons de largeur de 3D à 6M dans le coin supérieur droit du tracé, les libellés de période sur l'axe, et la mention Synthétique sous le graphique">
  </div>
  <div class="lf-screenshot-carousel-item chart-crop-container" data-title="Revenus" alt="Mode P&L, vue Revenus">
     <img class="gallery-img" data-category="dashboard" data-name="growth-pnl-income" alt="Le graphique Croissance du portefeuille en mode P&L, vue Revenus en 1M : des groupes mensuels de barres pour les Intérêts, les Frais et impôts sous zéro, le Dépôt et le Coût d'achat">
  </div>
</div>

Quand utiliser chaque vue, et ce qu'un chandelier peut ou ne peut pas dire : [Vue P&L](pnl.md).

## 🥧 Panneau de l'allocation {: #allocation-panel }

De quoi est fait le portefeuille, par type, secteur, zone ou actif, aujourd'hui (**Maintenant**) et dans le temps (**Historique**).

<div class="lf-screenshot-carousel" data-carousel="carousel-charts-alloc" data-carousel-interval="5000" data-show-titles="true" style="margin: 1.5rem 0 2.5rem 0;">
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
</div>

Les quatre dimensions, les deux anneaux par type, et la façon dont les liquidités sont comptées : [Panneau de l'allocation](allocation-panel.md).

---

## 🔗 Voir aussi

- 💰 **[Cartes KPI](../kpi-cards.md)** — Valeur nette, P&L période, Rendements
- 💼 **[NAV / Valeur nette](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/nav.md)**
- 💸 **[Capital versé et P&L total](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital/index.md)**
- 📈 **[TWRR](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md)** · **[MWRR](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/mwrr.md)** · **[Effet timing](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/timing-effect.md)**
- 🛠️ **[Fonctionnement interne des graphiques](../../../developer/frontend/components/charts/index.md)** — pour les développeurs : comment ces graphiques sont construits

---

*[⬅️ Retour à la vue d'ensemble du tableau de bord](../index.md)*

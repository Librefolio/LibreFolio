# 📊 Analyse technique

L'analyse technique étudie les **configurations de prix et la dynamique de marché** afin d'identifier les tendances, le momentum et la volatilité. Contrairement à l'analyse fondamentale (qui évalue la valeur intrinsèque d'une entreprise), l'analyse technique se concentre uniquement sur les données historiques de prix et de volume.

---

## 📖 Au sommaire

### 📉 [Indicateurs](indicators/index.md)

Superpositions sur graphique qui extraient des informations de tendance, de momentum, de volatilité, de volume ou de risque à partir des données de marché. LibreFolio implémente **24 indicateurs backend**, chacun expliqué d'un point de vue à la fois **financier** et **de traitement du signal** :

- 📈 **[Tendance](indicators/trend.md)** — EMA, SMA, KAMA, ADX, Aroon
- ⚡ **[Momentum](indicators/momentum.md)** — RSI, MACD, ROC, RSI stochastique, PPO, CCI
- 🌊 **[Volatilité](indicators/volatility.md)** — Bandes de Bollinger, ATR, NATR, Canaux de Donchian
- 📊 **[Volume](indicators/volume.md)** — OBV, MFI
- ⚠️ **Risque** — Repli sous le sommet, Rendement glissant, Volatilité glissante, Ratio de Sharpe glissant, Semi-déviation glissante, Gains / pertes glissants (Omega), Bêta glissant (actifs uniquement ; les concepts sont traités dans [Métriques de risque](risk-metrics/index.md), et celui du rendement glissant dans [Rendements](../fundamentals/returns.md#rolling-return))

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-signals-tree" alt="La recherche d’indicateurs du graphique de l’actif, regroupés par famille"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 🎯 [Benchmarks synthétiques](synthetic-benchmarks/index.md)

Courbes de référence mathématiques superposées aux graphiques à des fins de comparaison. Contrairement aux indicateurs (calculés *à partir* des données de marché), les benchmarks synthétiques sont générés uniquement à partir de paramètres :

- **[Croissance linéaire](synthetic-benchmarks/linear.md)** — Modèle d'intérêt simple
- **[Croissance composée](synthetic-benchmarks/compound.md)** — Modèle d'intérêts composés
- **[Onde sinusoïdale](synthetic-benchmarks/sine-wave.md)** — Référence cyclique pour la saisonnalité

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-chart-synthetic-benchmark" alt="Un graphique d'actif avec un benchmark Croissance Composée tracé sur le prix"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## ⚡ L'intuition « rapide » vs « lent »

En finance, *rapide* et *lent* font référence à la **constante de temps** ($\tau$) du filtre sous-jacent.

| Propriété | Rapide ($N$ petit) | Lent ($N$ grand) |
|---|---|---|
| Fréquence de coupure $f_c$ | Plus élevée | Plus basse |
| Rejet du bruit | Faible — laisse passer les hautes fréquences | Bon — lissage important |
| Retard de phase | Faible — réagit rapidement | Important — retard significatif |
| $N$ typique | 9, 12, 14 | 26, 50, 200 |

---

## 🔗 Sections connexes

- 🏦 **[Instruments](../instruments/index.md)** — Les actifs analysés par ces indicateurs
- 📐 **[Fondamentaux](../fundamentals/index.md)** — Rendements, conventions de décompte des jours
- 📈 **[Théorie du portefeuille](../portfolio-theory/index.md)** — Métriques de risque et allocation

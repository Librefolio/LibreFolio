# 📉 Indicateurs techniques

LibreFolio expose **24 indicateurs techniques calculés côté backend**, regroupés selon la propriété de marché qu'ils mesurent. Les mêmes contrats mathématiques alimentent les graphiques d'actifs, les graphiques FX compatibles, les annotations et les consommateurs analytiques tels que l'export IA.

Les indicateurs comptent des **séances**, et non des jours calendaires : une séance est un jour où la série possède une cotation qui lui est propre — un prix pour un actif, un taux publié pour une paire FX. Un jour que la série comble avec la dernière valeur connue — un week-end, un jour férié de marché, tout jour sans cotation — n'est pas une séance, et ne l'est pas non plus un prix stocké daté d'un week-end ou d'un jour férié de marché qui ne fait que répéter la clôture précédente (un [report stocké](../risk-metrics/data-quality/freshness.md#stored-carries)). Les périodes, la phase de chauffe et l'historique minimum se comptent tous en séances ; ainsi, une SMA 200 fait la moyenne des 200 dernières séances, soit environ 290 jours calendaires. Le graphique conserve ses dates calendaires : un indicateur n'a de valeurs que sur les séances, et sa courbe relie les jours de fermeture intermédiaires. La famille Risque compte ses fenêtres autrement. La Volatilité glissante, le Ratio de Sharpe glissant, la Semi-déviation glissante, les Gains / Pertes glissants et le Bêta glissant comptent des **observations de rendement** de la série de rendements préparée de l'actif : un rendement par séance, mesuré depuis la séance précédente — pour le Bêta glissant, par date du [calendrier commun](../risk-metrics/data-quality/alignment.md#alignment-what-missing-data-actually-costs) des deux actifs — de sorte qu'une fenêtre de $w$ utilise $w$ rendements issus de $w + 1$ prix. Le **Rendement glissant** compte des **jours calendaires** : il compare chaque date à la clôture résolue exactement $N$ jours calendaires plus tôt ([Rendement glissant](../../fundamentals/returns.md#rolling-return-calendar)), le même calcul que le [mode Rendement glissant](../../../user/assets/detail/chart.md#primary-modes) du graphique.

!!! info "Les champs de prix ont leur importance"

    Tous les indicateurs ne peuvent pas fonctionner sur toutes les séries. **10 des 24** sont des
    indicateurs à clôture seule et fonctionnent aussi bien sur les actifs que sur les taux FX (EMA, SMA, KAMA, MACD, RSI,
    ROC, PPO, RSI stochastique, Bandes de Bollinger, Rendement glissant). Les indicateurs nécessitant le haut, le bas ou le
    volume sont réservés aux actifs et se signalent comme indisponibles lorsque ces champs
    n'existent pas. La famille **Risque** est également réservée aux actifs, à l'exception
    du Rendement glissant, qui est aussi produit pour les paires FX.

---

## 📈 Tendance

Les indicateurs de tendance lissent le prix ou mesurent si un mouvement directionnel est établi.

| Indicateur | Question principale | Données | Détails |
|---|---|---|---|
| **EMA** | Où se situe la tendance pondérée récente ? | Clôture | [📖](ema.md) |
| **SMA** | Quel est le prix moyen à pondération égale ? | Clôture | [📖](sma.md) |
| **KAMA** | Comment le lissage doit-il s'adapter au bruit ? | Clôture | [📖](kama.md) |
| **ADX** | Quelle est la force de la tendance ? | Haut, Bas, Clôture | [📖](adx.md) |
| **Aroon** | À quand remontent les nouveaux extrêmes ? | Haut, Bas | [📖](aroon.md) |

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-signals-ema" alt="Graphique de l’actif avec une superposition EMA"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

➡️ [Vue d'ensemble du groupe Tendance](trend.md)

---

## ⚡ Momentum

Les indicateurs de momentum mesurent la vitesse, la pression directionnelle et l'accélération.

| Indicateur | Question principale | Données | Détails |
|---|---|---|---|
| **RSI** | Qui domine, acheteurs ou vendeurs ? | Clôture | [📖](rsi.md) |
| **MACD** | Le momentum de tendance accélère-t-il ? | Clôture | [📖](macd.md) |
| **ROC** | À quelle vitesse le prix a-t-il changé ? | Clôture | [📖](roc.md) |
| **RSI stochastique** | Où se situe le RSI dans sa plage récente ? | Clôture | [📖](stochastic-rsi.md) |
| **PPO** | Quel est le momentum de moyenne mobile en pourcentage ? | Clôture | [📖](ppo.md) |
| **CCI** | À quelle distance le prix se trouve-t-il de sa moyenne statistique récente ? | Haut, Bas, Clôture | [📖](cci.md) |

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-signals-macd" alt="Graphique de l’actif avec le MACD, sa ligne de signal et son histogramme"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

➡️ [Vue d'ensemble du groupe Momentum](momentum.md)

---

## 🌊 Volatilité

Les indicateurs de volatilité mesurent l'amplitude, la dispersion et la largeur du canal plutôt que la direction.

| Indicateur | Question principale | Données | Détails |
|---|---|---|---|
| **Bandes de Bollinger** | Quelle est la largeur de l'enveloppe statistique du prix ? | Clôture | [📖](bollinger-bands.md) |
| **ATR** | Quelle est l'amplitude réelle typique ? | Haut, Bas, Clôture | [📖](atr.md) |
| **NATR** | Quelle est l'ampleur de la volatilité relativement au prix ? | Haut, Bas, Clôture | [📖](natr.md) |
| **Canaux de Donchian** | Quels sont le plus haut et le plus bas de la période ? | Haut, Bas | [📖](donchian-channels.md) |

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-signals-bollinger" alt="Graphique de l’actif avec les Bandes de Bollinger"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

➡️ [Vue d'ensemble du groupe Volatilité](volatility.md)

---

## 📊 Volume

Les indicateurs de volume combinent la direction du prix avec l'activité de négociation.

| Indicateur | Question principale | Données | Détails |
|---|---|---|---|
| **OBV** | Le volume signé est-il en accumulation ou en distribution ? | Clôture, Volume | [📖](obv.md) |
| **MFI** | Le flux monétaire traduit-il une pression acheteuse ou vendeuse ? | Haut, Bas, Clôture, Volume | [📖](mfi.md) |

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-signals-obv" alt="Un graphique d'actif avec la ligne OBV dans son propre panneau"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

➡️ [Vue d'ensemble du groupe Volume](volume.md)

---

## ⚠️ Risque

Les indicateurs de risque transforment la série de prix elle-même en une lecture glissante du risque. Ils sont **réservés aux actifs** — les paires FX ne les produisent pas — à l'exception du **Rendement glissant**, qui s'exécute aussi sur les séries de taux FX.

| Indicateur | Question principale | Données | Détails |
|---|---|---|---|
| **Repli sous le sommet** | À quelle distance le prix se trouve-t-il sous le sommet courant ? | Clôture | [📖](../risk-metrics/current-drawdown.md) |
| **Rendement glissant** | De combien le prix a-t-il varié sur les $N$ derniers jours calendaires ? | Clôture | [📖](../../fundamentals/returns.md#rolling-return) |
| **Volatilité glissante** | Quelle est la dispersion des rendements récents ? | Clôture | [📖](../risk-metrics/volatility.md) |
| **Ratio de Sharpe glissant** | Le rendement excédentaire rémunère-t-il son risque ? | Clôture | [📖](../risk-metrics/sharpe-ratio.md) |
| **Semi-déviation glissante** | Quelle est l'ampleur des baisses récentes sous un objectif ? | Clôture | [📖](../risk-metrics/sortino-ratio.md#downside-deviation) |
| **Gains / Pertes glissants (Omega)** | Les gains récents ont-ils dépassé les pertes récentes ? | Clôture | [📖](../risk-metrics/omega-ratio.md#rolling-signal) |
| **Bêta glissant** | Quelle est la sensibilité de l'actif à un actif de comparaison ? | Clôture + actif de comparaison | [📖](../risk-metrics/beta-active-return.md) |

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-signals-drawdown" alt="Graphique de l’actif avec la ligne de repli sous le sommet"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

➡️ [Vue d'ensemble des métriques de risque](../risk-metrics/index.md)

---

## 🔗 Voir aussi

- 🎯 **[Benchmarks synthétiques](../synthetic-benchmarks/index.md)** — Courbes de référence mathématiques
- 📈 **[Graphique interactif](../../../user/assets/detail/chart.md)** — Où les indicateurs sont affichés
- 📊 **[Signaux](../../../user/assets/detail/signals.md)** — Comment configurer les superpositions dans LibreFolio

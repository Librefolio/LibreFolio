# 📊 Signaux

Les signaux sont des lignes tracées sur le graphique des prix : des **indicateurs techniques** que LibreFolio calcule à partir des prix enregistrés, **un autre actif ou une paire de devises** avec lesquels se comparer, et des **courbes de référence** comme une croissance régulière. Utilisez-les pour lire la tendance, le momentum, la volatilité et le risque d'un seul coup d'œil.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-signals" alt="Panneau des signaux de l'actif" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🛠️ Ajouter un signal

1. Ouvrez le panneau **Signaux** au-dessus du graphique.
2. Choisissez un signal dans l'un de ses trois menus : **Indicateurs techniques**, **Comparaison de données** ou **Benchmarks synthétiques**. Dans le menu des indicateurs, tapez pour rechercher par nom, description ou données utilisées par un indicateur.
3. Réglez ses paramètres sur la carte qui apparaît ; le graphique suit.
4. Faites glisser une carte par sa poignée (des flèches sur un téléphone) pour changer l'ordre, ou supprimez-la avec 🗑️.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-signals-tree" alt="Recherche groupée d'indicateurs dans le panneau des signaux de l'actif">
</div>

Chaque ligne d'une carte, et chaque zone des indicateurs comme le RSI, a sa propre couleur et son propre style de ligne. Vos signaux sont mémorisés pour cet actif, dans ce navigateur.

---

## 📉 Indicateurs techniques {: #technical-indicators }

**24 indicateurs**, regroupés selon ce qu'ils mesurent. Chaque nom renvoie à sa page théorique ; le **?** d'une carte ouvre la même page.

### 📈 Tendance

- [SMA](../../../financial-theory/technical-analysis/indicators/sma.md) — moyenne simple des cours de clôture
- [EMA](../../../financial-theory/technical-analysis/indicators/ema.md) — moyenne qui accorde plus de poids aux prix récents
- [KAMA](../../../financial-theory/technical-analysis/indicators/kama.md) — moyenne qui s'adapte au bruit du marché
- [ADX](../../../financial-theory/technical-analysis/indicators/adx.md) — force de la tendance, avec +DI et −DI pour sa direction
- [Aroon](../../../financial-theory/technical-analysis/indicators/aroon.md) — l'ancienneté des derniers plus hauts et plus bas

### ⚡ Momentum

- [RSI](../../../financial-theory/technical-analysis/indicators/rsi.md) — pression acheteuse et vendeuse, avec des zones de surachat et de survente
- [MACD](../../../financial-theory/technical-analysis/indicators/macd.md) — momentum entre deux moyennes mobiles, avec une ligne de signal et un histogramme
- [PPO](../../../financial-theory/technical-analysis/indicators/ppo.md) — le même momentum, en pourcentage
- [ROC](../../../financial-theory/technical-analysis/indicators/roc.md) — vitesse de variation du prix
- [Stochastic RSI](../../../financial-theory/technical-analysis/indicators/stochastic-rsi.md) — position du RSI dans sa plage récente
- [CCI](../../../financial-theory/technical-analysis/indicators/cci.md) — écart par rapport au prix moyen

### 🌊 Volatilité

- [Bandes de Bollinger](../../../financial-theory/technical-analysis/indicators/bollinger-bands.md) — une bande autour d'une moyenne mobile qui s'élargit avec la volatilité
- [ATR](../../../financial-theory/technical-analysis/indicators/atr.md) — volatilité en unités de prix
- [NATR](../../../financial-theory/technical-analysis/indicators/natr.md) — volatilité en pourcentage du prix
- [Canaux de Donchian](../../../financial-theory/technical-analysis/indicators/donchian-channels.md) — le plus haut et le plus bas de la période

### 📊 Volume

- [OBV](../../../financial-theory/technical-analysis/indicators/obv.md) — pression du volume derrière les mouvements de prix
- [MFI](../../../financial-theory/technical-analysis/indicators/mfi.md) — momentum pondéré par le volume

### ⚠️ Risque

- [Repli sous le sommet](../../../financial-theory/technical-analysis/risk-metrics/current-drawdown.md) — de combien le prix se situe sous son sommet courant ([historique complet](#drawdown-full-history))
- [Rendement glissant](../../../financial-theory/fundamentals/returns.md#rolling-return-calendar) — rendement basé uniquement sur le prix par rapport à la clôture d'un nombre choisi de jours calendaires auparavant, la même mesure que le mode [Rendement glissant](chart.md#rolling-return) du graphique
- [Volatilité glissante](../../../financial-theory/technical-analysis/risk-metrics/volatility.md) — volatilité annualisée sur une fenêtre glissante
- [Ratio de Sharpe glissant](../../../financial-theory/technical-analysis/risk-metrics/sharpe-ratio.md) — rendement excédentaire par unité de volatilité sur une fenêtre glissante
- [Semi-déviation glissante](../../../financial-theory/technical-analysis/risk-metrics/sortino-ratio.md#downside-deviation) — la volatilité des jours sous un rendement cible, sur le même axe que la Volatilité glissante : lorsque les baisses et les hausses se ressemblent, elle se situe à environ 70 % de la volatilité ; bien en dessous, les baisses ont été plus légères que les hausses, au-dessus, plus lourdes
- [Gains / Pertes glissants (Omega)](../../../financial-theory/technical-analysis/risk-metrics/omega-ratio.md#rolling-signal) — sur une fenêtre glissante, les gains au-dessus d'une cible divisés par les pertes en dessous : au-dessus de la ligne 1×, la fenêtre a enregistré plus de gains que de pertes ; une fenêtre sans perte n'a pas de valeur. Avec une fenêtre courte et de nombreux jours sans mouvement, des pics rares peuvent apparaître : ils sont réels ; pour examiner la zone autour de 1, réglez l'échelle de l'axe à la main dans les paramètres du graphique
- [Bêta glissant](../../../financial-theory/technical-analysis/risk-metrics/beta-active-return.md) — dans quelle mesure l'actif suit l'actif de comparaison que vous choisissez

Le Ratio de Sharpe glissant, la Semi-déviation glissante et les Gains / Pertes glissants utilisent **votre taux sans risque**, celui que vous définissez dans le champ de taux d'un [onglet Risque](../../dashboard/risk/index.md#risk-free-rate) : le graphique l'affiche à la place d'un champ, ainsi un graphique et un onglet Risque n'utilisent jamais deux taux différents. Lorsque vous modifiez le taux dans l'onglet Risque de l'actif lui-même, ou dans l'onglet [Corrélation](../correlation/index.md) de la liste des actifs, ces lignes sont recalculées avec le nouveau taux, sur le graphique et sur les cartes d'actifs. Pour l'actif de comparaison du Bêta glissant, l'actif affiché par le graphique est listé séparément et ne peut pas être choisi.

Les périodes se comptent en **séances**, les jours où l'actif a été coté : une SMA 200 couvre 200 séances, soit environ 290 jours calendaires ([pourquoi](../../../financial-theory/technical-analysis/indicators/index.md)). La **Fenêtre** de la Volatilité glissante, du Ratio de Sharpe glissant, de la Semi-déviation glissante, des Gains / Pertes glissants et du Bêta glissant se compte en **observations** : un rendement pour chaque jour où l'actif a été coté — pour le Bêta glissant, pour chaque jour où au moins l'un des deux actifs a été coté, l'autre étant pris en compte à son dernier prix. La **Fenêtre** du Rendement glissant se compte en **jours calendaires**, comme dans le mode [Rendement glissant](chart.md#rolling-return) du graphique.

!!! info "Tous les indicateurs ne peuvent pas être calculés sur tous les actifs"

    ADX, Aroon, ATR, NATR, CCI, Canaux de Donchian et MFI nécessitent des prix **hauts** et **bas** ; OBV et MFI nécessitent le **volume**. Sans ces données, la carte indique lesquelles manquent.

### 📉 Repli sur l'historique complet {: #drawdown-full-history }

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-signals-drawdown" alt="Carte du signal de repli avec l'interrupteur Historique complet">
</div>

La carte **Repli sous le sommet** comporte une case à cocher **Historique complet**, cochée par défaut : le repli est mesuré depuis le prix le plus haut de tout l'historique de l'actif, même des années avant les dates affichées. Décochez-la pour une vue plus rapide, mesurée depuis le prix le plus haut parmi les dates affichées.

---

## 💱 Comparer avec un actif ou une paire de devises {: #data-comparison }

Le menu **Comparaison de données** ajoute :

- **Comparaison d'actifs** — un autre actif sur le même graphique, comme une action face à son ETF indiciel. En vue **%**, les deux lignes partent de 0 %. L'actif se choisit dans le même panneau que celui de la comparaison de risque : une zone de recherche, des filtres **Type** et **Devise**, les indices de référence listés en premier, un clic pour choisir. L'actif du graphique lui-même est grisé ; un actif qu'une autre comparaison utilise déjà porte une marque d'avertissement mais peut tout de même être choisi.
- **Paire FX** — le taux de l'une de vos paires de devises.

Avec **Tout** sélectionné, le graphique commence sur la plus ancienne des deux séries. Si l'actif comparé a des prix depuis 1985 et l'actif du graphique depuis 2010, le graphique est tracé depuis 1985, la ligne de l'actif du graphique restant vide jusqu'en 2010, et la date **Depuis** affiche 1985. En vue **%**, chaque ligne part de 0 % sur son propre premier prix. Si l'actif comparé commence après celui du graphique, le graphique reste tel quel et la ligne de comparaison débute à son propre premier jour. Les autres signaux (indicateurs et benchmarks synthétiques) suivent les jours du graphique, ils sont donc vides avant son premier jour.

**Synchro** (🔄) sur une carte de Comparaison d'actifs télécharge les prix de cet actif pour les dates du graphique, ainsi que les taux de change qui le convertissent, pour les paires qui existent. Lorsque la paire est absente, un ⚠️ ambre sur la carte la crée ; lorsque ses taux sont absents, un 🔄 ambre les synchronise.

En mode [Rendement glissant](chart.md#rolling-return), seules la Comparaison d'actifs et la comparaison de paires FX subsistent : chaque actif comparé ou paire FX devient un rendement glissant, avec la même fenêtre et la même devise. Les indicateurs et les autres signaux sont masqués, non supprimés, et reviennent en mode **Prix**.

---

## 📐 Benchmarks synthétiques

Des courbes de référence tracées à partir de leurs seuls paramètres, sans données de marché :

- [Croissance linéaire](../../../financial-theory/technical-analysis/synthetic-benchmarks/linear.md) — $y(t) = y_0\,(1 + r\,t)$
- [Croissance composée](../../../financial-theory/technical-analysis/synthetic-benchmarks/compound.md) — $y(t) = y_0\,(1 + r)^t$
- [Onde sinusoïdale](../../../financial-theory/technical-analysis/synthetic-benchmarks/sine-wave.md) — $y(t) = A \sin(2\pi t / T) + y_0$

---

## 🩺 Lire une carte de signal

- Un **indicateur de chargement** tourne pendant le calcul du signal.
- **📈 N** est le nombre de points de prix chargés.
- Un **ℹ** gris — calculé, avec une petite réserve : une courte lacune ou une période d'amorçage presque complète. Survolez l'icône pour les détails.
- Un **⚠** ambre — calculé, avec une réserve qui mérite un coup d'œil : des lacunes plus importantes, une période d'amorçage incomplète ou des données qui commencent après la première date affichée. La carte devient ambre elle aussi.
- Un **⚠** rouge — non calculé : un champ de prix manquant, un historique trop court pour les paramètres, aucune donnée du tout ou une erreur de calcul. La carte devient rouge.

??? note "🧩 Historique de prix lacunaire — lorsqu'un signal est partiel"

    ADX, Aroon, ATR, NATR, CCI, Canaux de Donchian, MFI et OBV peuvent fonctionner sur un historique lacunaire : ils utilisent la portion la plus récente sans lacunes qui est suffisamment longue, et l'infobulle précise cette portion et le nombre de points écartés. Les autres indicateurs nécessitent un historique sans lacunes et expliquent pourquoi ils ne peuvent pas être calculés plutôt que de tracer une ligne trompeuse. Un week-end ou un jour de fermeture du marché ne constitue pas une lacune.

---

## 🔗 Voir aussi

- 📚 **[Indicateurs techniques](../../../financial-theory/technical-analysis/indicators/index.md)** — La formule de chaque indicateur et comment le lire
- ⚠️ **[Métriques de risque](../../../financial-theory/technical-analysis/risk-metrics/index.md)** — Les métriques derrière les signaux de risque
- 🧠 **[Export IA de l'actif](../../ai-export/asset.md)** — Les indicateurs techniques calculés par le même backend, exportés pour un assistant IA
- 🛠️ **[Guide des plugins de signaux](../../../developer/architecture/patterns/signal_plugin_guide/index.md)** — Pour les développeurs : comment les indicateurs sont calculés, vérifiés et ajoutés

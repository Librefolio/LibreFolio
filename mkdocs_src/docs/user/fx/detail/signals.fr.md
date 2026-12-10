# 📈 Signaux

Le panneau **Signaux** trace des indicateurs techniques, des séries de comparaison et des courbes de référence sur le graphique FX. LibreFolio calcule les indicateurs à partir des taux enregistrés de la paire.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="fx" data-name="detail-signals" alt="Panneau Signaux FX" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🛠️ Ajouter un signal

1. Cliquez sur la barre **Signaux** au-dessus du graphique pour déplier le panneau.
2. Choisissez un signal dans l'un des trois menus déroulants : **Indicateurs techniques**, **Comparaison de données** ou
   **Benchmarks synthétiques**.
3. Ajustez ses paramètres sur sa carte : le graphique suit.
4. Faites glisser les cartes pour les réordonner ; 🗑️ en supprime une.

Les signaux que vous ajoutez sont conservés avec les [paramètres du graphique](../chart-settings.md) de cette paire.

Dans le mode [Rendement glissant](chart.md#rolling-return) du graphique, le panneau ne propose que les signaux **Paire FX** et **Comparaison d'actif**, chacun traçant son propre rendement glissant ; vos autres signaux restent enregistrés et reviennent avec **Prix**.

---

## 🧮 Indicateurs techniques — 10 pour le FX

Dix indicateurs s'appliquent aux taux de change. Suivez les liens ci-dessous, ou cliquez sur 📖 sur une carte, pour découvrir les mathématiques derrière chacun d'eux.

| Famille | Indicateurs |
|---|---|
| 📈 **Tendance** (3) | [EMA](../../../financial-theory/technical-analysis/indicators/ema.md) · [SMA](../../../financial-theory/technical-analysis/indicators/sma.md) · [KAMA](../../../financial-theory/technical-analysis/indicators/kama.md) |
| ⚡ **Momentum** (5) | [RSI](../../../financial-theory/technical-analysis/indicators/rsi.md) · [MACD](../../../financial-theory/technical-analysis/indicators/macd.md) · [ROC](../../../financial-theory/technical-analysis/indicators/roc.md) · [RSI stochastique](../../../financial-theory/technical-analysis/indicators/stochastic-rsi.md) · [PPO](../../../financial-theory/technical-analysis/indicators/ppo.md) |
| 🌊 **Volatilité** (1) | [Bandes de Bollinger](../../../financial-theory/technical-analysis/indicators/bollinger-bands.md) |
| ⚠️ **Risque** (1) | [Rendement glissant](../../../financial-theory/fundamentals/returns.md#rolling-return-calendar), la même mesure que le mode [Rendement glissant](chart.md#rolling-return) du graphique |

??? info "🤔 Pourquoi seulement 10 ? — les autres indicateurs nécessitent plus qu'un taux quotidien"

    Les taux de change ont une seule valeur par jour, sans cours haut, cours bas ni volume. Les autres indicateurs ont besoin de ces champs, ou mesurent un risque de type portefeuille ; ils ne sont donc disponibles que sur les
    [graphiques d'actifs](../../assets/detail/signals.md). La liste complète se trouve dans
    [Indicateurs techniques — Théorie financière](../../../financial-theory/technical-analysis/indicators/index.md).

### 🔍 Trouver un indicateur

Le menu déroulant **Indicateurs techniques** est une arborescence regroupée par famille (tendance, momentum, volatilité), avec une zone de recherche en haut : saisissez du texte pour filtrer toutes les familles à la fois. Les touches fléchées et `Enter` fonctionnent aussi.

*Capture d'écran à venir : l'arborescence groupée des indicateurs ouverte sur le panneau Signaux FX.*

---

## 💱 Comparaison de données {: #data-comparison }

- 💱 **Paire FX** — une autre de vos paires, p. ex. GBP/USD à côté d'EUR/USD. Dans la liste, 👑 marque la paire de cette page et 📌 une paire déjà utilisée par un autre signal.
- ↔️ **Comparaison d'actif** — le prix d'un actif à côté du taux de change, l'actif étant choisi dans le même panneau que celui de la comparaison des risques (recherche, filtres **Type** et **Devise**, indices de référence en premier). Un actif déjà utilisé par une autre comparaison porte une marque d'avertissement mais peut tout de même être choisi.

Une carte de comparaison dispose de boutons pour synchroniser la paire ou l'actif comparé et pour ouvrir sa page. En vue %, les deux courbes démarrent à 0 %, ce qui permet de comparer directement leurs évolutions.

## 📐 Benchmarks synthétiques

Courbes de référence construites à partir des seuls paramètres, sans données de marché :
[Croissance linéaire](../../../financial-theory/technical-analysis/synthetic-benchmarks/linear.md),
[Croissance composée](../../../financial-theory/technical-analysis/synthetic-benchmarks/compound.md) et
[Onde sinusoïdale](../../../financial-theory/technical-analysis/synthetic-benchmarks/sine-wave.md).

---

## 🎛️ Lire une carte de signal

- 📖 ouvre la page de théorie de l'indicateur ; survolez un paramètre pour obtenir de l'aide.
- Un badge compte les points de données chargés pour le signal.
- Une roue de chargement tourne pendant que le signal est calculé. Ensuite, une icône peut signaler un problème — survolez-la pour obtenir les détails :
    - gris ℹ️ — une petite réserve ;
    - orange ⚠️ — calculé avec des réserves, telles que des lacunes, une courte période d'amorçage ou des données commençant après la période ;
    - rouge ⚠️ — non calculé, par exemple parce que l'historique est trop court.

Si une carte signale des données manquantes, la synchronisation de la paire comble généralement cette lacune.

---

## 📚 Pour aller plus loin : théorie financière

La formule de chaque indicateur, sa lecture en traitement du signal (EMA comme filtre IIR, SMA comme filtre FIR) et comment interpréter ses croisements :

:material-book-open-variant: **[Indicateurs techniques — Théorie financière](../../../financial-theory/technical-analysis/indicators/index.md)**

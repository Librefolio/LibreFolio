# 🛡️ Onglet Risque

L'onglet **Risque** du [Tableau de bord](../index.md) montre à quel point votre portefeuille est risqué, à travers des questions simples — de ce qui s'est réellement passé à ce qui pourrait arriver. Il se situe entre **Allocation** et **Transactions**, et la page de chaque courtier possède le même onglet pour ce courtier uniquement.

L'onglet est une colonne de blocs, chacun avec une question. Chaque bloc ci-dessous a sa propre page, avec ses outils et la façon de les lire.

Sur un écran étroit, l'onglet affiche une question à la fois : les flèches passent à la suivante et le menu les énumère toutes, chacune avec ses chiffres principaux. Sur un écran large, toutes les questions sont sur la page, et une barre avec leurs noms vous suit pendant le défilement.

---

## 📉 Combien cela peut-il me coûter ? {: #how-much-can-it-hurt }

Les pertes que votre portefeuille a réellement subies : une mauvaise journée, un mauvais mois, la pire chute.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-hurt" alt="Le bloc Combien cela peut-il me coûter ? : les cartes Une mauvaise journée, Trente mauvaises journées et La pire chute, chacune avec son montant, et leurs lignes de détail (la pire journée et sa date, la pire période de 30 jours et sa date, les dates de la pire chute et sa durée, la récupération nécessaire, le Repli à risque, la Moyenne au-delà du seuil, l'indice d'Ulcer) ; puis le Temps passé sous le sommet, et la Distribution des rendements quotidiens avec le seuil de VaR" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Ses cartes, le temps passé sous le sommet et la distribution des rendements quotidiens : [Combien cela peut-il me coûter ?](hurt.md)

---

## 📈 Comment cela évolue-t-il ? {: #how-does-it-move }

Le jumeau positif du premier : les meilleurs moments de la période, et à quoi ressemblaient les journées.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-move" alt="Le bloc Comment cela évolue-t-il ? : les cartes La meilleure journée avec sa date et la journée moyenne à la hausse et à la baisse, Trente bons jours avec ses dates, La plus forte hausse avec ses dates, sa durée et la série positive, et À quoi ressemblaient les journées avec gains face aux pertes, journées positives, semi-déviation, sous le sommet en moyenne et journées extrêmes" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Ses cartes et la façon de les lire : [Comment cela évolue-t-il ?](move.md)

---

## 🧩 Suis-je aussi diversifié que je le pense ? {: #diversification }

Quelles positions portent le risque, et lesquelles évoluent ensemble.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-diversification" alt="Le bloc Suis-je aussi diversifié que je le pense ? : la phrase sous le titre ; les cartes Combien de paris indépendants est-ce que je détiens vraiment ?, La répartition de l'argent a-t-elle apporté quelque chose ? et Quelle part de mon portefeuille n'est pas mesurée ici ? ; les positions avec leur poids, leur contribution au risque et la barre bidirectionnelle ; et Lesquelles de ces positions sont le même pari ?, avec sa matrice, Les plus similaires et Celles qui se compensent" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Les paris indépendants, la contribution au risque et la matrice : [Suis-je aussi diversifié que je le pense ?](diversification.md)

---

## ⚖️ Suis-je rémunéré pour ce risque ? {: #being-paid }

Le rendement par rapport au risque, position par position et par rapport à un indice de référence.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-paid" alt="Le bloc Suis-je rémunéré pour ce risque ?, comparé à l'indice MSCI World : le tableau ouvert par les lignes Portefeuille et indice de référence, avec Poids, Volatilité, Rendement ann., Sortino, Sharpe, Bêta et Corrélation ; le graphique risque/rendement avec les points des positions et du portefeuille dimensionnés par le poids, le losange de l'indice de référence et la ligne pointillée partant du taux sans risque ; et les notes sous le graphique" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Le tableau, le graphique risque/rendement et l'indice de référence : [Suis-je rémunéré pour ce risque ?](paid.md)

---

## 🔮 Et si… ? {: #what-if }

Une crise passée, un choc que vous choisissez, ou une simulation.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-whatif" alt="Le bloc Et si… ? ouvert : le Rejeu historique : l'avertissement Partiel, les boutons Ajouter : Choc hypothétique et Simulation, et l'encadré Rejeu historique après Lancer le rejeu, avec le préréglage Crise financière mondiale et sa période, l'encadré de l'actif exclu, la phrase du total, et le tableau avec Poids, Rendement, Contribution, Impact et Effet" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Les trois outils et la façon de lire leurs résultats : [Et si… ?](what-if.md)

---

## 🚩 Avertissements et données manquantes {: #notices }

Un indicateur de risque ne vaut que ce que valent les prix qui le sous-tendent. Lorsque des données manquent ou sont obsolètes, l'onglet l'indique, ainsi que ce que cela a changé.

**Outils affichés**

- **Qualité des données** — prix et taux manquants ou obsolètes, et les positions qu'ils excluent → [Qualité des données](../../../financial-theory/technical-analysis/risk-metrics/data-quality/index.md)

**Comment le lire**

- **La bannière en haut** liste les prix et taux de change manquants ou obsolètes : corrigez-les avec ses boutons, ou avec **Synchroniser** en haut à droite.
- **Une paire de devises sans route de taux de change** reçoit son propre bouton **Ajouter une paire FX** dans la bannière. Il ouvre la fenêtre **Ajouter une nouvelle paire de devises** déjà remplie avec cette paire ; une fois la paire enregistrée et ses taux téléchargés, l'onglet recalcule automatiquement → [Ajouter une paire de devises](../../fx/add-pair.md)
- **L'avertissement au-dessus des blocs** indique quels résultats sont partiels, et pourquoi.
- **Une bannière à l'intérieur d'un bloc** nomme un indicateur qui n'a pas pu être calculé, avec la raison.
- **Un tiret (—)** signifie qu'un indicateur n'a pas pu être mesuré : il ne signifie jamais zéro.
- **Pour réessayer**, appuyez sur **Actualiser**, ou relancez l'outil Et si… ?

---

## 🔎 Bon à savoir {: #good-to-know }

- **L'onglet du Tableau de bord couvre votre portefeuille** — chaque courtier que vous détenez avec une part supérieure à 0 %, à votre quote-part — sur la plage de dates et dans la devise du Tableau de bord. Un filtre de courtier le restreint comme il restreint les autres onglets : le risque est alors celui des courtiers conservés par le filtre, et un sous-titre l'indique.
- **Sur la page d'un courtier**, l'onglet affiche les mêmes blocs pour ce courtier uniquement.
- **Passé et présent.** Les pertes, les mouvements et la ligne Portefeuille de **Suis-je rémunéré pour ce risque ?** suivent le portefeuille que vous avez réellement détenu. La contribution au risque et **Et si… ?** portent sur les positions que vous détenez aujourd'hui.
- **Changer la période ou la devise** recalcule chaque bloc et efface les résultats de l'outil Et si… ? : relancez-les.
- **Les détails de calcul**, repliés en bas de chaque bloc, indiquent sur combien de données reposent les chiffres.

---

## 📐 Taux sans risque {: #risk-free-rate }

**Le taux sans risque** est ce que vous pourriez gagner sans prendre de risque : 0 % tant que vous ne l'avez pas défini, une valeur unique pour toutes les pages Risque. Définissez-le à côté de **Comparé à** dans [Suis-je rémunéré pour ce risque ?](paid.md) (sur l'onglet d'un actif unique, sous la ligne avec la période et la devise) ; il est appliqué lorsque vous appuyez sur Entrée ou quittez le champ.

Sharpe et Sortino comptent le rendement au-dessus de ce taux ; **Gains / pertes** et la semi-déviation comptent à partir de celui-ci, et leurs phrases nomment le taux utilisé. Le ⓘ à côté suggère où en lire un : le dernier rendement d'un bon du Trésor à court terme → [Ratio de Sharpe](../../../financial-theory/technical-analysis/risk-metrics/sharpe-ratio.md)

---

## 🔗 Liens connexes {: #related }

- 🧪 **[Onglet Corrélation](../../assets/correlation/index.md)** — les mêmes questions, posées à une sélection d'actifs que vous choisissez
- 📚 **[Métriques de risque](../../../financial-theory/technical-analysis/risk-metrics/index.md)** — la théorie derrière chaque indicateur ; l'icône de livre de chaque bloc l'ouvre
- 📊 **[Tableau de bord](../index.md)** — les autres onglets, la plage de dates, la devise et le filtre de courtier
- 🏦 **[Courtiers](../../brokers/index.md)** — la page de chaque courtier, avec son propre onglet Risque
- 🛠️ **[Détails techniques](../../../developer/frontend/components/features/risk-lab/dashboard-risk-tab.md#dashboard-risk-tab)** — pour les développeurs : comment cet onglet fonctionne à l'intérieur

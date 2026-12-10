# 🛡️ Onglet Risque

L'onglet **Risque** du [Tableau de bord](index.md) montre à quel point votre portefeuille est risqué, à travers des questions simples — de ce qui s'est réellement passé à ce qui pourrait arriver. Il se situe entre **Allocation** et **Transactions**, et la page de chaque courtier possède le même onglet pour ce courtier uniquement.

Chaque bloc ci-dessous suit le même schéma : ce à quoi il répond, une capture d'écran, ses outils et comment les lire.

- 📉 **[Combien cela peut-il me coûter ?](#how-much-can-it-hurt)** — les pertes que votre portefeuille a réellement subies
- 📈 **[Comment cela évolue-t-il ?](#how-does-it-move)** — le jumeau positif du premier : les meilleurs moments de la période, et à quoi ressemblaient les journées
- 🧩 **[Suis-je aussi diversifié que je le pense ?](#diversification)** — quelles positions portent le risque, et lesquelles évoluent ensemble
- ⚖️ **[Suis-je rémunéré pour ce risque ?](#being-paid)** — le rendement par rapport au risque, position par position et par rapport à un indice de référence
- 🔮 **[Et si… ?](#what-if)** — une crise passée, un choc que vous choisissez, ou une simulation
- 🚩 **[Avertissements et données manquantes](#notices)** — ce qui manquait aux données, et que faire à ce sujet

---

## 📉 Combien cela peut-il me coûter ? {: #how-much-can-it-hurt }

Combien pourriez-vous perdre, et à quel point cela a-t-il déjà été mauvais ? Chaque chiffre ici correspond à ce que votre portefeuille a réellement subi au cours de la période ; les dépôts et les retraits ne comptent pas comme des gains ou des pertes.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-hurt" alt="Le bloc Combien cela peut-il me coûter ? : les cartes Une mauvaise journée, Trente mauvaises journées et La pire chute, chacune avec son montant, et leurs lignes de détail (la pire journée et sa date, la pire période de 30 jours et sa date, les dates de la pire chute et sa durée, la récupération nécessaire, le Repli à risque, la Moyenne au-delà du seuil, l'indice d'Ulcer) ; puis le Temps passé sous le sommet, et la Distribution des rendements quotidiens avec le seuil de VaR" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Outils affichés**

- **Une mauvaise journée**, **Trente mauvaises journées** — votre perte moyenne lors des 5 % de jours les plus mauvais, ou des 5 % de périodes de 30 jours les plus mauvaises → [VaR conditionnelle](../../financial-theory/technical-analysis/risk-metrics/conditional-value-at-risk.md)
- **Seuil de VaR** — sur la *Distribution des rendements quotidiens* : la perte quotidienne que seuls les 5 % de jours les plus mauvais ont dépassée ; une ligne pointillée le marque sur le graphique, et survoler une barre indique combien de jours y sont tombés et si elle se situe au-delà du seuil ; la molette ou deux doigts permettent de zoomer sur le graphique, et avec de nombreuses barres un curseur apparaît en dessous → [Valeur à risque](../../financial-theory/technical-analysis/risk-metrics/value-at-risk/index.md)
- **Les meilleurs jours** — sur le même graphique, la queue droite en vert : le gain que seuls les 5 % de jours les meilleurs ont dépassé, le miroir du seuil de VaR ; la ligne sous le graphique indique où il commence, et survoler une barre verte indique qu'elle fait partie des meilleurs jours
- **La pire journée** — sous *Une mauvaise journée* : la journée la plus mauvaise de la période, et sa date → [Pire réalisation](../../financial-theory/technical-analysis/risk-metrics/worst-realization.md)
- **La pire période de 30 jours** — sous *Trente mauvaises journées* : la pire période de 30 jours que le portefeuille a réellement traversée, et sa date. *Trente mauvaises journées* est elle-même une moyenne des 5 % de périodes de 30 jours les plus mauvaises, qu'aucune période unique n'a jamais affichée
- **La pire chute** — la baisse la plus profonde d'un sommet à un plus bas ultérieur, quand elle a commencé et pris fin, et combien de temps elle a duré → [Perte maximale](../../financial-theory/technical-analysis/risk-metrics/max-drawdown.md)
- **Repli à risque** — à quelle distance sous son sommet se trouvait le portefeuille, en mettant de côté ses 5 % de jours les plus mauvais → [Repli à risque](../../financial-theory/technical-analysis/risk-metrics/drawdown-at-risk.md)
- **Moyenne au-delà du seuil** — à quelle distance sous son sommet il se trouvait, en moyenne, lors de ces pires journées → [Repli à risque conditionnel](../../financial-theory/technical-analysis/risk-metrics/conditional-drawdown-at-risk.md)
- **Sous le sommet, aujourd'hui** — à quelle distance sous son dernier sommet le portefeuille se trouve aujourd'hui → [Repli actuel](../../financial-theory/technical-analysis/risk-metrics/current-drawdown.md)
- **Indice d'Ulcer** — sous *La pire chute*, à côté du Repli à risque : quelle profondeur et quelle durée avaient les chutes ; plus il est bas, plus c'est calme → [Indice d'Ulcer](../../financial-theory/technical-analysis/risk-metrics/ulcer-index.md)

**Comment le lire**

- **Des horizons différents** : les cartes vont d'un jour à un mois jusqu'à la pire chute, ne les additionnez donc jamais.
- **Le montant** à côté de chaque pourcentage est cette perte appliquée à votre valeur nette.
- **Chaque carte a la même forme** : un titre et un sous-titre, le pourcentage avec son montant, puis des lignes de détail avec le nom à gauche et le chiffre à droite. Une date est écrite selon les conventions de votre langue.
- **Sous le sommet, aujourd'hui** n'apparaît que tant que votre portefeuille est sous son dernier sommet.
- **Les icônes ? et ⓘ** à côté d'un chiffre ouvrent sa page théorique.

---

## 📈 Comment cela évolue-t-il ? {: #how-does-it-move }

L'autre face de *Combien cela peut-il me coûter ?* : les meilleurs moments de la période, et à quoi ressemblaient les journées. Chaque carte est le jumeau vert d'une carte rouge ci-dessus, mesuré sur les mêmes journées.

**Outils affichés**

- **La meilleure journée** — la meilleure journée de la période, et sa date ; en dessous, la **Journée moyenne** : la journée moyenne à la hausse et la journée moyenne à la baisse → [Meilleure journée](../../financial-theory/technical-analysis/risk-metrics/return-shape.md#best-day), [Journée moyenne](../../financial-theory/technical-analysis/risk-metrics/return-shape.md#average-day)
- **Trente bons jours** — la meilleure période de 30 jours que le portefeuille a réellement traversée, d'un jour à l'autre, et sa date : le jumeau de *La pire période de 30 jours*. Ce chiffre peut être négatif : un portefeuille qui n'a fait que baisser a tout de même sa meilleure période → [Meilleurs 30 jours](../../financial-theory/technical-analysis/risk-metrics/return-shape.md#best-30-days)
- **La plus forte hausse** — la plus forte progression d'un plus bas à un sommet ultérieur, quand elle a commencé et pris fin, et combien de temps elle a duré : le jumeau de *La pire chute*. En dessous, la **Série positive** : la plus longue suite de jours consécutifs avec un gain → [Plus forte hausse](../../financial-theory/technical-analysis/risk-metrics/return-shape.md#largest-rally), [Série positive](../../financial-theory/technical-analysis/risk-metrics/return-shape.md#positive-streak)
- **À quoi ressemblaient les journées** — **gains face aux pertes** (Oméga) : pour chaque 1 perdu lors des mauvais jours, combien ont été gagnés lors des bons (*1,25×* signifie 1,25 gagné pour chaque 1 perdu ; un mauvais jour est un jour sous votre taux sans risque, 0 % tant que vous ne l'avez pas défini) → [Gains face aux pertes (Oméga)](../../financial-theory/technical-analysis/risk-metrics/omega-ratio.md). En dessous :
    - **Journées positives** — la part des journées avec un gain ; une journée exactement à zéro ne compte pas → [Journées positives](../../financial-theory/technical-analysis/risk-metrics/return-shape.md#positive-days)
    - **Semi-déviation** — l'ampleur des variations du portefeuille à la baisse, sur une base annuelle, écrite à côté de la variation totale dont elle fait partie : *9,8 % à la baisse · sur une variation de 13,9 % sur la période* signifie que les baisses pèsent moins que les hausses. Les deux proviennent des mêmes journées que les cartes → [Déviation à la baisse](../../financial-theory/technical-analysis/risk-metrics/sortino-ratio.md#downside-deviation)
    - **Sous le sommet, en moyenne** — à quelle distance sous son plus haut niveau le portefeuille se trouvait lors d'une journée moyenne : tout le temps passé sous un sommet, pas seulement la pire chute → [Sous le sommet, en moyenne](../../financial-theory/technical-analysis/risk-metrics/return-shape.md#average-drawdown)
    - **Journées extrêmes** — combien de fois plus souvent des journées très amples, à la hausse ou à la baisse, sont survenues par rapport à ce qu'une courbe en cloche donnerait : *1×* correspond à la courbe en cloche, au-dessus les queues sont plus épaisses → [Journées extrêmes](../../financial-theory/technical-analysis/risk-metrics/return-shape.md#extreme-days)

**Comment le lire**

- **Le montant** à côté de la meilleure journée, des trente bons jours et de la plus forte hausse est ce gain appliqué à votre valeur nette aujourd'hui ; la plus forte hausse l'indique, comme la pire chute.
- **Un tiret en explique la raison** : une période sans journée gagnante n'a pas de meilleure journée, ni de journée moyenne à la hausse, ni de série ; une période sans journée perdante n'a pas de journée moyenne à la baisse ; une période sans journée sous votre taux sans risque n'a pas de gains face aux pertes ; la ligne sous le chiffre en donne la raison.
- **Une hausse de 0,0 %**, sans dates, signifie que le portefeuille n'a jamais remonté depuis un plus bas au cours de la période : un zéro mesuré, pas un chiffre manquant.
- **La volatilité, le rendement annualisé, le Sharpe et le Sortino** ne sont pas répétés ici : ils figurent dans le tableau de *Suis-je rémunéré pour ce risque ?*, mesurés sur le portefeuille tel que vous le détenez aujourd'hui, tandis que ce bloc lit la période telle que vous l'avez vécue ; la variation indiquée à côté de la semi-déviation peut donc différer de la volatilité de ce tableau, et l'infobulle de la semi-déviation le dit. Sur la page d'un actif, les deux correspondent à la même série.

---

## 🧩 Suis-je aussi diversifié que je le pense ? {: #diversification }

Détenir de nombreuses positions ne revient pas à être diversifié. Ce bloc montre quelles positions portent réellement votre risque, et lesquelles évoluent si étroitement ensemble qu'elles constituent le même pari.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-diversification" alt="Le bloc Suis-je aussi diversifié que je le pense ? : la phrase sous le titre ; les cartes Combien de paris indépendants est-ce que je détiens vraiment ?, La répartition de l'argent a-t-elle apporté quelque chose ? et Quelle part de mon portefeuille n'est pas mesurée ici ? ; les positions avec leur poids, leur contribution au risque et la barre bidirectionnelle ; et Lesquelles de ces positions sont le même pari ?, avec sa matrice, Les plus similaires et Celles qui se compensent" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Outils affichés**

- **Combien de paris indépendants est-ce que je détiens vraiment ?** — le nombre effectif de positions : à quel point votre argent est réparti uniformément entre les positions qui ont un prix — les liquidités et les positions sans prix sont exclues, il ne dépasse donc jamais leur nombre → [Concentration](../../financial-theory/technical-analysis/risk-metrics/concentration.md)
- **La répartition de l'argent a-t-elle apporté quelque chose ?** — à quel point vos positions s'amortissent mutuellement : 1 signifie aucun bénéfice, une valeur plus élevée signifie davantage, jusqu'à environ √N pour N positions → [Concentration](../../financial-theory/technical-analysis/risk-metrics/concentration.md)
- **Quelle part de mon portefeuille n'est pas mesurée ici ?** — les liquidités, plus les positions sans prix exploitables → [Qualité des données](../../financial-theory/technical-analysis/risk-metrics/data-quality/exclusions.md#excluded-weight)
- **Poids** et **contribution au risque** — la part de votre argent et de votre risque que représente chaque position → [Contribution au risque](../../financial-theory/technical-analysis/risk-metrics/risk-contribution.md)
- **Lesquelles de ces positions sont le même pari ?** — à quel point chaque paire de positions évolue ensemble → [Corrélation](../../financial-theory/technical-analysis/risk-metrics/correlation.md)

**Comment le lire**

- **Une longue barre rouge** à droite signale une position qui porte une part de votre risque supérieure à ce que son poids suggère ; lorsqu'une position ressort, la phrase sous le titre la nomme.
- **Dans la matrice**, les paires bleues évoluent ensemble, donc détenir les deux apporte peu ; les paires rouges évoluent en sens opposé et s'amortissent mutuellement. Ses cinq boutons d'ordre — par similarité, type, secteur, région et nom — sont toujours présents ; celui pour lequel vos positions n'ont pas de données est grisé et indique pourquoi lorsqu'on appuie dessus.
- **Survolez un carré** pour obtenir sa valeur en clair. Les listes *Les plus similaires* et *Celles qui se compensent* mettent en évidence les paires qui méritent un coup d'œil.

---

## ⚖️ Suis-je rémunéré pour ce risque ? {: #being-paid }

Le risque ne vaut la peine d'être pris que s'il rapporte. Ce bloc compare le rendement de votre portefeuille et de chaque position à ses variations — dans un tableau et dans un graphique — et, si vous en choisissez un, à un indice de référence.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-paid" alt="Le bloc Suis-je rémunéré pour ce risque ?, comparé à l'indice MSCI World : le tableau ouvert par les lignes Portefeuille et indice de référence, avec Poids, Volatilité, Rendement ann., Sortino, Sharpe, Bêta et Corrélation ; le graphique risque/rendement avec les points des positions et du portefeuille dimensionnés par le poids, le losange de l'indice de référence et la ligne pointillée partant du taux sans risque ; et les notes sous le graphique" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Outils affichés**

- **Volatilité** — l'ampleur des variations des rendements sur un an → [Volatilité](../../financial-theory/technical-analysis/risk-metrics/volatility.md)
- **Rendement ann.** — le rendement moyen, ramené à une année → [Annualisation observée](../../financial-theory/technical-analysis/risk-metrics/observed-annualization.md)
- **Sortino** — le rendement obtenu pour chaque unité de variation à la baisse → [Ratio de Sortino](../../financial-theory/technical-analysis/risk-metrics/sortino-ratio.md)
- **Sharpe** — le rendement obtenu pour chaque unité de variation, à la hausse ou à la baisse → [Ratio de Sharpe](../../financial-theory/technical-analysis/risk-metrics/sharpe-ratio.md)
- **Bêta** — l'ampleur du mouvement d'une position lorsque l'indice de référence bouge → [Bêta et rendement actif](../../financial-theory/technical-analysis/risk-metrics/beta-active-return.md)
- **Corrélation** — à quel point une position évolue avec l'indice de référence → [Corrélation](../../financial-theory/technical-analysis/risk-metrics/correlation.md)
- **Comparé à** et la ligne pointillée — votre indice de référence, et la ligne entre une meilleure et une moins bonne rémunération → [Sélection de l'indice de référence](../../financial-theory/technical-analysis/risk-metrics/benchmark-selection.md#the-risk-return-line)

**Comment le lire**

- **Choisissez un indice de référence** dans **Comparer avec** — un tracker d'un large indice mondial est le plus pertinent. Il s'applique à toutes les pages Risque et ajoute les colonnes **Bêta** et **Corrélation**.
- **Au-dessus de la ligne pointillée**, un point était mieux rémunéré pour son risque que l'indice de référence — ou, sans indice de référence, que votre portefeuille.
- **Cliquez** sur le titre d'une colonne pour trier le tableau, ou sur une ligne pour trouver son point dans le graphique. Survolez un titre (sur un téléphone, maintenez-le enfoncé) pour savoir ce qu'il mesure.
- **La ligne Portefeuille** (*Portefeuille, positions actuelles*) rejoue les positions actuelles, aux poids actuels, sur la période — le titre indique *sur la composition actuelle* — elle ne correspond donc pas à l'historique de vos transactions. Les rendements proviennent uniquement des prix, sans dividendes ni coupons pour l'instant.

---

## 🔮 Et si… ? {: #what-if }

Quel effet une crise passée, ou un choc que vous imaginez, aurait-il sur le portefeuille que vous détenez aujourd'hui — et que pourrait-il se passer à l'avenir ? Le bloc est fermé au départ : cliquez sur son titre pour l'ouvrir.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-whatif" alt="Le bloc Et si… ? ouvert : le Rejeu historique : l'avertissement Partiel, les boutons Ajouter : Choc hypothétique et Simulation, et l'encadré Rejeu historique après Lancer le rejeu, avec le préréglage Crise financière mondiale et sa période, l'encadré de l'actif exclu, la phrase du total, et le tableau avec Poids, Rendement, Contribution, Impact et Effet" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Outils affichés**

- **Rejeu historique** — une période passée réelle, appliquée à votre portefeuille tel qu'il est aujourd'hui → [Rejeu historique](../../financial-theory/technical-analysis/risk-metrics/historical-replay/index.md)
- **Choc hypothétique** — une baisse ou une hausse que vous supposez pour chaque classe d'actifs, secteur ou zone géographique → [Choc hypothétique](../../financial-theory/technical-analysis/risk-metrics/hypothetical-shock.md)
- **Simulation** — une plage d'avenirs possibles, construite à partir de votre propre historique → [Modes de simulation](../../financial-theory/technical-analysis/risk-metrics/simulation-modes/index.md)

**Comment le lire**

- **Ajoutez un outil** avec les boutons **Ajouter :** ; son **×** le ferme et supprime son résultat. Les outils que vous laissez ouverts reviennent la prochaine fois, dans ce navigateur.
- **Rejeu historique** : choisissez une crise dans **Préréglage**, ou votre propre **Période**, puis **Lancer le rejeu**. Les positions sans prix pour cette période sont exclues, et un bouton peut proposer une période pour laquelle elles ont toutes des prix.
- **Choc hypothétique** : cliquez sur un scénario, comme *Krach actions*, pour l'exécuter ; **Afficher le choc par catégorie d'exposition** vous permet d'en modifier les hypothèses.
- **Simulation** : choisissez un mode — *Historique remélangé* est recommandé — et un horizon, en jours ou en années, mois et jours (`2y3m5d`), puis **Simuler**. Lisez le cône comme une plage de possibilités, pas comme une prévision.

!!! note "La simulation dépend de l'historique qu'elle lit"

    Elle ne lit pas la période de la page : par défaut, elle utilise tout l'historique commun à vos positions, jusqu'à aujourd'hui, et le résultat indique quelles dates et combien d'observations. Sous **Jours tirés de**, vous pouvez choisir à la place **Une période que je choisis** — une portion plus calme ou plus agitée de cet historique commun, jamais avant son début ni après aujourd'hui : un début trop précoce est déplacé là où commence l'historique commun, et le résultat l'indique. Une position dont l'historique est plus court que l'horizon est exclue — son poids compte comme des liquidités, et le résultat la nomme — sauf si aucune n'atteint l'horizon : elles participent alors toutes, et lorsque leur historique commun est plus court que l'horizon, une ligne ambre l'indique — voir [Combien d'historique la simulation lit](../../financial-theory/technical-analysis/risk-metrics/simulation-modes/index.md#why-beta).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="whatif-simulation" alt="L'encadré Et si… ? Simulation : l'avertissement sur le modèle, les cinq modes avec Historique remélangé recommandé, l'horizon, les trajectoires et la graine, et après Simuler les chiffres terminaux, le cône et Ce que cette simulation a supposé" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🚩 Avertissements et données manquantes {: #notices }

Un indicateur de risque ne vaut que ce que valent les prix qui le sous-tendent. Lorsque des données manquent ou sont obsolètes, l'onglet l'indique, ainsi que ce que cela a changé.

**Outils affichés**

- **Qualité des données** — prix et taux manquants ou obsolètes, et les positions qu'ils excluent → [Qualité des données](../../financial-theory/technical-analysis/risk-metrics/data-quality/index.md)

**Comment le lire**

- **La bannière en haut** liste les prix et taux de change manquants ou obsolètes : corrigez-les avec ses boutons, ou avec **Synchroniser** en haut à droite.
- **Une paire de devises sans route de taux de change** reçoit son propre bouton dans la bannière, un par paire (infobulle **Ajouter une paire FX**) : il ouvre la fenêtre **Ajouter une nouvelle paire de devises** directement, déjà remplie avec cette paire, et l'onglet recalcule automatiquement une fois la paire enregistrée et ses taux téléchargés → [Ajouter une paire de devises](../fx/add-pair.md)
- **L'avertissement au-dessus des blocs** indique quels résultats sont partiels, et pourquoi.
- **Une bannière à l'intérieur d'un bloc** nomme un indicateur qui n'a pas pu être calculé, avec la raison.
- **Un tiret (—)** signifie qu'un indicateur n'a pas pu être mesuré : il ne signifie jamais zéro.
- **Pour réessayer**, appuyez sur **Actualiser**, ou relancez l'outil Et si… ?

---

## 🔎 Bon à savoir {: #good-to-know }

- **L'onglet du Tableau de bord couvre votre portefeuille** — chaque courtier que vous détenez avec une part supérieure à 0 %, à votre quote-part — sur la plage de dates et dans la devise du Tableau de bord. Un filtre de courtier le restreint comme il restreint les autres onglets : le risque est alors celui des courtiers conservés par le filtre, et un sous-titre l'indique.
- **Sur la page d'un courtier**, l'onglet affiche les mêmes blocs pour ce courtier uniquement.
- **Changer la période ou la devise** recalcule chaque bloc et efface les résultats de l'outil Et si… ? : relancez-les.
- **Le taux sans risque**, à côté de **Comparer avec** dans le bloc *Suis-je rémunéré pour ce risque ?* (sur l'onglet d'un actif unique, sous la ligne avec la période et la devise), est ce que vous pourriez gagner sans prendre de risque : 0 % tant que vous ne l'avez pas défini, appliqué lorsque vous appuyez sur Entrée ou quittez le champ. Sharpe et Sortino comptent le rendement au-dessus de ce taux ; **Gains / pertes** et la semi-déviation comptent à partir de celui-ci, et leurs phrases nomment le taux utilisé. Il s'agit d'une valeur unique pour toutes les pages Risque. Le ⓘ à côté suggère où en lire un : le dernier rendement d'un bon du Trésor à court terme → [Ratio de Sharpe](../../financial-theory/technical-analysis/risk-metrics/sharpe-ratio.md)
- **Les détails de calcul**, repliés en bas de chaque bloc, indiquent sur combien de données reposent les chiffres.

---

## 🔗 Liens connexes {: #related }

- 🧪 **[Onglet Corrélation](../assets/correlation.md)** — les mêmes questions, posées à une sélection d'actifs que vous choisissez
- 📚 **[Métriques de risque](../../financial-theory/technical-analysis/risk-metrics/index.md)** — la théorie derrière chaque indicateur ; l'icône de livre de chaque bloc l'ouvre
- 📊 **[Tableau de bord](index.md)** — les autres onglets, la plage de dates, la devise et le filtre de courtier
- 🏦 **[Courtiers](../brokers/index.md)** — la page de chaque courtier, avec son propre onglet Risque
- 🛠️ **[Détails techniques](../../developer/frontend/components/features/risk-lab/dashboard-risk-tab.md#dashboard-risk-tab)** — pour les développeurs : comment cet onglet fonctionne à l'intérieur

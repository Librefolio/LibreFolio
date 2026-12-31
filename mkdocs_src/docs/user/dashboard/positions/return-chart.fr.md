# 📉 Rendement des positions {: #return-of-the-positions }

Lesquelles de vos positions ont fait mieux que le portefeuille, et lesquelles ont fait moins bien ? Sur le tableau de bord, la vue **Tableau** de **Portefeuille** et de **Période** place une case à cocher sur chaque ligne et, sous le tableau, un graphique **Rendement des positions**. La vue **Carte** n'a pas de graphique.

À côté du graphique se trouvent l'allocation par actif, le camembert du jour et son historique ; son badge **Analyser** ouvre l'onglet [Allocation](../allocation.md) sur la dimension **Actif**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="positions-return-chart" alt="Le graphique Rendement des positions avec deux positions cochées face à la ligne du portefeuille"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## ☑️ Comparer les positions

1. Sans aucune case cochée, le graphique n'affiche que la ligne du portefeuille.
2. **Cochez une ligne**, dans l'un ou l'autre tableau, pour ajouter une ligne pour cette position ; cochez-en d'autres pour les comparer. Jusqu'à 50 positions peuvent être tracées en même temps.
3. Choisissez la vue avec les boutons du graphique, en haut à droite : **Abs**, **%** ou **Glissant**. Survolez un bouton pour lire son nom. LibreFolio se souvient de la vue choisie.

| Vue | Ce que montre une ligne |
|---|---|
| **Abs** | Le gain ou la perte de la position en montant, depuis le début de la période |
| **%** | Son rendement en *base 100* : chaque ligne démarre à 100 le premier jour, donc 112 signifie +12 % sur la même base que [Période](period.md#how-to-read-it) |
| **Glissant** | L'évolution du prix de l'actif sur une fenêtre glissante (ci-dessous) |

## 👁️ Lire les lignes

- **La légende** sous le titre comporte un bouton par ligne, nommé d'après l'actif : cliquez dessus pour masquer ou afficher la ligne.
- **Un drapeau** marque une position clôturée ; sa ligne s'arrête le jour de la clôture (survolez le bouton pour voir la date).
- **Un symbole d'avertissement** signale un prix ou un taux de change manquant ; la ligne ignore ces jours.
- **Les couleurs** sont celles de l'actif, comme dans le camembert d'allocation à côté du graphique. Deux courtiers détenant le même actif partagent la couleur : la première ligne est pleine, l'autre en pointillés. En [Global](index.md#global-or-broker), l'actif n'a qu'une seule ligne.
- **L'encadré qui suit le curseur** liste toutes les lignes tracées ce jour-là.
- **Pointez une ligne** du tableau, dans l'une ou l'autre vue, avec la souris ou la touche Tab : sa part s'illumine
  dans le camembert et, si sa courbe est tracée, elle ressort tandis que les autres s'estompent.

??? info "📐 Pourquoi la ligne du portefeuille peut différer des positions"

    La ligne du portefeuille correspond au rendement que mesure le tableau de bord, le
    [rendement pondéré dans le temps](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md),
    et non le gain de vos positions sur le capital qu'elles ont employé. Les deux peuvent donc différer, même avec
    toutes les positions cochées ; une phrase sous le graphique le précise.

    Les jours où vos dettes dépassent ce que vous détenez, il n'y a pas de rendement pondéré dans le temps ; la ligne
    présente donc un trou en **%**
    ([Quand aucun TWRR n'est affiché](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md#when-no-twrr)).

---

## 🔄 Glissant — comparer les actifs entre eux

**Glissant** affiche, pour chaque position cochée, le pourcentage de variation du **prix** de l'actif sur une fenêtre
qui glisse le long de la période. Ainsi, des actifs achetés à des dates différentes se comparent sur un pied d'égalité.

- La fenêtre est la plus grande parmi 1 semaine, 1 mois, 3 mois et 1 an qui s'inscrit dans la période ; 1 semaine lorsque
  la période est plus courte.
- La rangée **Fenêtre** au-dessus du graphique propose ces quatre choix et **Personnalisée** : une durée de votre choix
  en semaines, mois ou années. Votre choix est conservé lorsque vous changez de période, puis le mode automatique est rétabli
  lorsque vous quittez la page.
- Cette vue est **par actif** : deux courtiers détenant le même actif partagent une seule ligne. Il n'y a pas de ligne de
  portefeuille, car le portefeuille n'a pas de prix.

!!! example "Une fenêtre de 1 mois"

    La fenêtre de 1 mois correspond à 30 jours. Le 31 mars, une ligne à +4 % signifie que le prix de l'actif était
    4 % plus élevé que le 1er mars.

---

## 🔗 Voir aussi

- 📋 **[Positions](holdings.md)** — le tableau au-dessus du graphique
- 📈 **[Période](period.md)** — ce que chaque position a gagné sur la période

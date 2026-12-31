# ⚖️ Combien chacun de ces actifs a-t-il payé pour son risque ? {: #what-did-each-pay }

Cette section met le risque face à la récompense — l'ampleur des variations de chaque actif et ce qu'il a rapporté en moyenne par an — dans un tableau et un graphique. Avec un indice de référence choisi sous *Comparé à*, elle montre aussi comment chaque actif a évolué avec lui. Vous pouvez la lire [à n'importe quel jour de votre période](#through-time).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-risk-return" alt="Combien chacun de ces actifs a-t-il payé pour son risque ? avec le S&P 500 comme indice de référence : sa ligne colorée en tête du tableau, la barre de temps, et le graphique avec les cercles des actifs, le losange de l'indice de référence et la ligne pointillée" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Outils présentés**

- **Volatilité** — l'ampleur des variations des rendements, sur une base annuelle → [Volatilité](../../../financial-theory/technical-analysis/risk-metrics/volatility.md)
- **Rend. ann.** — le *rendement annuel moyen* : le rendement moyen de la fenêtre, ramené à une année → [Annualisation observée](../../../financial-theory/technical-analysis/risk-metrics/observed-annualization.md)
- **Sortino** — le rendement obtenu par unité de variation à la baisse → [Ratio de Sortino](../../../financial-theory/technical-analysis/risk-metrics/sortino-ratio.md)
- **Sharpe** — le rendement obtenu par unité de volatilité → [Ratio de Sharpe](../../../financial-theory/technical-analysis/risk-metrics/sharpe-ratio.md)
- **Bêta** — avec un indice de référence : l'ampleur du mouvement de l'actif lorsque l'indice bougeait → [Bêta et rendement actif](../../../financial-theory/technical-analysis/risk-metrics/beta-active-return.md#interpretation)
- **Corrélation** — avec un indice de référence : à quel point les deux ont évolué ensemble → [Choix de l'indice de référence](../../../financial-theory/technical-analysis/risk-metrics/benchmark-selection.md#interpretation)
- **Écart**, **Tracking error** et **Ratio d'information** — avec un indice de référence : de combien chaque actif a fini au-dessus ou en dessous sur la fenêtre, en points de pourcentage ; à quel point les deux se sont éloignés, sur un an ; et à quel point cet écart a été régulier → [Bêta et rendement actif](../../../financial-theory/technical-analysis/risk-metrics/beta-active-return.md#interpretation)
- **Droite risque/rendement** — avec un indice de référence : la ligne pointillée tracée à travers lui sur le graphique → [La droite risque/rendement](../../../financial-theory/technical-analysis/risk-metrics/benchmark-selection.md#the-risk-return-line)

**Comment le lire**

- **Pas un classement** : le tableau s'ouvre avec la ligne de l'indice de référence, puis votre sélection dans son propre ordre. Cliquez sur un titre de colonne pour trier.
- **La fenêtre** est ce sur quoi les chiffres sont mesurés. Sous le tableau, **Mesuré au** indique quels jours.
- **Sur le graphique**, plus à droite signifie plus de variation et plus haut signifie plus de rendement moyen ; l'indice de référence est le losange. Un cercle au-dessus de la ligne pointillée a été mieux rémunéré pour son risque que l'indice de référence. Cliquez sur une ligne ou un cercle pour mettre cet actif en évidence dans les deux.

!!! warning "Le rendement annuel moyen n'est pas le rendement que vous avez vécu"

    Sur un actif très volatil, le rendement réellement vécu est plus faible : ne lisez pas la hauteur d'un point comme ce que l'actif a rapporté. Il provient en outre des seuls cours — coupons et dividendes ne sont pas encore inclus.

    Sur moins d'un an, le chiffre est une projection, et non ce que l'actif a réellement rapporté, et il peut descendre sous −100 % : l'aide de la colonne le dit alors.

## ⏳ Les mêmes chiffres dans le temps {: #through-time }

1. Choisissez la **Fenêtre** : 3 mois, 6 mois, 1 an, toute la **Période** de la page, ou une durée de votre choix, de 3 mois à 3 ans.
2. Faites glisser la barre de temps, ou appuyez sur ▶ pour voir les points bouger. Tout à droite, c'est le dernier jour.
3. Avec un indice de référence, **Centre des quadrants** choisit ce qui divise le graphique en quatre : l'indice de référence, ou l'indice d'aujourd'hui maintenu fixe.

**Ce que vous voyez**

- **Un point** est la fenêtre qui se termine le jour indiqué par la barre de temps, mesurée sur le cours de l'actif.
- **Ses deux barres d'erreur** disent à quel point ses deux chiffres sont incertains. Sur une fenêtre courte, un point monte et descend beaucoup : son rendement relève surtout du hasard.
- **La ligne pointillée plus pâle** est la ligne de trois mois plus tôt.

??? info "Un actif manque sur le graphique"

    - Il n'a pas encore une fenêtre entière de cours. Une note indique à partir de quel jour il apparaît.
    - L'un de ses cours dans la fenêtre est enregistré à zéro : corrigez-le sur la page de l'actif.
    - Sa ligne reste dans le tableau, estompée.

## 🎯 Choisir l'indice de référence {: #choosing-the-benchmark }

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-benchmark-picker" alt="Le sélecteur Comparé à ouvert : recherche, filtres Type et Devise, les actifs utilisables, puis, en lecture seule, ceux qui ne le sont pas sur cette période, chacun avec sa raison" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- **Un seul indice de référence pour toutes les pages de risque** : votre choix sous *Comparé à* s'applique aussi au Tableau de bord et aux pages de risque du courtier et de l'actif, afin qu'elles restent comparables.
- **Sa ligne ouvre le tableau**, avec un tiret sous **Bêta** et **Corrélation** : l'indice de référence n'est pas comparé à lui-même. Il peut aussi faire partie de vos actifs sélectionnés.
- **Les actifs qui ne peuvent pas être mesurés sur la période** sont listés à part dans le sélecteur, en lecture seule. Un indice de référence figurant parmi eux reste choisi mais n'est pas utilisé tant que vous n'avez pas choisi une période qui lui convient.

---

*[⬅️ Retour à l'onglet Corrélation](index.md)*

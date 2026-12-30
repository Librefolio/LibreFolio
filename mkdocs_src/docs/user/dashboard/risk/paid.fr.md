# ⚖️ Suis-je rémunéré pour ce risque ? {: #being-paid }

Le risque ne vaut la peine d'être pris que s'il rapporte. Ce bloc compare le rendement de votre portefeuille et de chaque position à ses variations — dans un tableau et dans un graphique — et, si vous en choisissez un, à un indice de référence.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-paid" alt="Le bloc Suis-je rémunéré pour ce risque ?, comparé à l'indice MSCI World : le tableau ouvert par les lignes Portefeuille et indice de référence, avec Poids, Volatilité, Rendement ann., Sortino, Sharpe, Bêta et Corrélation ; le graphique risque/rendement avec les points des positions et du portefeuille dimensionnés par le poids, le losange de l'indice de référence et la ligne pointillée partant du taux sans risque ; et les notes sous le graphique" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Outils affichés**

- **Volatilité** — l'ampleur des variations des rendements sur un an → [Volatilité](../../../financial-theory/technical-analysis/risk-metrics/volatility.md)
- **Rendement ann.** — le rendement moyen, ramené à une année. Mesuré sur moins d'un an, c'est une projection et non ce qui a réellement été rapporté, et il peut descendre sous −100 % : l'aide de la colonne le dit alors. → [Annualisation observée](../../../financial-theory/technical-analysis/risk-metrics/observed-annualization.md)
- **Sortino** — le rendement obtenu pour chaque unité de variation à la baisse → [Ratio de Sortino](../../../financial-theory/technical-analysis/risk-metrics/sortino-ratio.md)
- **Sharpe** — le rendement obtenu pour chaque unité de variation, à la hausse ou à la baisse → [Ratio de Sharpe](../../../financial-theory/technical-analysis/risk-metrics/sharpe-ratio.md)
- **Bêta** — l'ampleur du mouvement d'une position lorsque l'indice de référence bouge → [Bêta et rendement actif](../../../financial-theory/technical-analysis/risk-metrics/beta-active-return.md)
- **Corrélation** — à quel point une position évolue avec l'indice de référence → [Corrélation](../../../financial-theory/technical-analysis/risk-metrics/correlation.md)
- **Écart**, **Tracking error** et **Ratio d'information** — avec un indice de référence, dans les trois encadrés sous **Comparé à**, chacun avec une phrase qui le lit et la période qu'il couvre : de combien votre portefeuille a fini au-dessus ou en dessous sur la période, en points de pourcentage ; à quel point les deux se sont éloignés, sur un an ; et à quel point cet écart a été régulier. Si une position a son premier prix à l'intérieur de la période, les encadrés la couvrent quand même en entier, tandis que le **Bêta** et la **Corrélation** de chaque position partent du jour où toutes ont un prix. → [Bêta et rendement actif](../../../financial-theory/technical-analysis/risk-metrics/beta-active-return.md#interpretation)
- **Rendement par année** — les barres à côté du graphique risque/rendement : le rendement de votre portefeuille pour chaque année civile à côté de celui des indices de référence → [Rendement par année](#by-year)
- **Comparé à** et la ligne pointillée — votre indice de référence, et la ligne entre une meilleure et une moins bonne rémunération → [Sélection de l'indice de référence](../../../financial-theory/technical-analysis/risk-metrics/benchmark-selection.md#the-risk-return-line)

**Comment le lire**

- **Choisissez un indice de référence** dans **Comparé à** — un tracker d'un large indice mondial est le plus pertinent. Il s'applique à toutes les pages Risque et ajoute les colonnes **Bêta** et **Corrélation**.
- **Le taux sans risque** à côté de **Comparé à** trace le début de la ligne pointillée et entre dans Sharpe et Sortino → [Le taux sans risque](index.md#risk-free-rate)
- **Au-dessus de la ligne pointillée**, un point était mieux rémunéré pour son risque que l'indice de référence — ou, sans indice de référence, que votre portefeuille.
- **Cliquez** sur le titre d'une colonne pour trier le tableau, ou sur une ligne pour trouver son point dans le graphique. Survolez un titre (sur un téléphone, maintenez-le enfoncé) pour savoir ce qu'il mesure.
- **La ligne Portefeuille** suit le portefeuille tel que vous l'avez réellement détenu, jour après jour, avec vos achats et vos ventes. Les dividendes et les intérêts y sont compris.
- **La ligne d'une position** lit le cours de cet actif sur la période : les dividendes et les coupons ne sont pas encore comptés.

---

## 📊 Rendement par année {: #by-year }

Les barres répondent à la question « comment s'est passée chaque année ? », depuis que votre portefeuille existe. Elles **ne suivent pas la période** choisie en haut de la page. Sur un écran large, elles sont à côté du graphique risque/rendement ; sur un écran plus étroit, elles viennent d'abord, au-dessus du graphique.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-paid-bars" alt="Les barres du Rendement par année : un groupe par année civile, le portefeuille à côté des indices de référence, un badge au-dessus du graphique pour chaque série, et un astérisque sur une année qui n'est pas entière" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

1. Affichez ou masquez une série avec son badge. Les indices de référence sont les actifs marqués « Référence » ; celui de **Comparé à** vient en premier, et les trois premiers sont allumés au départ.
2. Quand toutes les années ne tiennent pas, le graphique s'ouvre sur les plus récentes : faites-le glisser, ou utilisez deux doigts sur un téléphone, pour voir les précédentes.
3. Survolez une année pour lire les chiffres. Une année marquée \* n'est pas entière : l'infobulle indique de quand à quand.

Si un indice de référence n'a pas de barre dans les années à l'écran, un bouton **Synchroniser** apparaît sous le graphique : il télécharge les prix de cet indice pour ces années, puis les barres sont redessinées. Aucun téléchargement ne démarre tout seul.

Il aide si l'actif existait déjà ces années-là et que LibreFolio n'a pas ses prix. Un actif plus récent reste sans barre ces années-là.

!!! example "Un portefeuille ouvert en mai 2022"

    Son groupe 2022 est marqué \*, car il commence en mai. Un indice de référence n'a pas de barre pour une année où il n'avait pas de cours : ce n'est pas un zéro.

---

## ⏳ Le même graphique dans le temps {: #through-time }

Le tableau et le graphique peuvent se lire à n'importe quel jour de votre période. Chaque point est alors mesuré sur la **fenêtre** : les jours qui se terminent à cette date.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-paid-time" alt="Le graphique risque/rendement avec sa barre de temps en dessous : les points des positions, du portefeuille et de l'indice de référence, chacun avec ses deux barres d'erreur, les quadrants, et la ligne pointillée avec sa copie plus pâle de trois mois plus tôt" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

1. Choisissez la **Fenêtre** : 3 mois, 6 mois, 1 an, toute la **Période** de la page, ou une durée de votre choix, de 3 mois à 3 ans.
2. Faites glisser la barre de temps, ou appuyez sur ▶ pour voir les points bouger. Tout à droite, c'est le dernier jour.
3. Avec un indice de référence, sous **Centre des quadrants**, choisissez ce qui divise le graphique en quatre : l'indice de référence, votre portefeuille, ou l'indice d'aujourd'hui maintenu fixe.

**Ce que vous voyez**

- **Mesuré au** indique à quel jour et à quelle fenêtre se rapportent les chiffres. La mention **ce n'est pas aujourd'hui** signale que la barre est dans le passé.
- **Les deux barres d'erreur** d'un point disent à quel point ses deux chiffres sont incertains. Sur une fenêtre courte, le rendement relève surtout du hasard.
- **La ligne pointillée plus pâle** est la ligne de trois mois plus tôt.
- **Les poids** sont ceux d'aujourd'hui le dernier jour, et ceux du jour affiché les autres jours.

!!! example "Un point au 1er mars"

    Avec une fenêtre de 1 an, le point d'un fonds au 1er mars 2025 est mesuré de mars 2024 à mars 2025. Son infobulle ajoute ce que le fonds a rapporté sur ces jours.

??? info "Une position manque sur le graphique"

    - Elle n'a pas encore une fenêtre entière de cours. Une note indique à partir de quel jour elle apparaît.
    - L'un de ses cours dans la fenêtre est enregistré à zéro : corrigez-le sur la page de l'actif.
    - Sa ligne reste dans le tableau, estompée. Le Portefeuille la compte toujours pour les jours où vous la déteniez.
    - Une position que vous ne déteniez pas ce jour-là ne manque pas : son point est creux, mesuré sur son cours, et son nom est en italique.

??? info "Bêta et corrélation du portefeuille proches de zéro"

    Un portefeuille avec beaucoup de liquidités bouge peu avec le marché. Il en va de même avec de nombreux mouvements qui ne sont pas des mouvements de marché : transferts entre des courtiers que vous détenez avec des parts différentes, ajustements, achats éloignés du prix du marché. Son bêta et sa corrélation restent alors proches de zéro, et c'est le bon chiffre.

---

*[⬅️ Retour à l'onglet Risque](index.md)*

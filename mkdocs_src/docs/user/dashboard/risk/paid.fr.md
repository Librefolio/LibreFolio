# ⚖️ Suis-je rémunéré pour ce risque ? {: #being-paid }

Le risque ne vaut la peine d'être pris que s'il rapporte. Ce bloc compare le rendement de votre portefeuille et de chaque position à ses variations — dans un tableau et dans un graphique — et, si vous en choisissez un, à un indice de référence.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-paid" alt="Le bloc Suis-je rémunéré pour ce risque ?, comparé à l'indice MSCI World : le tableau ouvert par les lignes Portefeuille et indice de référence, avec Poids, Volatilité, Rendement ann., Sortino, Sharpe, Bêta et Corrélation ; le graphique risque/rendement avec les points des positions et du portefeuille dimensionnés par le poids, le losange de l'indice de référence et la ligne pointillée partant du taux sans risque ; et les notes sous le graphique" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Outils affichés**

- **Volatilité** — l'ampleur des variations des rendements sur un an → [Volatilité](../../../financial-theory/technical-analysis/risk-metrics/volatility.md)
- **Rendement ann.** — le rendement moyen, ramené à une année → [Annualisation observée](../../../financial-theory/technical-analysis/risk-metrics/observed-annualization.md)
- **Sortino** — le rendement obtenu pour chaque unité de variation à la baisse → [Ratio de Sortino](../../../financial-theory/technical-analysis/risk-metrics/sortino-ratio.md)
- **Sharpe** — le rendement obtenu pour chaque unité de variation, à la hausse ou à la baisse → [Ratio de Sharpe](../../../financial-theory/technical-analysis/risk-metrics/sharpe-ratio.md)
- **Bêta** — l'ampleur du mouvement d'une position lorsque l'indice de référence bouge → [Bêta et rendement actif](../../../financial-theory/technical-analysis/risk-metrics/beta-active-return.md)
- **Corrélation** — à quel point une position évolue avec l'indice de référence → [Corrélation](../../../financial-theory/technical-analysis/risk-metrics/correlation.md)
- **Écart**, **Tracking error** et **Ratio d'information** — avec un indice de référence, dans les trois encadrés sous **Comparé à**, chacun avec une phrase qui le lit et la période qu'il couvre : de combien votre portefeuille a fini au-dessus ou en dessous sur la période, en points de pourcentage ; à quel point les deux se sont éloignés, sur un an ; et à quel point cet écart a été régulier → [Bêta et rendement actif](../../../financial-theory/technical-analysis/risk-metrics/beta-active-return.md#interpretation)
- **Rendement par année** — avec un indice de référence, les barres sous le tableau : le rendement de votre portefeuille pour chaque année civile à côté de celui de l'indice de référence et des autres actifs marqués « Référence ». Les trois premiers sont allumés, un badge au-dessus du graphique affiche ou masque une série, et une année marquée \* n'est pas entière → [Bêta et rendement actif](../../../financial-theory/technical-analysis/risk-metrics/beta-active-return.md#interpretation)
- **Comparé à** et la ligne pointillée — votre indice de référence, et la ligne entre une meilleure et une moins bonne rémunération → [Sélection de l'indice de référence](../../../financial-theory/technical-analysis/risk-metrics/benchmark-selection.md#the-risk-return-line)

**Comment le lire**

- **Choisissez un indice de référence** dans **Comparer avec** — un tracker d'un large indice mondial est le plus pertinent. Il s'applique à toutes les pages Risque et ajoute les colonnes **Bêta** et **Corrélation**.
- **Le taux sans risque** à côté de **Comparer avec** trace le début de la ligne pointillée et entre dans Sharpe et Sortino → [Le taux sans risque](index.md#risk-free-rate)
- **Au-dessus de la ligne pointillée**, un point était mieux rémunéré pour son risque que l'indice de référence — ou, sans indice de référence, que votre portefeuille.
- **Cliquez** sur le titre d'une colonne pour trier le tableau, ou sur une ligne pour trouver son point dans le graphique. Survolez un titre (sur un téléphone, maintenez-le enfoncé) pour savoir ce qu'il mesure.
- **La ligne Portefeuille** (*Portefeuille, positions actuelles*) rejoue les positions actuelles, aux poids actuels, sur la période — le titre indique *sur la composition actuelle* — elle ne correspond donc pas à l'historique de vos transactions. Les rendements proviennent uniquement des prix, sans dividendes ni coupons pour l'instant.

---

*[⬅️ Retour à l'onglet Risque](index.md)*

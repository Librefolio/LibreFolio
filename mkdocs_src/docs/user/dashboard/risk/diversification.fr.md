# 🧩 Suis-je aussi diversifié que je le pense ? {: #diversification }

Détenir de nombreuses positions ne revient pas à être diversifié. Ce bloc montre quelles positions portent réellement votre risque, et lesquelles évoluent si étroitement ensemble qu'elles constituent le même pari.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-diversification" alt="Le bloc Suis-je aussi diversifié que je le pense ? : la phrase sous le titre ; les cartes Combien de paris indépendants est-ce que je détiens vraiment ?, La répartition de l'argent a-t-elle apporté quelque chose ? et Quelle part de mon portefeuille n'est pas mesurée ici ? ; les positions avec leur poids, leur contribution au risque et la barre bidirectionnelle ; et Lesquelles de ces positions sont le même pari ?, avec sa matrice, Les plus similaires et Celles qui se compensent" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Outils affichés**

- **Combien de paris indépendants est-ce que je détiens vraiment ?** — le nombre effectif de positions : à quel point votre argent est réparti uniformément entre les positions qui ont un prix — les liquidités et les positions sans prix sont exclues, il ne dépasse donc jamais leur nombre → [Concentration](../../../financial-theory/technical-analysis/risk-metrics/concentration.md)
- **La répartition de l'argent a-t-elle apporté quelque chose ?** — à quel point vos positions s'amortissent mutuellement : 1 signifie aucun bénéfice, une valeur plus élevée signifie davantage, jusqu'à environ √N pour N positions → [Concentration](../../../financial-theory/technical-analysis/risk-metrics/concentration.md)
- **Quelle part de mon portefeuille n'est pas mesurée ici ?** — les liquidités, plus les positions sans prix exploitables → [Qualité des données](../../../financial-theory/technical-analysis/risk-metrics/data-quality/exclusions.md#excluded-weight)
- **Poids** et **contribution au risque** — la part de votre argent et de votre risque que représente chaque position → [Contribution au risque](../../../financial-theory/technical-analysis/risk-metrics/risk-contribution.md)
- **Lesquelles de ces positions sont le même pari ?** — à quel point chaque paire de positions évolue ensemble → [Corrélation](../../../financial-theory/technical-analysis/risk-metrics/correlation.md)

**Comment le lire**

- **Une longue barre rouge** à droite signale une position qui porte une part de votre risque supérieure à ce que son poids suggère ; lorsqu'une position ressort, la phrase sous le titre la nomme.
- **Dans la matrice**, les paires bleues évoluent ensemble, donc détenir les deux apporte peu ; les paires rouges évoluent en sens opposé et s'amortissent mutuellement. Ses cinq boutons d'ordre — par similarité, type, secteur, région et nom — sont toujours présents ; celui pour lequel vos positions n'ont pas de données est grisé et indique pourquoi lorsqu'on appuie dessus.
- **Survolez un carré** pour obtenir sa valeur en clair. Les listes *Les plus similaires* et *Celles qui se compensent* mettent en évidence les paires qui méritent un coup d'œil.

---

*[⬅️ Retour à l'onglet Risque](index.md)*

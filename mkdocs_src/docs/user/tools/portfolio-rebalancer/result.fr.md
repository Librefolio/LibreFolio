# 📊 4. Lecture du résultat {: #reading-the-result }

Un plan calculé s'ouvre sur le même en-tête que dans le PAC : les
[cadres **Qualité du plan** et **Score**](../pac-allocator/result.md), les badges de résultat, le **Score** avec son
$\lambda$, la **Distance en argent** $D/F$ et les **Frais et commissions** $C$ (avec **La cible avant tout**, la
distance et les coûts séparément), ainsi que les notes. Les résultats (**Plan disponible** avec
**Optimum prouvé** ou **Optimum local**, **Aucune opération**,
**Infaisable avec ces contraintes**, **Aucun plan dans les limites**,
**Données supplémentaires nécessaires**, **Entrée non valide**, **Scénario non pris en charge**) ont
la même signification que dans le PAC : voir
[Lecture du résultat](../pac-allocator/result.md) dans l'allocateur PAC.

Lorsqu'aucun plan n'existe et que l'étape **Cibles** comporte des limites, le message indique
**Aucune solution avec ces limites** et liste chaque ligne comportant une limite, avec son
minimum et son maximum, chaque ligne étant accompagnée d'un lien vers l'étape **Cibles**. Le planificateur
ne choisit pas quelle limite assouplir.

## 🗂️ Organisation d'un plan

1. **Chiffres clés** :
    - **Vaut aujourd'hui** : l'ensemble du portefeuille aujourd'hui, $F$ : les actifs que vous détenez à
      leur cours de cotation, plus toutes les liquidités et tous les versements choisis pour le plan.
      En dessous, les deux parties, **Actifs** et **Liquidités**.
    - **Vaudra après** : l'ensemble du portefeuille après le plan, les actifs et les
      liquidités restants. Il s'agit de la valeur d'aujourd'hui diminuée des coûts et frais.
    - **Frais et commissions** : ce que le plan vous coûte, $C$, avec ses composantes ci-dessous.
    - **Écart maximal à l'objectif** : l'écart de la ligne la plus éloignée de sa cible
      après le plan, en points de pourcentage, avec la même valeur avant le
      plan. Les entrées d'actifs et de liquidités comptent, **Toutes les liquidités** avec une
      cible comprise ; la partie sans cible ne compte pas.
    - **Resté en liquidités** : toutes les liquidités à la fin du plan, avec, devise par
      devise, combien il y en avait au départ et combien il en reste.
    - **Ordres** : combien d'ordres le plan vous demande de passer, avec combien de
      courtiers, de transferts et de changes de devises il implique.
2. **Allocation par ligne** : pour chaque actif et chaque entrée de liquidités, sa
   **Part aujourd'hui** et sa **Valeur aujourd'hui**, sa **Part cible** et
   sa **Valeur idéale**, sa **Part finale** et sa **Valeur finale**, l'**Écart à l'idéal**,
   et la **Valeur achetée**. Chaque part est une part de l'ensemble du portefeuille
   aujourd'hui, liquidités comprises. Les deux dernières lignes répartissent ce qui n'a
   pas de cible : **Liquidités sans objectif** et **Frais et commissions**. Lorsqu'une ligne a
   une limite, des colonnes **Minimum** et **Maximum** apparaissent.
    - Avec une cible, la ligne
      [**Toutes les liquidités**](routing-targets.md#targets) prend la place de
      **Liquidités sans objectif**.
    - Avec des limites seules, c'est une ligne en plus qui répète **Liquidités sans
      objectif**, à comparer avec vos limites. Elle ne s'ajoute pas aux 100 %.
3. **Plan opérationnel** : les étapes à suivre, numérotées. D'abord les dépôts,
   les transferts et les changes de devises, dans l'ordre indiqué, puis les achats,
   un tableau par courtier, avec l'en-tête **Achats sur** suivi du nom du courtier. Le
   détail d'un ordre fonctionne comme dans le PAC.

    <div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
        <img class="gallery-img" data-category="tools" data-name="rebalancer-result-plan" alt="Le Plan opérationnel en étapes numérotées : un versement chez le courtier, puis le tableau Ventes sur Interactive Brokers, avec la vente de 6 titres Apple, son prix, sa plus-value et son impôt, puis Achats sur Interactive Brokers, avec l'achat de 5 titres Microsoft">
    </div>

4. **Expositions – aujourd'hui, après le plan, objectif** : comment l'ensemble du portefeuille,
   liquidités comprises, se répartit selon le type d'actif, le secteur et le pays, aujourd'hui, après le
   plan et au niveau de votre cible. Les liquidités constituent la dernière ligne de chaque graphique. Les graphiques ne
   modifient pas le plan.
5. **Soldes par courtier et devise** : comment chaque solde de trésorerie évolue, avec les colonnes
   **Transferts entrants** et **Transferts sortants**, et ce qui reste.
6. **Preuve et solveur** : comme dans le PAC.

Le mode confidentialité masque les mêmes chiffres que dans le PAC, ainsi que les quantités de vos positions.

---

## 🔗 Voir aussi

- ⚖️ **[Rééquilibreur de portefeuille](index.md)** — les étapes du planificateur et ses limites
- 📊 **[Lecture du résultat dans l'allocateur PAC](../pac-allocator/result.md)** — les résultats et l'en-tête en détail

<nav class="lf-step-nav" markdown>
[← 3. Stratégie et calcul](strategy.md){ .lf-step-nav__prev }
</nav>

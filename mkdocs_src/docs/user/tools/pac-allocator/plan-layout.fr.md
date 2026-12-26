# 🗂️ Comment un plan est organisé

**Allocation par ligne** et **Plan opérationnel** sont ouverts au départ ; les autres sections s'ouvrent à la demande.
**Tout développer** et **Tout réduire** agissent sur elles toutes ensemble.

1. **Chiffres clés** : **Base des cibles**, **Investi après**, **Resté en liquidités**, **Liquidités choisies**,
   **Frais et commissions** et **Ordres**, chacun avec un **?** qui l'explique. Sous la plupart d'entre eux, les parties qui
   les composent. À côté, l'encadré **Calcul** : combien de temps l'optimiseur a travaillé, avec ses limites
   et, à partir du deuxième tour, le nombre de **Tours**.
2. **Allocation par ligne** : pour chaque Actif, et pour chaque ligne de liquidités avec une cible, sa **Part cible** à côté de sa **Part finale**, sa **Valeur idéale**,
   sa **Valeur finale** et son **Écart à l'idéal**. Les deux dernières lignes, **Liquidités libres** et **Coûts de la base**,
   complètent les 100 % de la base. Lorsqu'une ligne a une limite, des colonnes **Minimum** et **Maximum** apparaissent.
    - Avec une cible, la ligne [**Toutes les liquidités**](cash-targets.md#all-the-cash) prend la place de **Liquidités libres**.
    - Avec des limites seules, **Toutes les liquidités** est une ligne de plus, hors des 100 %, avec sa valeur finale et ses limites.
    - Les lignes de liquidités sans cible peuvent montrer le même argent plus d'une fois : une ligne sous le tableau le signale.
3. **Plan opérationnel** : les étapes à suivre, dans l'ordre : les liquidités (**Liquidités disponibles**, **Virement**,
   **Dépôt**), les opérations de change que vous effectuez vous-même, puis un tableau d'ordres par Courtier. Une conversion
   que le Courtier effectue lors d'un achat s'affiche au-dessus de ses ordres comme une **Conversion automatique**.
4. **Expositions – idéal vs réel** : cartes et barres par pays, type et secteur, à partir des compositions des
   Actifs. Elles ne changent pas le plan.
5. **Soldes par courtier et devise** : comment chaque solde de trésorerie évolue, et ce qu'il en reste.
6. **Preuve et solveur** : les badges de résultat, de preuve et d'arrêt, la valeur exacte du score, les critères de
   départage dans leur ordre, les étapes du solveur et les durées. **Preuve et durées**, en haut du résultat, l'ouvre.

!!! example "Lire une ligne de l'Allocation par ligne"

    La base des cibles est de 1 000,00 EUR et un ETF a une cible de 60 %. Sa **Valeur idéale** est de 600,00 ; le plan
    achète 11 unités à 52,00, donc sa **Valeur finale** est de 572,00 et son **Écart à l'idéal** de −28,00.

Sans plan (**Infaisable avec ces contraintes** ou **Aucun plan dans les limites**), **Preuve et solveur** est la seule
section, et les chiffres clés n'affichent que l'encadré **Calcul**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-result-plan" alt="Le Plan opérationnel : des étapes numérotées, d'abord les virements et le dépôt qui amènent les liquidités chez un Courtier, puis une opération de change de devises avec son taux, chacune avec son montant ; ensuite les ordres de ce Courtier, avec Instruction, Prix, Montant de l'ordre et Frais ; puis les ordres du Courtier suivant">
</div>

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-result-proof" alt="La section Preuve et solveur : les badges Résultat, Preuve et Arrêt ; la valeur exacte du Score, avec son λ, la Distance en argent et les Frais et commissions ; les critères de départage dans l'ordre, Moins d'opérations, Priorité des courtiers et des sources et un ordre fixe des Actifs et des Courtiers ; le tableau des Étapes du solveur ; les Durées du backend ; et Répartition du temps, une barre des phases du calcul">
</div>

## 🔎 Un ordre en détail

Cliquez sur un ordre, ou sur son bouton **Détail**. Le détail affiche l'instruction, la quantité, les prix utilisés
(prix source, prix médian et prix avec la marge sur le prix), le débit de liquidités et les frais, les conversions qui
le financent, ainsi que la priorité, la limite et les minimums de sa route. **Afficher la provenance** liste l'origine
de chaque valeur, **Copié** ou **Manuel**, avec sa date et son heure.

---

<nav class="lf-step-nav" markdown>
[← 5. Lire le résultat](result.md){ .lf-step-nav__prev }
</nav>

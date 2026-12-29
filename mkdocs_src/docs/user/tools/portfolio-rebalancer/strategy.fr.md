# 🧠 3. Stratégie et calcul

Combien le plan peut dépenser pour se rapprocher des cibles, la dernière vérification avant le calcul, et ce que le moteur en fait.

## 💱 Change (uniquement si nécessaire)

Comme dans le PAC : un taux par paire de devises, **Auto** ou **Manuel**, un
**Spread de conversion**, le contrôle de cohérence entre les taux et la règle
d'arrondi. Voir [Change](../pac-allocator/fx.md) dans l'allocateur PAC.

## 🧠 Stratégie {: #strategy }

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="rebalancer-step-strategy" alt="L'étape Stratégie avec Investir et vendre choisi : en dessous, les cinq choix de Fidélité à la cible, avec Équilibré choisi, et le tableau Coût maximal acceptable, avec des sommes d'argent au mauvais endroit, dont une marquée comme référence, et ce que le plan peut dépenser pour chacune à trois niveaux de fidélité">
</div>

Il y a deux stratégies :

- **Investir seulement** : cette stratégie utilise les liquidités pour acheter ce qui est sous la cible. Elle ne vend rien.
- **Investir et vendre** : cette stratégie peut aussi vendre, sur les routes où **Vendre** est activé, pour se rapprocher davantage des cibles.

Pour estimer les impôts sur les ventes, **Investir et vendre** a besoin du **Prix de revient moyen** des positions qu'elle peut vendre, à l'étape **Actifs**, et de vos règles fiscales, à l'étape **Fiscalité**. Ce sont des estimations prudentes, pas un calcul fiscal.

En dessous, vous choisissez la **Fidélité à la cible**, avec les mêmes cinq choix que dans le PAC : **Attentif aux coûts**, **Équilibré** (par défaut), **Fidèle à la cible**, **La cible avant tout** et **Personnalisée**.

Parmi tous les plans qui respectent vos paramètres, le calcul choisit celui dont le score est le plus faible :

$$
J = \lambda\,\frac{D}{F} + C
$$

- $F$ est le total qui entre dans le plan, la base des cibles.
- $D$ est la distance aux cibles, sur chaque actif, chaque poste de liquidités avec une cible et la part du total qui ne se retrouve ni dans l'un ni dans l'autre. Cette somme n'est toute la règle que lorsqu'aucun poste de liquidités n'a de cible :

    $$
    D = \sum_i \big(V_i - w_i\,F\big)^2 + \sum_c \big(K_c - w_c\,F\big)^2 + N^2,
    \qquad N = F - \sum_i V_i - \sum_c K_c
    $$

    où $V_i$ est la valeur de l'actif $i$ après le plan (les unités que vous détenez plus celles achetées, moins celles vendues, au prix de cotation, hors frais et marge sur le prix), $K_c$ les liquidités laissées dans le poste de liquidités $c$, les deux dans la devise de valorisation, et $N$ ce qui ne se retrouve dans aucun actif ni dans aucun poste de liquidités avec une cible propre : les autres liquidités, les versements non utilisés et l'argent que le plan dépense.

    Avec une cible sur des liquidités, l'argent que le plan dépense compte comme s'il était encore en liquidités, là où il pèse le plus : payer des frais ne rapproche jamais le plan des cibles. Avec une cible $w$ sur [**Toutes les liquidités**](routing-targets.md#targets), les liquidités sans cible propre sont mesurées à partir de $w\,F$, et non de zéro.

- $C$ correspond aux **Frais et commissions** : ce que le plan vous coûte, c'est-à-dire les frais, les spreads de change, les marges sur le prix, les impôts sur les ventes et l'arrondi.
- $\lambda$ provient de la fidélité : $1/4$ pour **Attentif aux coûts**, $1$ pour **Équilibré**, $4$ pour **Fidèle à la cible**, et pour **Personnalisée**, la valeur calculée à partir du chiffre que vous saisissez. **La cible avant tout** n'a pas de $\lambda$ : le plan rend d'abord $D$ aussi petit que possible, puis, parmi ces plans, $C$.

Le tableau **Coût maximal acceptable** convertit la fidélité en argent, comme dans le PAC, mais sur $F$ : la ligne au-dessus indique *Les chiffres valent pour votre total de* suivi de $F$. Chaque ligne correspond à une somme d'argent au mauvais endroit $d$ : la ligne **référence** est le montant rond le plus proche de $5\%$ de $F$, choisi comme dans le PAC, et les autres lignes en sont un cinquième, la moitié et le double. Chaque cellule est le maximum que le plan peut dépenser pour remettre cet argent là où les cibles le veulent :

$$
\frac{2\,\lambda\,d^2}{F}
$$

Si le remettre en place coûte plus cher, le plan laisse l'argent où il est. Le tableau n'est donc pas un budget que le plan dépense : c'est le prix au-delà duquel le plan préfère l'écart au coût. **La cible avant tout** n'a pas de colonne, car elle n'a pas de maximum. Avec **Personnalisée**, le chiffre que vous saisissez est la cellule de la ligne de référence.

Parmi les plans ayant le même score, le calcul privilégie le plus petit nombre d'opérations (ordres, dépôts, transferts et changes de devises), puis la plus petite somme des numéros de **Priorité** des routes utilisées par le plan, puis un ordre fixe des actifs et des courtiers.

## ✅ Récapitulatif, copies et attente

L'étape **Récapitulatif**, la façon dont les valeurs copiées sont marquées et relues, et le panneau **Calcul en cours** fonctionnent comme dans le PAC : voir [Récapitulatif](../pac-allocator/strategy.md#review), [Valeurs copiées ou saisies](../pac-allocator/index.md#copied-or-typed-values) et [Pendant le calcul](../pac-allocator/strategy.md#while-it-calculates) dans l'allocateur PAC. Il en va de même pour le choix de [continuer à chercher](../pac-allocator/strategy.md#keep-searching) quand un plan n'est pas prouvé le meilleur.

Avant un calcul, les positions que vous avez copiées et non modifiées sont relues depuis LibreFolio, comme les prix, les taux et les soldes ; une position copiée que LibreFolio n'a plus est lue comme clôturée, à zéro. Une quantité que vous avez modifiée reste telle que vous l'avez saisie.

## 🧮 Ce que fait le moteur de calcul

Le moteur est celui de l'allocateur PAC, avec vos positions intégrées. Ses trois propriétés valent aussi ici : il achète par incréments de chaque courtier, ses chiffres publiés proviennent d'une arithmétique exacte, et il ne fait jamais passer un plan non prouvé pour optimal.

Chaque calcul lance **trois recherches**, chacune avec son propre point de départ aléatoire. Un plan n'est marqué **Optimum prouvé** que lorsque au moins deux d'entre elles ont terminé leur recherche sur la même meilleure valeur ; sinon, le meilleur plan trouvé est publié comme **Optimum local**. De la même manière, **Impossibilité prouvée** nécessite deux recherches ayant atteint ce verdict. Chaque recherche a une limite de temps, 30 secondes aujourd'hui, de nouveau entière à chaque tour de plus. Sur un serveur doté de moins de trois processeurs utilisables, les recherches s'exécutent à tour de rôle, ce qui peut allonger l'attente.

---

<nav class="lf-step-nav" markdown>
[← 2. Routes et cibles](routing-targets.md){ .lf-step-nav__prev }
[4. Lire le résultat →](result.md){ .lf-step-nav__next }
</nav>

# 🎯 Concentration

La concentration mesure à quel point le poids d'un portefeuille se rassemble sur quelques positions, offrant une lecture qu'un simple décompte des positions ne peut pas fournir.

Elle est traitée ici sous la forme de **deux** chiffres plutôt que d'un seul, et c'est délibéré : le premier compte la façon dont l'argent est réparti, le second vérifie si répartir l'argent a effectivement apporté quelque chose. Lu seul, le premier qualifiera de diversifié un portefeuille qui ne l'est pas.

---

## 🔢 Le chiffre fondé sur le décompte {: #the-count-based-figure }

Le point de départ est l'indice de Herfindahl — la somme des poids au carré :

$$
H = \sum_i w_i^{2}
$$

C'est l'élévation au carré qui en fait une mesure de concentration : un poids de 50 % contribue vingt-cinq fois plus qu'un poids de 10 %, si bien que les grosses positions dominent le total d'une manière qu'un simple décompte ne reflète jamais.

L'inverse transforme cela en quelque chose de lisible, le **nombre d'actifs effectifs** :

$$
N_{eff} = \frac{1}{H}
$$

Il répond à la question : *combien de positions de taille égale produiraient la concentration que j'ai réellement ?* Dix positions de 10 % chacune donnent $H = 10 \times 0.1^2 = 0.1$ et donc exactement 10. Une position de 50 % accompagnée de dix positions de 5 % donne bien moins que onze — le nombre descend vers le décompte des positions qui comptent réellement.

Le chiffre est intuitif précisément parce qu'il s'exprime sur l'échelle d'un décompte tout en ne se comportant pas du tout comme tel. Cette lecture dépend du fait que les poids somment à un. La page Risque s'en assure : elle pondère les positions qu'elle a mesurées sur leur propre total, si bien que son chiffre reste compris entre un et leur décompte. Là où la trésorerie est conservée au dénominateur, les poids ne somment plus à un, et le résultat peut dépasser nettement le nombre de positions — [Où se situe la trésorerie](#where-cash-sits) traite des deux cas.

---

## 🙈 Ce qu'un décompte ne peut pas voir {: #what-a-count-cannot-see }

Le nombre d'actifs effectifs ne lit **que les poids**. Il ne regarde jamais comment les positions se comportent, et c'est là son angle mort — un angle mort total.

Considérons trois portefeuilles détenant chacun dix actifs de poids égal, ne différant que par la corrélation de ces actifs. Outre le chiffre fondé sur le décompte, le tableau montre le **ratio de diversification**, qui compare la volatilité que les positions auraient eue séparément à la volatilité du portefeuille qu'elles forment :

$$
DR = \frac{\sum_i w_i \sigma_i}{\sigma_p}
$$

| Corrélation entre les positions | Nombre d'actifs effectifs | Ratio de diversification |
|---|---|---|
| 0 | **10,00** | 3,15 |
| 0,5 | **10,00** | 1,35 |
| 0,95 | **10,00** | **1,02** |

Le chiffre fondé sur le décompte ne bouge pas d'un centième. Le ratio de diversification s'effondre.

!!! warning "Dix positions qui évoluent ensemble ne font pas dix paris"

    À une corrélation de 0,95, le portefeuille se comporte presque exactement comme une seule position : le ratio de 1,02 dit que répartir l'argent sur dix actifs n'a apporté qu'une réduction de 2 % de la volatilité par rapport à la détention de l'un d'entre eux. Le chiffre fondé sur le décompte indique 10,00 dans les trois cas, et un lecteur qui ne regarderait que ce nombre conclurait que les trois portefeuilles étaient aussi bien diversifiés.

    C'est pourquoi les deux chiffres ont leur place sur la même page et d'un même coup d'œil. L'un mesure comment l'argent est **réparti**, l'autre si la répartition a **fonctionné**.

Les valeurs mesurées ci-dessus sont cohérentes avec le cas idéalisé : pour $n$ positions de poids égal, de volatilité égale et de corrélation par paires constante $\rho$, le ratio vaut $\sqrt{n / (1 + (n-1)\rho)}$, ce qui donne environ 3,16, 1,35 et 1,02 pour les trois lignes du tableau.

---

## 🏦 Le même mot à deux granularités {: #two-granularities }

Un portefeuille peut afficher deux chiffres de concentration différents au même moment, et aucun des deux n'est faux. Ce qui change, c'est **ce qui est considéré comme une seule position**.

Supposons que le même instrument soit détenu chez deux courtiers, à 6 % et 4 % du portefeuille.

- Compté **par position**, il contribue à hauteur de $0.06^2 + 0.04^2 = 0.0052$.
- Comptées **par instrument**, les positions sont d'abord additionnées pour donner 10 %, ce qui contribue à hauteur de $0.10^2 = 0.0100$.

La différence vaut exactement $2 w_1 w_2$, toujours positive. La vue par instrument affiche donc **toujours** la concentration la plus élevée — et, comme le chiffre d'actifs effectifs en est l'inverse, la vue par position affiche **toujours** le nombre le plus rassurant.

!!! info "Deux questions, pas deux réponses"

    *À quel point suis-je concentré par position ?* et *à quel point suis-je concentré par instrument ?* sont deux questions différentes, et un portefeuille réparti entre plusieurs courtiers y répond différemment par construction. La vue par instrument est celle qui correspond à l'exposition de marché : le même fonds détenu sur deux comptes est un seul pari, quel que soit le nombre de lignes qu'il occupe.

    Quand deux chiffres divergent, il faut établir à quelle granularité chacun a compté — et non lequel est correct.

Un chiffre calculé sur les positions est vérifiable sur ce point : les rapports de portefeuille et de courtier de LibreFolio construisent leur indice de Herfindahl à partir des poids de chaque position, et une position y est identifiée **à la fois par son instrument et par son courtier**.

---

## 🪙 Où se situe la trésorerie {: #where-cash-sits }

La trésorerie doit bien être traitée d'une manière ou d'une autre, et ce choix change le résultat. LibreFolio fait deux choix, un par chiffre.

**Sur la page Risque**, le nombre effectif de positions est mesuré sur les seules positions disposant d'un prix, chacune pondérée sur le total de ces positions : la trésorerie et les positions sans série de prix ne figurent pas dans ce dénominateur — le bandeau en haut de la page indique les positions écartées. Le chiffre correspond donc à la lecture simple en nombre de positions égales, et il ne dépasse jamais les positions mesurées.

**Dans les rapports de portefeuille et de courtier**, la règle est énoncée dans le code lui-même : les poids sont la valeur de la position rapportée à la **NAV totale**, et la trésorerie est *incluse dans le dénominateur mais ne constitue pas elle-même un terme de l'indice*. Ce dénominateur doit être positif : avec une NAV totale — la valeur nette — nulle ou négative, il n'y a pas de poids, si bien que le rapport ne fournit ni le poids de la plus grande position ni l'indice (les deux valant null), plutôt qu'un chiffre divisé par une valeur de substitution arbitraire.

La conséquence mérite d'être explicitée, car elle va dans une direction que la plupart des lecteurs ne devineraient pas. La trésorerie dilue chaque poids sans apporter son propre carré, si bien que détenir plus de trésorerie **abaisse** l'indice et donc **augmente** le décompte d'actifs effectifs. Un portefeuille détenant la moitié de sa valeur en trésorerie paraît mieux diversifié que les mêmes positions sans cette trésorerie.

Sous cette règle, l'effet est plus marqué que ne le suggère « paraît mieux ». Notons $s$ la part investie du portefeuille, de sorte que $s = 1 - \text{fraction de trésorerie}$ et que les poids somment à $s$ au lieu de un. Ajouter de la trésorerie à un ensemble fixe de positions multiplie l'indice par $s^{2}$ et le décompte d'actifs effectifs par $1/s^{2}$ ; pour $n$ positions de poids égal, cela vaut exactement

$$
N_{eff} = \frac{n}{s^{2}}
$$

Deux positions et pas de trésorerie donnent 2,00. Les deux mêmes positions donnent 8,00 avec la moitié de la valeur en trésorerie, environ **11,4** avec un peu plus de la moitié en trésorerie, et 200 avec quatre-vingt-dix pour cent de trésorerie. Un portefeuille de deux positions peut donc afficher un chiffre plusieurs fois supérieur à deux, et il n'y a aucune borne supérieure : à mesure que la trésorerie tend vers la totalité du portefeuille, le décompte diverge.

Des poids inégaux tirent dans l'autre sens, si bien qu'un portefeuille déséquilibré détenant peu de trésorerie peut encore afficher moins d'actifs effectifs que de positions. L'inflation elle-même, en revanche, est toujours présente — et la lecture habituelle, une valeur située entre un et le nombre de positions, ne décrit que le cas sans trésorerie.

Cela se défend — la trésorerie est réellement une position non concentrée, et elle réduit réellement l'exposition à un instrument donné —, mais c'est une hypothèse, non un fait neutre, et lire un chiffre de concentration sans connaître cette hypothèse invite à la mauvaise conclusion. Deux portefeuilles aux positions identiques et avec des soldes de trésorerie différents ne sont pas également diversifiés dans leur capital investi.

---

## 💡 Interprétation {: #interpretation }

Lisez les deux chiffres comme une paire, dans cet ordre :

1. **Les actifs effectifs face au nombre réel de positions.** Sur la page Risque, le chiffre ne dépasse jamais les positions mesurées : **en dessous** du décompte, les poids sont déséquilibrés et quelques positions portent le portefeuille quel que soit le nombre de lignes ; **au niveau** du décompte, les poids sont égaux. Dans les rapports de portefeuille et de courtier, où la trésorerie reste au dénominateur, un chiffre **au-dessus** du décompte correspond à la trésorerie, et il ne dit rien de la répartition des poids.
2. **Le ratio de diversification.** Une valeur proche de 1 signifie que les positions évoluent comme une seule et que la répartition a peu apporté. Plus la valeur dépasse 1, plus les positions se compensent mutuellement.

C'est le second chiffre qui peut contredire le premier, et c'est cette contradiction qui porte l'information. Un portefeuille peut être parfaitement équilibré en poids et non diversifié en substance — c'est le résultat ordinaire de la détention de plusieurs fonds suivant des marchés qui se recoupent.

Aucun des deux chiffres ne dit **quelles** positions portent le risque. Cette attribution est traitée dans [Contribution au risque](risk-contribution.md), et le comportement par paires qui sous-tend les deux est traité dans [Corrélation](correlation.md).

---

## ⚠️ Limites {: #limitations }

!!! warning "Les poids seuls peuvent rassurer"

    Le chiffre fondé sur le décompte est une fonction des poids et de rien d'autre. Il ne peut pas distinguer un portefeuille réellement varié d'un ensemble de positions quasi identiques, et il ne constitue pas en soi une preuve de diversification.

!!! warning "Sensible aux corrélations ne veut pas dire prospectif"

    Le ratio de diversification dépend de volatilités et de corrélations estimées sur une fenêtre, et celles-ci changent — généralement dans la direction la moins commode, car les corrélations ont tendance à augmenter sur les marchés sous tension. Un ratio confortable mesuré sur une période calme est une mesure de cette période. Voir [Qualité des données](data-quality/index.md) pour la fenêtre sur laquelle chaque résultat a été calculé.

!!! warning "La concentration n'est pas automatiquement un défaut"

    Aucun des deux chiffres n'est une note. Un portefeuille volontairement concentré est un choix, et un décompte d'actifs effectifs élevé n'est pas une réussite en soi — comme le montre le tableau ci-dessus, il peut être affiché par un portefeuille qui détient dix versions du même pari.

---

## 🔗 Voir aussi {: #related }

- 🔗 **[Corrélation](correlation.md)** — le comportement par paires que résume le ratio de diversification
- 🧩 **[Contribution au risque](risk-contribution.md)** — quelles positions portent le risque, une fois poids et co-mouvements combinés
- 📊 **[Volatilité](volatility.md)** — la grandeur à laquelle le ratio de diversification se compare
- 🧪 **[Qualité des données](data-quality/index.md)** — la fenêtre sur laquelle les volatilités et corrélations ont été estimées

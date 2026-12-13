# 🎯 Quelle observation est la VaR {: #what-the-correction-changes }

La valeur à risque est ici une **statistique d'ordre** : le calcul trie les pertes observées, des plus graves aux moins graves, et relève
celle située à la position qu'indique le niveau de confiance. Le chiffre rapporté est toujours une perte que le portefeuille a réellement
subie. Cette page indique de quelle position il s'agit, et ce qu'est le nombre d'observations $T$ qui la sous-tend.

---

## 🔢 La position dans la queue {: #the-position-in-the-tail }

Avec $T$ pertes triées des plus graves aux moins graves et un niveau de confiance $c$, la queue nominale contient $m = (1-c) \cdot T$
observations, et la valeur à risque est la $\lceil m \rceil$-ième perte la plus lourde :

$$
VaR_c = L_{(\lceil m \rceil)}, \qquad m = (1 - c)\,T
$$

Les pertes sont bornées à zéro par le bas : lorsque l'observation à cette position est un gain, la valeur à risque est zéro, jamais
négative.

!!! example "250 et 500 jours à 95 %"

    Avec $T = 250$, $m = 12{,}5$ : la valeur à risque est la 13e perte la plus lourde. Avec $T = 500$, $m = 25$ exactement : c'est la
    25e perte la plus lourde — la dernière observation à l'intérieur de la queue nominale.

---

## 🎚️ Une fonction en escalier de l'indice {: #why-the-change-is-all-or-nothing }

Parce qu'elle lit une seule position, le chiffre est une fonction en escalier d'un indice, et non une fonction continue des données.
Entre une position et la suivante, il ne bouge pas du tout ; lorsque la position se déplace, il sélectionne une **autre
observation** et saute d'une statistique d'ordre entière.

Ainsi, deux façons de compter la queue donnent soit un chiffre identique, au bit près, soit un écart d'une observation entière.
Rien entre les deux n'est possible.

---

## 📅 Quand $(1-c) \cdot T$ est un nombre entier {: #which-histories-are-affected }

Lorsque $m$ n'est pas un nombre entier, $\lceil m \rceil = \lfloor m \rfloor + 1$, et les deux façons courantes de compter la queue
choisissent la même observation. Lorsque $m$ est entier, elles divergent : LibreFolio prend la $m$-ième perte la plus lourde, la dernière à l'intérieur
de la queue ; une convention qui compte $\lfloor m \rfloor + 1$ prend la $(m+1)$-ième, une perte moins grave.

$m$ est entier lorsque $T$ est divisible par 10 à un niveau de confiance de 90 %, par 20 à 95 %, et par 100 à 99 % :

| Observations $T$ | 90 % | 95 % | 99 % |
|---|---|---|---|
| 250 | entier | — | — |
| 500 | entier | entier | entier |
| 750 | entier | — | — |
| 1 000 | entier | entier | entier |
| 1 003 | — | — | — |
| 2 000 | entier | entier | entier |

**Les cas entiers sont les historiques bien nets.** Un an, deux ans, mille jours : les nombres ronds sont les nombres divisibles,
et les nombres ronds sont ceux qu'une interface vous invite à saisir. Un historique de 1 003 observations n'est entier à aucun
niveau de confiance.

!!! tip "Comparer avec un autre outil"

    Sur un historique rond, un chiffre calculé ailleurs peut se situer exactement une observation en dessous de celui-ci, pour cette seule
    raison. Faites correspondre la longueur de l'historique et le niveau de confiance avant d'interpréter l'écart.

---

## ⏳ Le nombre d'observations n'est pas la longueur de l'historique {: #the-observation-count-is-not-the-history-length }

$T$ n'est pas le nombre de jours dans la fenêtre. La queue est calculée à partir de rendements **composés sur l'horizon** — chaque suite de
$n$ rendements consécutifs composée en un seul — de sorte que le nombre de valeurs entrant dans le calcul est

$$
T = N - n + 1
$$

où $N$ est le nombre de rendements dans la fenêtre et $n$ est l'horizon compté en observations. Le
paramètre **Horizon (jours)** $h$ est en **jours calendaires**, converti au rythme auquel la série a été observée — son
[facteur d'annualisation observé](../observed-annualization.md) $f$ :

$$
n = \max\left(1,\ \operatorname{round}\left(\frac{h \cdot f}{365}\right)\right)
$$

Un horizon couvre donc la même période calendaire sur chaque série, à l'observation la plus proche près.

!!! example "Trente jours sur deux types de séries"

    Trente jours — la carte « Trente mauvais jours » à côté de celle du « mauvais jour » — représentent $n = 21$ observations d'une série cotée en
    jours de bourse ($f \approx 252$), et $n = 30$ pour une série cotée chaque jour calendaire ($f = 365$).

L'analyse publie les deux quantités avec le résultat : $n$ comme son horizon en observations, $T$ comme son
nombre d'observations. C'est ce nombre publié, et non la longueur de la fenêtre, qui constitue le $T$ de la règle ci-dessus.

C'est aussi le nombre auquel est comparé le minimum de 20 observations : avec moins de 20 fenêtres composées, le
chiffre n'est pas calculé, et le résultat est renvoyé comme indisponible pour historique insuffisant. Un mauvais mois nécessite donc
$N \ge 40$ rendements à $f \approx 252$, où $n = 21$, et $N \ge 49$ à $f = 365$.

### 🔀 Comment l'horizon déplace les cas entiers {: #how-the-horizon-moves-the-whole-cases }

L'horizon est un champ de formulaire de l'analyse, avec $h = 1$ par défaut et acceptant des valeurs de 1 à 365. À la valeur par défaut,
$n = 1$ sur chaque série — aucune n'est observée plus d'une fois par jour calendaire, donc $f \le 365$ — et $T = N$ : les historiques
ronds sont les cas entiers.

Augmentez-le et le tableau ci-dessus s'inverse :

- à $h = 10$, une série cotée en jours de bourse compose $n = 7$ observations, donc un $N$ rond donne $T = N - 6$, un
  nombre se terminant par 4 ;
- une série cotée chaque jour calendaire compose $n = 10$, et $T = N - 9$ se termine par 1.

Aucun des deux n'est jamais divisible par 10, 20 ou 100. Il en va de même pour toute série observée au moins 54,75 fois par an : dix jours
contiennent alors entre 2 et 10 observations, donc un $N$ rond en perd entre 1 et 9.

À $h = 10$, 250, 500, 750, 1 000, 1 250 et 2 000 observations ne sont entières à aucun des trois niveaux de confiance, sur
l'un comme sur l'autre type de série.

L'exception est une série observée moins souvent, comme un fonds hebdomadaire ($f \approx 52$) : dix jours s'arrondissent encore à une seule
observation, et $T = N$.

Ainsi, une comparaison entre deux analyses doit faire correspondre l'horizon ainsi que la fenêtre et le niveau — et, puisque le même
horizon donne un $n$ différent selon $f$, la fréquence observée de la série également.

!!! info "Comment vérifier un cas particulier"

    Prenez le nombre d'observations que la valeur à risque publie avec ses chiffres — `observations`, déjà net de l'effet de
    l'horizon et publié à côté de `horizon_observations` — et multipliez-le par $1 - c$. Un nombre entier signifie que le chiffre
    est exactement la $m$-ième perte la plus lourde ; tout autre nombre signifie qu'il s'agit de l'observation juste après $m$.

    Le nombre d'observations dans les métadonnées du résultat (`n_observations`, voir [Qualité des données](../data-quality/index.md)) est
    $N$, compté avant composition : il n'est égal à $T$ que lorsque $n = 1$.

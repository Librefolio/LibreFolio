# 🎯 Quelle observation est la VaR {: #what-the-correction-changes }

La moyenne de queue utilisée par la [VaR conditionnelle](../conditional-value-at-risk.md) a été corrigée, et la question naturelle est de savoir si le chiffre de la valeur à risque bouge avec elle.

C’est le cas pour certaines configurations et pas pour d’autres, et la frontière entre les deux est exacte. Le côté où tombe un chiffre donné est décidé par l’arithmétique, non par l’inspection, de sorte qu’il peut être vérifié plutôt que supposé.

!!! info "La condition, dans son intégralité"

    La valeur à risque rapportée change **exactement lorsque $(1-c) \cdot T$ est un nombre entier**, où $c$ est le niveau de confiance et $T$ le nombre d’observations entrant dans le calcul de la queue.

    Lorsque ce produit n’est pas un nombre entier, les deux conventions sélectionnent la même observation et le chiffre n’est pas simplement proche, mais identique.

---

## 🎚️ Pourquoi le changement est tout ou rien {: #why-the-change-is-all-or-nothing }

Une étude de mesure portant sur 24 combinaisons de niveau de confiance et de longueur d’historique, avec 300 échantillons chacune — 7 200 essais — a constaté que chaque combinaison était de celles où **soit tous les échantillons bougeaient, soit aucun**. Aucune combinaison n’a produit une proportion intermédiaire.

Cela découle de ce qu’est le chiffre. Ici, la valeur à risque est une **statistique d’ordre** : le calcul trie les pertes observées et lit celle qui se trouve à la position qu’indique le niveau de confiance, de sorte que le nombre rapporté est toujours une perte que le portefeuille a réellement subie. C’est une fonction en escalier d’un indice, non une fonction continue des données.

Lorsque la condition ci-dessus est remplie, l’indice se décale d’une position — et un indice qui se décale ne se décale pas un peu. Il sélectionne une **observation différente**. Le chiffre saute donc d’une statistique d’ordre entière, et le plus grand saut de ce type mesuré a été de **+4,587 %**. Entre deux nombres entiers, les deux conventions arrondissent au même indice et la sortie est identique bit à bit.

!!! info "Là où le chiffre bouge, il bouge à la hausse"

    Ce chiffre et la [VaR conditionnelle](../conditional-value-at-risk.md) bougent tous deux dans la même direction : à la hausse. Aucune configuration n’a été trouvée dans laquelle l’un ou l’autre nombre aurait bougé vers une lecture plus optimiste. Là où une valeur à risque a changé, le risque précédemment rapporté était **trop faible**.

---

## 📅 Quels historiques sont concernés {: #which-histories-are-affected }

$(1-c) \cdot T$ est un nombre entier lorsque $T$ est divisible par 10 à 90 % de confiance, par 20 à 95 %, et par 100 à 99 % :

| Observations $T$ | 90 % | 95 % | 99 % |
|---|---|---|---|
| 250 | change | — | — |
| 500 | change | change | change |
| 750 | change | — | — |
| 1000 | change | change | change |
| 1003 | — | — | — |
| 2000 | change | change | change |

Le schéma de ce tableau mérite d’être nommé, car c’est l’inverse d’un cas limite rare : **les historiques concernés sont les historiques bien ronds**. Un an, deux ans, trois ans, mille jours — les nombres ronds sont précisément les nombres divisibles, et les nombres ronds sont ce qu’une interface vous invite à saisir. Un historique de 1 003 observations, en revanche, n’est concerné à aucun niveau de confiance.

C’est le fait qui répond à la question que la correction suscite habituellement — **pourquoi une analyse a changé et pas celle d’un collègue**. Deux analyses du même portefeuille au même niveau de confiance peuvent ne pas s’accorder sur le point de savoir si quelque chose a changé, parce que l’une a été exécutée sur une fenêtre ronde et l’autre non. Aucune n’est fausse, et leur différence n’est pas une question de degré : c’est la divisibilité d’un seul entier.

---

## ⏳ Le nombre d’observations n’est pas la longueur de l’historique {: #the-observation-count-is-not-the-history-length }

$T$ n’est pas le nombre de jours de la fenêtre. La queue est calculée à partir de rendements **composés sur l’horizon** — chaque suite de $n$ rendements consécutifs composée en un seul — de sorte que le nombre de valeurs entrant dans le calcul est

$$
T = N - n + 1
$$

où $N$ est le nombre de rendements de la fenêtre et $n$ l’horizon exprimé en observations. Le paramètre **Horizon (jours)** $h$ est en **jours calendaires**, et il est converti en observations au rythme auquel la série a réellement été observée — son [facteur d’annualisation observé](../observed-annualization.md) $f$ :

$$
n = \max\left(1,\ \operatorname{round}\left(\frac{h \cdot f}{365}\right)\right)
$$

Un horizon couvre donc la même étendue de calendrier sur chaque série, à l’observation la plus proche près. Trente jours — la carte « Trente mauvais jours » que l’application affiche à côté de la carte « mauvais jour » — représentent $n = 21$ observations d’une série cotée en jours de bourse ($f \approx 252$) et $n = 30$ observations d’une série cotée chaque jour calendaire ($f = 365$).

L’analyse calcule exactement ces quantités et publie les deux avec le résultat : $n$ comme horizon en observations, $T$ comme nombre d’observations. C’est ce nombre publié, et non la longueur de la fenêtre, qui constitue le $T$ auquel la règle s’applique. C’est aussi le nombre par rapport auquel le minimum de 20 observations est vérifié : avec moins de 20 fenêtres composées, le chiffre n’est pas calculé, et le résultat revient indisponible faute d’historique suffisant. Un mauvais mois nécessite donc $N \ge 40$ rendements à $f \approx 252$, où $n = 21$, et $N \ge 49$ à $f = 365$.

L’horizon est un champ de formulaire de l’analyse, avec une valeur par défaut de $h = 1$ et des valeurs acceptées de 1 à 365. À la valeur par défaut, $n = 1$ sur chaque série — aucune n’est observée plus d’une fois par jour calendaire, donc $f \le 365$ — et $T = N$, ce qui explique pourquoi les historiques ronds sont ceux qui sont concernés.

Augmentez-le et le tableau ci-dessus s’inverse. À $h = 10$, une série cotée en jours de bourse compose $n = 7$ observations, si bien qu’un $N$ rond donne $T = N - 6$, un nombre se terminant par 4 ; une série cotée chaque jour calendaire compose $n = 10$, et $T = N - 9$ se termine par 1. Ni l’un ni l’autre n’est jamais divisible par 10, 20 ou 100, et il en va de même pour toute série observée au moins 54,75 fois par an ($f \ge 54{,}75$) : dix jours contiennent alors entre 2 et 10 observations, si bien qu’un $N$ rond en perd entre 1 et 9. Pour les mêmes longueurs d’historique, à $h = 10$, **250, 500, 750, 1000, 1250 et 2000 observations ne sont concernées à aucun des trois niveaux de confiance**, sur l’un ou l’autre type de série. L’horizon par défaut de 1 est précisément le réglage sous lequel les historiques bien ronds bougent ; un horizon de 10 laisse ces mêmes historiques intacts — sauf sur une série observée moins souvent, comme un fonds hebdomadaire ($f \approx 52$), où dix jours arrondissent encore à une seule observation et $T = N$. C’est une conséquence de l’arithmétique plutôt qu’un défaut de celle-ci, mais cela signifie qu’une comparaison entre deux analyses doit faire correspondre l’horizon ainsi que la fenêtre et le niveau — et, comme un même horizon correspond à un $n$ différent selon $f$, la fréquence d’observation de la série également.

!!! info "Comment vérifier un cas particulier"

    Prenez le nombre d’observations que la valeur à risque publie avec ses chiffres — `observations`, déjà net de l’horizon et publié à côté de `horizon_observations` — et multipliez-le par $1 - c$. Un nombre entier signifie que le chiffre a bougé, d’une observation ; tout autre nombre signifie qu’il est inchangé. Le nombre d’observations dans les métadonnées du résultat (`n_observations`, voir [Qualité des données](../data-quality/index.md)) est $N$, compté avant composition : il n’est égal à $T$ que lorsque $n = 1$.

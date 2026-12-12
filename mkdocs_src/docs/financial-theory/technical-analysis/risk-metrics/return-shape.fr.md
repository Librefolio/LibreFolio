# 🌗 La forme des jours

Les mesures de « Comment évolue-t-il ? » sont l'autre face de « Combien peut-il faire mal ? ». Là où les mesures de perte lisent la queue gauche d'une série — son pire jour, son pire mois, sa chute la plus profonde — celles-ci lisent le reste : les meilleurs moments de la période, et à quoi ressemblait une journée ordinaire.

Chacune est calculée par le backend à partir de la même série de rendements, sur les mêmes jours que les mesures de perte qui l'accompagnent. Les fonctions partagées se trouvent dans `backend/app/services/risk/metrics.py` (`return_shape()` et ses fonctions auxiliaires, `largest_rally()`, `best_horizon_window()`) et dans `backend/app/services/risk/acquired.py` (`best_realization()`, `average_drawdown()`).

---

## 🧭 D'où viennent les chiffres {: #where-the-figures-come-from }

Aucune analyse dédiée ne les calcule. Ce sont des champs des réponses dont les mesures de perte ont déjà besoin :

| Réponse | Une série (onglet Risque) | Une ligne par actif (onglet Corrélation) | Champs |
|---|---|---|---|
| Indicateurs historiques | `historical_kpi` | `asset_set_kpi` | `best_realization` (+ date), `positive_observation_share`, `mean_positive_return`, `mean_negative_return`, `longest_positive_run_*`, `omega_ratio`, `downside_deviation`, `extreme_day_ratio` |
| Repli | `drawdown_summary` | `asset_set_drawdown` | `largest_rally` (+ dates et durée), `average_drawdown` |
| Valeur à risque à 30 jours | `historical_var` | `asset_set_var` | `best_horizon` |

Dans l'onglet Risque, la série est celle du périmètre : le rendement pondéré dans le temps d'un portefeuille ou d'un courtier, les rendements de prix d'un actif. Dans l'onglet Corrélation, chaque actif est mesuré sur ses propres rendements de prix, sur le calendrier partagé par la sélection.

!!! info "Deux points de référence"

    - **Autour de zéro** : les mesures de comptage des jours — le meilleur jour, la part de jours positifs, le jour de hausse moyen et le jour de baisse moyen,
      la suite de gains consécutifs. Un gain est un rendement supérieur à $0$.
    - **Autour du taux sans risque du lecteur** : les gains face aux pertes (Omega) et la semi-déviation, comme toute mesure d'« excès »
      — voir [Le taux sans risque](sharpe-ratio.md#risk-free-rate).

    Au taux par défaut de 0 %, les deux points de référence coïncident.

Tout au long de la page, $r_1, \dots, r_N$ sont les rendements de la période et $W_0 = 1,\ W_t = \prod_{s \le t}(1 + r_s)$ est l'indice de croissance composé que parcourt la [Perte maximale](max-drawdown.md).

---

## ☀️ Le meilleur jour {: #best-day }

$$
r_{best} = \max_{i} r_i
$$

Le meilleur rendement de la période, avec sa date. En cas de rendements égaux, le plus ancien est retenu. C'est le pendant de la [Pire réalisation](worst-realization.md) : un fait observé, pas une estimation.

**Vide** («—») lorsqu'aucune observation n'a enregistré de gain : $r_{best} \le 0$ n'est pas un « meilleur jour » au sens où la carte le nomme, et l'afficher pointerait vers un jour qui a perdu ou est resté stable. L'avertissement est `best_realization_undefined`, qui vide aussi le jour de hausse moyen et la suite de gains consécutifs.

---

## 📆 Les 30 meilleurs jours {: #best-30-days }

$$
R^{(n)}_{best} = \max_{k} \prod_{i=k}^{k+n-1} (1 + r_i) - 1
$$

La meilleure période composée de 30 jours calendaires que la série a réellement traversée, avec sa première et sa dernière date. Elle est lue à partir des fenêtres de la [valeur à risque](value-at-risk/index.md) à 30 jours (`best_horizon`, le pendant de son `worst_horizon`).

Les 30 jours sont convertis en $n = \max(1, \operatorname{round}(30 f / 365))$ observations selon le [facteur d'annualisation observé](observed-annualization.md) $f$ de la série — 21 pour une série cotée en jours de bourse, 30 pour une série cotée chaque jour calendaire — et chaque suite de $n$ rendements consécutifs est composée. En cas de fenêtres égales, la plus ancienne est retenue.

Elle n'est **pas ramenée à zéro** : dans une période où chaque fenêtre de 30 jours a perdu, la meilleure a également perdu, et le chiffre est négatif. C'est la vérité de la période, pas une valeur manquante.

**Vide** lorsque la valeur à risque à 30 jours elle-même est indisponible — moins de 20 fenêtres composées, soit $N < n + 19$ rendements. Il n'y a pas de code d'avertissement propre : la réponse qui porterait la fenêtre est celle qui signale un historique insuffisant.

Les fenêtres se chevauchent, donc la mise en garde de la [page valeur à risque](value-at-risk/index.md#limitations) s'applique ici aussi.

---

## 🚀 La plus forte remontée {: #largest-rally }

$$
\text{Remontée} = \max_{t} \left( \frac{W_t}{\min_{s < t} W_s} - 1 \right)
$$

La plus forte hausse d'un point bas vers un sommet **ultérieur**, mesurée sur le même indice composé que la [Perte maximale](max-drawdown.md) — le pendant de la pire chute.

Le résultat porte la date du point bas, la date du sommet et le nombre de jours calendaires entre eux ; en cas de remontées égales, la plus ancienne est retenue. Le point bas peut être le point de départ de l'indice, la veille du premier rendement.

Parce qu'elle est mesurée sur les rendements, un dépôt n'est pas une remontée : sur un portefeuille, l'indice est le rendement pondéré dans le temps, que les entrées et sorties d'argent ne font pas monter.

**Jamais vide.** Une série qui n'a jamais monté depuis un point bas rapporte une remontée d'exactement $0$, sans dates et avec une durée nulle : un zéro mesuré, pas un chiffre manquant. Une valeur de zéro (une perte totale) ne peut pas être le point bas d'où part une remontée.

---

## ➕ Jours positifs {: #positive-days }

$$
p = \frac{\#\{\, i : r_i > 0 \,\}}{N}
$$

La part des observations présentant un gain. Un jour à **exactement zéro** ne compte pas comme positif — sur un instrument peu agité, ou partout où un prix est inchangé par rapport à l'observation précédente, ces jours peuvent être nombreux, et les compter gonflerait la part.

**Jamais vide** : une série sans jour gagnant a une part de $0$.

---

## ⚖️ Le jour de hausse moyen et le jour de baisse moyen {: #average-day }

$$
\bar r_{+} = \frac{1}{N_{+}} \sum_{r_i > 0} r_i,
\qquad
\bar r_{-} = \frac{1}{N_{-}} \sum_{r_i < 0} r_i
$$

où $N_{+}$ et $N_{-}$ sont les nombres d'observations gagnantes et perdantes. Chacun ne fait la moyenne que de ses propres jours ; les jours à exactement zéro n'entrent dans aucun des deux. Ces deux moyennes, lues avec la part de jours positifs, distinguent une série qui gagne souvent et peu d'une série qui gagne rarement et beaucoup.

**Vide** lorsque son côté est vide : l'absence de jour gagnant laisse $\bar r_{+}$ vide (avertissement `best_realization_undefined`), l'absence de jour perdant laisse $\bar r_{-}$ vide (avertissement `average_loss_undefined`).

---

## 🔁 La plus longue suite de gains consécutifs {: #positive-streak }

La plus longue suite d'observations **consécutives** présentant un gain, avec sa première et sa dernière date. Un jour à exactement zéro interrompt la suite ; en cas de suites égales, la plus ancienne est retenue.

La longueur est comptée en observations de la série : sur une série cotée en jours de bourse, le week-end entre le vendredi et le lundi n'interrompt pas une suite, car il ne comporte aucune observation.

**Vide** en l'absence totale d'observation gagnante (avertissement `best_realization_undefined`).

---

## 🌊 Sous le sommet, en moyenne {: #average-drawdown }

$$
ADD = \frac{1}{N} \sum_{t=1}^{N} DD_t,
\qquad
DD_t = \frac{W_t - \max_{\tau \le t} W_\tau}{\max_{\tau \le t} W_\tau}
$$

Le repli moyen : la moyenne de la courbe sous le sommet, sur le même indice composé que la [Perte maximale](max-drawdown.md), l'[indice d'Ulcer](ulcer-index.md) et les quantiles de repli. Là où le maximum indique l'unique point le plus profond, cette mesure fait la moyenne de **chaque** jour — la mesure d'une période passée sous le sommet, non d'une seule mauvaise chute.

C'est un nombre non positif. La somme porte aussi sur le point de départ de l'indice, où le repli est nul, mais elle est divisée par le nombre de rendements $N$ — le même diviseur que celui utilisé par l'indice d'Ulcer.

**Jamais vide** : une série qui n'est jamais tombée sous un sommet précédent rapporte $0$.

---

## 📉 La semi-déviation {: #semi-deviation }

La volatilité des observations **sous le taux sans risque**, annualisée : le dénominateur du ratio de Sortino, publié séparément. Sa formule et le choix de convention (autour d'un seuil, sur $N$) se trouvent sur la page Sortino — voir [Déviation à la baisse](sortino-ratio.md#downside-deviation).

L'application l'affiche à côté de la volatilité de la même série — *9,8 % à la baisse · sur une amplitude de 13,9 %* — car c'est la comparaison qui donne la lecture : lorsque les rendements sont symétriques autour du seuil, la semi-déviation vaut environ $1/\sqrt{2} \approx 71\%$ de la volatilité ; bien en dessous, les chutes ont été plus légères que les hausses ; au-dessus, plus lourdes.

**Jamais vide** : sans rien sous le seuil, elle vaut $0$ — précisément le cas qui laisse le Sortino et l'Omega indéfinis.

---

## ➗ Gains face aux pertes {: #omega }

Le titre phare du bloc : la somme des gains au-dessus du taux sans risque divisée par la somme des écarts négatifs sous ce seuil, lue par rapport à **1×**. Cette mesure a sa propre page — voir [Gains face aux pertes (Omega)](omega-ratio.md).

**Vide** lorsqu'aucune observation n'est tombée sous le seuil (avertissement `omega_undefined`).

---

## 🎲 Jours extrêmes {: #extreme-days }

$$
\text{Jours extrêmes} = \frac{K}{3},
\qquad
K = \frac{m_4}{m_2^{2}},
\qquad
m_k = \frac{1}{N} \sum_{i=1}^{N} (r_i - \bar r)^k
$$

$K$ est le **kurtosis de Pearson** des rendements, calculé à partir des moments de population — la valeur que SciPy renvoie pour `kurtosis(x, fisher=False)` avec son estimateur biaisé par défaut, et non le kurtosis d'excès $K - 3$. Une distribution normale a $K = 3$, donc le chiffre se lit **1×** sur une courbe en cloche. `extreme_day_ratio()` le calcule.

L'application interprète ce chiffre ainsi : *dans quelle mesure des journées très amples, à la hausse ou à la baisse, sont plus fréquentes qu'avec une courbe en cloche*.

C'est l'intuition, et la direction est bonne, mais il ne s'agit pas d'un rapport littéral de dénombrements : le kurtosis est le poids de la puissance quatrième des écarts, rapporté au carré de la variance ; il mesure donc quelle part de la dispersion se situe dans les **queues** plutôt que près de la moyenne.

- **1×** — des queues semblables à celles d'une distribution normale de même volatilité
- **au-dessus de 1×** — des queues plus épaisses : les grands mouvements, dans un sens ou dans l'autre, portent une plus grande part de la variance qu'une courbe en cloche ne le permettrait ; les rendements quotidiens des actions se situent généralement bien au-dessus de 1
- **en dessous de 1×** — des queues plus fines qu'une courbe en cloche, p. ex. $0.6\times$ pour des rendements répartis uniformément sur un intervalle, $\approx 0.33\times$ pour une série qui n'alterne qu'entre deux valeurs

Le chiffre est symétrique : il ne dit pas si les jours extrêmes étaient des gains ou des pertes. Pour savoir de quel côté ils se situaient, comparez le meilleur jour à la [Pire réalisation](worst-realization.md).

**Vide** lorsque la série ne bouge pas — moins de deux observations, ou un écart-type d'échantillon indiscernable de zéro, le même test qui laisse le ratio de Sharpe indéfini (avertissement `extreme_day_ratio_undefined`).

---

## ➖ Quand un chiffre est vide {: #when-blank }

Un vide n'est jamais un zéro. L'application affiche «—» avec la raison, lue dans l'avertissement que porte la réponse ; aucun de ces avertissements ne marque le résultat comme partiel, car une série qui n'a jamais gagné, jamais perdu ou jamais bougé est complète — simplement ainsi constituée.

| Avertissement | Chiffres vidés | Condition |
|---|---|---|
| `best_realization_undefined` | Meilleur jour, jour de hausse moyen, suite de gains consécutifs | Aucune observation au-dessus de zéro |
| `average_loss_undefined` | Jour de baisse moyen | Aucune observation en dessous de zéro |
| `omega_undefined` | Gains face aux pertes | Aucune observation sous le taux sans risque |
| `extreme_day_ratio_undefined` | Jours extrêmes | La série ne bouge pas |

Dans le tableau de l'onglet Corrélation, chacun d'eux est un avertissement nommant les actifs qu'il concerne. Les 30 meilleurs jours n'ont pas de code propre (ils sont vides lorsque la valeur à risque à 30 jours est indisponible) ; la part de jours positifs, la semi-déviation, la plus forte remontée et le repli moyen sont toujours définis.

---

## ⚠️ Limitations {: #limitations }

!!! warning "Faits d'une période, pas propriétés de l'actif"

    Le meilleur jour, les 30 meilleurs jours et la plus forte remontée sont des épisodes observés isolément. Une autre période en montrerait d'autres, et une période courte peut simplement ne pas contenir le type de journée sur lequel porte la question.

!!! warning "Non additifs d'un horizon à l'autre"

    Un jour, 30 jours et la période entière sont des horizons différents : le meilleur jour, les 30 meilleurs jours et la plus forte remontée ne sont pas destinés à être additionnés ni comparés entre eux, mais seulement entre sujets mesurés sur la même période.

---

## 🔗 Voir aussi {: #related }

- ➗ **[Gains face aux pertes (Omega)](omega-ratio.md)** — le titre phare du bloc
- 📊 **[Ratio de Sortino](sortino-ratio.md)** — la semi-déviation et sa convention
- 📉 **[Perte maximale](max-drawdown.md)** — la courbe que parcourent la remontée et le repli moyen
- 🔻 **[Pire réalisation](worst-realization.md)** — le pendant du meilleur jour
- 📉 **[Valeur à risque](value-at-risk/index.md)** — les fenêtres de 30 jours à partir desquelles sont lus les 30 meilleurs jours

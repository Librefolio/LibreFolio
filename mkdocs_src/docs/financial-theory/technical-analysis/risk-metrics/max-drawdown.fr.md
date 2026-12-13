# 📉 Perte maximale

La perte maximale (MDD) mesure **la plus forte baisse entre un pic et un creux** de la courbe de rendement composé avant qu’un nouveau pic ne soit établi. Elle répond à la question : *« Quelle a été la pire chute subie par un investissement, du plus haut au plus bas qui a suivi ? »*

La courbe est construite à partir des **rendements**, et non des capitaux détenus. Un dépôt augmente la valeur d’un portefeuille sans constituer une récupération, et un retrait la diminue sans constituer une chute ; une courbe des valeurs enregistrerait les deux comme des mouvements de marché. Une courbe des rendements composés n’enregistre ni l’un ni l’autre.

---

## 🔢 Formule {: #formula }

Les rendements $r_1, \dots, r_T$ de la période sont composés en un indice de croissance qui démarre à $1$ la veille du premier rendement :

$$
W_0 = 1, \qquad W_t = \prod_{s=1}^{t} (1 + r_s)
$$

Le repli à un instant $t$ donné est l’écart entre cet indice et le niveau le plus haut qu’il avait atteint jusque-là :

$$
DD_t = \frac{W_t - \max_{\tau \leq t} W_\tau}{\max_{\tau \leq t} W_\tau}
$$

et la perte maximale est la valeur minimale (la plus négative) de $DD_t$ sur toute la période d’observation :

$$
MDD = \frac{Trough - Peak}{Peak} = \min_{t} DD_t
$$

!!! info "Quels rendements la courbe compose"

    Les rendements utilisés sont ceux de la série préparée par l’analyse (`wealth_index` et `underwater_drawdown`, lus par `summarize_drawdown` et `drawdown_episodes`) :

    - sur un **portefeuille** ou un **courtier**, le [rendement pondéré par le temps](../performance-metrics/portfolio-engine/twrr.md) (TWRR) de chaque jour, qui est neutre vis-à-vis des dépôts et retraits par construction ;
    - sur un **actif**, ses rendements de prix, convertis dans la devise de l’analyse ;
    - sur un portefeuille restreint à certains de ses actifs, ou dans le mode qui mesure la composition actuelle, les pondérations actuelles étant rejouées sur les rendements passés des actifs — un backtest des positions actuelles, que le résultat déclare dans son `return_basis` (`current_composition_backtest`).

    Le [repli actuel](current-drawdown.md), l’[indice d’Ulcer](ulcer-index.md) et les quantiles de repli parcourent la même courbe.

---

## 💡 Interprétation {: #interpretation }

| Perte maximale | Contexte typique |
|---|---|
| $-5\%$ à $-10\%$ | Correction normale, portefeuille bien diversifié |
| $-10\%$ à $-20\%$ | Correction significative |
| $-20\%$ à $-30\%$ | Territoire de marché baissier |
| $-30\%$ à $-50\%$ | Marché baissier sévère (2008, COVID-2020) |
| $> -50\%$ | Catastrophique (positions concentrées, crypto) |

!!! example "Exemple numérique"

    Indice de croissance ramené à 100 : 100 → 120 → 90 → 110 → 130 (rendements de $+20\%$, $-25\%$, $+22.2\%$, $+18.2\%$)

    - Pic : 120
    - Creux : 90
    - MDD : $(90 - 120) / 120 = -25\%$
    - Récupération : retour à 120, puis nouveau plus haut à 130

    Si l’investisseur avait déposé de l’argent le jour du creux, la valeur du portefeuille aurait bondi alors que l’indice ci-dessus n’aurait pas bougé : le dépôt est du capital ajouté, et non du terrain regagné.

---

## ⏱️ Temps de récupération {: #recovery-time }

Une mesure tout aussi importante est le **temps de récupération** — la durée pendant laquelle le portefeuille est resté sous un pic qu’il avait déjà atteint. Le chronomètre démarre au **pic**, et non au creux : il commence le jour où le portefeuille quitte son plus haut niveau atteint et ne s’arrête que lorsque ce niveau est de nouveau atteint.

$$
T_{recovery} = t_{recovery} - t_{peak}
$$

La baisse fait donc partie du décompte, et la durée est exprimée en **jours calendaires** entre ces deux dates. Le pire épisode est toujours indiqué avec son état, et cet état détermine ce que l’on peut dire d’autre à son sujet :

| État de récupération | Signification | Ce qui l’accompagne |
|---|---|---|
| *récupéré* | Le pic précédent a été atteint de nouveau | Dates du pic, du creux et de la récupération ; la durée est définitive |
| *en cours* | Le pic n’a pas été atteint de nouveau au cours de la période observée | Dates du pic et du creux, et **aucune date de récupération** ; la durée court toujours |
| *aucun repli* | Le portefeuille n’a jamais clôturé sous un pic précédent | Aucune date et aucune fraction récupérée ; la profondeur et la durée sont nulles |

Il ne s’agit pas de conventions de présentation : les combinaisons sont imposées au résultat lui-même, de sorte qu’un épisode en cours ne peut pas porter de date de récupération, et qu’un épisode qui n’a jamais eu lieu ne peut pas porter de récupération partielle.

!!! info "Lorsque le repli est encore en cours"

    Si le pic n’a pas été atteint de nouveau à la fin de la période observée, il n’y a pas de date de récupération, et la durée est alors mesurée jusqu’à la dernière observation :

    $$
    T_{open} = t_{last} - t_{peak}
    $$

    Ce chiffre **augmente chaque jour qui passe** tant que le portefeuille reste sous le pic : le nombre ne dérive pas, l’épisode n’est simplement pas encore terminé.

    Un épisode en cours porte aussi une **fraction récupérée** comprise entre $0$ et $1$ : quelle part de la chute, mesurée depuis le creux, a déjà été remontée. Il s’agit d’une lecture de progression plutôt que d’un verdict — la partie de la descente qui a été annulée jusqu’à présent — et c’est le chiffre qui répond à la question que se pose réellement un investisseur encore sous le sommet.

!!! warning "Pourquoi le décompte commence au pic"

    Mesurer uniquement la remontée — du creux à un nouveau pic — donne toujours un nombre **plus petit**, car cela écarte la baisse elle-même. Or l’investisseur était déjà sous son plus haut niveau atteint pendant que le portefeuille baissait : cette période n’est pas un prélude à la perte, c’est la perte en train de se produire. Commencer le décompte au pic rend compte de toute la période passée sous le sommet, c’est-à-dire de la période que l’investisseur a réellement dû traverser.

Contexte historique, par classe d’actifs :

| Classe d’actifs | Temps de récupération typique (après un repli majeur) |
|-------------|---------------------------------------------|
| Actions américaines (S&P 500) | 1 à 5 ans |
| Obligations | De quelques mois à 1-2 ans |
| Crypto | Très variable (de quelques mois à quelques années) |

Ces chiffres relèvent de l’histoire générale des marchés, et non d’une mesure LibreFolio, et la base sur laquelle ils ont été comptés n’est pas précisée — les temps de récupération publiés sont parfois mesurés depuis le creux, parfois depuis le pic. Ils ne sont donc **pas directement comparables** à la durée indiquée ci-dessus, qui compte toujours depuis le pic et couvre ainsi une période plus longue qu’un chiffre basé sur le creux pour le même épisode.

!!! warning "Asymétrie des pertes"

    Une perte de 50 % exige un **gain de 100 %** pour être récupérée :

    $$
    \text{Gain requis} = \frac{1}{1 + MDD} - 1 = \frac{-MDD}{1 + MDD}
    $$

    <div style="display: flex; justify-content: center;">

    | Perte | Gain requis |
    |:----:|:-------------:|
    | -10% | +11.1% |
    | -25% | +33.3% |
    | -50% | +100% |
    | -75% | +300% |

    </div>

    Une perte totale ne comporte aucun gain de récupération fini : à $MDD = -100\%$, le dénominateur $1 + MDD$ est nul, et aucun gain ne peut ramener une valeur tombée à zéro.

Le tableau ci-dessus présente l’arithmétique générale de l’asymétrie, établie en fonction de la profondeur de la **perte maximale**, et le résultat du repli porte ce chiffre pour la pire chute elle-même. À côté de sa profondeur, il publie le **gain du creux au pic**, $-MDD / (1 + MDD)$ : le gain nécessaire pour remonter du pire creux jusqu’au pic qui le précédait — $+33.3\%$ pour passer de 90 à 120 dans l’exemple ci-dessus. Ce chiffre est fourni aussi bien pour un épisode en cours que pour un épisode récupéré, car il décrit la profondeur de la chute, et non la question de savoir si elle a été remontée. Il est nul lorsqu’il n’y a eu aucun repli ; une perte totale le laisse sans valeur numérique, et le résultat porte un avertissement qui en explique la raison.

La même formule, calculée par une fonction unique partagée par les deux chiffres, est aussi appliquée au repli **actuel** : elle répond alors à la question de savoir quel gain est nécessaire pour revenir au pic *depuis la position actuelle du portefeuille*, ce qui est la seule version de la question sur laquelle il est encore possible d’agir. Les deux lectures ne coïncident que lorsque le portefeuille se trouve à son point le plus bas jamais atteint — voir [Repli actuel](current-drawdown.md#what-it-takes-to-get-back).

---

## 📊 Graphique de repli {: #drawdown-chart }

Un graphique de repli représente $DD_t$ au fil du temps. La valeur représentée est toujours nulle ou négative et touche zéro à chaque nouveau pic. La vallée la plus profonde correspond à la perte maximale. Cette visualisation permet de :

- Identifier le **moment** des périodes les plus défavorables
- Voir à quelle fréquence les replis se produisent
- Comparer les profils de récupération entre différentes stratégies

Sur le graphique de l'actif, c'est le signal **Repli depuis le sommet**. Vu comme un filtre, il divise la série par un détecteur de crête à maintien — voir [Repli actuel](current-drawdown.md#signal-processing-equivalent).

---

## 🔗 Voir aussi {: #related }

- 📊 **[Volatilité](volatility.md)** — L’écart type ne rend pas compte de la gravité du repli
- 📐 **[Ratio de Sharpe](sharpe-ratio.md)** — Rendement ajusté au risque (utilise la volatilité, et non le repli)
- 🔀 **[Diversification](../../portfolio-theory/diversification.md)** — Le principal outil pour réduire la perte maximale

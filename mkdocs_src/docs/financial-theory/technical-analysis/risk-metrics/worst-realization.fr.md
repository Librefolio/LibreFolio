# 🔻 Pire réalisation

La pire réalisation est simplement le rendement le moins favorable sur une période unique effectivement observé dans l’historique disponible — un fait observé plutôt qu’une estimation.

Toutes les autres valeurs de cette section sont calculées *à partir* des observations. Celle-ci **en est** une.

---

## 🔢 Ce que c’est {: #what-it-is }

Étant donné les rendements de la fenêtre analysée, la pire réalisation est leur minimum :

$$
WR = \min_t \; r_t
$$

Si le même minimum se produit à plusieurs dates, la date la plus ancienne est indiquée.

!!! note "Aucune observation perdante, aucune pire réalisation"

    Lorsque chaque rendement de la fenêtre est un gain, le minimum est positif et ne constitue pas une perte. L’application indique alors **aucune pire réalisation et aucune date**, et émet l’avertissement *« Aucune observation perdante dans la fenêtre sélectionnée. »* La valeur n’est jamais que nulle ou négative, et elle n’est jamais présentée comme une perte qui n’a pas eu lieu.

Il n’y a pas de niveau de confiance à choisir, pas de distribution à supposer, pas de moyenne à calculer. Cette valeur est un rendement qui s’est produit, et elle est accompagnée de **la date à laquelle il s’est produit** — ce qui la distingue de tous les paramètres des pages voisines. Une date peut être consultée. Elle ancre le chiffre à un événement que le portefeuille a réellement traversé, plutôt qu’à une construction statistique.

---

## 🆚 Face à la valeur à risque {: #against-value-at-risk }

Le pendant naturel est la [valeur à risque](value-at-risk/index.md), et le duo fonctionne par **contraste** plutôt que par répétition :

| | Indique | Nature |
|---|---|---|
| Valeur à risque | *Une période sur vingt fait pire que cela* | Un seuil, estimé |
| Pire réalisation | *Et la pire était celle-ci, à cette date* | Un point unique, observé |

La valeur à risque décrit une **fréquence** et ne dit rien de l’ampleur au-delà du seuil. La pire réalisation décrit une **ampleur** et ne dit rien de la fréquence — elle s’est produite une fois, et la valeur ne dit rien de la probabilité qu’elle se reproduise. La [VaR conditionnelle](conditional-value-at-risk.md) se situe entre les deux, en faisant la moyenne de toute la queue plutôt qu’en lisant sa frontière ou son extrême.

Ensemble, elles encadrent la queue : où elle commence, sa profondeur moyenne, et la variation la plus profonde sur une période enregistrée.

---

## 🧭 Distribution ou trajectoire {: #distribution-or-path }

Les indicateurs étiquetés *risque* se répartissent en deux familles qui répondent à des questions différentes, et rien dans une ligne de huit nombres n’indique à quelle famille appartient chacun.

!!! info "Mélangez les rendements, et voyez ce qui bouge"

    **Mélangez l’ordre des rendements d’un portefeuille, et la valeur à risque ne varie pas d’une virgule — tandis que la perte maximale peut doubler.**

    La valeur à risque, la VaR conditionnelle et la pire réalisation lisent la **distribution** : quels rendements se sont produits, dans n’importe quel ordre. La [Perte maximale](max-drawdown.md), le [Repli actuel](current-drawdown.md) et les durées qui leur sont associées lisent la **trajectoire** : l’ordre dans lequel ils sont arrivés.

La pire réalisation appartient clairement à la famille des mesures de distribution, et la distinction n’a rien de théorique. Elle répond à la question *à quel point une période unique peut-elle être mauvaise ?* — alors qu’un portefeuille n’est pas détruit par une seule mauvaise journée, mais par une **séquence** de celles-ci. Trois pertes consécutives de 5 % font plus de dégâts qu’une perte isolée de 12 %, et seule la famille qui lit la trajectoire peut les distinguer.

Lire un indicateur de distribution comme s’il décrivait la pire expérience possible est l’erreur que cette section est conçue pour éviter.

---

## 💡 Interprétation {: #interpretation }

Utilisez-la comme une vérification concrète des valeurs estimées. Une valeur à risque bien plus faible que la pire réalisation n’est pas une contradiction — le quantile est censé être dépassé parfois, et c’est à quoi ressemblait ce dépassement dans son cas le plus extrême.

La date compte autant que la valeur. Une pire réalisation issue d’un événement de marché bien connu se lit différemment d’une réalisation survenue un jour anodin, ce qui pointe souvent vers un élément propre au portefeuille : une seule position, une opération sur titres, ou un artefact de valorisation qu’il vaut la peine de vérifier dans [Qualité des données](data-quality/index.md).

---

## ⚠️ Limites {: #limitations }

!!! warning "C’est un extremum, la fenêtre ne peut donc que l’aggraver"

    Allonger la période analysée ne peut jamais améliorer cette valeur et ne peut que l’aggraver : une fenêtre plus longue contient toutes les observations de la fenêtre plus courte, ainsi que davantage d’occasions de trouver pire. Comparer les pires réalisations entre portefeuilles n’a donc pas de sens, à moins qu’elles n’aient été mesurées sur la même fenêtre — un historique plus long paraîtra généralement pire pour cette seule raison.

!!! warning "Une observation ne renseigne pas sur la fréquence"

    La valeur repose sur une seule période. Elle ne dit rien sur la fréquence à laquelle une telle période se produit, si quelque chose d’approchant s’est produit plus d’une fois, ni sur le comportement du reste de la queue. Pour la forme de la queue plutôt que son extrême, utilisez la [VaR conditionnelle](conditional-value-at-risk.md).

!!! warning "Cela dépend de la durée d’une période"

    Le pire jour, la pire semaine et le pire mois sont des grandeurs différentes, et elles ne se convertissent pas les unes en les autres. La valeur est liée à la fréquence d’observation de la série dont elle est issue — voir [Annualisation observée](observed-annualization.md) pour savoir comment cette fréquence est établie.

---

## 🔗 Voir aussi {: #related }

- 📉 **[Valeur à risque](value-at-risk/index.md)** — où la queue commence, sous forme de fréquence plutôt que de fait
- 🌊 **[VaR conditionnelle](conditional-value-at-risk.md)** — la profondeur moyenne de la queue dont cette valeur marque l’extrémité
- 📉 **[Perte maximale](max-drawdown.md)** — la pire baisse cumulée, qui lit la trajectoire plutôt que la distribution
- 📊 **[Volatilité](volatility.md)** — la dispersion typique, à l’aune de laquelle un extrême peut être jugé
- 🧪 **[Qualité des données](data-quality/index.md)** — la fenêtre et la série sur lesquelles le minimum a été calculé

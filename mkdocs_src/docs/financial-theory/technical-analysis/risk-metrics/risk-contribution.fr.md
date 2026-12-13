# 🧩 Contribution au risque

La contribution au risque attribue le risque total du portefeuille aux positions individuelles, et ce que chaque position apporte n'est généralement pas la même chose que la part du portefeuille qu'elle représente.

Les pondérations sont visibles dans le portefeuille lui-même. D'où vient le **risque**, en revanche, ne l'est pas : la contribution d'une position dépend de sa volatilité et de la manière dont elle évolue conjointement avec tout le reste du portefeuille.

---

## 🔢 Formule {: #formula }

La décomposition part de la variance du portefeuille, écrite à partir de la matrice de covariance $\Sigma$ des rendements des actifs et du vecteur de pondérations $w$ :

$$
\sigma_p = \sqrt{w^{\top} \Sigma\, w}
$$

Trois grandeurs en sont dérivées, dans cet ordre :

$$
MCTR_i = \frac{(\Sigma w)_i}{\sigma_p}, \qquad
CCTR_i = w_i \cdot MCTR_i, \qquad
PCTR_i = \frac{CCTR_i}{\sigma_p}
$$

| Quantité | Se lit comme | Répond à |
|---|---|---|
| $MCTR_i$ — marginale | Sensibilité de la volatilité du portefeuille à la pondération de $i$ | *Si j'ajoute un peu de cette position, de combien bouge le risque total ?* |
| $CCTR_i$ — composante | Cette sensibilité multipliée par la pondération effectivement détenue | *Quelle part du risque total cette position apporte-t-elle, en unités de volatilité ?* |
| $PCTR_i$ — pourcentage | La composante en proportion de la volatilité totale | *Quelle fraction du risque du portefeuille cette position représente-t-elle ?* |

La grandeur marginale est la dérivée $\partial \sigma_p / \partial w_i$ : elle décrit la **prochaine** unité de la position, et non celle déjà détenue. La grandeur de composante décrit la position telle qu'elle se présente.

!!! example "Deux positions à parts égales"

    Un actif oscille de 20 % par an, l'autre de 10 %, avec une corrélation de 0,5, chacun à une pondération de 50 %. Alors $(\Sigma w) = (0.025,\ 0.010)$ et $\sigma_p = \sqrt{0.0175} \approx 13.2\%$ :

    | Position | Pondération | $MCTR$ | $CCTR$ | $PCTR$ |
    |---|---|---|---|---|
    | L'actif à 20 % | 50% | 18,9% | 9,4% | **71%** |
    | L'actif à 10 % | 50% | 7,6% | 3,8% | **29%** |

    La moitié de l'argent, presque les trois quarts du risque. Les deux composantes s'additionnent pour donner les 13,2 % du portefeuille.

!!! info "L'annualisation est appliquée à la matrice de covariance"

    Chaque entrée de $\Sigma$ est multipliée par le facteur d'annualisation observé $f$ avant que la décomposition ne soit calculée, de sorte que la volatilité du portefeuille et les trois grandeurs de contribution ressortent sur une base annuelle.

    Mettre une covariance à l'échelle par $f$ correspond, sous forme matricielle, à multiplier un écart-type par $\sqrt{f}$ — la même opération, et le même facteur mesuré, que dans [Volatilité](volatility.md). Voir [Annualisation observée](observed-annualization.md) pour savoir d'où vient $f$.

---

## ➗ Pourquoi les parties s'additionnent {: #why-the-parts-add-up }

Les contributions de composante s'additionnent pour donner **exactement** la volatilité du portefeuille, et la somme des contributions en pourcentage vaut donc $1$ :

$$
\sum_i CCTR_i = \sum_i w_i \frac{(\Sigma w)_i}{\sigma_p} = \frac{w^{\top} \Sigma\, w}{\sigma_p} = \frac{\sigma_p^{2}}{\sigma_p} = \sigma_p
\qquad\Longrightarrow\qquad
\sum_i PCTR_i = 1
$$

Il ne s'agit pas d'une approximation, ni d'une normalisation appliquée après coup pour forcer un total rond. C'est la décomposition d'Euler, et elle tient parce que $\sigma_p$ est **homogène de degré 1** en les pondérations : doubler chaque pondération double la volatilité du portefeuille. Toute fonction de ce type est reconstituée exactement par la somme de ses arguments multipliés par ses propres dérivées partielles.

Parce que les parts sont exactes et totalisent 1, **une contribution en pourcentage peut être comparée directement à une pondération**. Une position représentant 10 % du portefeuille et portant 30 % du risque est un énoncé qui ne contient aucune mise à l'échelle cachée.

---

## ⚖️ La contribution n'est pas la pondération {: #contribution-is-not-weight }

Les deux nombres répondent à des questions différentes, et ils divergent pour deux raisons qui se cumulent :

- **Volatilité.** Une position qui varie deux fois plus que le reste apporte plus de risque par unité de capital.
- **Corrélation.** Une position qui évolue *avec* les autres ajoute sa volatilité à la leur ; une position qui évolue contre elles annule en partie ce que font les autres. Une même position, à pondération identique, contribue différemment selon les positions qu'elle côtoie.

C'est cette seconde raison qui fait que la contribution ne peut pas être lue sur une seule position prise isolément : $(\Sigma w)_i$ contient toutes les covariances entre l'actif $i$ et le reste du portefeuille, si bien que modifier une position *sans rapport* modifie la contribution de celle-ci.

!!! tip "Là où la métrique justifie sa place"

    Une petite position sur un actif volatil et étroitement lié au reste du portefeuille peut porter une part de risque plusieurs fois supérieure à sa part de capital — et la vue du portefeuille, qui montre des pondérations, ne le montrera jamais. À l'inverse, une grosse position qui évolue en décalage avec tout le reste peut contribuer bien moins au risque que sa taille ne le suggère.

    La [corrélation](correlation.md) indique quelles paires évoluent ensemble ; cette page indique ce que cela coûte une fois les montants détenus pris en compte.

Dans l'onglet **Risque**, le bloc **Suis-je aussi diversifié que je le crois ?** dessine une barre par position : l'écart entre sa part de risque et sa pondération, rouge lorsqu'elle porte plus de risque que de pondération, verte lorsqu'elle en porte moins.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-diversification" alt="Le bloc Suis-je aussi diversifié que je le crois ? du tableau de bord : sous trois cartes de synthèse, une ligne par position avec une barre partant du centre, rouge vers la droite pour une position qui porte plus de risque que de pondération et verte vers la gauche pour une qui en porte moins, avec sa pondération et sa contribution au risque écrites sous la barre" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🧾 Ce que les entrées doivent satisfaire {: #what-the-inputs-must-satisfy }

La décomposition refuse les entrées qu'elle ne peut pas décomposer honnêtement. Ce sont là des **limites déclarées** du contrat, et non des manques laissés par omission :

| Exigence | Comportement en cas de violation |
|---|---|
| Les pondérations doivent être non négatives | Rejeté — les positions courtes sont hors du contrat |
| La composition ne doit pas être à effet de levier | Rejeté en amont — des pondérations d'actifs supérieures à 100 % de la valeur du périmètre sont hors du contrat |
| La matrice de covariance doit être symétrique | Rejeté, à une tolérance numérique près pour le bruit de virgule flottante |
| Les dimensions de la matrice doivent correspondre aux pondérations | Rejeté |
| Toutes les séries de rendements doivent partager un calendrier commun | Rejeté — la matrice de covariance est construite sur un calendrier d'observation unique |

Les pondérations négatives sont refusées (`risk_contributions_from_covariance` lève une exception dans ce cas), donc toute position examinée par la décomposition est longue. Cela ne rend **pas** pour autant toutes les contributions positives.

Le signe d'une contribution de composante est le signe de $(\Sigma w)_i = \sum_j \sigma_{ij} w_j$, la covariance de l'actif $i$ avec le portefeuille dans son ensemble. Une position longue qui tend à évoluer **contre** le reste du portefeuille — une couverture — a $(\Sigma w)_i < 0$, et donc des contributions marginale, de composante et en pourcentage négatives, à une pondération positive.

Une telle part négative est publiée telle que calculée : rien ne la ramène à zéro. La position **réduit** la volatilité du portefeuille, et les parts totalisent toujours exactement $1$, celles des autres positions dépassant alors $1$ au total.

Les liquidités sont traitées sans apparaître du tout dans la matrice. La somme des pondérations d'actifs est égale à un moins la part de liquidités, de sorte que la volatilité calculée est déjà celle du portefeuille **entier**, liquidités comprises. Les liquidités n'apparaissent jamais comme contributrices, car une position qui ne varie pas a une contribution marginale nulle ; la part de liquidités est publiée aux côtés des contributions.

---

## 💡 Interprétation {: #interpretation }

Lisez la contribution en pourcentage **par rapport à la pondération**, et non isolément :

- contribution ≈ pondération — la position porte sa propre part, pas plus
- contribution > pondération — c'est une source concentrée de risque par rapport au capital qui lui est engagé
- contribution < pondération — elle dilue le risque du portefeuille, soit parce qu'elle est calme, soit parce qu'elle évolue différemment du reste
- contribution < 0 — elle constitue une couverture : elle évolue contre le portefeuille dans son ensemble, donc la détenir réduit la volatilité totale, et la part de chaque autre position s'en trouve d'autant plus grande

La grandeur marginale répond à une autre question et c'est celle à utiliser lorsqu'on envisage un changement : elle indique ce que le **prochain** euro placé dans cette position fait à la volatilité totale. Une position peut porter une forte contribution de composante simplement parce qu'elle est grosse, alors que sa contribution marginale est banale.

---

## ⚠️ Limitations {: #limitations }

!!! warning "Elle décompose la volatilité, pas la perte"

    Chaque grandeur de cette page est une part de la **volatilité du portefeuille**. La volatilité compte les mouvements dans les deux sens, donc une position qui contribue à hauteur de 30 % du risque n'est pas pour autant censée produire 30 % d'une quelconque perte. Les contributions à une mesure de baisse relèvent d'une autre décomposition. Pour savoir ce que la fluctuation capte et ne capte pas, voir [Volatilité](volatility.md).

!!! warning "C'est un instantané de la composition actuelle"

    Les pondérations sont celles détenues aujourd'hui, et la matrice de covariance est estimée sur la fenêtre analysée. Le résultat décrit le portefeuille d'aujourd'hui mesuré à l'aune de cet historique — ce n'est pas un énoncé sur la façon dont le risque était réparti dans le passé, alors que la composition était différente.

!!! warning "La matrice est une estimation, et elle hérite de sa fenêtre"

    Les covariances sont estimées à partir d'un échantillon fini sur un calendrier commun. Une fenêtre courte, une période agitée ou un actif dont l'historique de prix est clairsemé produisent une estimation qu'une autre fenêtre ne reproduirait pas, et chaque contribution découle de cette estimation. Les corrélations en particulier évoluent lorsque les marchés sont sous tension.

    Chaque résultat publie le nombre d'observations et la fenêtre utilisés — voir [Qualité des données](data-quality/index.md).

!!! warning "Une volatilité nulle renvoie des zéros, pas un résultat absent"

    Si la volatilité du portefeuille est indiscernable de zéro, les trois grandeurs de contribution sont renvoyées comme exactement nulles. C'est la réponse, pas un espace réservé : sans risque à attribuer, chaque part de ce risque est nulle.

    Sur [Bêta et rendement actif](beta-active-return.md), en revanche, un indice de référence sans variance ne produit **aucune valeur** : là, la grandeur serait une division par zéro ; ici elle existe et vaut zéro.

---

## 🔗 Voir aussi {: #related }

- 🔗 **[Corrélation](correlation.md)** — quelles positions évoluent ensemble, avant que les montants ne soient pris en compte
- 📊 **[Volatilité](volatility.md)** — le total qui est décomposé
- 🎯 **[Concentration](concentration.md)** — quelle part du portefeuille repose sur un nombre réduit de positions
- 🗓️ **[Annualisation observée](observed-annualization.md)** — le facteur appliqué à la matrice de covariance
- 🧪 **[Qualité des données](data-quality/index.md)** — la fenêtre et les observations sur lesquelles la matrice a été estimée

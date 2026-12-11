# 🎯 Sélection de l’indice de référence

Chaque grandeur relative transporte un passager invisible : l’élément par rapport auquel elle a été mesurée. « Le portefeuille a battu le marché de trois points » n’est pas une affirmation sur le portefeuille — c’est une affirmation sur le portefeuille **et** sur ce qui a été appelé « le marché ». Changez le second terme et le verdict change avec lui, sans qu’une seule position ait bougé.

Cette page porte sur ce second terme. Le choix de la comparaison n’est pas une préférence d’affichage appliquée après l’analyse : il fait partie du résultat.

---

## 🔢 Ce que signifie « relatif » {: #what-relative-means }

Étant donné une série de rendements principale $r_p$ et une série de comparaison $r_b$ observées aux mêmes dates, LibreFolio dérive les grandeurs relatives de ce couple.

**Le rendement actif** est la différence entre les deux rendements de période de détention, chacun composé sur la fenêtre partagée :

$$\text{Active} = \left[ \prod_{t=1}^{N} (1 + r_{p,t}) - 1 \right] - \left[ \prod_{t=1}^{N} (1 + r_{b,t}) - 1 \right]$$

Il s’agit d’une différence de rendements composés sur la fenêtre réellement partagée par les deux séries — pas d’un chiffre annualisé, ni d’un ratio.

**Le bêta** mesure l’intensité avec laquelle la série principale a répondu à la série de comparaison :

$$\beta = \frac{\mathrm{Cov}(r_p, r_b)}{\mathrm{Var}(r_b)}$$

Le dénominateur est la clé de toute cette page : le bêta est la covariance **divisée par la variance de l’indice de référence**. Tout ce que fait l’indice de référence — ou ce qu’il ne fait pas — se propage dans le chiffre.

**La corrélation** est calculée avec le même estimateur que la [matrice de corrélation](correlation.md), et indique si la comparaison est même pertinente : un bêta mesuré par rapport à un élément que le portefeuille ne suit pas décrit une relation inexistante.

---

## 💡 Interprétation {: #interpretation }

Ces trois grandeurs répondent à des questions différentes et sont censées être lues ensemble.

| Grandeur | Question à laquelle elle répond |
|---|---|
| Rendement actif | Le portefeuille a-t-il terminé la fenêtre partagée devant ou derrière la comparaison ? |
| Bêta | Dans quelle mesure la réponse du portefeuille aux mouvements de la comparaison a-t-elle été amplifiée ? |
| Corrélation | La comparaison constituait-elle vraiment une référence pertinente ? |

En pratique, la corrélation vient en premier. Le rendement actif et le bêta restent arithmétiquement bien définis face à une comparaison que le portefeuille ignore totalement, mais ils n’y ont aucun sens — une corrélation faible indique que l’indice de référence posait la mauvaise question, non que le portefeuille donnait la mauvaise réponse.

### 🧭 Pourquoi le choix constitue déjà la moitié du verdict {: #why-the-choice-is-already-half-the-verdict }

Un même portefeuille d’actions mondiales comparé à un large indice mondial, à un indice national et à un fonds obligataire produira trois rendements actifs différents, trois bêtas différents et trois impressions différentes — à partir des mêmes positions sur les mêmes dates. Aucun des trois n’est une erreur de mesure. Ils répondent à trois questions différentes, et la question a été choisie au moment où l’indice de référence a été choisi.

La conséquence pratique est une règle de comparabilité : **deux grandeurs relatives ne peuvent être comparées entre elles que si elles ont été mesurées par rapport au même indice de référence**. Un bêta n’est pas une propriété d’un portefeuille ; c’est une propriété d’un portefeuille *et* d’une référence. LibreFolio consigne l’actif de comparaison dans les métadonnées propres au résultat, précisément pour qu’une grandeur ne puisse jamais être séparée de la référence qui l’a produite.

---

## 🧮 Ce qui peut servir d’indice de référence {: #what-can-serve-as-a-benchmark }

La comparaison n’est pas arbitraire. L’analyse prend pour référence un **actif réel qui existe dans vos données**, identifié explicitement, et trois conséquences en découlent.

**Il doit exister.** Une comparaison avec un actif inconnu n’est ni écartée silencieusement ni remplacée par une valeur par défaut : l’analyse ne renvoie aucune valeur, signale des paramètres invalides et nomme l’actif demandé.

**Il doit disposer d’un historique de prix exploitable.** La série de l’indice de référence est préparée exactement comme les positions analysées, sur le même calendrier partagé et dans la même devise cible. Si aucune série exploitable ne peut être construite pour lui, le résultat est indisponible plutôt qu’approximatif.

Le sélecteur d’indice de référence demande au moteur quels actifs possèdent un historique de prix exploitable qui leur est propre sur la période d’analyse et dans la devise cible, et liste les autres à part, en lecture seule, chacun avec les raisons données par le moteur. Un indice de référence choisi précédemment qui ne passe pas cette vérification reste choisi et affiché dans le sélecteur, mais rien n’est mesuré par rapport à lui. Si la vérification ne peut pas être effectuée, rien n’est verrouillé.

**Il doit varier.** Le bêta divise par la variance de la série de comparaison ; une référence qui ne varie jamais n’a donc aucune variance par laquelle diviser : le bêta est renvoyé comme non défini, tout comme la corrélation avec cet indice, et les deux déclenchent un avertissement explicite plutôt que de renvoyer un nombre. C’est pourquoi une référence plate — une constante, un taux de rendement fixe hypothétique — ne peut pas servir d’indice de référence ici. Cette contrainte n’est pas une politique que l’on pourrait écarter ; c’est l’arithmétique du ratio.

!!! info "Un indice de référence n’est pas un seuil"

    La comparaison répond à « par rapport à quoi ? », pas à « est-ce bon ? ». Un portefeuille qui reste derrière un indice de référence en hausse et un portefeuille qui baisse moins qu’un indice de référence en chute produisent tous deux un chiffre ; aucun des deux chiffres ne sait si l’investisseur devrait être satisfait. Ce jugement nécessite l’objectif, qui se situe en dehors de la métrique.

---

## 📏 La fenêtre partagée {: #the-shared-window }

Deux séries couvrent rarement exactement les mêmes dates ; la comparaison est donc calculée sur l’**intersection** des deux calendriers : à chaque date partagée, chaque série apporte ses rendements depuis la date partagée précédente — pour la première, depuis la date précédente de la série principale — composés en un seul. Un indice de référence coté les jours que la série principale saute — un crypto-actif le week-end, à côté d’un portefeuille évalué à ses [jours d’observation](data-quality/alignment.md#coverage) — conserve ces mouvements.

Trois conséquences sont publiées avec le résultat.

**Un minimum s’applique.** En dessous de 20 observations partagées, la comparaison n’est pas calculée du tout : le résultat revient indisponible avec un motif d’historique insuffisant indiquant à la fois le nombre d’observations partagées trouvées et le nombre requis. Un indice de référence qui ne recoupe que très peu votre historique ne produit aucun chiffre plutôt qu’un chiffre fragile.

**La couverture est indiquée.** Le résultat consigne la fraction des dates propres à la série principale qui ont survécu à l’intersection — autrement dit, sur combien de vos dates la référence choisie avait un rendement qui lui était propre. Un indice de référence lancé à mi-parcours de votre période de détention ne compare pas silencieusement une demi-période ; il l’indique.

**Le facteur d’annualisation est mesuré à nouveau sur la fenêtre partagée.** Comme l’intersection est généralement plus courte et plus clairsemée que la fenêtre d’analyse complète, toute grandeur annualisée de la comparaison est mise à l’échelle par un facteur mesuré sur l’échantillon commun plutôt qu’hérité de l’analyse plus large — la même logique de facteur observé que celle décrite dans [Annualisation observée](observed-annualization.md), appliquée au recouvrement.

---

## 📈 La droite risque/rendement {: #the-risk-return-line }

Sur l’onglet **Risque** du tableau de bord et de la page d’un courtier, le niveau **Suis-je payé pour ce risque ?** trace un graphique du risque en fonction du rendement — volatilité annualisée en abscisse, rendement annuel moyen en ordonnée. Il affiche un point par position, dimensionné selon son poids dans le portefeuille ; un point pour le portefeuille lui-même, tel qu’il est composé aujourd’hui et rejoué sur la fenêtre ; un point pour l’indice de référence, dessiné sous forme de losange ; et une droite en pointillés.

La droite part de l’axe vertical au **taux sans risque utilisé par la page** — le même taux que ses indicateurs de Sharpe et de Sortino, celui que vous définissez dans le champ de taux à côté du sélecteur d’indice de référence, à 0 % tant que vous ne l’avez pas défini, partagé par toutes les pages de risque — et passe **par l’indice de référence**. En théorie, il s’agit de la droite du marché des capitaux, qui passe par le *portefeuille de marché* ; ici, l’indice de référence est ce qui tient lieu de marché :

$$R = R_f + \frac{R_b - R_f}{\sigma_b}\,\sigma$$

où :

- $\sigma$ est une volatilité annualisée, et $R$ le rendement annuel moyen que la droite atteint à cette volatilité ;
- $R_f$ est le taux sans risque utilisé par la page ;
- $R_b$ et $\sigma_b$ sont le rendement annuel moyen de l’indice de référence — son rendement moyen par période, mis à l’échelle d’une année — et sa volatilité annualisée.

**Lecture.** La pente, $(R_b - R_f)/\sigma_b$, est le [ratio de Sharpe](sharpe-ratio.md) de l’indice de référence : son rendement moyen au-delà du taux sans risque par unité de volatilité. Un point situé au-dessus de la droite a été mieux rémunéré pour son risque que l’indice de référence — davantage de rendement moyen au-delà du taux sans risque par unité de volatilité, donc un ratio de Sharpe plus élevé. Un point situé en dessous a été moins bien rémunéré. Comme pour toute grandeur relative de cette page, il s’agit d’une comparaison avec la référence, non d’une note.

**Choisir l’indice de référence à cette fin.** Parce que l’indice de référence tient lieu de « marché », un **large indice mondial** — par exemple un tracker d’un indice actions mondial — est la référence de substitution la plus pertinente. Un indice national, un indice sectoriel ou un fonds obligataire trace encore une droite, mais en fait une comparaison avec cette référence plus étroite : voir [Pourquoi le choix constitue déjà la moitié du verdict](#why-the-choice-is-already-half-the-verdict).

**Sans indice de référence choisi** — ou avec un indice de référence qui n’a pas pu être mesuré sur la fenêtre — la droite passe à la place **par votre propre portefeuille**. Au-dessus d’elle signifie alors mieux rémunéré que le portefeuille dans son ensemble, et la pente est le ratio de Sharpe du portefeuille.

**Un indice de référence que vous détenez** est dessiné une seule fois, et non sous forme de deux points : c’est le point propre à votre position, à son poids, dans le style de l’indice de référence, et la droite passe par ce point.

**Sur la page Actifs.** Son [onglet Corrélation](../../../user/assets/correlation.md#what-did-each-pay), qui compare une sélection d’actifs que vous avez constituée, trace la même droite lorsqu’un indice de référence est choisi et mesuré sur la fenêtre : elle part du taux sans risque retenu pour les réponses — celui que vous définissez dans le champ de taux à côté du sélecteur d’indice de référence, à 0 % tant que vous ne l’avez pas défini, comme sur le tableau de bord — et passe par le losange de l’indice de référence ; sa pente est donc le ratio de Sharpe de l’indice de référence, et un point situé au-dessus a été mieux rémunéré pour son risque que l’indice de référence. Un indice de référence qui fait partie des actifs sélectionnés est dessiné une seule fois, comme le point propre à cet actif dans le style de l’indice de référence, et la droite passe par ce point. Sans indice de référence, ou avec un indice de référence qui n’a pas pu être mesuré sur la fenêtre, aucune droite n’est tracée, car aucun portefeuille ne peut prendre la place de l’indice de référence — une sélection n’a pas de poids et donc pas d’ensemble qui lui soit propre par lequel faire passer une droite — et le graphique montre l’arbitrage et vous laisse le jugement.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-risk-return" alt="Ce que chacun de ces actifs a rapporté pour son risque, dans l’onglet Corrélation, avec le S&P 500 comme indice de référence : le tableau ouvert par sa ligne colorée, et le graphique avec les cercles des actifs, le losange de l’indice de référence et la droite en pointillés partant du taux sans risque et passant par ce losange" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

!!! warning "Prix uniquement, pour l’instant"

    Les rendements de ce graphique proviennent uniquement des séries de prix : les coupons et les dividendes ne sont pas encore inclus. Une position qui distribue une part importante de son rendement sous forme de revenus se situe donc plus bas que ne le ferait son rendement total — et lorsque c’est le cas de l’indice de référence, la droite s’incline vers le bas avec lui.

---

## ⚠️ Limites {: #limitations }

!!! warning "L’indice de référence est un choix, et ce choix n’est pas neutre"

    Comme le bêta et le signe du rendement actif dépendent tous deux de la référence, une comparaison choisie après avoir vu les résultats n’est pas une mesure — c’est un récit. La démarche honnête consiste à décider ce que le portefeuille cherche à suivre *avant* de demander comment il s’est comporté par rapport à cet élément.

!!! warning "Les grandeurs relatives ne s’empilent pas"

    Les bêtas et les rendements actifs mesurés par rapport à des références différentes appartiennent à des échelles différentes. Comparer le bêta d’un actif par rapport à un indice national avec le bêta d’un autre actif par rapport à un indice mondial produit la comparaison de deux nombres sans lien qui se trouvent porter le même nom.

!!! warning "Les deux côtés ne sont pas toujours du même type de rendement"

    L’actif de comparaison apporte toujours le rendement de sa propre série de prix, tandis que le côté principal conserve la base de rendement de ce qui est analysé — un actif ou un portefeuille entier. Le résultat consigne la base utilisée du côté principal, et il vaut la peine de le vérifier avant d’interpréter un faible rendement actif comme significatif.

!!! warning "Un calendrier partagé masque ce qu’il écarte"

    Seules les dates présentes dans les deux séries sont comparées. Si la référence manque précisément pendant la période agitée qui compte le plus, la comparaison voit cette période comme une seule étape composée — ou pas du tout, avant la première date partagée de la référence — plutôt que telle qu’elle s’est déroulée. La grandeur de couverture est ce qui rend cette perte visible — lisez-la avant de lire le bêta.

---

## 🔗 Voir aussi {: #related }

- 📈 **[Bêta et rendement actif](beta-active-return.md)** — les deux grandeurs que ce choix détermine
- 🔗 **[Corrélation](correlation.md)** — si la référence choisie est réellement pertinente
- 📅 **[Annualisation observée](observed-annualization.md)** — pourquoi le facteur est mesuré à nouveau sur le recouvrement
- 🧪 **[Qualité des données](data-quality/index.md)** — ce que le calendrier partagé écarte, et comment cela est signalé
- 📐 **[Ratio de Sharpe](sharpe-ratio.md)** — la pente de la droite risque/rendement

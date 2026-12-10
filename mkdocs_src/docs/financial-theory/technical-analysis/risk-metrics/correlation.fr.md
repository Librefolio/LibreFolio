# 🔗 Corrélation

La corrélation mesure **comment deux positions évoluent l'une par rapport à l'autre**. C'est la métrique qui détermine si un portefeuille est véritablement diversifié ou simplement exposé à la hausse : posséder beaucoup de choses ne constitue pas une diversification si ces choses montent et descendent ensemble.

---

## 🔢 Formule {: #formula }

Pour deux séries de rendements $r_i$ et $r_j$ observées sur les mêmes $N$ périodes, le coefficient de corrélation de Pearson est leur covariance normalisée par leurs écarts types :

$$\rho_{i,j} = \frac{\mathrm{Cov}(r_i, r_j)}{\sigma_i \, \sigma_j}$$

avec les estimateurs non biaisés sur l'échantillon ($N-1$) :

$$\mathrm{Cov}(r_i, r_j) = \frac{1}{N-1} \sum_{t=1}^{N} (r_{i,t} - \bar{r_i})(r_{j,t} - \bar{r_j}) \qquad \sigma_i = \sqrt{\frac{1}{N-1} \sum_{t=1}^{N} (r_{i,t} - \bar{r_i})^2}$$

Diviser par les deux écarts types est ce qui rend le résultat comparable : la covariance s'exprime en unités de rendement au carré et croît avec la volatilité de ses entrées, tandis que $\rho$ est un nombre pur borné par $-1$ et $+1$, quels que soient les actifs.

!!! info "La corrélation est calculée après conversion de devise"

    Les rendements entrent dans le calcul déjà convertis dans la devise cible demandée pour l'analyse — la même règle pour un portefeuille que pour un ensemble d'actifs. Le chiffre décrit donc ce qu'un détenteur mesurant dans cette devise a vécu, mouvements de taux de change inclus — et non ce que l'instrument a fait dans sa devise d'origine. Deux actifs cotés dans des devises différentes sont comparés sur la même base convertie.

---

## 💡 Interprétation {: #interpretation }

Le coefficient possède trois points de référence, et seulement trois qui ne nécessitent aucune convention :

| Valeur | Signification |
|---|---|
| $\rho = +1$ | Les deux séries évoluent en parfait synchronisme : l'une est une fonction linéaire positive exacte de l'autre |
| $\rho = 0$ | Aucune relation **linéaire** entre les deux séries sur la fenêtre observée |
| $\rho = -1$ | Opposition parfaite : une série est une fonction linéaire négative exacte de l'autre |

Tout ce qui se situe entre ces pôles est une question de degré. Pour rendre la matrice lisible, LibreFolio interprète chaque coefficient selon l'une de quatre bandes, partout où une matrice de corrélation est affichée — dans l'onglet Risque du tableau de bord et dans celui de la page d'un courtier, et dans l'onglet [Corrélation](../../../user/assets/correlation.md#correlation) de la page Actifs —, dans l'infobulle de chaque cellule et dans les deux listes de paires à côté de la matrice :

| Bande | Plage | Lecture affichée |
|---|---|---|
| Élevée | $\rho > 0.7$ | elles évoluent ensemble |
| Modérée | $0.3 \le \rho \le 0.7$ | elles évoluent en partie ensemble |
| Faible | $-0.3 < \rho < 0.3$ | elles évoluent indépendamment |
| Inverse | $\rho \le -0.3$ | elles évoluent en sens opposé |

Les seuils sont symétriques autour de zéro, si bien qu'un coefficient faible se lit comme une indépendance quel que soit son signe : $\rho = -0.01$ ne prouve nullement que deux actifs se compensent. Les deux listes ne retiennent que les cas nets — *les plus semblables* pour la bande élevée, *celles qui se compensent* pour la bande inverse — et une paire avec $\rho \ge 0.9$ est en outre signalée comme *quasi identique* : deux instruments qui constituent, en pratique, une seule exposition. Une cellule sans coefficient n'appartient à aucune bande : une corrélation inconnue n'est jamais lue comme faible.

Les bandes sont des aides à la lecture, pas des verdicts. Il n'existe aucun niveau auquel une paire deviendrait « trop corrélée », car la réponse dépend de la part du portefeuille que ces deux positions représentent — une question à laquelle la matrice de corrélation seule ne peut répondre.

### 🧩 Pourquoi la matrice répond-elle à « Suis-je diversifié ? » {: #why-the-matrix-answers-am-i-diversified }

Le nombre de positions est un comptage ; la diversification est un comportement. Dix positions qui répondent toutes au même facteur se comportent, lors d'un mauvais mois, comme une seule position détenue dix fois. La matrice de corrélation est ce qui rend cela visible : c'est la carte des relations, non un verdict sur celles-ci.

Lisez-la pour sa structure plutôt que pour ses valeurs individuelles — les groupes de positions qui évoluent ensemble, les paires qui ne le font véritablement pas, et si un diversificateur supposé se comporte réellement comme tel. La diagonale ne porte aucune information : partout où elle porte une valeur, cette valeur est $+1$ par construction — mais la cellule diagonale d'une série plate est `undefined`, et une matrice située sous le seuil d'observations ne contient aucune valeur (voir [Comment chaque cellule est calculée](#how-each-cell-is-computed)).

L'ordre par défaut de la matrice sert cette lecture. Il range les actifs par classification agglomérative avec liaison moyenne selon la distance

$$d_{ij} = 1 - |\rho_{ij}|$$

de sorte que les paires fortement liées — dans le même sens ou en sens opposé — se retrouvent côte à côte, et que les groupes apparaissent sous forme de blocs. Liaison moyenne plutôt que simple, car la liaison simple produit des chaînes : deux groupes sans lien, joints par un actif intermédiaire, seraient représentés comme un seul bloc. Une paire dépourvue de coefficient est placée à la distance maximale, $d_{ij} = 1$, afin qu'une valeur manquante ne puisse jamais entraîner deux actifs dans le même bloc ; les égalités sont départagées par leur rang, de sorte que la même matrice produit toujours le même ordre.

La corrélation répond à *comment* les positions évoluent ensemble. Elle ne dit rien sur **quelle part** du portefeuille chacune représente, ce qui explique qu'elle se lise aux côtés de [Concentration](concentration.md) et de [Contribution au risque](risk-contribution.md) : une corrélation forte entre deux positions marginales importe bien moins qu'une corrélation modérée entre les deux plus importantes.

---

## 🧮 Comment chaque cellule est calculée {: #how-each-cell-is-computed }

Chaque cellule de la matrice est renvoyée dans l'un de trois états, et chaque cellule porte le nombre d'observations sur lequel elle a été jugée, ainsi que la valeur de couverture du calendrier (voir ci-dessous).

| État de la cellule | Quand | Ce qui est publié |
|---|---|---|
| `ok` | Le calendrier partagé contient suffisamment d'observations et aucune des deux séries n'est plate | Le coefficient, borné à $[-1, +1]$ |
| `insufficient` | Le calendrier partagé contient moins d'observations que le minimum requis — chaque cellule de la matrice est alors dans cet état | Aucune valeur — le nombre d'observations est publié sans coefficient |
| `undefined` | Au moins une des deux séries a une variance (numériquement) nulle | Aucune valeur — une série qui ne bouge jamais n'a aucune direction à partager |

Le minimum s'applique à la **matrice dans son ensemble**, et non paire par paire. Comme toutes les séries reposent sur le même calendrier partagé (voir ci-dessous), chaque paire est calculée exactement sur les mêmes dates, si bien qu'il existe un seul nombre d'observations pour toute la matrice : soit il atteint le seuil, soit il ne l'atteint pas, et s'il ne l'atteint pas, chaque cellule est signalée comme insuffisante. Un historique court ne laisse donc jamais certaines paires calculées et d'autres vides — il raccourcit le calendrier, et avec lui l'échantillon, pour toutes les paires à la fois. Le seuil par défaut est de 20 observations, et il s'agit d'un paramètre ajustable de l'analyse (`min_observations`) plutôt que d'une règle codée en dur.

Chaque état autre que `ok` qui survient au moins une fois déclenche aussi un avertissement sur le résultat — `insufficient_pair_history` et `flat_series` respectivement — afin qu'une matrice entièrement ou partiellement inexploitable l'indique explicitement plutôt que de laisser des cellules vides à interpréter. Malgré son nom, `insufficient_pair_history` concerne toujours la matrice entière.

Un troisième avertissement, `low_pair_coverage`, concerne le calendrier lui-même plutôt qu'une cellule. L'analyse possède un second paramètre ajustable, `min_coverage` (0,6 par défaut, soit 60 %) : lorsque le calendrier partagé couvre une proportion de la période demandée inférieure à ce seuil, l'avertissement est déclenché. C'est exactement ce que provoque un historique court, puisqu'il raccourcit le calendrier. La couverture est une valeur unique pour toute la matrice, celle des observations du calendrier rapportée à celle de la période demandée, et chaque cellule la porte ; les paires ne sont jamais jugées sur leur propre couverture, car elles partagent toutes les mêmes dates. Le seuil de couverture ne change pas l'état d'une cellule : les cellules peuvent toujours être `ok` alors que l'avertissement vous indique que la fenêtre est bien plus courte que demandée. Une série plate, en revanche, ne vide que sa propre ligne et sa propre colonne et laisse toutes les autres corrélations intactes.

!!! info "Toutes les séries partagent un même calendrier"

    Avant tout calcul de corrélation, chaque série du périmètre est alignée sur un calendrier partagé unique : une date n'entre dans l'analyse que si **chaque position** peut être valorisée à cette date dans la devise cible. Les paires ne sont donc jamais calculées sur des dates discordantes ou interpolées — mais le coût est collectif, car une date qui échoue pour une position est écartée pour toutes les positions. Une position à l'historique court — qui ne peut être valorisée avant le début demandé — raccourcit la fenêtre pour toute la matrice : le calendrier commence à la première date à laquelle toutes les positions peuvent être valorisées, et le rapport de qualité des données nomme les positions concernées plutôt que de lister les dates écartées. Un trou à l'intérieur d'un historique ne supprime aucune date : un cours manquant, comme un taux de change manquant, est remplacé par le dernier connu, reporté sans limite d'ancienneté, et le rapport ne compte comme points reportés que ceux conservés au-delà du [seuil d'obsolescence](data-quality/freshness.md#staleness-threshold). Une fois le calendrier démarré, une date n'est écartée que si une position n'a toujours aucune valeur dans la devise cible à cette date, et ces dates sont listées dans le rapport comme incomplètes. Voir [Qualité des données](data-quality/index.md).

    Lorsque la matrice est construite sur un ensemble d'actifs choisis directement, sans portefeuille derrière eux, un actif **dépourvu de toute série de cours** ne relève pas d'un historique court mais d'un historique absent : il est exclu du périmètre avant la construction du calendrier. Le résultat le liste comme exclu — avec la raison `no_price_source` lorsqu'aucune source de cours ne lui est assignée et qu'aucun cours n'a jamais été enregistré pour lui, `missing_price` sinon — déclenche un avertissement `assets_excluded` et est marqué `partial`. L'actif n'apparaît pas comme une ligne plate et ne raccourcit pas la fenêtre des autres actifs. Voir [Exclusions](data-quality/exclusions.md#exclusions).

---

## ⚠️ Limitations {: #limitations }

!!! warning "La corrélation ne voit que la partie linéaire d'une relation"

    $\rho$ mesure à quel point la relation entre deux séries est décrite par une droite. Une dépendance réelle mais courbe — un actif ne réagissant qu'aux mouvements importants d'un autre, par exemple — peut produire un coefficient proche de zéro. Une corrélation faible signifie « aucun lien linéaire n'a été détecté dans cette fenêtre », jamais « ces positions sont sans rapport ».

!!! warning "Un seul nombre pour toute la fenêtre"

    Une corrélation est une moyenne sur la période demandée. Une paire sans rapport pendant l'essentiel de la fenêtre et qui évolue ensemble au pire moment produit une moyenne rassurante. C'est l'asymétrie bien documentée de la diversification : les corrélations observées en période calme ne promettent rien sur le comportement en situation de stress, lorsque des positions qui semblaient indépendantes cessent fréquemment de l'être. La matrice décrit la fenêtre sur laquelle elle a été mesurée, et rien d'autre.

!!! warning "La corrélation n'est ni causalité ni ampleur"

    Deux actifs peuvent être fortement corrélés par un facteur commun sans aucun rapport entre eux. Et la corrélation ne dit rien de la taille : une paire corrélée à $+1$ où un actif bouge violemment et l'autre à peine partage une direction, pas un risque. L'ampleur relève de la [Volatilité](volatility.md), le poids relève de la [Contribution au risque](risk-contribution.md).

---

## 🔗 Voir aussi {: #related }

- 🧩 **[Concentration](concentration.md)** — quelle part du portefeuille chaque position représente réellement
- ⚖️ **[Contribution au risque](risk-contribution.md)** — quelles positions portent le risque du portefeuille une fois la corrélation et le poids combinés
- 📊 **[Volatilité](volatility.md)** — l'ampleur que la corrélation neutralise délibérément par normalisation
- 🧪 **[Qualité des données](data-quality/index.md)** — le calendrier partagé, et ce qu'une date manquante coûte à toute la matrice

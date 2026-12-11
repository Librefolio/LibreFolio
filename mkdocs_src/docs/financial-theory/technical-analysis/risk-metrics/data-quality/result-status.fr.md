# 💡 Statut du résultat

Chaque résultat analytique porte un statut qui lui est propre, distinct du [statut des données sources](index.md#source-data-status) :
il indique si ce chiffre a été calculé et s’il porte une imperfection connue.

---

## 💡 Interprétation {: #interpretation }

| Statut du résultat | Signification |
|---|---|
| `ok` | Calculé sans donnée source manquante ou obsolète, sans exclusion de ce qu’il lit et sans avertissement dégradant |
| `partial` | Calculé, mais avec des données sources manquantes ou obsolètes, un élément exclu de ce qu’il lit, ou un avertissement dégradant |
| `unavailable` | Non calculé ; un code de motif stable explique pourquoi (historique insuffisant, données indisponibles, paramètres invalides, calcul trop lourd à exécuter, périmètre ou mode incompatible, …) |
| `failed` | Le calcul s’est interrompu sur une erreur que l’analytique ne déclare pas — une défaillance du calcul, jamais un jugement sur les données. Il porte le code `execution_failed` (*Le calcul backend a échoué.*), le serveur l’enregistre dans ses journaux, et l’écran affiche **Échec du calcul** |

Un échec n’est pas une valeur indéfinie. Une métrique qui n’a réellement aucune valeur pour des données bien formées — la corrélation d’une
série qui n’a jamais bougé, un ratio de Sharpe sur une volatilité nulle — n’échoue pas.

Cette valeur est renvoyée vide, signalée comme `undefined` dans une cellule de corrélation ou expliquée par un avertissement tel que
`sharpe_undefined`, et le reste du résultat demeure exploitable.

À l’inverse, une erreur que l’analytique n’a pas anticipée n’est jamais signalée comme une métrique indéfinie : cela transformerait une défaillance
du calcul en affirmation sur vos données.

### ⚠️ Quand un résultat est partiel {: #when-a-result-is-partial }

Un résultat est `partial` lorsque **l’une** des conditions suivantes est remplie :

- un avertissement qui dégrade le résultat est présent ;
- un actif du périmètre que le résultat lit a été [exclu](exclusions.md#which-results-carry-an-exclusion) ;
- l’analytique a elle-même exclu quelque chose ;
- le statut du rapport sur les données sources sur lequel le résultat est évalué est autre que `ok`. Dans ce cas, un avertissement
  explicite y est également joint, afin que la dégradation ne soit jamais déduite du seul statut.

Ce rapport est celui des séries que le résultat a consommées :

- **Un résultat construit à partir des séries par actif du périmètre** — y compris les KPI, les chiffres de la valeur à risque, le
  repli et la comparaison lorsqu’ils sont rejoués à partir de ces séries, sur la composition actuelle ou sur une tranche — est
  évalué sur le rapport de leur préparation. Lorsque le périmètre est un portefeuille, ce rapport est fusionné avec celui du
  portefeuille.
- **Les KPI, les chiffres de la valeur à risque et le repli sur le TWRR d’un portefeuille** sont évalués sur le rapport sur les données sources du portefeuille lui-même. Une position qui n’a pas pu être valorisée, un taux de change manquant ou un jour pour lequel la valeur nette n’a pas pu être valorisée intégralement les rendent `partial`.
- **La comparaison à un indice de référence sur le TWRR** est évaluée sur le rapport du portefeuille ainsi que sur la préparation de son
  indice de référence, alignés sur le calendrier commun du périmètre. Un prix ou un taux de change qui y est conservé au-delà du
  [seuil d’obsolescence](freshness.md#staleness-threshold) — celui de l’indice de référence ou d’une position — ou une date qui en est absente la rendent `partial`.

Le rapport du portefeuille recense ce qui n’a pas pu être valorisé, et non l’ancienneté d’une valorisation : un prix conservé au-delà du
seuil d’obsolescence dans l’historique du portefeuille ne dégrade pas les chiffres lus sur le TWRR. Et les positions exclues du périmètre
n’ont jamais intégré le calendrier de l’indice de référence, de sorte que leur exclusion ne dégrade pas la comparaison.

!!! info "Comment lire un résultat partiel"

    `partial` ne signifie pas *faux*. Le chiffre porte une imperfection connue : il peut reposer sur des prix ou des taux de change
    conservés au-delà du seuil d’obsolescence, ou répondre à une question légèrement différente — sur un calendrier aux dates incomplètes,
    ou sur un nombre réduit de positions.

    Le chiffre et la raison vont de pair, et ils sont faits pour être lus ensemble : une contribution au risque calculée
    avec deux positions exclues décrit un portefeuille dans lequel ces deux positions sont restées figées, comme des liquidités — et non le portefeuille tel
    qu’il est.

### 🔢 Le nombre minimal d’observations {: #the-minimum-number-of-observations }

Les analytiques refusent de répondre plutôt que de mal répondre. Chacune déclare le nombre minimal d’observations dont elle a besoin ;
en dessous de ce plancher, elle est renvoyée `unavailable` avec un motif `insufficient_history`, en indiquant à la fois les observations
disponibles et le nombre requis. La contribution au risque et la comparaison à un indice de référence, par exemple, nécessitent toutes deux au
moins 20 observations.

- **La valeur à risque** compte ses fenêtres composées sur l’horizon plutôt que ses rendements, de sorte qu’un horizon plus long nécessite une fenêtre plus longue — voir
  [Valeur à risque](../value-at-risk/order-statistic.md#the-observation-count-is-not-the-history-length).
- **[Corrélation](../correlation.md#how-each-cell-is-computed)** n’est jamais refusée pour un historique court. Son plancher — un
  paramètre ajustable, 20 observations par défaut — s’applique à la matrice dans son ensemble : chaque paire partage un même calendrier,
  donc sous le plancher, chaque cellule est renvoyée `insufficient` sans coefficient, dans un résultat marqué `partial` plutôt que `unavailable`.

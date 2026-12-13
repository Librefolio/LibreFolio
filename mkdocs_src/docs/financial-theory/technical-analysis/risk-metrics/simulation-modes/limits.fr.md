# 🚧 Refus et limites de taille {: #limits }

Une simulation est refusée, plutôt que mal exécutée, dans les cas ci-dessous. Le refus est lui-même le résultat — la simulation revient indisponible — et la bannière de **Que se passe-t-il si… ?** en indique la raison :

| Refus | Quand | À l'écran | Que changer |
|---|---|---|---|
| Historique trop court | Moins de 30 observations dans la fenêtre de la simulation | *Historique insuffisant pour ce calcul.* | Aucun paramètre : l'historique partagé s'allonge avec le temps, ou un courtier dépourvu de la position dont le titre a été récemment introduit en bourse peut être simulé depuis sa propre page |
| Bloc plus long que l'historique | Une longueur de bloc demandée couvre plus d'observations que la simulation n'en lit | *Paramètres de calcul non valides.* | Un bloc plus court |
| Nombre de trajectoires | Quasi-Monte Carlo avec un nombre de trajectoires qui n'est pas une puissance de deux | *Paramètres de calcul non valides.* | Une puissance de deux : 4 096, 8 192, 16 384… |
| Trop volumineux même à 1 024 trajectoires | Tout mode, lorsqu'une demande supérieure aux budgets dépasserait encore l'un d'eux avec 1 024 trajectoires — en pratique, lorsque 1 024 × jours d'horizon × positions dépasse 200 000 000 | *Cette simulation est trop grande pour être exécutée, même en ramenant les trajectoires à 1 024. Choisissez un horizon plus court.* | Un horizon plus court (une demande de moins de 1 024 trajectoires qui tient telle quelle s'exécute telle quelle) |
| Séquence trop grande | Courbe normale (MBG) avec quasi-Monte Carlo, lorsque positions × jours d'horizon dépasse 21 201 | *Cette simulation quasi-Monte-Carlo est trop volumineuse pour être exécutée. Raccourcissez l'horizon ou choisissez l'échantillonnage Monte-Carlo.* | Un horizon plus court, ou l'échantillonnage Monte Carlo |
| Trop de positions | Tout mode, lorsque plus de 100 positions participent | *Une simulation peut inclure au plus 100 positions, et ce portefeuille en compte davantage. Simulez plutôt un courtier avec moins de positions.* | Aucun paramètre : un courtier avec moins de positions, simulé depuis sa propre page |

Une demande qui dépasse plusieurs limites les rencontre une par une : chaque refus en nomme une, et la suivante apparaît une fois celle-ci corrigée. Dans tous les décomptes ci-dessous, les positions sont celles que la simulation lit ; une position [exclue](../data-quality/exclusions.md#exclusions) n'entre donc dans aucun d'eux.

---

## 📦 Les budgets de trajectoires {: #the-path-budgets }

Deux budgets encadrent chaque simulation :

| Budget | Plafond |
|---|---|
| trajectoires × (jours d'horizon + 1) | 20 000 000 |
| trajectoires × jours d'horizon × positions | 200 000 000 |

Une demande qui reste dans les deux budgets s'exécute telle quelle. Au-delà de ces budgets, la simulation n'est pas refusée : le nombre de trajectoires est ramené à la plus grande puissance de deux qui tient, jamais en dessous de 1 024. À l'étape **Que se passe-t-il si… ?**, le résultat l'indique — *… trajectoires au lieu de … : autant que le calcul en permet pour ce portefeuille et cet horizon.*

!!! example "Où se situent les 8 192 trajectoires par défaut"

    - **365 jours.** Avec 66 positions, 8 192 trajectoires passent ; avec 67, 4 096, car 8 192 × 365 × 67 = 200 335 360.
    - **Au-delà de 2 440 jours**, le premier budget devient contraignant quel que soit le nombre de positions : à 3 650 jours, 8 192 × 3 651 =
      29 908 992, le nombre descend donc à 4 096 (14 954 496).
    - **3 650 jours, de nombreuses positions.** Le second budget devient lui aussi contraignant : 4 096 trajectoires tiennent jusqu'à 13 positions
      (4 096 × 3 650 × 13 = 194 355 200).

La simulation n'est refusée que lorsque même 1 024 trajectoires ne tiennent pas. Comme 1 024 trajectoires restent dans le premier budget à tout horizon proposé, cela ne se produit que par le second budget : avec 100 positions, 1 024 trajectoires tiennent jusqu'à 1 953 jours (1 024 × 1 953 × 100 = 199 987 200), et un horizon plus long est refusé.

Au-delà de 100 positions, aucun paramètre n'aide : le périmètre est refusé avant tout rééchantillonnage ou estimation, et il ne reste qu'à simuler un seul courtier avec moins de positions.

---

## 🔢 La séquence quasi-Monte Carlo {: #the-quasi-monte-carlo-sequence }

Le refus lié à Sobol indique le nombre de dimensions de séquence nécessaires — une par position et par jour de l'horizon — ainsi que la limite, 21 201. Le nombre de trajectoires n'y joue aucun rôle, et l'échantillonnage Monte Carlo n'a pas de limite de ce type.

| Horizon | Positions admises |
|---|---|
| 365 jours (par défaut) | jusqu'à 58 |
| 3 650 jours (le plus long) | jusqu'à 5 : cinq exigent 18 250 dimensions, six en exigent 21 900 |

---

## 🧾 Ce que porte un refus {: #what-a-refusal-carries }

- **Une limite de taille** répond `resource_limit` — trop volumineux pour être exécuté, ce qui n'est ni un échec ni un défaut dans les paramètres. Ses détails nomment la limite atteinte, la valeur atteinte et le plafond.
- **Son `remedy`** nomme ce qui ramène la demande à portée, et choisit la phrase affichée à l'écran. Un refus de taille qui ne nomme aucun remède, ou un refus pour lequel la bannière n'a pas de phrase, est affiché avec la phrase générique *Ce calcul est trop volumineux pour être exécuté.*
- **Le refus de longueur de bloc** est plutôt le refus d'un paramètre de simulation : des paramètres invalides plutôt qu'un historique insuffisant. Il indique la longueur demandée, les observations qu'elle couvre et les observations que la simulation lit. Le remède est un bloc plus court, puisque davantage d'historique n'est pas disponible.

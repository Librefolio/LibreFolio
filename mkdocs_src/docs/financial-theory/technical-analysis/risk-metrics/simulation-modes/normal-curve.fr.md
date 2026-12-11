# 📈 La courbe normale (GBM)

## 📈 Mouvement brownien géométrique {: #the-process }

Dans le mode *Courbe normale (MBG)*, chaque trajectoire provient d'un **mouvement brownien géométrique**. Pour un actif unique, la valeur $S_t$ évolue selon

$$
dS_t = \mu S_t \, dt + \sigma S_t \, dW_t
$$

où $\mu$ est la dérive, $\sigma$ la volatilité et $W_t$ un mouvement brownien, par lequel le hasard entre. Chaque actif simulé part de 1,0, si bien que sa trajectoire est un facteur de croissance plutôt qu'un prix, et il est avancé un jour à la fois jusqu'à atteindre l'horizon.

Les actifs ne sont pas simulés séparément puis additionnés. Ils sont assemblés en un processus unique dont les chocs sont liés par **une seule matrice de corrélation**, de sorte qu'un mouvement d'un actif arrive accompagné des mouvements qu'implique son co-mouvement mesuré.

L'intégration de l'équation donne la trajectoire sous forme close :

$$
S_t = S_0 \exp\left(\left(\mu - \frac{\sigma^{2}}{2}\right) t + \sigma W_t\right)
$$

Deux propriétés de ce modèle font l'essentiel du travail, et toutes deux sont des restrictions :

- **$\mu$ et $\sigma$ sont des constantes.** Chacun prend une valeur et la conserve pour tout l'horizon, et il en va de même pour chaque entrée de la matrice de corrélation. Rien dans la simulation ne change sa propre volatilité, ni ses propres corrélations, en cours d'exécution.
- **Le hasard n'entre que par $W_t$**, si bien que sur tout intervalle le rendement logarithmique est distribué normalement. La forme des rendements simulés est fixée avant que la première trajectoire ne soit tirée, et cette forme est la courbe en cloche.

La seconde propriété est celle à retenir pour tout ce qui suit : la distribution normale est **plus mince dans les queues** que les rendements que les marchés produisent réellement, et ce sont les queues que l'on cherche à lire dans une simulation de risque.

---

## 🎲 Deux façons de tirer le même modèle {: #sampling-strategies }

La **Stratégie d'échantillonnage** offerte avec la courbe normale — et seulement avec elle — se choisit entre **Monte Carlo** et **quasi-Monte Carlo**. C'est un choix portant sur la façon dont les nombres aléatoires sont produits, et sur rien d'autre. Le bootstrap n'a pas un tel choix : il tire toujours les débuts de ses blocs d'un générateur pseudo-aléatoire amorcé.

!!! warning "Deux entrées ne sont pas deux modèles"

    Un menu à deux éléments invite à lire qu'il y a deux modèles disponibles, et que l'un d'eux pourrait mieux convenir à un portefeuille que l'autre. Il n'y en a pas deux. Les deux entrées pilotent le même mouvement brownien géométrique, avec la même dérive, la même volatilité et la même matrice de corrélation, et toutes deux tirent des nombres **gaussiens** pour ce faire.

    Le quasi-Monte Carlo achète la **convergence**, non le réalisme. Sa séquence à faible discrépance couvre l'espace d'échantillonnage plus uniformément que les tirages pseudo-aléatoires, si bien que l'estimation se stabilise avec moins de trajectoires. Il ne simule pas un marché différent et ne répare aucune des hypothèses de cette page.

Ce qui diffère, c'est ce dont chacun a besoin pour être reproductible, et ce que chacun exige du nombre de trajectoires :

| | Monte Carlo | Quasi-Monte Carlo |
|---|---|---|
| Nombres tirés de | un générateur pseudo-aléatoire | une séquence de Sobol à faible discrépance |
| Reproduits par | une graine aléatoire | un indice de départ dans la séquence |
| Nombre de trajectoires | aucune exigence supplémentaire | doit être une **puissance de deux** |
| Limite supplémentaire | — | positions × jours d'horizon au plus 21 201 — voir [La séquence quasi-Monte Carlo](limits.md#the-quasi-monte-carlo-sequence) |

Les deux sont pleinement reproductibles : la même graine, ou le même indice de départ, régénère les mêmes trajectoires. Une graine et un indice de départ de Sobol sont mutuellement exclusifs.

L'interface n'offre pas d'indice de départ : l'étape de simulation entre toujours dans la séquence à 0, aussi bien sur le tableau de bord que sur la page d'un actif. Seule l'API en accepte un autre.

---

## 📐 D'où viennent les paramètres {: #parameters }

Dans la courbe normale, le modèle est fourni par la mesure plutôt que par le choix. Les rendements de la [fenêtre entière](index.md#why-beta) de la simulation sont convertis en rendements logarithmiques, et à partir de ceux-ci :

- la **covariance** est la covariance d'échantillon, symétrisée et mise à l'échelle annuelle. Chaque observation de la fenêtre porte le même poids — un rendement du premier jour compte exactement autant qu'un rendement du dernier ;
- les **volatilités** sont les racines carrées de sa diagonale, et la **matrice de corrélation** est ce qui reste une fois cette échelle retirée ;
- la mise à l'échelle annuelle utilise le facteur de durée observée mesuré, décrit dans [Annualisation observée](../observed-annualization.md), non une convention fixe.

```mermaid
flowchart LR
    W["rendements<br/>logarithmiques de la fenêtre"] --> C["covariance<br/>× f"]
    C --> V["volatilités"]
    C --> R["matrice de corrélation"]
    W --> M["moyenne × f<br/>+ σ²/2"]
    V --> G["un seul GBM<br/>pour toutes les positions"]
    R --> G
    M --> G
    G --> P["trajectoires : Monte Carlo<br/>ou quasi-Monte Carlo"]
```

La dérive est le seul paramètre qui ne soit pas simplement la moyenne mesurée :

$$
\mu = \bar{r}_{\log} \cdot f + \frac{\sigma^{2}}{2}
$$

avec $\bar{r}_{\log}$ le rendement logarithmique moyen par observation, $f$ le facteur d'annualisation et $\sigma^{2}$ la variance annuelle. Le terme de demi-variance est la correction de convexité d'Itô.

La dérive du processus est un taux de croissance *simple* espéré, tandis que ce qui a été mesuré est un rendement *logarithmique* moyen ;
les deux diffèrent d'exactement la moitié de la variance. La rajouter rend la croissance logarithmique espérée des trajectoires simulées égale au
rendement logarithmique moyen de la fenêtre. Sans elle, les trajectoires croîtraient plus lentement que les données dont elles proviennent.

!!! example "Une fenêtre qui a crû de 6 % par an en termes logarithmiques"

    $\bar{r}_{\log} \cdot f = 0.06$ et $\sigma = 0.20$, donc $\sigma^2 / 2 = 0.02$ et $\mu = 0.08$. Les trajectoires simulées
    croissent alors de $\mu - \sigma^2/2 = 0.06$ par an en termes logarithmiques, comme la fenêtre.

La liquidité est portée différemment des positions, dans chaque mode. Elle entre dans la trajectoire du portefeuille à son poids et y reste : le compartiment de liquidité **rapporte exactement zéro** sur tout l'horizon et ne contribue à aucune variation propre.

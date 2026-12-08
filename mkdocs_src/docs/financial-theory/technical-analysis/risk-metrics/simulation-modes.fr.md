# 🎲 Modes de simulation

La simulation projette un portefeuille vers l'avant en générant un grand nombre de futurs possibles et en lisant la distribution de leurs points d'arrivée. C'est le seul endroit de cette section où **rien dans la sortie ne s'est produit** : chaque trajectoire est fabriquée, et la façon dont elle est fabriquée décide de ce que les résultats peuvent contenir et de ce qu'ils ne peuvent pas.

Il existe cinq façons de les fabriquer. Le résultat nomme celle qu'il a utilisée, avec ses paramètres, dans un court bloc — *Ce que cette simulation a supposé* — mais pas ce que ces paramètres impliquent. Cette page l'énonce.

---

## 🧭 Les cinq modes {: #the-five-modes }

Sur l'onglet **Risque** du tableau de bord et de la page d'un courtier, la simulation est le troisième outil de **Et si… ?**, après le rejeu historique et le choc hypothétique. Elle propose cinq modes, chacun avec son hypothèse inscrite sous son nom :

| Mode | Comment les trajectoires sont fabriquées | Hypothèse ajoutée à l'historique |
|---|---|---|
| **Historique remélangé** — *Recommandé*, par défaut | [Bootstrap par blocs joints](#block-bootstrap) | Aucune : vos propres rendements, réordonnés en blocs |
| **Marché calme** | Bootstrap par blocs joints avec un [régime](#prescribed-regimes) | Amplitude des variations réduite de 30 % sur tout l'horizon |
| **Crise prolongée** | Bootstrap par blocs joints avec un régime | Variations ×2,5 et un niveau baissant de 20 % par an, pendant 14 mois |
| **Choc et reprise** | Bootstrap par blocs joints avec un régime | Une chute de 35 % sur les deux premiers mois, puis l'historique tel qu'il était |
| **Courbe normale (MBG)** — *Avancé* | [Mouvement brownien géométrique](#the-process) | Rendements gaussiens avec une dérive, une volatilité et une corrélation constantes |

Les quatre premiers tirent des rendements réels de la [fenêtre propre](#why-beta) de la simulation et ne diffèrent que par le régime qu'ils déclarent par-dessus ; le dernier tire d'un modèle ajusté à cette fenêtre. Un régime ne peut pas être combiné avec la courbe normale, et la liste n'offre pas une telle paire.

À côté du mode, l'étape demande un **Horizon (jours)** — 365 par défaut, au plus 3 650 ; saisissez un nombre de jours, ou d'années, de mois et de jours (`2y3m5d` : 2 ans, 3 mois et 5 jours), où une année compte 365 jours et un mois 30, si bien que `2y3m5d` fait 825 jours ; le champ affiche le nombre de jours obtenu — et un nombre de **Trajectoires de simulation** — 8 192 par défaut, de 256 à 100 000, exécutées comme demandé sauf si la requête dépasse les [budgets de taille](#limits), auquel cas le compte tombe à la plus grande puissance de deux qui convient — et, pour la courbe normale uniquement, une **Stratégie d'échantillonnage**. Une **Graine aléatoire** fixe les tirages — le quasi-Monte Carlo n'en a pas besoin — afin que les mêmes entrées donnent toujours le même résultat. **Simuler** l'exécute. La réponse donne le **Rendement moyen terminal**, la **Probabilité de perte** — la part de trajectoires qui se terminent sous leur point de départ — et l'intervalle du 5e au 95e percentile le dernier jour, au-dessus d'un cône qui trace les 5e, 50e et 95e percentiles jour après jour.

L'onglet **Risque & Scénarios** de la page de détail d'un actif affiche le même panneau que le tableau de bord, pour cet actif unique : son étape **Et si… ?** propose les mêmes cinq modes, avec *Historique remélangé* par défaut. La **Stratégie d'échantillonnage** y apparaît, comme sur le tableau de bord, uniquement pour la courbe normale.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="whatif-simulation" alt="La boîte Et si… ? Simulation du tableau de bord : l'avertissement sur le modèle, les cinq modes avec Historique remélangé recommandé, horizon, trajectoires et graine, et après Simuler les chiffres terminaux, le cône et Ce que cette simulation a supposé" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🧪 Quelle quantité d'historique la simulation lit {: #why-beta }

La simulation ne lit pas la période choisie sur la page. Comme le [rejeu historique](historical-replay.md), elle prépare sa propre fenêtre : par défaut tout l'historique que partagent les positions, depuis le lendemain du plus tardif des premiers prix parmi elles — le premier jour où chaque position a un prix derrière elle — jusqu'à aujourd'hui. Changer la période de la page laisse cette fenêtre inchangée. L'étape dispose de son propre choix, **Jours tirés de** : *Tout l'historique commun* (par défaut) ou *Une période au choix*, avec un sélecteur de date. Une période choisie restreint la fenêtre à cette période à l'intérieur de l'historique commun ; un début antérieur à l'historique commun est ramené à celui-ci, avec un avertissement, et une période qui se termine avant le début de l'historique commun ou commence après sa fin est refusée. Les positions qui prennent part sont toujours décidées sur tout l'historique disponible, et le cône commence toujours là où l'historique disponible se termine, non là où la période choisie se termine. Son début n'est pas non plus avancé plus tôt que ne le permet le budget de prix d'une préparation, 1 000 000 de jours de prix sur toutes les positions : environ 27 ans de jours calendaires à 100 positions, davantage avec moins de positions.

La part de cette fenêtre utilisée par chaque mode dépend de ce qu'il transporte vers le calcul :

- **Les modes à historique remélangé** — le bootstrap et ses régimes — transportent l'historique lui-même et conservent ses observations **les plus récentes** qui conviennent : au plus 5 000, et au plus 250 000 divisé par le nombre de positions. La première borne gouverne jusqu'à 50 positions ; la seconde au-delà, jusqu'à 2 500 observations, environ dix ans de jours de bourse, à 100 positions. Un historique plus long n'est jamais refusé : ses observations les plus anciennes sont écartées.
- **La courbe normale** ne transporte que ses estimations — dérive, volatilité, corrélation — et les ajuste sur toute la fenêtre.

Sur l'étape **Et si… ?**, le résultat énonce l'historique sur lequel il repose : *Estimé sur … d'historique, de … à … (… observations), quelle que soit la période choisie ci-dessus.* Lorsque des observations plus anciennes ont été écartées, il ajoute : *Un historique commun plus long existe : ce sont ses … observations les plus récentes, autant que le calcul peut en porter.* Lorsqu'une période a été choisie, le résultat ajoute *(période choisie)*. Le cône commence là où cet historique se termine. En haut de l'étape de simulation, un avertissement demeure définitivement, car un modèle reste un modèle : *C'est le seul échelon qui soit un modèle plutôt qu'une mesure. Lisez-le comme une plage de possibilités, non comme une prévision.*

Ce qui reste à l'œuvre est le rapport entre l'horizon $H$, compté en pas, et les $n$ observations que lit la simulation. Une trajectoire rééchantillonnée de $H$ pas réutilise chaque observation $H/n$ fois en moyenne : à partir d'un quart d'historique, un horizon d'un an est ce quart, remélangé et répété environ quatre fois, et quoi que le quart ait fait — un rallye, une accalmie, une glissade — devient l'année. La courbe normale n'y échappe pas, car sa dérive et sa volatilité sont celles de la fenêtre, reportées inchangées quelle que soit la longueur de l'horizon. L'historique partagé est court quand une position l'est : une position cotée récemment le raccourcirait pour toutes (voir [Qualité des données](data-quality.md#alignment-what-missing-data-actually-costs)). Ainsi une position dont l'historique propre — depuis son premier prix, ou depuis son premier taux de change vers la devise de la page lorsque celui-ci est plus tardif — est plus court que l'horizon reste hors de la simulation : son poids est compté comme de la liquidité ne rapportant rien, et le résultat la nomme, avec son historique et l'horizon ; un horizon plus court la ramène. Lorsque aucune position n'atteint l'horizon, toutes prennent part, et l'historique partagé ne croît qu'avec le temps. Lorsque cet historique, compté en jours calendaires jusqu'à aujourd'hui, est plus court que l'horizon, une ligne ambre le signale — *La simulation projette … jours à partir de … jours d'historique : la bande n'est pas plus large que cet historique.* — sans refuser la simulation et sans marquer le résultat comme partiel. L'[incertitude de la dérive](#the-drift-is-an-estimate), affichée à côté de chaque résultat, est ce rapport à l'œuvre.

---

## 🔁 Historique remélangé : le bootstrap par blocs joints {: #block-bootstrap }

Le mode par défaut n'estime rien. Il prend les rendements simples des positions sur les observations les plus récentes de la [fenêtre propre](#why-beta) de la simulation qui conviennent, alignées sur un calendrier partagé — une ligne par date d'observation, une colonne par position — les convertit en rendements logarithmiques $x_{s,i} = \ln(1 + r_{s,i})$, et construit chaque futur à partir de **blocs** de lignes consécutives de cette matrice.

Avec $n$ observations dans la fenêtre et des blocs de $b$ observations, une trajectoire de $H$ pas est assemblée à partir de $\lceil H/b \rceil$ blocs. Chaque bloc commence à une ligne tirée uniformément au hasard parmi les $n$ et prend les $b$ lignes à partir de là, en rebouclant de la dernière ligne vers la première ; les blocs sont posés bout à bout et coupés à $H$ pas. La position $i$ croît le long de la trajectoire par la somme composée de ses rendements logarithmiques tirés, et le portefeuille est la composition d'aujourd'hui détenue sans rééquilibrage, sa part de liquidité $c$ ne rapportant rien :

$$
G_i(s) = \exp\Big(\sum_{u=1}^{s} x_{u,i}\Big), \qquad R(s) = c + \sum_i w_i \, G_i(s) - 1
$$

où $w_i$ sont les poids d'aujourd'hui et $R(s)$ est le rendement du portefeuille après $s$ pas. Trois propriétés découlent de la construction :

- **Des lignes entières sont tirées.** Le rendement d'une date de chaque position voyage avec le rendement de la même date de toutes les autres positions, si bien que leur co-mouvement est porté par construction : aucune covariance n'est estimée, inversée ou vérifiée, et aucune ne peut échouer.
- **Les rendements consécutifs restent ensemble dans un bloc.** La dépendance à courte portée — une semaine turbulente, une série de jours calmes — survit à l'intérieur de chaque bloc, et n'est rompue qu'aux jonctions.
- **Sans régime, chaque pas a eu lieu.** Les queues sont celles de la fenêtre, non celles d'une courbe en cloche : un pas unique ne peut pas aller plus loin que le plus grand mouvement enregistré par la fenêtre, et une trajectoire ne contient rien que la fenêtre n'ait contenu.

### 📏 Jours calendaires et pas {: #calendar-days-and-steps }

L'horizon est exprimé en jours calendaires, mais l'historique est une séquence d'observations : une série cotée en jours de bourse en compte environ 252 par an, non 365. Un horizon de $D$ jours calendaires est donc converti selon la fréquence observée $f$ de la fenêtre, le nombre d'observations qu'elle contient par an (voir [Annualisation observée](observed-annualization.md)) :

$$
H = \max\Big(1,\ \operatorname{round}\Big(\frac{D \, f}{365}\Big)\Big)
$$

Les $H$ pas sont simulés puis relus un point par jour calendaire : le jour $d$ affiche le pas $\lfloor d \, H / D \rfloor$, si bien qu'un jour qui tombe entre deux pas répète le précédent — pas de bourse, pas de mouvement.

### 🧱 La longueur de bloc {: #block-length }

Sauf si une longueur de bloc est demandée, elle suit la règle empirique des blocs mobiles, proportionnelle à la racine cubique de l'échantillon :

$$
b = \min\big(n,\ \max(2,\ \operatorname{round}(n^{1/3}))\big)
$$

Cela donne 6 observations pour une année de jours de bourse, et 9 pour trois ans : assez long pour porter le regroupement de volatilité sur quelques jours consécutifs, assez court pour laisser de nombreux blocs distincts où puiser. Le résultat rapporte la longueur utilisée, reconvertie en jours calendaires, sous *Longueur de bloc*.

L'analyse accepte aussi une longueur demandée, `block_length_days`, de 1 à 5 000 jours calendaires, convertie en observations à la même fréquence $f$. L'étape **Et si… ?** ne l'offre pas et utilise toujours la règle ci-dessus, si bien que seule une requête envoyée directement à l'analyse peut la fixer — et seule une telle requête peut rencontrer le refus décrit sous [Limites](#limits).

---

## 🌦️ Régimes prescrits {: #prescribed-regimes }

*Marché calme*, *Crise prolongée* et *Choc et reprise* rééchantillonnent exactement comme ci-dessus, puis transforment chaque rendement logarithmique tiré pendant la durée du régime :

$$
\tilde{x}_{s,i} = \bar{x}_i + k_s \, (x_{s,i} - \bar{x}_i) + \delta_s
$$

où $\bar{x}_i$ est le rendement logarithmique moyen de la position $i$ sur la fenêtre, $k_s$ met à l'échelle les variations autour de celui-ci et $\delta_s$ décale leur niveau. En dehors de la durée, $k_s = 1$ et $\delta_s = 0$ : l'historique est tiré tel qu'il était.

| Mode | Durée | $k_s$ | $\delta_s$, par pas |
|---|---|---|---|
| Marché calme | tout l'horizon | $0.7$ | $0$ |
| Crise prolongée | les 426 premiers jours calendaires (14 mois) | $2.5$ | $\ln(0.8)/f$ |
| Choc et reprise | les 61 premiers jours calendaires (2 mois) | $1$ | $\ln(0.65)/m$ |

avec $f$ la fréquence observée de la fenêtre et $m$ le nombre de pas que couvre le choc. Sur une année de pas, le décalage de crise se compose en un facteur de $0.8$ — un niveau inférieur de 20 % chaque année à ce que donnerait l'historique seul — en plus de variations deux fois et demie plus larges. Le choc se compose en $0.65$, une chute de 35 % en plus de l'historique, sur sa durée, et toujours en totalité : sur un horizon plus court que deux mois, toute la chute tombe dans l'horizon. Les durées sont converties en pas de la même manière que l'horizon.

Un régime est **déclaré, jamais estimé** : ces chiffres sont l'hypothèse, écrite, et non quelque chose de mesuré sur vos données. Chaque pas applique le même $k_s$ et le même $\delta_s$ à chaque position, ce qui laisse les corrélations entre elles celles de l'historique.

Lorsque l'horizon est plus court que la durée d'un régime, le régime ne couvre que l'horizon, et le résultat le précise — pour une crise sur un horizon d'un an : *Déclarée sur 426 jours, appliquée sur 365 : le cône répond à la question plus courte.*

---

## 📈 La courbe normale : le mouvement brownien géométrique {: #the-process }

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
| Limite supplémentaire | — | positions × jours d'horizon au plus 21 201 — voir [Limites](#limits) |

Les deux sont pleinement reproductibles : la même graine, ou le même indice de départ, régénère les mêmes trajectoires. Ni l'un ni l'autre n'accepte le paramètre de l'autre — une graine et un indice de départ de Sobol sont mutuellement exclusifs. L'interface n'offre pas d'indice de départ : l'étape de simulation entre toujours dans la séquence à 0, aussi bien sur le tableau de bord que sur la page d'un actif. Seule l'API en accepte un autre.

---

## 📐 D'où viennent les paramètres {: #parameters }

Dans la courbe normale, le modèle est fourni par la mesure plutôt que par le choix. Les rendements de la [fenêtre entière](#why-beta) de la simulation sont convertis en rendements logarithmiques, et à partir de ceux-ci :

- la **covariance** est la covariance d'échantillon, symétrisée et mise à l'échelle annuelle. Chaque observation de la fenêtre porte le même poids — un rendement du premier jour compte exactement autant qu'un rendement du dernier ;
- les **volatilités** sont les racines carrées de sa diagonale, et la **matrice de corrélation** est ce qui reste une fois cette échelle retirée ;
- la mise à l'échelle annuelle utilise le facteur de durée observée mesuré, décrit dans [Annualisation observée](observed-annualization.md), non une convention fixe.

La dérive est le seul paramètre qui ne soit pas simplement la moyenne mesurée :

$$
\mu = \bar{r}_{\log} \cdot f + \frac{\sigma^{2}}{2}
$$

avec $\bar{r}_{\log}$ le rendement logarithmique moyen par observation, $f$ le facteur d'annualisation et $\sigma^{2}$ la variance annuelle. Le terme de demi-variance est la correction de convexité d'Itô. Le paramètre de dérive du processus est un taux de croissance *simple* espéré, tandis que ce qui a été mesuré est un rendement *logarithmique* moyen, et les deux diffèrent d'exactement la moitié de la variance ; le rajouter est ce qui rend la croissance logarithmique espérée des trajectoires simulées égale au rendement logarithmique moyen de la fenêtre. Sans lui, les trajectoires croîtraient plus lentement que les données dont elles proviennent.

La liquidité est portée différemment des positions, dans chaque mode. Elle entre dans la trajectoire du portefeuille à son poids et y reste : le compartiment de liquidité **rapporte exactement zéro** sur tout l'horizon et ne contribue à aucune variation propre.

---

## 🧮 La dérive est une estimation {: #the-drift-is-an-estimate }

Quel que soit le mode, le centre du cône repose sur la croissance moyenne de la fenêtre — le bootstrap tire chaque ligne avec la même probabilité, la courbe normale fixe sa dérive à partir de la même moyenne — et cette moyenne est une estimation d'échantillon, avec sa propre erreur type. Le cône ne contient pas cette erreur : il est la dispersion des trajectoires *étant donné* la dérive. Aussi, à côté du résultat, une ligne énonce de combien cette erreur seule déplace la médiane.

Avec $\hat{\sigma}$ l'écart-type du rendement logarithmique du portefeuille par observation sur les $n$ observations que lit la simulation — liquidité comptée à son poids, ne rapportant rien — et $H$ l'horizon en pas, le facteur à 95 % est

$$
\varphi = \exp\left(z_{0.975} \, \frac{H \, \hat{\sigma}}{\sqrt{n}}\right), \qquad z_{0.975} \approx 1.96
$$

et la médiane $M$ du dernier jour reçoit l'intervalle $\big[(1 + M)/\varphi - 1,\ (1 + M)\,\varphi - 1\big]$ : *La dérive provient de … observations : cela seul situe cette médiane entre … et ….* Lorsque $\varphi$ dépasse la dispersion du cône lui-même, $(1 + P_{95})/(1 + P_{5})$, la ligne devient un avertissement ambre : l'incertitude sur la dérive seule est alors plus large que la bande tracée par la simulation.

L'exposant croît avec $H$ et ne décroît qu'avec $\sqrt{n}$ : doubler l'horizon le double, tandis que réduire l'exposant de moitié exige quatre fois plus d'historique. C'est le [rapport entre horizon et historique](#why-beta), écrit sous forme de nombre.

---

## 🚧 Limites {: #limits }

Une simulation est refusée, plutôt que mal exécutée, dans les cas ci-dessous. Le refus est lui-même le résultat — la simulation revient indisponible — et la bannière de **Et si… ?** en dit la raison :

| Refus | Quand | À l'écran | Que changer |
|---|---|---|---|
| Historique trop court | Moins de 30 observations dans la fenêtre de la simulation | *Historique insuffisant pour ce calcul.* | Aucun paramètre : l'historique partagé croît avec le temps, ou un courtier sans la position cotée récemment peut être simulé depuis sa propre page |
| Bloc plus long que l'historique | Une longueur de bloc demandée couvre plus d'observations que n'en lit la simulation | *Paramètres de calcul invalides.* | Un bloc plus court |
| Nombre de trajectoires | Quasi-Monte Carlo avec un nombre de trajectoires qui n'est pas une puissance de deux | *Paramètres de calcul invalides.* | Une puissance de deux : 4 096, 8 192, 16 384… |
| Trop grande même à 1 024 trajectoires | Tout mode, lorsqu'une requête au-dessus des budgets dépasserait encore à 1 024 trajectoires — en pratique 1 024 × jours d'horizon × positions supérieur à 200 000 000 | *Cette simulation est trop grande pour être exécutée, même après avoir abaissé les trajectoires de simulation à 1 024. Utilisez un horizon plus court.* | Un horizon plus court (une requête de moins de 1 024 trajectoires qui convient comme demandé s'exécute comme demandé) |
| Séquence trop grande | Courbe normale avec quasi-Monte Carlo, lorsque positions × jours d'horizon dépasse 21 201 | *Cette simulation quasi-Monte Carlo est trop grande pour être exécutée. Raccourcissez l'horizon ou choisissez l'échantillonnage Monte Carlo.* | Un horizon plus court, ou l'échantillonnage Monte Carlo |
| Trop de positions | Tout mode, lorsque plus de 100 positions prennent part | *Une simulation peut inclure au plus 100 positions, et ce portefeuille en a davantage. Simulez plutôt un courtier avec moins de positions.* | Aucun paramètre : un courtier avec moins de positions, simulé depuis sa propre page |

Chaque limite de taille répond `resource_limit` — trop grande pour être exécutée, ce qui n'est ni un échec ni un défaut des paramètres. Ses détails nomment la limite atteinte, la valeur atteinte et le plafond, et un `remedy` nomme ce qui ramène la requête à portée. Le remède choisit la phrase à l'écran, si bien que chacune dit quoi changer ; un refus de taille qui ne nomme aucun remède, ou un remède pour lequel la bannière n'a pas de phrase, est affiché avec la phrase générale *Ce calcul est trop grand pour être exécuté.* Le refus de longueur de bloc est plutôt un refus d'un paramètre, et son code l'indique — paramètres invalides plutôt qu'historique insuffisant. Il énonce la longueur demandée, les observations qu'elle couvre et les observations que lit la simulation : le remède est un bloc plus court, puisque davantage d'historique n'est pas disponible. Le refus de Sobol énonce le nombre de dimensions de séquence dont il a besoin — une par position et par jour de l'horizon — et la limite. À l'horizon par défaut de 365 jours, la limite admet 58 positions ; à l'horizon le plus long, 3 650 jours, elle tombe entre cinq et six : cinq positions nécessitent 18 250 dimensions, six en nécessitent 21 900. Le nombre de trajectoires n'y joue aucun rôle, et l'échantillonnage Monte Carlo n'a pas une telle limite.

Deux budgets de trajectoires bornent chaque simulation : trajectoires × (jours d'horizon + 1) au plus 20 000 000, et trajectoires × jours d'horizon × positions au plus 200 000 000. Une requête dans les deux s'exécute comme demandé. Au-dessus, la simulation n'est pas refusée : le nombre de trajectoires tombe à la plus grande puissance de deux qui convient, jamais sous 1 024, et sur l'étape **Et si… ?** le résultat le précise — *… trajectoires au lieu de … : autant que le calcul en admet pour ce portefeuille et cet horizon.* Aux 365 jours et 8 192 trajectoires par défaut, 66 positions exécutent 8 192 trajectoires et 67 en exécutent 4 096 : 8 192 × 365 × 67 = 200 335 360. Aux 8 192 trajectoires par défaut, tout horizon au-delà de 2 440 jours dépasse le premier budget — à l'horizon le plus long, 3 650 jours, 8 192 × 3 651 = 29 908 992 — et tombe à 4 096 trajectoires, 14 954 496 — ou moins lorsque le second budget s'applique aussi : à 3 650 jours, 4 096 trajectoires conviennent jusqu'à 13 positions (4 096 × 3 650 × 13 = 194 355 200). Ce n'est que lorsque même 1 024 trajectoires ne conviennent pas que la simulation est refusée, et comme 1 024 trajectoires restent dans le premier budget à chaque horizon offert, cela n'arrive que par le second : avec 100 positions, 1 024 trajectoires conviennent jusqu'à 1 953 jours (1 024 × 1 953 × 100 = 199 987 200), et un horizon plus long est refusé. Au-delà de 100 positions, aucun paramètre n'aide : la portée est refusée avant que quoi que ce soit ne soit rééchantillonné ou estimé, quels que soient les paramètres, et il ne reste qu'à simuler un courtier unique avec moins de positions. Dans chaque compte, les positions sont celles que lit la simulation, si bien qu'une position [exclue](data-quality.md#exclusions) n'entre dans aucun d'eux. Une requête au-delà de plusieurs limites les rencontre une à la fois : chaque refus en nomme une, et la suivante apparaît une fois celle-ci levée.

---

## 💡 Interprétation {: #interpretation }

Lisez la sortie comme ce que le mode implique, jamais comme ce à quoi l'on s'attend :

- **Rien en elle ne constitue une preuve.** Une trajectoire rééchantillonnée réarrange ce que la fenêtre contenait ; une trajectoire de modèle est une conséquence de la dérive, de la volatilité et des corrélations injectées. Ni l'une ni l'autre ne transporte d'information que la fenêtre ne détenait pas déjà, et un régime n'ajoute que l'hypothèse qu'il déclare.
- **Plus de trajectoires réduisent l'erreur d'échantillonnage, non l'erreur de modèle.** Augmenter le nombre de trajectoires fait converger le résultat — vers la réponse que donne *ce mode*. Aucun nombre de trajectoires n'ajoute un krach que la fenêtre ne contenait, n'épaissit une queue gaussienne ni ne fait bouger une corrélation fixe.
- **Le centre de la distribution est une extrapolation.** C'est la croissance moyenne de la fenêtre reportée inchangée — décalée, sous une crise ou un choc, du montant que déclare le régime. Une fenêtre qui a monté produit des futurs qui montent, aussi longtemps que dure l'horizon, et la précision avec laquelle cette moyenne est connue est l'[incertitude de la dérive](#the-drift-is-an-estimate).
- **La dispersion est aussi large que la fenêtre l'était, et pas plus** — hormis le facteur que déclare un régime. Une période d'estimation calme fournit des variations calmes et un co-mouvement confortable, et la simulation produit alors un futur calme en toute bonne foi.

Les chiffres qui lisent ce qui s'est réellement produit — [Valeur à risque](value-at-risk.md), [Pire réalisation](worst-realization.md), [Perte maximale](max-drawdown.md) — sont au moins bornés par un historique advenu. Une simulation n'est bornée que par ses propres hypothèses. La courbe normale peut montrer une perte pire que tout ce qui est consigné, dont la forme est celle du modèle plutôt que celle du marché ; une longue trajectoire rééchantillonnée peut enchaîner de mauvais blocs en une chute que le marché n'a jamais livrée d'un seul tenant.

---

## ⚠️ Limitations {: #limitations }

!!! warning "La fenêtre est l'unique source"

    Chaque mode lit une seule fenêtre — la [sienne](#why-beta), tout l'historique que partagent les positions ou la période choisie à l'intérieur de celui-ci, non la période de la page : le bootstrap réutilise ses lignes les plus récentes qui conviennent, la courbe normale ajuste ses moyennes, et tous deux pèsent chaque observation à égalité, sans poids supplémentaire sur les plus récentes. Une fenêtre sans krach n'en détient aucun à tirer, et une fenêtre qui a monté est projetée vers le haut, quelle que soit la longueur de l'horizon. La fenêtre sur laquelle chaque résultat a été calculé est publiée avec lui, ses dates et son nombre d'observations énoncés à côté du cône sur l'étape **Et si… ?** — voir [Qualité des données](data-quality.md).

!!! warning "La courbe normale sous-estime les queues"

    Les rendements réels des marchés produisent des mouvements extrêmes plus souvent, et plus grands, qu'une distribution normale ne l'autorise. Le mode *Courbe normale (MBG)*, bâti sur des incréments gaussiens, rapporte donc les issues rares comme plus rares et plus douces qu'elles ne l'ont été historiquement, et il le fait avec le plus d'assurance à l'extrémité lointaine de la distribution — la partie qu'une simulation de risque existe pour décrire. [Valeur à risque](value-at-risk.md) couvre la même défaillance dans sa forme paramétrique. Le bootstrap conserve les queues propres à la fenêtre : ni plus minces, ni plus épaisses.

!!! warning "La volatilité ne se regroupe que sur un bloc"

    Dans la courbe normale, la volatilité est un nombre unique pour tout l'horizon, si bien qu'un mauvais jour ne rend pas le jour suivant plus probable d'être mauvais. Le bootstrap conserve le regroupement de la fenêtre à l'intérieur de chaque bloc, long de quelques jours, et le perd aux jonctions : une période turbulente rééchantillonnée dure à peu près aussi longtemps qu'un bloc, non aussi longtemps que celle dont elle provient, à moins qu'une *Crise prolongée* n'en déclare une. Les marchés réels se comportent autrement : les périodes turbulentes arrivent par séries, et les crises persistent. Une pire séquence simulée n'est pas le même objet qu'une crise historique et ne devrait pas être comparée à l'une d'elles.

!!! warning "Les corrélations ne se rompent jamais"

    La courbe normale applique une seule matrice de corrélation à chaque futur ; le bootstrap transporte le co-mouvement propre à la fenêtre, et les régimes le laissent inchangé par construction. Ni l'un ni l'autre ne peut produire, à moins que la fenêtre ne le contienne, l'événement qui endommage le plus un portefeuille diversifié : des corrélations tendant vers 1 exactement au moment où les marchés chutent, laissant des positions qui se compensaient auparavant chuter ensemble. [Corrélation](correlation.md) couvre la version mesurée, et combien elle dépend de la fenêtre dont elle est tirée.

!!! warning "La liquidité reste immobile, et rien d'autre ne survient"

    La portion de liquidité du portefeuille ne croît ni ne varie sur l'horizon, quoi qu'elle puisse rapporter en réalité, et la composition est détenue sans rééquilibrage. Les coûts, les flux de trésorerie et l'inflation sont aussi laissés de côté : le résultat les liste sous *Exclus du cône*. Plus l'horizon est long, plus ces simplifications comptent.

---

## 🔗 Voir aussi {: #related }

- 📊 **[Volatilité](volatility.md)** — la mesure de dispersion que la courbe normale prend comme l'un de ses deux paramètres
- 🔗 **[Corrélation](correlation.md)** — la structure de co-mouvement que la simulation maintient fixe à travers chaque trajectoire
- 📅 **[Annualisation observée](observed-annualization.md)** — la fréquence mesurée qui convertit les jours calendaires en pas, et les statistiques de la fenêtre en statistiques annuelles
- 📉 **[Valeur à risque](value-at-risk.md)** — la même question de queue, répondue à partir de rendements observés plutôt que générés
- ⏮️ **[Rejeu historique](historical-replay.md)** — un épisode réel appliqué au portefeuille actuel, où rien n'est généré
- 🧪 **[Qualité des données](data-quality.md)** — la fenêtre et le nombre d'observations à partir desquels les paramètres ont été estimés

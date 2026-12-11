# 🌦️ Régimes prescrits {: #prescribed-regimes }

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

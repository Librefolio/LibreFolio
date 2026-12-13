# 🌊 VaR conditionnelle

La VaR conditionnelle prend le relais exactement là où la valeur à risque s'arrête : elle mesure la perte moyenne dans les cas où le seuil de la valeur à risque a effectivement été franchi.

La [valeur à risque](value-at-risk/index.md) indique **où commence la queue**. Celle-ci indique **jusqu'où elle va**. Toute la différence est là, et c'est pourquoi c'est le chiffre que cette section met en avant.

---

## 🔢 Formule {: #formula }

Au niveau de confiance $c$, la VaR conditionnelle est la perte attendue **sachant** que la perte a dépassé la valeur à risque :

$$
CVaR_c = E\left[\, L \mid L \ge VaR_c \,\right]
$$

Empiriquement, c'est la moyenne des pertes dans la queue au-delà du seuil — la moyenne des cas défavorables, plutôt que la frontière des cas défavorables.

Parce qu'elle moyenne une région au lieu de lire un point, elle porte une information que le quantile ne peut pas fournir : deux portefeuilles ayant la **même** valeur à risque peuvent avoir des VaR conditionnelles très différentes, l'une dépassant le seuil de peu et l'autre de beaucoup. Rien dans le premier chiffre ne permet de les distinguer ; celui-ci le fait.

!!! tip "Elle récompense aussi la diversification de façon cohérente"

    Il existe une seconde raison, plus technique, pour laquelle la pratique du risque s'est tournée vers les moyennes de queue. Un quantile peut se comporter de façon perverse lorsque des portefeuilles sont combinés : il est possible que la valeur à risque d'un portefeuille combiné dépasse la somme des valeurs à risque de ses composantes, ce qui reviendrait à dire que la diversification a accru le risque. Une moyenne sur la queue ne présente pas ce défaut, ce qui en fait le chiffre au comportement le plus fiable lorsqu'on compare le risque entre différentes compositions.

---

## 🔬 Comment la moyenne de queue est calculée {: #how-the-tail-average-is-taken }

La queue contient rarement un nombre entier d'observations. À 95 % de confiance sur quelques centaines de périodes, la frontière de la queue tombe **entre** deux pertes observées, et l'observation située sur cette frontière n'appartient à la queue qu'en partie.

La moyenne pondère donc cette observation située à la frontière par la fraction de celle-ci qui se situe effectivement au-delà du seuil, au lieu de compter également chaque observation de la queue. Traiter une observation partiellement incluse comme pleinement incluse tire la moyenne vers la frontière — c'est-à-dire vers la perte la moins sévère de la queue — et rapporte donc une queue moins profonde qu'elle ne l'est.

---

## 📐 L'estimateur cohérent {: #the-correction }

Le calcul est l'estimateur cohérent d'Acerbi et Tasche (Rockafellar et Uryasev). Avec les $T$ pertes triées de la pire à la moins grave,
$m = (1 - c) \cdot T$ et $k = \lfloor m \rfloor$ :

$$
CVaR_c = \frac{1}{m} \left( \sum_{j=1}^{k} L_{(j)} + (m - k)\, L_{(k+1)} \right)
$$

la somme des $k$ pires pertes plus la fraction $m - k$ de la suivante, divisée par $m$.

!!! example "250 jours à 95 %"

    $m = 12.5$ et $k = 12$ : les douze pires pertes comptent en entier, la 13e compte pour moitié, et le total est divisé
    par 12,5.

!!! warning "Une moyenne uniforme lit la queue comme moins profonde"

    Compter l'observation de frontière en entier donne à chaque observation de la queue le même poids, et cette observation est la
    plus petite perte de la queue. Sur 2 000 séries simulées, la moyenne uniforme est ressortie plus basse que la moyenne cohérente
    dans chaque série, d'environ 0,27 % de sa valeur en moyenne : elle présente le cas défavorable moyen comme plus doux que ne le disent les données.

L'écart entre les deux croît avec le niveau de confiance : plus le niveau est élevé, moins il y a d'observations dans la queue,
et l'unique observation partiellement incluse porte donc une part plus grande de la moyenne. À 99 %, une poignée d'observations décide
du chiffre.

La [valeur à risque](value-at-risk/index.md) à côté de ce chiffre est l'observation en position $\lceil m \rceil$ — voir
[Quelle observation est la VaR](value-at-risk/order-statistic.md#what-the-correction-changes). Les deux répondent à des questions
différentes : celui-ci à la manière dont la queue est moyennée, celle-là à l'endroit où la queue commence.

---

## 💡 Interprétation {: #interpretation }

Comprenez ce chiffre comme une mesure de *la gravité lorsque les choses tournent mal* — le résultat moyen parmi les pires cas de la fenêtre, et non le pire d'entre eux.

- Elle est toujours au moins aussi sévère que la valeur à risque au même niveau, car elle moyenne des valeurs qui sont toutes au-delà de ce seuil.
- L'écart entre les deux est en soi informatif : une VaR conditionnelle bien supérieure à sa valeur à risque décrit un portefeuille dont les cas défavorables, lorsqu'ils surviennent, sont bien plus graves que ne le suggère le seuil.
- Comme le quantile qu'elle étend, elle lit la **distribution** et non la séquence : réordonner les rendements observés la laisse inchangée. La vue dépendante du chemin relève de la [Perte maximale](max-drawdown.md) et du [Repli actuel](current-drawdown.md), et une image complète exige les deux.

---

## ⚠️ Limitations {: #limitations }

!!! warning "La queue est estimée à partir de peu d'observations"

    Par définition, seule une petite fraction de la fenêtre se situe au-delà du seuil, et à 99 % cette fraction est très faible. Ce chiffre est donc le moins stable des mesures de distribution : il peut se déplacer sensiblement à l'arrivée de nouvelles observations, et deux fenêtres adjacentes peuvent diverger plus que ne le suggère la différence de leur longueur.

!!! warning "Elle reste bornée par l'historique qui lui a été fourni"

    Moyenner la queue ne fait pas surgir comme par magie des pertes que le portefeuille n'a jamais subies. Si la fenêtre ne contient aucun épisode sévère, la queue qu'elle moyenne est modérée — la mesure rendra honnêtement compte d'un historique qui n'a simplement pas été éprouvé. Un [rejeu historique](historical-replay/index.md) ou un [choc hypothétique](hypothetical-shock.md) est la manière de faire entrer dans l'analyse un scénario extérieur à la fenêtre.

!!! warning "Elle décrit la gravité, pas la probabilité"

    Le chiffre est conditionnel au fait que la queue soit atteinte. Il ne dit rien de la probabilité que cela se produise au-delà du niveau de confiance qui l'a défini, ni du moment — les périodes mauvaises se regroupent, et aucun résumé de distribution ne porte cette information.

---

## 🔗 Voir aussi {: #related }

- 📉 **[Valeur à risque](value-at-risk/index.md)** — le seuil au-delà duquel ce chiffre calcule sa moyenne
- 📉 **[Perte maximale](max-drawdown.md)** — la pire baisse cumulée le long du chemin
- 📊 **[Volatilité](volatility.md)** — la dispersion dans les deux sens, et non la seule queue des pertes
- ⚡ **[Choc hypothétique](hypothetical-shock.md)** — un scénario que l'historique observé n'a jamais contenu
- 🧪 **[Qualité des données](data-quality/index.md)** — la fenêtre dont la queue a été tirée

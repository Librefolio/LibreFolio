# 🔁 Historique remélangé (bootstrap par blocs) {: #block-bootstrap }

Le mode par défaut n'estime rien. Il prend les rendements simples des positions sur les observations les plus récentes de la [fenêtre propre](index.md#why-beta) de la simulation qui conviennent, alignées sur un calendrier partagé — une ligne par date d'observation, une colonne par position — les convertit en rendements logarithmiques $x_{s,i} = \ln(1 + r_{s,i})$, et construit chaque futur à partir de **blocs** de lignes consécutives de cette matrice.

---

## 🧱 Comment une trajectoire est assemblée {: #how-a-path-is-assembled }

Avec $n$ observations dans la fenêtre et des blocs de $b$ observations, une trajectoire de $H$ pas est assemblée à partir de $\lceil H/b \rceil$ blocs :

```mermaid
flowchart LR
    W["la fenêtre :<br/>n lignes × positions"] --> D["tirer une ligne de départ<br/>uniformément parmi les n"]
    D --> B["prendre b lignes à partir d'elle,<br/>en rebouclant après la dernière"]
    B --> J{"H pas<br/>atteints ?"}
    J -->|non| D
    J -->|oui| C["couper à H pas"]
```

Les blocs sont posés bout à bout. La position $i$ croît le long de la trajectoire par la somme composée de ses rendements logarithmiques tirés, et le portefeuille est la composition d'aujourd'hui détenue sans rééquilibrage, sa part de liquidité $c$ ne rapportant rien :

$$
G_i(s) = \exp\Big(\sum_{u=1}^{s} x_{u,i}\Big), \qquad R(s) = c + \sum_i w_i \, G_i(s) - 1
$$

où $w_i$ sont les poids d'aujourd'hui et $R(s)$ est le rendement du portefeuille après $s$ pas. Trois propriétés en découlent :

- **Des lignes entières sont tirées.** Le rendement d'une date de chaque position voyage avec le rendement de la même date de toutes les autres positions, si bien que leur co-mouvement est porté par construction : aucune covariance n'est estimée, inversée ou vérifiée, et aucune ne peut échouer.
- **Les rendements consécutifs restent ensemble dans un bloc.** La dépendance à courte portée — une semaine turbulente, une série de jours calmes — survit à l'intérieur de chaque bloc, et n'est rompue qu'aux jonctions.
- **Sans régime, chaque pas a eu lieu.** Les queues sont celles de la fenêtre, non celles d'une courbe en cloche : un pas unique ne peut pas aller plus loin que le plus grand mouvement enregistré par la fenêtre.

---

## 📏 Jours calendaires et pas {: #calendar-days-and-steps }

L'horizon est exprimé en jours calendaires, mais l'historique est une séquence d'observations : une série cotée en jours de bourse en compte environ 252 par an, non 365. Un horizon de $D$ jours calendaires est donc converti selon la fréquence observée $f$ de la fenêtre, le nombre d'observations qu'elle contient par an (voir [Annualisation observée](../observed-annualization.md)) :

$$
H = \max\Big(1,\ \operatorname{round}\Big(\frac{D \, f}{365}\Big)\Big)
$$

Les $H$ pas sont simulés puis relus un point par jour calendaire : le jour $d$ affiche le pas $\lfloor d \, H / D \rfloor$.
Un jour qui tombe entre deux pas répète le précédent — pas de bourse, pas de mouvement.

!!! example "Un horizon d'un an en jours de bourse"

    $D = 365$ et $f = 252$ donnent $H = 252$ pas. Le jour 100 du cône affiche le pas $\lfloor 100 \times 252 / 365 \rfloor = 69$.

---

## 🧱 La longueur de bloc {: #block-length }

Sauf si une longueur de bloc est demandée, elle suit la règle empirique des blocs mobiles, proportionnelle à la racine cubique de l'échantillon :

$$
b = \max\big(2,\ \min(n,\ \operatorname{round}(n^{1/3}))\big)
$$

Cela donne 6 observations pour une année de jours de bourse, et 9 pour trois ans : assez long pour porter le regroupement de volatilité sur quelques jours consécutifs, assez court pour laisser de nombreux blocs distincts où puiser. Le résultat rapporte la longueur utilisée, reconvertie en jours calendaires, sous *Longueur de bloc*.

??? info "Une longueur de bloc envoyée directement à l'analyse"

    L'analyse accepte aussi une longueur demandée, `block_length_days`, de 1 à 5 000 jours calendaires, convertie en observations à la même fréquence $f$. L'étape **Que se passe-t-il si… ?** ne l'offre pas et utilise toujours la règle ci-dessus, si bien que seule une requête envoyée directement à l'analyse peut la fixer — et seule une telle requête peut rencontrer le refus décrit sous [Refus et limites de taille](limits.md#limits).

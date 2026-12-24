# 🧮 Calendrier partagé et couverture

Une analyse qui couvre plusieurs positions — une matrice de corrélation, une décomposition de la contribution au risque — est calculée sur un **calendrier partagé unique**. C'est dans la construction de ce calendrier que les données manquantes se traduisent par un coût visible ; les ratios de couverture indiquent ensuite quelle part de ce qui aurait pu être observé l'a réellement été.

---

## 🧮 Alignement : ce que coûtent réellement les données manquantes {: #alignment-what-missing-data-actually-costs }

1. **Dates candidates.** Une date est candidate si au moins une position y a eu une cotation fraîche ; un [report stocké](freshness.md#stored-carries) ne compte pas. Les dates candidates sont l'union des calendriers de cotation des positions sur la fenêtre demandée.
2. **Chaque position valorisée.** Une date candidate n'entre dans l'analyse que si **chaque** position a pu être valorisée à cette date. Un prix ou un taux de change reporté d'une date antérieure compte, sans limite d'âge, si bien qu'en pratique le test échoue seulement avant le premier prix utilisable d'une position, ou lorsque sa conversion dans la devise cible n'a pas pu être résolue.
3. **La date de référence.** La date de référence est la dernière date avant le début demandé à laquelle toutes les positions étaient valorisables. S'il n'en existe aucune, l'analyse commence à l'intérieur de la fenêtre, à la première date à laquelle chaque position peut être valorisée, et les positions responsables du début tardif sont nommées.

```mermaid
flowchart LR
    Q{"Une position<br/>cotée ce jour-là ?"} -->|non| X["pas une date candidate"]
    Q -->|oui| V{"Chaque position<br/>valorisée ?"}
    V -->|oui| K["une observation"]
    V -->|non, avant le début du calendrier| S["début tardif :<br/>fenêtre raccourcie"]
    V -->|non, après son démarrage| I["date incomplète :<br/>résultat partiel"]
```

La conséquence mérite d'être énoncée clairement : **une position qui commence tard raccourcit la fenêtre pour tout le monde**. Une lacune à l'intérieur d'un historique ne raccourcit rien, car le prix ou le taux de change manquant est reporté. Rien n'est interpolé : une valeur reportée est la dernière connue.

!!! example "Une position cotée en mars"

    Vous analysez un fonds coté depuis janvier avec une action cotée à partir du 1er mars. Toutes les dates avant le 1er mars échouent à l'étape 2, donc le calendrier partagé commence là pour les deux : deux mois de l'historique du fonds ne sont pas utilisés.

Une position n'est jamais incluse partiellement : soit la date convient à toutes, soit ce n'est pas une observation. Les deux façons de perdre une date sont signalées différemment :

- **Un début tardif** ne rend pas le résultat `partial`. Les dates perdues de ce fait ne sont pas répertoriées comme incomplètes ; le rapport nomme les positions responsables dans ses entrées `short_history`, et la perte apparaît dans le nombre d'observations et dans la couverture du calendrier partagé ci-dessous.
- **Une date perdue après le démarrage du calendrier** est répertoriée comme incomplète, et elle rend le résultat `partial`.

Une valeur reportée au-delà du [seuil d’obsolescence](freshness.md#staleness-threshold) relève du statut `carried_forward`, et non de la longueur de la fenêtre. Une valeur plus récente ne dégrade pas le statut, mais chaque prix reporté, quel que soit son âge, pèse sur la mesure de fraîcheur ci-dessous.

---

## 📏 Couverture {: #coverage }

Plusieurs ratios différents portent le nom de *couverture*. Ils n'ont pas de dénominateur commun et ne mesurent pas tous le même type de chose : deux d'entre eux comptent des observations, le troisième compte des positions et ne contient aucune observation.

| Question | Le ratio | Ce qu'indique une valeur faible |
|---|---|---|
| **Combien le calendrier partagé a-t-il coûté ?** | Parmi les dates candidates, la part de celles où chaque position pouvait être valorisée | Une position dont l'historique commence bien après le début demandé, ou des conversions qui n'ont pas pu être résolues — rarement des lacunes, puisque les lacunes sont comblées par report |
| **Quelle part des données est réellement fraîche ?** | Sur l'ensemble positions × observations, la part de points dont le prix a été coté à cette date plutôt que reporté | Des prix reportés, quel que soit leur âge |
| **Quelle part du portefeuille a pu être classée ?** | Parmi les positions du périmètre, la part de celles dont le secteur ou la zone géographique est connu au lieu de tomber dans `Other` | Métadonnées d'actif manquantes : aucun prix ni date n'y entre. Un [choc hypothétique](../hypothetical-shock.md) rapporte ce ratio |

Le ratio de fraîcheur utilise un critère plus strict que le statut `carried_forward` : chaque prix reporté pèse sur lui, même récent, alors que le statut ne compte que ceux dépassant le seuil d’obsolescence. Il ne compte par ailleurs que les prix : une cotation fraîche convertie avec un taux de change reporté compte toujours comme fraîche, car les conversions reportées sont un signal en soi.

Ainsi, une fraîcheur inférieure à 100 % ne signifie pas à elle seule `carried_forward`, et une fraîcheur de 100 % ne l'exclut pas à elle seule — ni, par conséquent, un résultat `partial`.

### 🗓️ Le dénominateur dépend du chemin {: #the-denominator-depends-on-the-path }

Pour une analyse construite à partir de cotations d'instruments, le dénominateur de densité est constitué des dates de cotation candidates. Un chiffre plus faible y indique des dates que le calendrier partagé a réellement perdues — un début tardif ou une conversion qui n'a pas pu être résolue — jamais un marché fermé :

- une date à laquelle rien n'a été coté, ou à laquelle les seuls prix stockés étaient des reports, n'est pas candidate ;
- à une date où seules certaines positions ont été cotées, les autres sont reportées et restent valorisées, de sorte que la fermeture apparaît plutôt dans la mesure de fraîcheur.

Pour une série de portefeuille, ce sont les **jours d'observation** du portefeuille. L'analyse ne lit le [rendement pondéré par le temps](../../performance-metrics/portfolio-engine/twrr.md) du portefeuille lui-même que les jours où au moins un actif détenu ce jour-là avait une cotation propre, et enchaîne le rendement de chaque autre jour dans le suivant. Ce qui fait bouger la valeur après le dernier de ces jours, comme une vente ou un taux de change, compte au jour du dernier mouvement.

Le dénominateur compte ces jours sur l'intervalle — ou chaque jour calendaire couvert, si aucun actif détenu n'avait de cotation propre. Sur une période passée uniquement en liquidités, ou en actifs pas encore cotés ou qui ne le sont plus depuis plus d'une semaine, les jours où un actif que vous avez détenu pendant l'intervalle était coté comptent : le portefeuille ne bougeait pas alors que le marché était ouvert.

Sur une série de portefeuille, ce chiffre est élevé par construction. L'historique du portefeuille comporte un point pour chaque jour calendaire, en reportant la dernière valeur connue là où rien n'a été coté, de sorte que le chiffre ne certifie rien sur les prix qui le sous-tendent.

La question *ces prix ont-ils été cotés ou reportés ?* trouve sa réponse dans la mesure de fraîcheur, et non dans le chiffre qu'un résultat porte sous le nom de *couverture*.

!!! warning "Une couverture sans aucune observation est un ratio de classification"

    Lorsqu'un résultat indique `n_observations = 0` et `calendar_days = 0` à côté d'une couverture non nulle, cette couverture ne concerne pas la densité des données : rien n'a été observé. Elle indique quelle part du portefeuille a été classée.

    Ces deux lectures appellent des actions différentes. Une couverture de 80 % lue comme densité dit *un cinquième des prix manque* ; comme classification, elle dit *un cinquième des libellés de secteur ou de zone géographique manque* — une lacune dans les métadonnées d'actif, pas dans les données de marché.

Voir [Annualisation observée](../observed-annualization.md) pour savoir comment l'intervalle et le nombre d'observations produisent aussi le facteur d'annualisation.

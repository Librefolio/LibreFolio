# ⚡ Choc hypothétique

Un choc hypothétique remplace l'épisode historique par un épisode choisi, ce qui permet de tester un scénario que l'historique disponible n'a jamais contenu.

[Rejeu historique](historical-replay/index.md) pose la question : *que me ferait cet épisode ?* — les mouvements sont réels et vous ne choisissez que les dates. Un choc hypothétique pose la question : *que se passerait-il si je décidais ceci ?* — vous choisissez les mouvements. Ni l'un ni l'autre n'est une prévision, et leur différence réside dans l'origine des chiffres.

---

## 🔢 Comment le choc est calculé {: #how-the-shock-is-computed }

Vous choisissez une **dimension** selon laquelle appliquer le choc — classe d'actifs, secteur ou géographie — et attribuez un rendement à ses catégories : *la technologie chute de 30 %, l'énergie progresse de 5 %*. L'analyse procède ensuite en deux étapes.

Premièrement, le choc de chaque position est construit à partir de ses expositions à ces catégories :

$$
s_i = \sum_b e_{ib} \cdot \text{shock}_b
$$

où $e_{ib}$ est l'exposition de la position $i$ à la catégorie $b$. Une position est rarement *dans* une seule catégorie : un fonds diversifié réparti sur plusieurs secteurs reçoit un **mélange pondéré par l'exposition** des chocs que vous avez configurés, et non l'un d'entre eux.

Deuxièmement, l'impact sur le portefeuille est la somme pondérée de ces chocs par position, et la contribution de chaque position est son propre terme :

$$
r_{shock} = \sum_i w_i \, s_i, \qquad \text{contribution}_i = w_i \, s_i
$$

!!! example "Un fonds réparti entre deux secteurs"

    Un fonds détient 60 % de technologie et 40 % d'énergie, et pèse 25 % du portefeuille. Avec la technologie à −30 % et l'énergie à +5 % :

    $$
    s = 0.6 \times (-30\%) + 0.4 \times 5\% = -16\%, \qquad \text{contribution} = 0.25 \times (-16\%) = -4\%
    $$

Il n'y a aucun historique de rendements dans ce calcul. Contrairement à toutes les autres analyses de cette section, un choc hypothétique ne lit aucune observation passée : il a besoin des poids d'aujourd'hui et des classifications d'aujourd'hui, et de rien d'autre. Le résultat indique zéro observation pour exactement cette raison.

---

## 🧾 Ce qu'il advient de ce que vous n'avez pas configuré {: #what-you-did-not-configure }

Un scénario n'est jamais complet. Vous appliquez un choc à la technologie, et le portefeuille détient aussi des obligations, de l'or et un fonds auquel vous n'avez jamais pensé. Ce que l'analyse fait du reste est la chose la plus importante de cette page — et ce n'est **pas la même chose pour chaque dimension**.

| Dimension | Ce qu'il advient de ce que vous n'avez pas configuré |
|---|---|
| **Secteur**, **géographie** | Vous ne pouvez pas laisser ce reste indéfini. Le scénario est **refusé** à moins qu'il n'inclue une catégorie `Other`, de sorte que le reste évolue d'un montant **que vous avez choisi** |
| **Classe d'actifs** | Une catégorie non configurée reçoit un choc de **zéro**, et le résultat l'enregistre avec la règle `unconfigured_zero` ; l'application liste ces catégories sous le total |

Le refus de la première ligne intervient dès l'entrée : un scénario sectoriel ou géographique sans catégorie `Other` est rejeté **avant tout calcul**, de sorte qu'il n'existe jamais de résultat partiel construit sur un résidu non déclaré.

!!! warning "Un choc de zéro n'est pas une neutralité — c'est une prédiction"

    Laisser une position sans choc ne la retire pas du scénario. Cela revient à affirmer que, tandis que les actions chutent de 30 %, cette position ne **bouge pas**. C'est une affirmation sur le monde, et dans une vente généralisée, elle est généralement généreuse.

    L'affirmation est au moins **consignée** : le scénario enregistre, pour chaque position et chaque catégorie, qu'un zéro a été appliqué parce que rien n'avait été configuré. L'hypothèse reste une hypothèse, simplement pas cachée.

Sur le secteur et la géographie, vous êtes **obligé** de déclarer le résidu ; sur la classe d'actifs, vous ne l'êtes pas. Si vous appliquez donc un choc par classe d'actifs, vérifiez si quelque chose est revenu comme non configuré.

---

## 🖥️ Ce que montre le résultat {: #what-the-result-shows }

Un choc hypothétique est proposé dans l'onglet **Risque** du Tableau de bord et de la page d'un courtier, comme deuxième outil de **Que se passe-t-il si… ?**, ainsi que dans l'onglet **Risque et scénarios** de la page de détail d'un actif, qui affiche le même panneau.

L'[onglet Corrélation](../../../user/assets/correlation/what-if.md) de la page Actifs ne le propose pas : une sélection n'a pas de poids à choquer.

Un scénario se lance en un clic. Chaque scénario nommé — *Aversion globale au risque*, *Krach actions*, *Crise bancaire*, *Choc Union européenne* — s'exécute dès qu'il est choisi, selon la dimension pour laquelle il est écrit.

- **Afficher le choc par catégorie** ouvre ses catégories, chacune avec son choc en pourcentage entier.
- En modifier une écarte le scénario nommé, puisque les catégories à l'écran décrivent alors un autre scénario.
- **Exécuter le scénario** exécute celui qui a été modifié.

Le résultat affiche :

- le total, $r_{shock}$, sous la forme *Ce scénario déplacerait le périmètre de …*, avec le montant qu'il représente ;
- un tableau avec **une ligne par catégorie du scénario**, et non une par position, du pire au meilleur :

    | Colonne | Ce qu'elle contient |
    |---|---|
    | **Rendement** | Le choc appliqué à la catégorie |
    | **Contribution** | Le poids de chaque position multiplié par la part de son choc fournie par cette catégorie, le tout sommé sur les positions — les lignes s'additionnent au total |
    | **Effet** | Une barre de cette contribution, sur une même échelle partagée par toutes les lignes |

- lorsqu'une catégorie présente en portefeuille a été laissée hors du scénario, une note la nommant : *Absente de ce scénario, donc avec un choc de 0*, le total la comptant comme non touchée ;
- lorsque certaines positions n'ont pas pu être classées, une note indiquant la part qui a pu l'être — voir [Quand la classification manque](#when-the-classification-is-missing).

La dimension est celle pour laquelle le scénario nommé choisi est écrit ; il n'y a pas de sélecteur de dimension distinct. Sur un actif unique, les scénarios par classe d'actifs ne sont pas proposés, puisqu'un actif unique n'a pas de répartition de classes d'actifs à choquer. La vue position par position, avec la règle derrière chaque choc appliqué, est l'audit ci-dessous, que l'application n'affiche pas.

---

## 🔍 Lire l'audit {: #reading-the-audit }

L'application ne dessine pas l'audit, mais l'analyse le renvoie avec le résultat (le `bucket_audit` de chaque position dans la sortie de l'API), et c'est là qu'un scénario cesse d'être quelque chose que vous croyez pour devenir quelque chose que vous vérifiez. L'application ne le lit que pour construire les lignes par catégorie et nommer les catégories non configurées. Chaque ligne d'audit indique :

| Colonne | Ce qu'elle vous apprend |
|---|---|
| Catégorie d'exposition | De quelle catégorie de la dimension choisie cette ligne traite |
| Exposition | La part de la position qui se trouve dans cette catégorie |
| Catégorie appliquée | Le choc de quelle catégorie a réellement été utilisé — souvent, mais pas toujours, la même |
| Choc | Le rendement appliqué |
| Contribution | Ce choc pondéré par l'exposition |
| Règle | **Comment** la catégorie appliquée a été choisie |

La dernière colonne est celle qu'il faut lire en premier : deux positions peuvent afficher le même choc pour des raisons entièrement différentes, et seule la règle permet de les distinguer. Il existe six règles, nommées telles que l'API les renvoie. Sur la dimension géographique, elles forment une cascade essayée dans l'ordre :

```mermaid
flowchart TD
    H["Exposition pays d'une position"] --> M{"Classification<br/>disponible ?"}
    M -- "non" --> MO["missing_metadata_other:<br/>Other 100%"]
    M -- "oui" --> C{"Ce pays<br/>configuré ?"}
    C -- "oui" --> CO["country"]
    C -- "non" --> G{"Un groupe configuré<br/>le contient ?"}
    G -- "oui, un" --> GG["geography_group"]
    G -- "oui, deux ou plus" --> X["Refusé : le conflit est signalé"]
    G -- "non" --> O["other: le résidu"]
```

| Règle | Quand une ligne la contient |
|---|---|
| `direct` | La catégorie propre à la position est l'une de celles que vous avez configurées — le cas ordinaire pour la classe d'actifs et le secteur |
| `country` | Géographie, première étape : vous avez configuré **ce pays** lui-même |
| `geography_group` | Géographie, deuxième étape : pas le pays, mais un **groupe qui le contient**, comme une catégorie régionale |
| `other` | Géographie, dernière étape — et l'équivalent sectoriel : rien de ce qui précède ne correspondait, donc le résidu obligatoire a été appliqué |
| `missing_metadata_other` | La classification de la position était indisponible, elle a donc été traitée comme `Other` à 100 % |
| `unconfigured_zero` | Classe d'actifs uniquement : la catégorie n'a jamais été configurée et zéro a été appliqué |

La lecture de cette liste de haut en bas indique à quel point un choc s'est éloigné de votre intention avant d'être appliqué :

- une ligne `country` correspond au scénario que vous avez écrit ;
- une ligne `other` est le résidu qui rattrape ce que vous n'avez pas nommé ;
- une ligne `missing_metadata_other` est un problème de classification qui se présente sous les mêmes habits.

!!! info "L'ambiguïté est refusée, pas résolue"

    Un pays peut appartenir à plusieurs groupes que vous avez configurés : une position dans un pays couvert par deux catégories régionales qui se chevauchent n'a pas de choc correct unique. Plutôt que d'en choisir un, l'analyse **s'arrête et signale le conflit**, en nommant le pays et les groupes entrés en conflit. Lorsque le scénario est réellement indéterminé, la réponse n'est pas une valeur.

---

## 🏷️ Quand la classification manque {: #when-the-classification-is-missing }

Les chocs sectoriels et géographiques dépendent de la connaissance de ce à quoi chaque position est exposée. Lorsque ces métadonnées sont indisponibles, la position n'est ni écartée ni devinée : elle est traitée comme **`Other` à 100 %**, ce qui explique pourquoi ces deux dimensions exigent justement la catégorie `Other`. La position est signalée, afin que le fallback soit visible là où il s'est produit.

!!! info "Le chiffre de couverture de cette analyse ne porte pas sur la densité des données"

    Ailleurs dans cette section, la couverture décrit la densité d'échantillonnage d'une période — voir [Qualité des données](data-quality/index.md). Un choc hypothétique ne lit aucun historique ; ici, le chiffre de couverture est donc la part du périmètre classée à partir de **métadonnées réelles** plutôt que par un fallback sur `Other`.

    Un chiffre faible ne signifie pas que les données de prix sont clairsemées : il signifie qu'une grande partie du scénario a atterri sur la catégorie résiduelle au lieu des catégories que vous avez configurées.

---

## 💡 Interprétation {: #interpretation }

Le résultat est une affirmation linéaire sur une période unique : *si ces mouvements se produisaient, tous à la fois, sur un portefeuille composé tel qu'il est aujourd'hui, l'impact serait celui-ci.*

Chaque mot de cette phrase compte.

- **Période unique.** Il n'y a pas de trajectoire. L'arithmétique donne un point d'arrivée, pas une séquence ; rien du chemin parcouru ne peut donc être lu dans le résultat — aucun repli en cours de route, aucun [temps de récupération](max-drawdown.md#recovery-time), aucun ordre des événements.
- **Linéaire.** L'impact est exactement la somme pondérée de ce que vous avez spécifié. Il n'y a pas d'effets de second ordre, pas de rétroaction, pas de contagion d'une catégorie vers une autre.
- **Aucune corrélation.** C'est la différence la plus marquée avec le reste de cette section. [Corrélation](correlation.md) et [Contribution au risque](risk-contribution.md) déduisent de l'historique la manière dont les positions évoluent ensemble ; un choc hypothétique ne le consulte pas. Si vous configurez une baisse de la technologie et des obligations stables, elles font exactement cela : les co-mouvements du scénario sont ceux que **vous** avez affirmés.

La part de liquidités ne subit aucun choc : elle ne contribue en rien à l'impact ; un portefeuille détenant des liquidités voit donc le résultat réduit proportionnellement à la seule fraction investie. Pour les liquidités, c'est une hypothèse bien moins lourde que pour une position non configurée — mais le mécanisme est le même.

Bien utilisé, c'est l'outil pour une question à laquelle l'historique ne peut pas répondre, car le scénario que vous voulez tester ne s'est jamais produit. Utilisé sans discernement, il donne n'importe quel chiffre : rien dans l'arithmétique ne vous dira qu'un scénario est invraisemblable.

---

## ⚠️ Limites {: #limitations }

!!! warning "Il ne peut pas vous contredire"

    Toutes les autres métriques de cette section sont contraintes par les données. Celle-ci n'est contrainte que par votre jugement : elle calculera fidèlement l'impact d'un scénario incohérent en interne — où des actifs corrélés évoluent en sens opposé, ou où un choc est très au-delà de tout ce qui s'est jamais produit — sans aucun signal indiquant qu'il y a un problème.

!!! warning "Il ne dit rien de la probabilité"

    L'impact est conditionné à la réalisation exacte du scénario tel que spécifié. L'analyse ne lui attribue aucune probabilité, et un impact plus important issu d'un scénario plus extrême ne prouve pas que ce scénario est plus probable. Comparer deux chocs revient à comparer deux hypothèses, pas deux risques.

!!! warning "La composition est celle d'aujourd'hui"

    Comme pour le [Rejeu historique](historical-replay/index.md), le choc est appliqué au portefeuille tel qu'il se présente aujourd'hui. Il s'agit d'une affirmation sur l'exposition actuelle, et non sur ce qui était détenu auparavant.

---

## 🔗 Voir aussi {: #related }

- ⏮️ **[Rejeu historique](historical-replay/index.md)** — la même structure avec un épisode réel au lieu d'un épisode choisi
- 🧩 **[Contribution au risque](risk-contribution.md)** — quelles positions portent le risque, déduit de l'historique plutôt qu'affirmé
- 🔗 **[Corrélation](correlation.md)** — les co-mouvements qu'un choc hypothétique n'utilise délibérément pas
- 📉 **[Perte maximale](max-drawdown.md)** — la vue qui tient compte de la trajectoire, qu'un choc sur une période unique ne peut produire
- 🧪 **[Qualité des données](data-quality/index.md)** — ce que signifie la couverture dans les analyses qui lisent réellement l'historique

# 🎲 Modes de simulation

La simulation projette un portefeuille vers l'avant en générant un grand nombre de futurs possibles et en lisant la distribution de leurs points d'arrivée. C'est le seul endroit de cette section où **rien dans la sortie ne s'est produit** : chaque trajectoire est fabriquée, et la façon dont elle est fabriquée décide de ce que les résultats peuvent contenir et de ce qu'ils ne peuvent pas.

Il existe cinq façons de les fabriquer. Le résultat nomme celle qu'il a utilisée, avec ses paramètres, dans un court bloc — *Ce que cette simulation a supposé* — mais pas ce que ces paramètres impliquent. Cette page l'énonce.

---

## 🧭 Les cinq modes {: #the-five-modes }

Sur l'onglet **Risque** du tableau de bord et de la page d'un courtier, la simulation est le troisième outil de **Et si… ?**, après le rejeu historique et le choc hypothétique. Elle propose cinq modes, chacun avec son hypothèse inscrite sous son nom :

| Mode | Comment les trajectoires sont fabriquées | Hypothèse ajoutée à l'historique |
|---|---|---|
| **Historique remélangé** — *Recommandé*, par défaut | [Bootstrap par blocs joints](bootstrap.md#block-bootstrap) | Aucune : vos propres rendements, réordonnés en blocs |
| **Marché calme** | Bootstrap par blocs joints avec un [régime](regimes.md#prescribed-regimes) | Amplitude des variations réduite de 30 % sur tout l'horizon |
| **Crise prolongée** | Bootstrap par blocs joints avec un régime | Variations ×2,5 et un niveau baissant de 20 % par an, pendant 14 mois |
| **Choc et reprise** | Bootstrap par blocs joints avec un régime | Une chute de 35 % sur les deux premiers mois, puis l'historique tel qu'il était |
| **Courbe normale (MBG)** — *Avancé* | [Mouvement brownien géométrique](normal-curve.md#the-process) | Rendements gaussiens avec une dérive, une volatilité et une corrélation constantes |

Les quatre premiers tirent des rendements réels de la [fenêtre propre](#why-beta) de la simulation et ne diffèrent que par le régime qu'ils déclarent par-dessus ; le dernier tire d'un modèle ajusté à cette fenêtre. Un régime ne peut pas être combiné avec la courbe normale, et la liste n'offre pas une telle paire.

À côté du mode, l'étape demande un **Horizon (jours)** — 365 par défaut, au plus 3 650 ; saisissez un nombre de jours, ou d'années, de mois et de jours (`2y3m5d` : 2 ans, 3 mois et 5 jours), où une année compte 365 jours et un mois 30, si bien que `2y3m5d` fait 825 jours ; le champ affiche le nombre de jours obtenu — et un nombre de **Trajectoires de simulation** — 8 192 par défaut, de 256 à 100 000, exécutées comme demandé sauf si la requête dépasse les [budgets de taille](limits.md#limits), auquel cas le compte tombe à la plus grande puissance de deux qui convient — et, pour la courbe normale uniquement, une **Stratégie d'échantillonnage**. Une **Graine aléatoire** fixe les tirages — le quasi-Monte Carlo n'en a pas besoin — afin que les mêmes entrées donnent toujours le même résultat. **Simuler** l'exécute. La réponse donne le **Rendement moyen terminal**, la **Probabilité de perte** — la part de trajectoires qui se terminent sous leur point de départ — et l'intervalle du 5e au 95e percentile le dernier jour, au-dessus d'un cône qui trace les 5e, 50e et 95e percentiles jour après jour.

L'onglet **Risque & Scénarios** de la page de détail d'un actif affiche le même panneau que le tableau de bord, pour cet actif unique : son étape **Et si… ?** propose les mêmes cinq modes, avec *Historique remélangé* par défaut. La **Stratégie d'échantillonnage** y apparaît, comme sur le tableau de bord, uniquement pour la courbe normale.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="whatif-simulation" alt="La boîte Et si… ? Simulation du tableau de bord : l'avertissement sur le modèle, les cinq modes avec Historique remélangé recommandé, horizon, trajectoires et graine, et après Simuler les chiffres terminaux, le cône et Ce que cette simulation a supposé" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🧪 Quelle quantité d'historique la simulation lit {: #why-beta }

La simulation ne lit pas la période choisie sur la page. Comme le [rejeu historique](../historical-replay/index.md), elle prépare sa propre fenêtre : par défaut tout l'historique que partagent les positions, depuis le lendemain du plus tardif des premiers prix parmi elles — le premier jour où chaque position a un prix derrière elle — jusqu'à aujourd'hui. Changer la période de la page laisse cette fenêtre inchangée. L'étape dispose de son propre choix, **Jours tirés de** : *Tout l'historique commun* (par défaut) ou *Une période au choix*, avec un sélecteur de date. Une période choisie restreint la fenêtre à cette période à l'intérieur de l'historique commun ; un début antérieur à l'historique commun est ramené à celui-ci, avec un avertissement, et une période qui se termine avant le début de l'historique commun ou commence après sa fin est refusée. Les positions qui prennent part sont toujours décidées sur tout l'historique disponible, et le cône commence toujours là où l'historique disponible se termine, non là où la période choisie se termine. Son début n'est pas non plus avancé plus tôt que ne le permet le budget de prix d'une préparation, 1 000 000 de jours de prix sur toutes les positions : environ 27 ans de jours calendaires à 100 positions, davantage avec moins de positions.

La part de cette fenêtre utilisée par chaque mode dépend de ce qu'il transporte vers le calcul :

- **Les modes à historique remélangé** — le bootstrap et ses régimes — transportent l'historique lui-même et conservent ses observations **les plus récentes** qui conviennent : au plus 5 000, et au plus 250 000 divisé par le nombre de positions. La première borne gouverne jusqu'à 50 positions ; la seconde au-delà, jusqu'à 2 500 observations, environ dix ans de jours de bourse, à 100 positions. Un historique plus long n'est jamais refusé : ses observations les plus anciennes sont écartées.
- **La courbe normale** ne transporte que ses estimations — dérive, volatilité, corrélation — et les ajuste sur toute la fenêtre.

Sur l'étape **Et si… ?**, le résultat énonce l'historique sur lequel il repose : *Estimé sur … d'historique, de … à … (… observations), quelle que soit la période choisie ci-dessus.* Lorsque des observations plus anciennes ont été écartées, il ajoute : *Un historique commun plus long existe : ce sont ses … observations les plus récentes, autant que le calcul peut en porter.* Lorsqu'une période a été choisie, le résultat ajoute *(période choisie)*. Le cône commence là où cet historique se termine. En haut de l'étape de simulation, un avertissement demeure définitivement, car un modèle reste un modèle : *C'est le seul échelon qui soit un modèle plutôt qu'une mesure. Lisez-le comme une plage de possibilités, non comme une prévision.*

Ce qui reste à l'œuvre est le rapport entre l'horizon $H$, compté en pas, et les $n$ observations que lit la simulation. Une trajectoire rééchantillonnée de $H$ pas réutilise chaque observation $H/n$ fois en moyenne : à partir d'un quart d'historique, un horizon d'un an est ce quart, remélangé et répété environ quatre fois, et quoi que le quart ait fait — un rallye, une accalmie, une glissade — devient l'année. La courbe normale n'y échappe pas, car sa dérive et sa volatilité sont celles de la fenêtre, reportées inchangées quelle que soit la longueur de l'horizon. L'historique partagé est court quand une position l'est : une position cotée récemment le raccourcirait pour toutes (voir [Qualité des données](../data-quality/alignment.md#alignment-what-missing-data-actually-costs)). Ainsi une position dont l'historique propre — depuis son premier prix, ou depuis son premier taux de change vers la devise de la page lorsque celui-ci est plus tardif — est plus court que l'horizon reste hors de la simulation : son poids est compté comme de la liquidité ne rapportant rien, et le résultat la nomme, avec son historique et l'horizon ; un horizon plus court la ramène. Lorsque aucune position n'atteint l'horizon, toutes prennent part, et l'historique partagé ne croît qu'avec le temps. Lorsque cet historique, compté en jours calendaires jusqu'à aujourd'hui, est plus court que l'horizon, une ligne ambre le signale — *La simulation projette … jours à partir de … jours d'historique : la bande n'est pas plus large que cet historique.* — sans refuser la simulation et sans marquer le résultat comme partiel. L'[incertitude de la dérive](drift.md#the-drift-is-an-estimate), affichée à côté de chaque résultat, est ce rapport à l'œuvre.

---

## 💡 Interprétation {: #interpretation }

Lisez la sortie comme ce que le mode implique, jamais comme ce à quoi l'on s'attend :

- **Rien en elle ne constitue une preuve.** Une trajectoire rééchantillonnée réarrange ce que la fenêtre contenait ; une trajectoire de modèle est une conséquence de la dérive, de la volatilité et des corrélations injectées. Ni l'une ni l'autre ne transporte d'information que la fenêtre ne détenait pas déjà, et un régime n'ajoute que l'hypothèse qu'il déclare.
- **Plus de trajectoires réduisent l'erreur d'échantillonnage, non l'erreur de modèle.** Augmenter le nombre de trajectoires fait converger le résultat — vers la réponse que donne *ce mode*. Aucun nombre de trajectoires n'ajoute un krach que la fenêtre ne contenait, n'épaissit une queue gaussienne ni ne fait bouger une corrélation fixe.
- **Le centre de la distribution est une extrapolation.** C'est la croissance moyenne de la fenêtre reportée inchangée — décalée, sous une crise ou un choc, du montant que déclare le régime. Une fenêtre qui a monté produit des futurs qui montent, aussi longtemps que dure l'horizon, et la précision avec laquelle cette moyenne est connue est l'[incertitude de la dérive](drift.md#the-drift-is-an-estimate).
- **La dispersion est aussi large que la fenêtre l'était, et pas plus** — hormis le facteur que déclare un régime. Une période d'estimation calme fournit des variations calmes et un co-mouvement confortable, et la simulation produit alors un futur calme en toute bonne foi.

Les chiffres qui lisent ce qui s'est réellement produit — [Valeur à risque](../value-at-risk/index.md), [Pire réalisation](../worst-realization.md), [Perte maximale](../max-drawdown.md) — sont au moins bornés par un historique advenu. Une simulation n'est bornée que par ses propres hypothèses. La courbe normale peut montrer une perte pire que tout ce qui est consigné, dont la forme est celle du modèle plutôt que celle du marché ; une longue trajectoire rééchantillonnée peut enchaîner de mauvais blocs en une chute que le marché n'a jamais livrée d'un seul tenant.

---

## ⚠️ Limitations {: #limitations }

!!! warning "La fenêtre est l'unique source"

    Chaque mode lit une seule fenêtre — la [sienne](#why-beta), tout l'historique que partagent les positions ou la période choisie à l'intérieur de celui-ci, non la période de la page : le bootstrap réutilise ses lignes les plus récentes qui conviennent, la courbe normale ajuste ses moyennes, et tous deux pèsent chaque observation à égalité, sans poids supplémentaire sur les plus récentes. Une fenêtre sans krach n'en détient aucun à tirer, et une fenêtre qui a monté est projetée vers le haut, quelle que soit la longueur de l'horizon. La fenêtre sur laquelle chaque résultat a été calculé est publiée avec lui, ses dates et son nombre d'observations énoncés à côté du cône sur l'étape **Et si… ?** — voir [Qualité des données](../data-quality/index.md).

!!! warning "La courbe normale sous-estime les queues"

    Les rendements réels des marchés produisent des mouvements extrêmes plus souvent, et plus grands, qu'une distribution normale ne l'autorise. Le mode *Courbe normale (MBG)*, bâti sur des incréments gaussiens, rapporte donc les issues rares comme plus rares et plus douces qu'elles ne l'ont été historiquement, et il le fait avec le plus d'assurance à l'extrémité lointaine de la distribution — la partie qu'une simulation de risque existe pour décrire. [Valeur à risque](../value-at-risk/index.md) couvre la même défaillance dans sa forme paramétrique. Le bootstrap conserve les queues propres à la fenêtre : ni plus minces, ni plus épaisses.

!!! warning "La volatilité ne se regroupe que sur un bloc"

    Dans la courbe normale, la volatilité est un nombre unique pour tout l'horizon, si bien qu'un mauvais jour ne rend pas le jour suivant plus probable d'être mauvais. Le bootstrap conserve le regroupement de la fenêtre à l'intérieur de chaque bloc, long de quelques jours, et le perd aux jonctions : une période turbulente rééchantillonnée dure à peu près aussi longtemps qu'un bloc, non aussi longtemps que celle dont elle provient, à moins qu'une *Crise prolongée* n'en déclare une. Les marchés réels se comportent autrement : les périodes turbulentes arrivent par séries, et les crises persistent. Une pire séquence simulée n'est pas le même objet qu'une crise historique et ne devrait pas être comparée à l'une d'elles.

!!! warning "Les corrélations ne se rompent jamais"

    La courbe normale applique une seule matrice de corrélation à chaque futur ; le bootstrap transporte le co-mouvement propre à la fenêtre, et les régimes le laissent inchangé par construction. Ni l'un ni l'autre ne peut produire, à moins que la fenêtre ne le contienne, l'événement qui endommage le plus un portefeuille diversifié : des corrélations tendant vers 1 exactement au moment où les marchés chutent, laissant des positions qui se compensaient auparavant chuter ensemble. [Corrélation](../correlation.md) couvre la version mesurée, et combien elle dépend de la fenêtre dont elle est tirée.

!!! warning "La liquidité reste immobile, et rien d'autre ne survient"

    La portion de liquidité du portefeuille ne croît ni ne varie sur l'horizon, quoi qu'elle puisse rapporter en réalité, et la composition est détenue sans rééquilibrage. Les coûts, les flux de trésorerie et l'inflation sont aussi laissés de côté : le résultat les liste sous *Exclus du cône*. Plus l'horizon est long, plus ces simplifications comptent.

---

## 🔗 Voir aussi {: #related }

- 📊 **[Volatilité](../volatility.md)** — la mesure de dispersion que la courbe normale prend comme l'un de ses deux paramètres
- 🔗 **[Corrélation](../correlation.md)** — la structure de co-mouvement que la simulation maintient fixe à travers chaque trajectoire
- 📅 **[Annualisation observée](../observed-annualization.md)** — la fréquence mesurée qui convertit les jours calendaires en pas, et les statistiques de la fenêtre en statistiques annuelles
- 📉 **[Valeur à risque](../value-at-risk/index.md)** — la même question de queue, répondue à partir de rendements observés plutôt que générés
- ⏮️ **[Rejeu historique](../historical-replay/index.md)** — un épisode réel appliqué au portefeuille actuel, où rien n'est généré
- 🧪 **[Qualité des données](../data-quality/index.md)** — la fenêtre et le nombre d'observations à partir desquels les paramètres ont été estimés

# 🧪 Qualité des données

Un chiffre de risque n’est digne de confiance qu’à la mesure des observations qui le sous-tendent ; la quantité et la fraîcheur des données sous-jacentes font donc partie de la lecture du résultat. LibreFolio ne cache pas cette couche : chaque résultat de risque est accompagné d’un rapport sur les données sources, d’un statut qui en découle et — lorsqu’il manquait quelque chose — de la liste de ce qui manquait.

---

## 🚦 Statut des données sources {: #source-data-status }

Les données sources sont classées sur trois niveaux :

| Statut | Ce que cela signifie |
|---|---|
| `ok` | Rien ne manque, et rien n’est reporté au-delà du [seuil d’obsolescence](freshness.md#staleness-threshold). La série est bien ce qu’elle prétend être. |
| `carried_forward` | Rien ne manque à proprement parler, mais certains prix ou taux de change ont été reportés depuis une date antérieure au-delà du seuil d’obsolescence — cotations obsolètes, points de prix reportés, points FX reportés. |
| `partial` | Quelque chose manque à proprement parler : prix, paires FX, dates dans la fenêtre analysée pour lesquelles certaines positions n’ont pas pu être valorisées, paires de devises non résolues, ou actifs qui n’ont pas pu participer du tout. |

Deux propriétés de cette échelle importent davantage que les libellés.

**Il est déduit, non déclaré.** Le statut est une propriété calculée à partir du contenu même du rapport : un producteur ne peut pas revendiquer `ok` tout en signalant des prix manquants, car le statut est recalculé à partir de ce que contient le rapport. Tout ce qui manque à proprement parler donne `partial` ; si rien ne manque mais que quelque chose a été reporté au-delà du seuil d’obsolescence, `carried_forward` ; sinon `ok`. `partial` prime sur `carried_forward`.

**Il est catégoriel, non numérique.** Le statut répond à *quel type d’imperfection est présent*, jamais à *quelle quantité est tolérable*. Il n’existe aucun niveau de complétude en dessous duquel le système déclare un chiffre non fiable — ce jugement est laissé au lecteur, délibérément et explicitement.

---

## 📋 Ce que le rapport enregistre {: #what-the-report-records }

Le rapport est un inventaire, pas un score :

| Signal | Ce qu’il capte |
|---|---|
| Actifs à prix manquant | Positions pour lesquelles aucun prix exploitable n’a pu être obtenu |
| Paires FX manquantes / non résolues | Conversions de devises qui n’ont pas pu être résolues |
| Prix obsolètes | Positions dont le dernier prix est plus ancien que le [seuil d’obsolescence](freshness.md#staleness-threshold) |
| Points de prix reportés | Combien de points de prix ont été reportés au-delà du seuil d’obsolescence, et pour quels actifs |
| Points FX reportés | Combien de points de conversion ont été reportés au-delà du seuil d’obsolescence, et pour quelles paires |
| Dates incomplètes | Dates auxquelles la valorisation, la NAV, la valeur comptable ou l’allocation n’a pas pu être achevée pour chaque position |
| Actifs inutilisables | Actifs exclus avant toute tentative de calcul de métrique, chacun avec un motif |
| Avertissements | Notes libres ajoutées par l’étape de production |

Chaque entrée nomme l’objet concerné — l’actif, la paire de devises, la date. Le lecteur peut demander *quel* actif, *quelle* paire de devises ou *quelle* date a dégradé le chiffre, et pas seulement *si* quelque chose l’a dégradé.

---

## ⚠️ Limites {: #limitations }

!!! warning "Un statut décrit les entrées, pas le modèle"

    `ok` dit que la série était complète, non que la métrique est appropriée, que la fenêtre est suffisamment longue ou que le passé ressemble à l’avenir. Toutes les réserves des pages de métriques s’appliquent toujours à un chiffre construit sur des données impeccables.

!!! warning "Les données reportées flattent un chiffre de risque"

    Un prix reporté depuis une date antérieure produit un rendement de période exactement nul dans la devise propre à l’instrument ; après conversion dans la devise cible, seul le taux de change le fait bouger. Tout prix reporté fait cela, si récent soit-il, et ces rendements entrent dans l’échantillon comme n’importe quelle autre observation. En deçà du [seuil d’obsolescence](freshness.md#staleness-threshold), cela est ordinaire : pendant un week-end, un jour férié ou un jour où seul un autre marché s’est négocié, l’instrument n’a pas eu de nouvelle cotation, et sa cotation suivante rattrape le retard. Un prix reporté plus longtemps tient lieu de jours où l’instrument a très bien pu bouger ; une série riche en de tels points rapporte donc **moins** de mouvement que l’instrument n’en a réellement connu. Ce sont les points que compte le statut `carried_forward`, et le statut est l’avertissement qu’un chiffre d’apparence calme peut l’être pour la mauvaise raison.

!!! warning "Une position valorisée à partir de ses transactions reste immobile"

    Sur le TWRR d’un portefeuille, une position qu’aucun marché ne cote est valorisée au [prix de son dernier achat ou de sa dernière vente](../../performance-metrics/portfolio-engine/price-resolution.md) — ou, si elle n’a été reçue que par transfert, au coût de ce transfert —, de sorte que, dans sa propre devise, elle reste immobile d’une transaction à l’autre ; si elle n’a ni l’un ni l’autre, elle est valorisée à son coût, qui reste immobile dans la devise cible aussi. Pour un prêt détenu à sa valeur nominale — un investissement de crowdfunding typique —, c’est la vérité. Pour une position dont la valeur bouge réellement, cela aplatit chaque chiffre lu sur le TWRR, tout comme le fait un prix reporté. Aucun statut ne le signale : le rapport du portefeuille ne compte pas au débit de son statut une valorisation à partir de transactions ou au coût, et pour une position sans source de prix, il traite cette valorisation comme l’état voulu et permanent.

!!! warning "Aucun seuil de qualité n’écarte un chiffre"

    Hormis les nombres minimaux d’observations décrits ci-dessus, en dessous desquels une analyse n’est pas calculée du tout ou chaque cellule de corrélation revient `insufficient`, rien dans le système ne déclare une couverture ou une part de données reportées au-delà de laquelle un chiffre doit être écarté. Cette absence est délibérée — le chiffre honnête est celui qui vient avec sa propre provenance —, mais elle signifie que le jugement final vous appartient et ne peut être délégué à l’étiquette de statut.

---

## 🔗 Voir aussi {: #related }

- 📅 **[Annualisation observée](../observed-annualization.md)** — le facteur d’annualisation compté à partir des mêmes observations, et pourquoi une série clairsemée n’est pas nécessairement défectueuse
- 🔗 **[Corrélation](../correlation.md)** — rapporte le nombre d’observations derrière chaque cellule
- 📊 **[Volatilité](../volatility.md)** — le chiffre le plus directement aplati par les prix reportés

# 🧪 Qualité des données

Un chiffre de risque n'est digne de confiance que dans la mesure où les observations qui le sous-tendent le sont. Ainsi, chaque résultat de risque s'accompagne d'un rapport sur les données sources, d'un statut qui en découle et — lorsqu'il manquait quelque chose — de la liste de ce qui manquait.

| Page | La question à laquelle elle répond |
|---|---|
| ⏳ **[Prix à jour et prix reportés](freshness.md)** | À partir de quand un prix reporté d'une date antérieure pèse-t-il sur un chiffre ? |
| 🧮 **[Calendrier partagé et couverture](alignment.md)** | Que coûte aux autres une position qui démarre tard, et que mesurent les ratios de couverture ? |
| 🚫 **[Exclusions](exclusions.md)** | Quand un actif sort-il d'une analyse, quels résultats s'en aperçoivent, et quel poids laisse-t-il derrière lui ? |
| 💡 **[Statut du résultat](result-status.md)** | Que disent `ok`, `partial`, `unavailable` et `failed` d'un résultat ? |

---

## 🚦 Statut des données sources {: #source-data-status }

Les données sources sont classées selon trois niveaux :

| Statut | Signification |
|---|---|
| `ok` | Rien ne manque, et rien n'est reporté au-delà du [seuil d'obsolescence](freshness.md#staleness-threshold). La série est bien ce qu'elle prétend être. |
| `carried_forward` | Rien ne manque à proprement parler, mais certains prix ou taux de change ont été reportés depuis une date antérieure au-delà du seuil d'obsolescence — cotations obsolètes, points de prix reportés, points FX reportés. |
| `partial` | Quelque chose manque à proprement parler : des prix, des paires FX, des dates de la fenêtre analysée auxquelles il n'a pas été possible de valoriser toutes les positions, des paires FX non résolues, ou des actifs qui n'ont pas pu participer du tout. |

**Il est déduit, non déclaré.** Le statut est recalculé à partir de ce que contient le rapport, de sorte qu'un producteur ne peut pas prétendre à `ok` tout en signalant des prix manquants. `partial` prime sur `carried_forward` :

```mermaid
flowchart LR
    A{"Anything missing<br/>outright?"} -->|yes| P["partial"]
    A -->|no| B{"Anything held over<br/>past 7 days?"}
    B -->|yes| C["carried_forward"]
    B -->|no| O["ok"]
```

**Il est catégoriel, non numérique.** Le statut dit de quel type d'imperfection il s'agit, jamais quelle quantité est tolérable. Aucun niveau de complétude ne conduit le système à déclarer un chiffre non fiable : ce jugement est laissé au lecteur, à dessein.

---

## 📋 Ce que le rapport consigne {: #what-the-report-records }

Le rapport est un inventaire, pas une note :

| Signal | Ce qu'il saisit |
|---|---|
| Actifs dont le prix manque | Positions pour lesquelles aucun prix exploitable n'a pu être obtenu |
| Paires FX manquantes / non résolues | Conversions de devise qui n'ont pas pu être résolues |
| Prix obsolètes | Positions dont le dernier prix est plus ancien que le [seuil d'obsolescence](freshness.md#staleness-threshold) |
| Points de prix reportés | Combien de points de prix ont été reportés au-delà du seuil d'obsolescence, et pour quels actifs |
| Points FX reportés | Combien de points de conversion FX ont été reportés au-delà du seuil d'obsolescence, et pour quelles paires |
| Dates incomplètes | Dates auxquelles il n'a pas été possible de finaliser la valorisation, la NAV, la valeur comptable ou l'allocation pour toutes les positions |
| Actifs inutilisables | Actifs exclus avant toute tentative de calcul d'une métrique, chacun avec un motif |
| Avertissements | Notes libres ajoutées par l'étape de production |

Chaque entrée nomme l'objet qu'elle concerne — l'actif, la paire FX, la date. Le lecteur peut donc se demander *lequel* a dégradé le chiffre, et pas seulement *si* quelque chose l'a fait.

---

## ⚠️ Limites {: #limitations }

!!! warning "Un statut décrit les entrées, pas le modèle"

    `ok` indique que la série était complète. Il n'indique pas que la métrique est appropriée, que la fenêtre est suffisamment longue, ni que le passé ressemble à l'avenir : toutes les mises en garde des pages de métriques restent applicables.

!!! warning "Les données reportées flattent un chiffre de risque"

    Un prix reporté produit un rendement sur la période exactement nul dans la devise de l'instrument ; après conversion dans la devise cible, seul le taux de change le fait varier. Tout prix reporté fait cela, aussi récent soit-il, et ces rendements entrent dans l'échantillon comme les autres.

    Dans les limites du [seuil d'obsolescence](freshness.md#staleness-threshold), cela est normal : l'instrument n'a pas reçu de nouvelle cotation, et sa cotation suivante rattrape le retard.

    Un prix reporté plus longtemps tient lieu de jours où l'instrument a très bien pu bouger ; une série riche en de tels points rapporte donc **moins** de mouvement que l'instrument n'en a connu. Le statut `carried_forward` est l'avertissement qu'un chiffre d'apparence calme peut l'être pour une mauvaise raison.

!!! warning "Une position valorisée d'après ses transactions ne bouge pas"

    Dans le TWRR d'un portefeuille, une position qu'aucun marché ne valorise est évaluée au [prix de son dernier achat ou de sa dernière vente](../../performance-metrics/portfolio-engine/price-resolution.md) — ou, si elle n'a été reçue que par transfert, au coût de ce transfert.

    Dans sa propre devise, elle reste immobile d'une transaction à l'autre ; si elle n'a ni l'un ni l'autre, elle est valorisée à son coût, qui reste lui aussi immobile dans la devise cible.

    Pour un prêt conservé à sa valeur nominale — un investissement de financement participatif typique — c'est la vérité. Pour une position dont la valeur bouge réellement, cela aplatit chaque chiffre lu sur le TWRR, comme le fait un prix reporté.

    Aucun statut ne le signale : le rapport du portefeuille ne considère pas une valorisation issue des transactions ou établie au coût comme un défaut de son statut, et, pour une position sans source de prix, il traite cette valorisation comme l'état voulu et permanent.

!!! warning "Aucun seuil de qualité n'écarte un chiffre"

    Hormis les [nombres minimaux d'observations](result-status.md#the-minimum-number-of-observations), rien dans le système ne fixe de couverture ni de part de données reportées au-delà desquelles un chiffre devrait être écarté. Cette absence est délibérée — le chiffre honnête est celui qui vient avec sa propre provenance — mais le jugement final vous appartient.

---

## 🔗 Voir aussi {: #related }

- 📅 **[Annualisation observée](../observed-annualization.md)** — le facteur d'annualisation compté sur les mêmes observations, et pourquoi une série clairsemée n'est pas forcément une série cassée
- 🔗 **[Corrélation](../correlation.md)** — indique le nombre d'observations derrière chaque cellule individuelle
- 📊 **[Volatilité](../volatility.md)** — le chiffre le plus directement aplati par les prix reportés

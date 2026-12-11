# 📉 Valeur à risque

La valeur à risque répond à une question volontairement étroite : sur un horizon donné et à un niveau de confiance choisi, quelle est la perte qui ne devrait pas être dépassée ?

L’étroitesse de la question est tout l’intérêt, et c’est aussi le piège. La VaR marque **où commence la queue** — c’est un seuil, pas un maximum, et elle reste muette sur tout ce qui la dépasse.

---

## 🔢 Formule {: #formula }

Au niveau de confiance $c$, la valeur à risque est le quantile de la distribution des pertes :

$$
VaR_c = \inf\left\{\, \ell : P(L \le \ell) \ge c \,\right\}
$$

En pratique, il s’agit d’un exercice de tri : les pertes observées sur la fenêtre analysée sont classées, et le chiffre est lu à la position qu’indique le niveau de confiance — quelle position, et sur combien de valeurs, se trouve dans [Quelle observation est la VaR](order-statistic.md).

Le résultat est un **énoncé de fréquence**. À 95 %, il dit que dans 19 périodes sur 20, la perte n’est pas pire que le chiffre rapporté — et que dans la période restante, elle est pire, d’un montant que cette mesure ne précise pas.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-hurt" alt="Le bloc Quel mal cela peut-il faire ? de l’onglet Risque du tableau de bord : les cartes Un mauvais jour et Trente mauvais jours, La pire chute et Sous le sommet, aujourd’hui, le graphique sous l’eau du temps passé sous le sommet, et l’histogramme des rendements quotidiens avec une ligne en pointillés au seuil de la VaR" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

L’histogramme en bas est l’échantillon trié vu de côté : la ligne en pointillés est la valeur à risque, et les 5 % de jours à sa gauche sont la queue sur laquelle elle ne dit rien de plus. Les deux premières cartes au-dessus lisent à la place la profondeur de cette queue — la [valeur à risque conditionnelle](../conditional-value-at-risk.md).

---

## 📜 Mesurée, non modélisée {: #measured-not-modelled }

La valeur à risque de LibreFolio est **historique** : c’est le quantile empirique des pertes que le portefeuille a réellement subies. Aucune distribution n’y est supposée — un choix délibéré contre l’alternative la plus courante, dans laquelle les rendements sont supposés suivre une distribution normale et le quantile est lu sur cette courbe.

!!! warning "L’hypothèse gaussienne échoue précisément quand le chiffre compte"

    Les rendements réels des marchés ont des **queues plus épaisses** qu’une distribution normale : les mouvements extrêmes se produisent plus souvent, et sont plus amples, que la courbe en cloche ne le permet. Une VaR gaussienne paramétrique promet donc que les pires journées sont plus rares qu’elles ne le sont — et elle fait cette promesse avec le plus d’assurance aux niveaux de confiance élevés, qui sont précisément ceux utilisés pour penser les crises.

    C’est une mesure de risque d’autant plus rassurante qu’elle est fausse. L’approche empirique ne peut pas commettre cette erreur, car elle ne revendique aucune forme : elle compte ce qui s’est produit.

L’avantage se mérite, il n’est pas gratuit, et le prix figure sur la même page que le bénéfice :

!!! warning "Elle ne peut pas vous montrer une perte que vous n’avez jamais vécue"

    Un quantile empirique est borné par l’échantillon dont il est issu. Un historique court, ou calme, produit une valeur à risque calme — non parce que le portefeuille est sûr, mais parce que rien de pire n’a encore été observé. Une fenêtre qui ne contient aucune crise ne contient aucune perte de taille de crise.

---

## 💡 Interprétation {: #interpretation }

Lisez le chiffre comme *une fréquence*, jamais comme *un montant au pire* :

- **C’est un seuil, pas une borne.** Les pertes au-delà ne sont pas exclues — par construction, elles sont censées se produire au taux indiqué.
- **Elle ne dit rien de la profondeur au-delà.** Deux portefeuilles peuvent afficher la même VaR alors que l’un la dépasse modestement et l’autre catastrophiquement. C’est à cela que sert la [VaR conditionnelle](../conditional-value-at-risk.md), et c’est la raison pour laquelle cette section commence par ce chiffre plutôt que par celui-ci.
- **C’est un taux, pas un calendrier.** « Une période sur vingt » ne signifie pas une mauvaise période tous les vingt. Les mauvaises périodes arrivent par grappes, et un quantile n’a aucune mémoire de l’ordre.

Cette dernière propriété sépare cette mesure de la moitié de cette section : **mélangez l’ordre des rendements observés et la valeur à risque ne bouge pas du tout.** Elle lit la distribution, pas la séquence.

Les chiffres qui lisent la séquence — [Perte maximale](../max-drawdown.md) et [Repli actuel](../current-drawdown.md) — peuvent changer complètement sous le même mélange. Aucune des deux vues n’est complète seule, c’est pourquoi les deux sont publiées.

L’observation unique la moins favorable est rapportée comme un chiffre à part, la [Pire réalisation](../worst-realization.md) : là où la valeur à risque dit *une période sur vingt est pire que ceci*, celle-ci dit *et le pire a été ceci, à cette date*.

---

## ⚠️ Limites {: #limitations }

!!! warning "Muette au-delà du seuil"

    La mesure s’arrête à la frontière de la queue. Que les pertes au-delà soient légèrement pires ou plusieurs fois pires est une information qu’elle ne porte pas, et aucun niveau de confiance ne la récupère. Utilisez la [VaR conditionnelle](../conditional-value-at-risk.md) pour la profondeur.

!!! warning "Le niveau de confiance change la question, pas la précision"

    Passer de 95 % à 99 % ne produit pas une réponse plus précise ; cela pose une question sur un événement plus rare, estimé à partir de moins d’observations : une tranche plus mince du même historique.

!!! warning "Un horizon long compte des fenêtres chevauchantes, pas indépendantes"

    Au-delà d’un jour, la queue est lue sur des fenêtres **chevauchantes** : `horizon_compounded_returns` compose chaque suite de $n$ rendements consécutifs, en commençant une observation après la suite précédente, de sorte que deux fenêtres voisines partagent $n - 1$ de leurs $n$ rendements. Le nombre $T = N - n + 1$ surestime donc la quantité de preuves indépendantes sur lesquelles repose le chiffre.

    La valeur à risque à 30 jours — la carte Trente mauvais jours, `historical_var` et `asset_set_var` à un horizon de 30 jours — rend l’écart concret. Un an de jours de bourse donne $N \approx 252$ et $n = 21$, donc $T = 232$ fenêtres ; mais elles ne contiennent qu’environ $252 / 21 = 12$ mois **non chevauchants**.

    La queue de 5 % de $T = 232$ représente une douzaine de fenêtres qui partagent 20 de leurs 21 jours : surtout une ou deux mauvaises séquences vues depuis des jours de départ adjacents. Le seuil de 20 fenêtres composées est atteint à partir de $N = 40$ rendements, moins de deux mois indépendants.

    Le chiffre à 1 jour ne présente pas ce chevauchement : chacune de ses $T = N$ observations est un jour distinct.

    À fenêtre et niveau de confiance identiques, la valeur à risque à 30 jours est une **estimation bien plus bruitée** — une fenêtre différente, ou un seul mois de crise supplémentaire, la déplace bien davantage — et elle doit être lue comme un ordre de grandeur plutôt que jusqu’à son dernier chiffre.

!!! warning "Elle hérite de sa fenêtre"

    Le chiffre est calculé à partir des rendements de la période analysée, sur le calendrier d’observation que ces séries partagent. La fenêtre, le nombre d’observations et la base utilisée sont publiés avec le résultat — voir [Qualité des données](../data-quality/index.md).

---

## 🔗 Voir aussi {: #related }

- 🌊 **[VaR conditionnelle](../conditional-value-at-risk.md)** — jusqu’où va la queue une fois le seuil franchi
- 📉 **[Perte maximale](../max-drawdown.md)** — la pire chute le long du parcours, que le quantile ne peut pas voir
- 📊 **[Volatilité](../volatility.md)** — la dispersion dans son ensemble, plutôt qu’un point de la distribution
- ⏮️ **[Rejeu historique](../historical-replay/index.md)** — un épisode précis plutôt qu’une statistique de synthèse
- 🔻 **[Pire réalisation](../worst-realization.md)** — l’observation unique la plus profonde, comme un fait daté plutôt qu’un taux
- 🎯 **[Quelle observation est la VaR](order-statistic.md)** — la position lue dans la queue et le nombre de fenêtres composées qui la soutiennent
- 🧪 **[Qualité des données](../data-quality/index.md)** — la fenêtre et les observations à partir desquelles le quantile a été lu

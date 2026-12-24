# 🧠 4. Stratégie et calcul

Les dernières étapes indiquent combien le plan peut dépenser pour se rapprocher des cibles, comment vérifier le brouillon et comment lancer le calcul.

## 🧠 Stratégie

La stratégie est **Proportionnelle** : elle achète de façon à ce que l’argent que vous investissez se répartisse entre les Actifs le plus près possible de vos cibles. Elle achète uniquement ; elle ne vend jamais.

Choisissez la **Fidélité à la cible** : combien le plan peut dépenser pour se rapprocher des cibles.

| Niveau | Ce que fait le plan |
|---|---|
| **Attentif aux coûts** | Ne bouge que pour les écarts importants |
| **Équilibré** (par défaut) | Un juste milieu |
| **Fidèle à la cible** | Bouge aussi pour les petits écarts |
| **La cible avant tout** | Paie n’importe quel coût pour se rapprocher |
| **Personnalisée** | Vous saisissez combien vous acceptez de dépenser pour la ligne de référence du tableau ci-dessous |

### 💰 Coût maximal acceptable

Le tableau convertit la fidélité en argent. Chaque ligne correspond à une somme d’argent au mauvais endroit ; chaque cellule est le maximum que le plan peut dépenser pour la remettre là où les cibles la veulent. Si la remettre coûte plus cher, le plan laisse l’écart.

- La ligne de **référence** est un chiffre rond, une puissance de dix de 10 à 10 000 (de 1 000 à 1 000 000 dans une devise sans centimes, comme le yen) : celle qui est la plus proche de 5 % de la base des cibles. Sur une base très petite ou très grande, elle reste à la première ou à la dernière de ces puissances.
- Les autres lignes sont un cinquième, la moitié et le double de la référence.
- Avec **Personnalisée**, le montant que vous saisissez est la cellule de la ligne de référence. **La cible avant tout** n’a pas de colonne : elle n’a pas de maximum.

!!! example "Une base de 47 000 €"

    Les lignes sont 200, 500, 1 000 et 2 000 €. Avec **Équilibré**, remettre 1 000 € sur la cible vaut au plus 42,55 € ; avec **Attentif aux coûts**, 10,64 € ; avec **Fidèle à la cible**, 170,21 €.

Ainsi, le tableau n’est pas un budget que le plan dépense : c’est le prix au-delà duquel le plan préfère l’écart au coût.

??? info "📐 Le score que le plan minimise"

    Parmi tous les plans qui respectent vos paramètres, le calcul choisit celui qui a le score le plus bas

    $$
    J = \lambda\,\frac{D}{R} + C
    $$

    - $R$ est la **Base des cibles** : les liquidités que vous avez choisies et qui peuvent atteindre un Courtier où elles peuvent être utilisées pour acheter, ou des
      [liquidités avec une cible](routing-targets.md#cash-as-a-target). Avec une cible sur
      [**Toutes les liquidités**](routing-targets.md#all-the-cash), c’est tout l’argent que vous avez choisi.
    - $D$ est la distance aux cibles. Sans cible sur des liquidités, $D = \sum_i (V_i - w_i\,R)^2 + N^2$, avec $V_i$ la valeur de l’Actif $i$ après le plan, $w_i$ sa cible et $N$ la partie de la base qui n’aboutit à aucun Actif.
    - Avec une cible sur des liquidités, ces liquidités comptent comme un Actif, et l’argent dépensé en frais compte comme s’il était encore en liquidités, là où il pèse le plus. Payer des frais ne rapproche donc jamais le plan.
    - Avec une cible $w$ sur **Toutes les liquidités**, les liquidités sans cible propre sont mesurées à partir de $w\,R$, et non de zéro.
    - Les valeurs sont au prix de cotation, sans frais ni marge. $D/R$ est la **Distance en argent** du résultat.
    - $C$ représente les **Frais et commissions** : frais, spreads de change, marges sur le prix et arrondis.
    - $\lambda$ vaut $1/4$ pour **Attentif aux coûts**, $1$ pour **Équilibré**, $4$ pour **Fidèle à la cible** ; pour **Personnalisée**, la valeur calculée à partir de votre montant.

    Déplacer $d$ de là où il y en a trop vers là où il en manque réduit $D$ d’environ $2\,d^2$, donc une cellule du tableau vaut $2\,\lambda\,d^2 / R$. **La cible avant tout** n’a pas de $\lambda$ : elle rend d’abord $D$ aussi petit que possible, puis, parmi ces plans, $C$.

??? info "Égalités : lorsque deux plans obtiennent le même score"

    Parmi les plans ayant le même score, le calcul privilégie, dans l’ordre : le plus petit nombre d’opérations (ordres, mouvements de liquidités et échanges), la plus petite somme des numéros de **Priorité** utilisés, puis un ordre fixe des Actifs et des Courtiers.

    Plusieurs plans peuvent atteindre exactement le même meilleur score : chacun est optimal, et le calcul prouve seulement que ce score ne peut pas être battu. Un plan issu d’une recherche arrêtée par une limite de temps ou de nœuds n’est pas prouvé, et les mêmes données peuvent produire un plan différent.

## ✅ Récapitulatif {: #review }
Une dernière vérification avant le calcul :

1. Lisez le résumé de chaque étape. Une étape à laquelle il manque quelque chose est signalée, avec un lien vers celle-ci.
2. Dépliez **Données de calcul** pour voir la copie complète qui sera envoyée : le calcul reçoit ceci, et uniquement ceci.
3. Cliquez sur **Calculer le plan**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-step-review" alt="L’étape Récapitulatif : le résumé de chaque étape, avec l’étape Cibles signalée ; le champ qu’il reste à compléter avant le calcul, avec un lien vers son étape ; Données de calcul repliées ; et Calculer le plan, désactivé jusqu’à ce que ce champ soit rempli">
</div>

??? info "Un scénario très grand est refusé"

    Un scénario qui dépasse la taille acceptée par l’outil n’est pas calculé, et les étapes qui affichent des chiffres
    le disent avant que vous cliquiez sur **Calculer le plan**. Retirez quelques actifs ou courtiers, ou désactivez les
    routes inutiles. Un actif avec beaucoup de pays et de secteurs est celui qui pèse le plus.

## ⏳ Pendant le calcul {: #while-it-calculates }
Le planificateur affiche **Calcul en cours** et verrouille la configuration. **Arrêter le calcul** y met fin ; la configuration reste telle quelle.

Le calcul lance trois recherches. Sur un serveur doté de moins de trois processeurs utilisables, elles se relaient, et le panneau indique où elles en sont. Pendant qu'elles cherchent, sa barre compte les secondes par rapport à leur limite de temps ; avant et après, elle ne fait qu'avancer.

Si vous modifiez le brouillon après un résultat, une bannière **Résultat non à jour** apparaît : les anciens chiffres restent lisibles, mais ne décrivent plus le brouillon.

- **Retour à Récapitulatif** revient à la dernière étape.
- **Abandonner le résultat précédent** supprime l’ancien résultat et vous y ramène aussi.

### 🔁 Continuer à chercher, ou garder le plan {: #keep-searching }

Quand la recherche s’arrête à sa limite de temps avec un plan qu’elle n’a pas pu prouver le meilleur, la page affiche ce plan et demande quoi faire. Quand elle le sait, elle indique aussi à quelle distance maximale il se trouve du meilleur plan possible.

- **Continuer à chercher** lance un tour de plus, là où le précédent s’était arrêté et avec de nouveau tout le temps.
- **C’est bon ainsi** garde le plan. Pendant un tour de plus, ce bouton prend la place d’**Arrêter le calcul** et garde le plan déjà trouvé.

Sans réponse dans les 2 minutes, la recherche est fermée et le plan reste. Un tour de plus ne peut qu’améliorer le plan : vous ne perdez jamais celui que vous voyez.

<!-- [Screenshot Placeholder: pac-search-paused — le bandeau au-dessus d’un plan non prouvé optimal, avec Continuer à chercher et C’est bon ainsi] -->

!!! example "Un tour de plus"

    Le premier tour s’arrête avec un plan à 4,20 € au plus du meilleur possible. Vous cliquez sur **Continuer à chercher**, et le deuxième tour ramène cette distance à 0,90 €. Vous cliquez sur **C’est bon ainsi** : une autre attente pourrait améliorer le plan de 0,90 € au plus.

La page ne le demande que pour un plan qu’une recherche plus longue peut améliorer : jamais pour un **Optimum prouvé**, ni quand il n’y a pas de plan.

??? info "Pourquoi une recherche se ferme plus tôt"

    Le plan reste, et une ligne indique pourquoi la recherche a été fermée :

    - un autre calcul avait besoin de sa place sur le serveur ;
    - vous avez demandé un nouveau plan dans un autre onglet ;
    - le serveur n’avait pas assez de mémoire pour un autre tour ;
    - le serveur est en train de s’arrêter ;
    - la connexion avec le serveur a été interrompue ;
    - la recherche suivante s’est arrêtée sur une erreur ;
    - vous êtes revenu à la configuration, ou vous l’avez modifiée.

---

<nav class="lf-step-nav" markdown>
[← 3. Change (uniquement lorsque nécessaire)](fx.md){ .lf-step-nav__prev }
[5. Lire le résultat →](result.md){ .lf-step-nav__next }
</nav>

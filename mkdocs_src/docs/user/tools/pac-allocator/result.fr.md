# 📊 5. Lire le résultat {: #reading-the-result }

Un plan calculé s'ouvre sur un en-tête : la date du scénario, la devise de valorisation, la révision du brouillon et la
version du backend. Au-dessous, deux cadres résument le plan, suivis d'une rangée de badges. Survolez un badge, touchez-le ou placez le focus dessus pour lire sa signification.

- **Qualité du plan** dit si le plan est [prouvé le meilleur, ou à quelle distance du meilleur il peut être](#proven-or-not).
- **Score** est le $J$ du plan ([Stratégie](strategy.md)) : plus il est bas, mieux c'est. Son titre et son badge
  l'expliquent, avec le $\lambda$, la **Distance en argent** et les **Frais et commissions**. Avec **La cible avant
  tout**, le cadre affiche la distance et les coûts séparément.
- Un badge compte les notes laissées par le calcul ; elles sont listées sous **Notes sur le calcul**.
- **Modifier la configuration** vous ramène à **Récapitulatif** ; **Calculer un nouveau plan** relance le calcul.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-result" alt="Un plan calculé : l'en-tête avec les cadres Qualité du plan et Score, ses badges de résultat et les notes, Modifier la configuration et Calculer un nouveau plan ; les Chiffres clés, avec les parties de la plupart d'entre eux et, sous Resté en liquidités, les liquidités au début et à la fin devise par devise, à côté de l'encadré Calcul ; et le tableau Allocation par ligne, avec la part cible de chaque Actif à côté de sa part finale, sa valeur idéale et sa valeur finale, puis les lignes Liquidités libres et Coûts de la base, chacune expliquée sous le tableau">
</div>

---

## 🏁 Le résultat

| Résultat | Ce que cela signifie |
|---|---|
| **Plan disponible** | Un plan qui respecte chaque contrainte. Un second badge indique sa qualité : voir ci-dessous |
| **Aucune opération** | Avec les liquidités que vous avez choisies, aucun achat ne respecte les contraintes : le plan consiste à ne rien faire |
| **Infaisable avec ces contraintes** | Aucune combinaison ne respecte toutes les contraintes dures en même temps (**Infaisabilité prouvée**). Aucun plan partiel n'est affiché |
| **Aucun plan dans les limites** | La recherche n'a trouvé aucun plan avant sa limite (**Optimalité non prouvée**). Ce n'est pas la preuve qu'il n'en existe aucun |
| **Données supplémentaires nécessaires** | Il manque quelque chose. Votre brouillon est intact : ajoutez la donnée manquante ou retirez l'Actif |
| **Entrée non valide** | Certaines données ne sont pas valides |
| **Scénario non pris en charge** | Ce n'est pas une erreur dans vos données : l'outil ne gère pas ce cas |

Pour les trois derniers résultats, rien n'est calculé. Les problèmes sont listés avec un lien vers leur étape ; **Détails**
ajoute le code de chaque problème.

### 🏅 Prouvé ou non {: #proven-or-not }

Un **Plan disponible** porte l'un des deux badges :

- **Optimum prouvé** : aucun plan n'a un meilleur score, à la petite marge de calcul du solveur près — en général quelques
  centimes, jusqu'à quelques dizaines de centimes sur de gros montants —, et la vérification exacte du plan correspond à
  ses nombres.
- **Optimum local** : le meilleur plan trouvé, mais pas prouvé comme le meilleur. La recherche s'est arrêtée sur une
  limite de temps ou de nœuds, ses nombres ne correspondaient pas à la vérification exacte, ou une seconde recherche
  ne l'a pas confirmé. **Optimum local (à … près)** indique l'amélioration maximale qu'un meilleur plan pourrait apporter :
  une estimation, pas une preuve. Quand une recherche plus longue peut améliorer le plan, la page demande s'il faut
  [continuer à chercher](strategy.md#keep-searching).

Dans **Qualité du plan**, une coche signale un plan prouvé. Sinon le cadre, comme le badge, passe du vert au jaune : plus le plan peut être loin du meilleur, plus il est jaune, et une barre montre où il se situe. Quand cette distance n'est pas connue, le cadre est jaune.

!!! example "Optimum local à 2,00 € près"

    Le meilleur plan possible devrait avoir un score inférieur à celui-ci de 2,00 € au maximum. Plus le plan est grand, plus il faut d'euros pour que la couleur devienne jaune.

<!-- [Screenshot Placeholder: pac-result-margin — l'en-tête d'un plan « Optimum local à … près », avec les deux cadres et la barre de couleur] -->

Chaque plan affiché a été revérifié en arithmétique décimale exacte, indépendamment du solveur : **Vérifié en Decimal**.
Le dernier badge indique comment la recherche s'est terminée : **Terminé**, **Limite de temps** ou **Limite de nœuds**.

??? info "Avertissements sur un plan"

    - Lorsque la recherche s'est arrêtée sur la limite de nœuds, ou sur une erreur numérique interne au solveur, un avertissement
      indique qu'un meilleur plan peut exister. Lorsque seul un critère de départage a été interrompu, il indique qu'un plan
      tout aussi bon peut exister.
    - Si les arrondis laissent un Courtier légèrement à court, un avertissement indique de combien de liquidités
      supplémentaires ce Courtier a besoin.
    - Avec des montants d'environ dix milliards d'unités d'une devise ou plus, le solveur peut perdre en précision :
      l'outil peut s'arrêter sur une erreur, ou marquer le plan **Optimum local**.

### 🚧 Quand rien ne convient

- Lorsque des limites portent sur les cibles, **Infaisable avec ces contraintes** s'affiche comme **Aucune solution
  avec ces limites**. Il liste chaque ligne ayant une limite, chacune avec un lien vers l'étape **Cibles**. Sinon, il
  liste les liquidités qui peuvent atteindre les Courtiers, avec un lien vers l'étape **Liquidités**. Le planificateur
  ne choisit pas ce qu'il faut assouplir.
- Dans le PAC, quand le plan ne peut pas atteindre une partie des liquidités choisies, **Infaisable avec ces
  contraintes**, avec ou sans limites, indique combien. Pour les utiliser, faites-les prendre par un courtier qui peut
  acheter (étape **Courtiers**, **Liquidités utilisables**), ou faites acheter un Actif au courtier qui les détient
  (étape **Routes**).
- **Aucun plan dans les limites** : essayez une recherche plus légère, avec moins d'Actifs ou de routes, un
  **Achat maximum** plus bas, ou un **Incrément** plus grand.
- Un dépassement de délai, une file d'attente pleine ou un worker en panne est une erreur de plateforme, pas une
  conclusion sur votre scénario. Votre brouillon reste intact : réessayez plus tard, et si l'outil est indisponible,
  consultez [Paramètres → À propos → Diagnostics des plugins](../../settings/about/index.md).

---

## 🗂️ Comment un plan est organisé

**Allocation par ligne** et **Plan opérationnel** sont ouverts au départ ; les autres sections s'ouvrent à la demande.
**Tout développer** et **Tout réduire** agissent sur elles toutes ensemble.

1. **Chiffres clés** : **Base des cibles**, **Investi après**, **Resté en liquidités**, **Liquidités choisies**,
   **Frais et commissions** et **Ordres**, chacun avec un **?** qui l'explique. Sous la plupart d'entre eux, les parties qui
   les composent. À côté, l'encadré **Calcul** : combien de temps l'optimiseur a travaillé, avec ses limites
   et, à partir du deuxième tour, le nombre de **Tours**.
2. **Allocation par ligne** : pour chaque Actif, et pour chaque ligne de liquidités avec une cible, sa **Part cible** à côté de sa **Part finale**, sa **Valeur idéale**,
   sa **Valeur finale** et son **Écart à l'idéal**. Les deux dernières lignes, **Liquidités libres** et **Coûts de la base**,
   complètent les 100 % de la base. Lorsqu'une ligne a une limite, des colonnes **Minimum** et **Maximum** apparaissent.
    - Avec une cible, la ligne [**Toutes les liquidités**](cash-targets.md#all-the-cash) prend la place de **Liquidités libres**.
    - Avec des limites seules, **Toutes les liquidités** est une ligne de plus, hors des 100 %, avec sa valeur finale et ses limites.
    - Les lignes de liquidités sans cible peuvent montrer le même argent plus d'une fois : une ligne sous le tableau le signale.
3. **Plan opérationnel** : les étapes à suivre, dans l'ordre : les liquidités (**Liquidités disponibles**, **Virement**,
   **Dépôt**), les opérations de change que vous effectuez vous-même, puis un tableau d'ordres par Courtier. Une conversion
   que le Courtier effectue lors d'un achat s'affiche au-dessus de ses ordres comme une **Conversion automatique**.
4. **Expositions – idéal vs réel** : cartes et barres par pays, type et secteur, à partir des compositions des
   Actifs. Elles ne changent pas le plan.
5. **Soldes par courtier et devise** : comment chaque solde de trésorerie évolue, et ce qu'il en reste.
6. **Preuve et solveur** : les badges de résultat, de preuve et d'arrêt, la valeur exacte du score, les critères de
   départage dans leur ordre, les étapes du solveur et les durées. **Preuve et durées**, en haut du résultat, l'ouvre.

!!! example "Lire une ligne de l'Allocation par ligne"

    La base des cibles est de 1 000,00 EUR et un ETF a une cible de 60 %. Sa **Valeur idéale** est de 600,00 ; le plan
    achète 11 unités à 52,00, donc sa **Valeur finale** est de 572,00 et son **Écart à l'idéal** de −28,00.

Sans plan (**Infaisable avec ces contraintes** ou **Aucun plan dans les limites**), **Preuve et solveur** est la seule
section, et les chiffres clés n'affichent que l'encadré **Calcul**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-result-plan" alt="Le Plan opérationnel : des étapes numérotées, d'abord les virements et le dépôt qui amènent les liquidités chez un Courtier, puis une opération de change de devises avec son taux, chacune avec son montant ; ensuite les ordres de ce Courtier, avec Instruction, Prix, Montant de l'ordre et Frais ; puis les ordres du Courtier suivant">
</div>

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-result-proof" alt="La section Preuve et solveur : les badges Résultat, Preuve et Arrêt ; la valeur exacte du Score, avec son λ, la Distance en argent et les Frais et commissions ; les critères de départage dans l'ordre, Moins d'opérations, Priorité des courtiers et des sources et un ordre fixe des Actifs et des Courtiers ; le tableau des Étapes du solveur ; les Durées du backend ; et Répartition du temps, une barre des phases du calcul">
</div>

### 🔎 Un ordre en détail

Cliquez sur un ordre, ou sur son bouton **Détail**. Le détail affiche l'instruction, la quantité, les prix utilisés
(prix source, prix médian et prix avec la marge sur le prix), le débit de liquidités et les frais, les conversions qui
le financent, ainsi que la priorité, la limite et les minimums de sa route. **Afficher la provenance** liste l'origine
de chaque valeur, **Copié** ou **Manuel**, avec sa date et son heure.

---

## 🙈 Mode confidentialité

Chaque chiffre vient du backend ; la page ne fait aucune addition. Avec le mode confidentialité activé
([Préférences utilisateur](../../settings/preferences.md)), le résultat masque ce qui révélerait combien vous possédez :

- **masqués** : tous les montants, y compris le **Score** et la **Distance en argent**, toutes les quantités, ainsi que
  l'**Achat minimum** et l'**Achat maximum** d'une route ;
- **visibles** : les prix de marché, les taux de change, les pourcentages, le $\lambda$, les incréments, les priorités,
  les décomptes et les dates.

Il en va de même dans les étapes : les sommes des limites, **Vérifiez les limites**, le **Coût maximal acceptable** et
le chiffre **Personnalisée** sont masqués.

---

## 🔗 Voir aussi

- 🧮 **[Allocateur PAC](index.md)** — vue d'ensemble du planificateur
- 🧠 **[Stratégie et calcul](strategy.md)** — le score et la fidélité aux cibles

<nav class="lf-step-nav" markdown>
[← 4. Stratégie et calcul](strategy.md){ .lf-step-nav__prev }
</nav>

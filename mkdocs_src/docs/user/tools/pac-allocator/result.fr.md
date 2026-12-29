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

Dans **Qualité du plan**, une coche signale un plan prouvé. Sinon le cadre, comme le badge, passe du vert à l'ambre : plus le plan peut être loin du meilleur, plus il tire sur l'ambre, et une barre montre où il se situe. Quand cette distance n'est pas connue, le cadre est ambre.

!!! example "Optimum local à 2,00 € près"

    Le meilleur plan possible devrait avoir un score inférieur à celui-ci de 2,00 € au maximum. Plus le plan est grand, plus il faut d'euros pour que la couleur devienne ambre.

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
  acheter (étape **Courtiers**, **Liquidités utilisables**), ou faites acheter un Actif dont la cible
  dépasse 0 % au courtier qui les détient (étape **Routes**).
- **Aucun plan dans les limites** : essayez une recherche plus légère, avec moins d'Actifs ou de routes, un
  **Achat maximum** plus bas, ou un **Incrément** plus grand.
- Un dépassement de délai, une file d'attente pleine ou un worker en panne est une erreur de plateforme, pas une
  conclusion sur votre scénario. Votre brouillon reste intact : réessayez plus tard, et si l'outil est indisponible,
  consultez [Paramètres → À propos → Diagnostics des plugins](../../settings/about/index.md).

---

## 🗂️ Comment un plan est organisé

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-result-plan" alt="Le Plan opérationnel : des étapes numérotées, d'abord les virements et le dépôt qui amènent les liquidités chez un Courtier, puis une opération de change de devises avec son taux, chacune avec son montant ; ensuite les ordres de ce Courtier, avec Instruction, Prix, Montant de l'ordre et Frais ; puis les ordres du Courtier suivant">
</div>

Les sections d'un plan, des chiffres clés à la preuve, et le détail d'un ordre :
[Comment un plan est organisé](plan-layout.md).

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

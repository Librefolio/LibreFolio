# 🎬 1. Scénario, liquidités, courtiers et positions

Les quatre premières étapes du [rééquilibreur de portefeuille](index.md) : ce que vous planifiez, avec quelles liquidités, sur quels courtiers, à partir de quelles positions.

## 🎬 Scénario

Vous rééquilibrez un portefeuille que vous détenez déjà : le calcul part des positions et des liquidités que vous affectez au plan, les prend en compte, puis rapproche l’ensemble le plus possible des poids cibles.

La **Devise de valorisation** et la date de référence fonctionnent comme dans le PAC : les montants sont comparés et récapitulés dans la devise de valorisation, l’argent reste dans sa propre devise et la date est toujours celle du jour.

## 💰 Liquidités

Les trois sources sont les mêmes que dans le PAC : **Depuis vos courtiers** (les liquidités déjà présentes chez vos courtiers, avec le montant à utiliser), **Nouveau versement** et **Compte externe**. Seul ce que vous choisissez ici compte : les liquidités qu’un courtier détient au-delà du montant à utiliser restent hors du plan.

La différence réside dans la destination possible de l’argent. Aucun itinéraire de financement n’est à définir : chaque liquidité et chaque versement peut atteindre chaque courtier du plan, et le calcul décide de la somme à déplacer et de sa destination.

- Un **versement** peut être déposé, dans sa propre devise, chez tout courtier auprès duquel le plan peut acheter.
- Les liquidités déjà détenues chez un courtier, ou sur un compte externe, peuvent être **virées** vers un autre courtier du plan, dans la devise dans laquelle elles se trouvent déjà.

Les virements entre courtiers sont traités comme **gratuits et immédiats** : le plan ne facture aucun frais et n’impose aucun délai pour ceux-ci. Parmi des plans équivalents, il privilégie celui qui comporte le moins d’opérations, afin de ne pas déplacer d’argent sans raison. Deux règles garantissent que le plan reste exécutable étape par étape : l’argent ne circule entre courtiers que dans la devise dans laquelle il se trouve déjà, et une liquidité qui fait l’objet d’une conversion de devise n’envoie rien vers un autre courtier. Un courtier inactif conserve ce qu’il détient mais ne déplace rien.

## 🏦 Courtiers

L’ajout et la configuration d’un courtier fonctionnent comme dans le PAC : **Choisir un courtier existant** ou **Courtier manuel**, le mode d’ordre, l’**Incrément**, les **Frais d’achat**, la **Conversion de devise**, et **Enregistrer dans le courtier**. Voir [Courtiers](../pac-allocator/scenario.md#brokers) dans l’allocateur PAC pour les formules de l’incrément et des frais.

Il n’y a pas ici de paramètre **Liquidités utilisables**, car chaque liquidité peut atteindre chaque courtier. Deux autres types de carte peuvent apparaître sous les courtiers du plan :

- **liquidités seulement** : un compte dont les liquidités comptent dans le portefeuille, mais où aucun ordre n’est passé, comme un compte externe. Le plan peut déplacer ses liquidités vers les courtiers où il achète. Vous le modifiez à l’étape **Liquidités**.
- **positions seulement** : un courtier chez lequel vous détenez certaines positions du scénario, mais qui ne fait pas partie des courtiers du plan. Ses positions comptent dans le portefeuille, mais le plan n’y achète rien et n’utilise pas ses liquidités. **Ajouter au plan** récupère ce courtier depuis LibreFolio et l’ajoute comme tout courtier copié, afin que le plan puisse aussi y négocier.

## 💼 Actifs et positions {: #assets-and-positions }

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="rebalancer-step-assets" alt="L'étape Actifs du Rééquilibreur : un Actif avec son prix et sa composition et, en dessous, le tableau Positions, avec la quantité et le prix de revient moyen de chaque position et, sur un écran large, sa valeur et sa plus-value latente ; une flèche ambre signale la quantité modifiée à la main, une icône de copie la quantité copiée">
</div>

Vous ajoutez des actifs comme dans le PAC : recherchez les actifs enregistrés dans LibreFolio, ajoutez **Vos actifs** ou ajoutez un **Actif manuel**. Les prix (**Auto** ou **Manuel**) et les compositions fonctionnent de la même manière.

Ce qui change, c’est qu’un actif de LibreFolio est fourni avec **vos positions** :

- **Vos actifs** copie, pour chaque actif que vous sélectionnez, ce que vous en détenez courtier par courtier. Un actif déjà présent dans le scénario reste sélectionnable : l’ajouter à nouveau met à jour ses positions avec les dernières données et conserve toute quantité que vous avez modifiée.
- Un actif trouvé via la recherche apporte aussi vos positions, lorsque vous le détenez.

Sous chaque actif, un tableau **Positions** les répertorie :

- **Courtier** : le courtier chez qui vous détenez la position. Sur un compte partagé, un badge à côté du nom indique votre part.
- **Quantité** : les unités à partir desquelles le plan démarre, c’est-à-dire votre part de ce que détient le courtier ; une icône dans le champ indique qu'elle a été copiée depuis LibreFolio. Modifiez-la pour simuler un autre portefeuille : l'icône devient une flèche ambre qui rétablit la valeur copiée, et LibreFolio n’est pas modifié. Une quantité doit être un nombre supérieur ou égal à $0$.
- **Prix de revient moyen** : ce que chaque unité vous a coûté en moyenne, dans la devise de valorisation, indiquée dans le titre de la colonne. « Auto » est le chiffre de LibreFolio ; si vous saisissez le vôtre, il devient « Manuel ». Un coût enregistré dans une autre devise laisse le champ vide.
- **Valeur** : quantité × prix, dans la devise du prix.
- **Plus-value latente** : ce que rapporterait une vente aujourd’hui, avant frais et impôts : valeur moins prix de revient, dans la devise de valorisation. Quand elle ne peut pas être calculée, survolez « — » pour en connaître la raison.
- **En dépôt** : les unités que le courtier détient sur le compte, ainsi que votre part du compte lorsqu’il est partagé.

Sur un écran étroit, le tableau garde **Courtier**, **Quantité** et **Prix de revient moyen**. Avec **Investir et vendre**, une ligne sous le tableau demande le prix de revient moyen qui manque à une position que le plan peut vendre.

!!! example "Valeur et plus-value latente"

    Vous détenez 10 unités qui vous ont coûté 80,00 € chacune, et le prix est de 100,00 €. **Valeur** affiche 1 000,00 € et **Plus-value latente** +200,00 €.

Les positions proviennent uniquement de LibreFolio : vous ne pouvez pas en ajouter manuellement. Un actif manuel, ou un actif que vous ne détenez pas, part de zéro. Chaque position est valorisée au prix de son actif ; une position dont l’actif n’a pas de prix amène donc le calcul à réclamer ce prix.

---

<nav class="lf-step-nav" markdown>
[← Rééquilibreur de portefeuille](index.md){ .lf-step-nav__prev }
[2. Routes et cibles →](routing-targets.md){ .lf-step-nav__next }
</nav>

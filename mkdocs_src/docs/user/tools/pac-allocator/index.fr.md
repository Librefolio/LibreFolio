---
title: Allocateur PAC
description: Planifiez les achats qui amènent un nouvel investissement aussi près que possible de son allocation cible, en parts entières ou par montant, sans passer d'ordres.
---

# 🧮 Allocateur PAC

L'**allocateur PAC** répond à une question :

> Avec l'argent disponible pour ce cycle de versement, quels achats amènent
> mon allocation aussi près que possible de sa cible ?

C'est une simulation : rien n'est acheté et aucun ordre n'est envoyé à un courtier. Il part d'un portefeuille vide, donc ce que
vous détenez déjà n'entre pas en compte. Pour planifier à partir du portefeuille que vous détenez, utilisez **Investir seulement** dans le
[Rééquilibreur de portefeuille](../portfolio-rebalancer/index.md).

!!! example "Un versement mensuel"

    Vous investissez 1 000,00 EUR par mois dans deux ETF, avec des cibles de 60 % et 40 %. Le planificateur propose combien de parts
    de chacun acheter chez votre courtier, en tenant compte de ses frais et de ses incréments d'ordre, pour que la somme finale soit aussi proche
    que possible de 600,00 et 400,00 EUR.

## 🗺️ Utiliser le planificateur

1. Ouvrez **Outils** depuis la barre latérale et cliquez sur la carte de l'allocateur PAC.
2. Parcourez les étapes, dans l'ordre :
    - 🎬 **[1. Scénario, liquidités, courtiers et actifs](scenario.md)** — la devise de valorisation, d'où vient l'argent,
      où et quoi le plan peut acheter.
    - 🔀 **[2. Routes et cibles](routing-targets.md)** — quel courtier peut acheter quel actif, ainsi que la cible
      et les limites de chaque actif.
    - 💱 **[3. Change](fx.md)** — les taux de change et le spread de conversion ; l'étape n'apparaît que lorsque le scénario
      en a besoin.
    - 🧠 **[4. Stratégie et calcul](strategy.md)** — combien le plan peut dépenser pour se rapprocher des cibles,
      la dernière vérification, le calcul.
3. Cliquez sur **Calculer le plan** et lisez le plan : 📊 **[5. Lire le résultat](result.md)**.

<div class="lf-screenshot-carousel" data-carousel="carousel-pac-steps" data-carousel-interval="5000" data-show-titles="true" style="margin: 1.5rem 0 2.5rem 0;">
  <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="tools" data-name="pac-step-liquidity" data-title="1. Liquidités" alt="L'étape Liquidités, à côté de la liste des étapes : des liquidités provenant d'un courtier, avec le montant à utiliser sur les liquidités disponibles ; un nouveau versement, avec son montant et sa devise ; et un compte externe, avec ses liquidités déclarées et le montant à utiliser">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="tools" data-name="pac-step-assets" data-title="1. Actifs" alt="L'étape Actifs : Rechercher un actif, Vos actifs et Actif manuel, puis un actif de LibreFolio valorisé Auto, un autre valorisé Manuel, et un Actif manuel avec son badge Manuel, chacun avec son prix et sa composition">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="tools" data-name="pac-step-routing" data-title="2. Routes" alt="L'étape Routes : pour chaque courtier, ses paramètres d'ordres, Tout autoriser, Tout exclure et combien d'actifs il peut acheter ; sur le premier courtier, des actifs exclus et un actif autorisé avec son Achat minimum, son Achat maximum, sa Marge sur le prix et sa Priorité">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="tools" data-name="pac-step-targets" data-title="2. Cibles" alt="L'étape Cibles de l'allocateur PAC : la note sur ce qu'il faut écrire dans la colonne Limites ; pour chaque actif, sa barre de répartition, son pourcentage cible et ses champs min et max ; la ligne Total à 100 % ; Équilibrer tout, désactivé parce que les cibles sont déjà équilibrées, Copier la répartition actuelle et Ajouter une entrée de liquidités">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="tools" data-name="pac-step-review" data-title="4. Récapitulatif" alt="L'étape Récapitulatif : le résumé de chaque étape, avec l'étape Cibles signalée ; le champ restant à compléter avant le calcul, avec un lien vers son étape ; Données de calcul repliées ; et Calculer le plan, désactivé jusqu'à ce que ce champ soit complété">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="tools" data-name="pac-result" data-title="5. Le résultat" alt="Un plan calculé : l'en-tête avec les cadres Qualité du plan et Score, ses badges de résultat et les notes, Modifier la configuration et Calculer un nouveau plan ; les Chiffres clés, avec les composantes de la plupart d'entre eux et, sous Reste en liquidités, les liquidités au début et à la fin, devise par devise, à côté de l'encadré Calcul ; et le tableau Allocation par entrée, avec la part cible de chaque actif à côté de sa part finale, sa valeur idéale et sa valeur finale, puis les lignes de base Liquidités libres et Coûts, chacune expliquée sous le tableau">
</div>

## 📋 Valeurs copiées ou saisies {: #copied-or-typed-values }
Tout peut être saisi : le planificateur fonctionne sans aucun courtier ni actif enregistré. Pour partir de vos données LibreFolio,
copiez-les avec l'une de ces actions : **Choisir un courtier existant**, **Depuis vos courtiers**, la recherche d'actif ou
**Vos actifs**, et **Copier la répartition actuelle**.

- Chaque valeur indique son origine : **Copiée**, **Manuelle** ou **Modifiée**. Une copie affiche aussi sa date.
- Une copie ne suit pas sa source pendant que vous la modifiez. Une copie que vous avez modifiée peut être restaurée.
- Dans l'étape **Change**, un taux **Auto** est lu depuis LibreFolio dès que l'étape s'ouvre.

Avant chaque calcul, le planificateur relit les prix, taux et soldes que vous avez copiés et n'avez pas modifiés. Si cette
lecture échoue, rien n'est calculé : **Réessayer**, ou **Calculer avec les données copiées** pour utiliser les copies précédentes.

## 🎯 Ce que décrivent les cibles

Les cibles répartissent les liquidités disponibles **maintenant**, les liquidités existantes plus les nouveaux versements. Elles ne décrivent pas la composition
finale d'un portefeuille que vous détenez déjà. **Copier la répartition actuelle** ne fait que transformer les positions d'aujourd'hui en poids cibles
que vous pouvez modifier.

## 🚫 Ce que cet outil ne fait jamais

- Il ne passe aucun ordre, n'exécute aucune transaction et ne contacte aucun courtier.
- Il n'écrit pas dans vos actifs ni dans vos transactions. Il ne modifie un courtier que par **Enregistrer dans le courtier**, après
  que vous avez confirmé la liste des modifications.
- Il ne lit vos données LibreFolio que lorsque vous copiez quelque chose, ouvrez l'étape **Change**, enregistrez sur un courtier ou lancez un calcul.
- Son résultat est un plan à évaluer, et non un conseil ni une instruction.

## 🔒 Votre brouillon

Votre brouillon n'existe que dans la page ouverte : il n'est enregistré ni sur le serveur ni dans le navigateur, et le calcul
ne stocke rien.

- Quitter le planificateur, recharger ou fermer l'onglet vous demande d'abord confirmation.
- Se déconnecter ou changer de compte supprime le brouillon sans demander confirmation.

## 📊 Lire le résultat {: #reading-the-result }

Les résultats d'un calcul et la présentation d'un plan : [Lire le résultat](result.md), [Comment un plan est organisé](plan-layout.md).

## 🔗 Voir aussi

- 🧰 **[Vue d'ensemble des outils](../index.md)**
- ⚖️ **[Rééquilibreur de portefeuille](../portfolio-rebalancer/index.md)** — le même planificateur, en partant de vos positions
- 🙈 **[Préférences utilisateur](../../settings/preferences.md)** — mode confidentialité
- 🛠️ **[Moteur du planificateur](../../../developer/backend/pac_allocator/index.md)** — pour les développeurs : comment le calcul fonctionne
  et prouve son plan

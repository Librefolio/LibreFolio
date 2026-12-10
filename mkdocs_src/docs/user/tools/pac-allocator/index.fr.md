---
title: Allocateur PAC
description: Planifiez les achats qui rapprochent le plus possible un nouvel investissement de son allocation cible, en unités entières ou par montant, sans passer d'ordres.
---

# 🧮 Allocateur PAC

L'**allocateur PAC** répond à une question :

> Avec l'argent disponible pour ce cycle de versement, quels achats
> rapprochent le plus mon allocation de sa cible ?

Ouvrez **Outils** depuis la barre latérale et cliquez sur la carte Allocateur PAC : cela ouvre un
planificateur guidé. Vous décrivez un scénario étape par étape, appuyez sur **Calculer le plan**,
et obtenez un plan d'achat à évaluer. C'est une simulation : rien n'est acheté et
aucun ordre n'est envoyé à un courtier.

## 🗺️ Utilisation du planificateur

Le planificateur vous guide à travers ces étapes, dans l'ordre. L'étape **Change** n'apparaît
que lorsque le scénario nécessite des taux de change.

- 🎬 **[Scénario, liquidités, courtiers et actifs](scenario.md)** — la devise de valorisation, d'où vient l'argent, où et quoi le plan peut acheter.
- 🔀 **[Routes et cibles](routing-targets.md)** — quel Courtier peut acheter quel Actif, et la cible et les limites de chaque Actif.
- 💱 **[Change](fx.md)** — les taux de change et l'écart de conversion, seulement quand le scénario en a besoin.
- 🧠 **[Stratégie et calcul](strategy.md)** — combien le plan peut dépenser pour se rapprocher des cibles, le dernier contrôle, le calcul.
- 📊 **[Lire le résultat](result.md)** — l'issue, le plan à suivre et sa preuve.

## 📋 Valeurs copiées ou saisies {: #copied-or-typed-values }
Le planificateur fonctionne sans aucun courtier ou actif enregistré : tout peut être
saisi. Lorsque vous préférez partir de vos données LibreFolio, vous les copiez avec une
action explicite : **Choisir un courtier existant**, **Depuis vos courtiers**, la recherche
d'actif ou **Vos actifs**, et **Copier la répartition actuelle**. Dans l'étape **Change**, un taux
**Auto** est lu depuis LibreFolio dès que l'étape s'ouvre.

Chaque valeur indique sa provenance (**Copié**, **Manuel** ou **Modifié**),
et une copie indique aussi sa date. Une copie ne suit pas sa source pendant que vous
modifiez, et une copie que vous avez modifiée peut être restaurée.

Lorsque vous appuyez sur **Calculer le plan**, le planificateur relit d'abord depuis
LibreFolio les prix, taux et soldes que vous avez copiés et n'avez pas modifiés.
Les valeurs que vous avez saisies ou modifiées restent telles quelles. Si cette lecture échoue,
rien n'est calculé : vous pouvez **Réessayer**, ou **Calculer avec les données copiées** pour
utiliser les copies précédentes.

## 🎯 Comment lire sa cible

L'allocateur PAC répartit les liquidités disponibles **maintenant** — liquidités
existantes plus nouveaux versements. Ses cibles décrivent comment cet argent doit être
alloué ; elles ne décrivent pas la composition finale d'un portefeuille que vous détenez déjà.

Le calcul ne prend pas du tout les positions que vous détenez déjà comme entrée, donc
les modifier ne peut pas changer ce que cet outil planifie. **Copier la répartition actuelle**
ne fait que les transformer en poids cibles à modifier, et ces poids cibles ne suivent pas
les changements ultérieurs.

## 🚫 Ce que cet outil ne fait jamais

Le planificateur et le calcul derrière lui restent dans le contrat de la plateforme
Outils :

- il ne passe pas d'ordres, n'exécute pas de transactions et ne contacte pas de courtier ;
- il n'écrit pas dans vos actifs, courtiers ou transactions ;
- il ne lit pas votre portefeuille de lui-même : le calcul reçoit uniquement le
  scénario envoyé depuis **Récapitulatif**, et le planificateur lit vos données LibreFolio
  uniquement lorsque vous copiez quelque chose ou ouvrez l'étape **Change** (pour ses taux
  **Auto**), puis à nouveau juste avant un calcul pour les valeurs copiées que vous n'avez
  pas modifiées ;
- son résultat est un plan à évaluer, pas un conseil et pas une instruction.

## 🔒 Vos données financières

Le calcul s'exécute sur le scénario soumis avec la requête. Il ne reçoit
ni portefeuille en direct, ni connexion à la base de données, ni votre session connectée, et
il ne produit rien qui soit stocké.

Votre brouillon vit uniquement dans la page ouverte : il n'est enregistré ni sur le serveur ni
dans le navigateur. Quitter le planificateur, ou recharger ou fermer l'onglet, avec un
brouillon en cours vous demande de confirmer d'abord. Se déconnecter ou changer de compte
supprime le brouillon sans demander.

Comme toujours, évitez de coller de vraies valeurs de portefeuille, des exports de courtiers ou des
identifiants de compte dans des exemples ou des messages d'assistance.

## 📊 Lire le résultat {: #reading-the-result }

Les issues d'un calcul et la présentation d'un plan : [Lire le résultat](result.md).

## 🔗 Voir aussi

- [Vue d'ensemble des outils](../index.md)
- [Préférences utilisateur](../../settings/preferences.md), y compris le mode confidentialité

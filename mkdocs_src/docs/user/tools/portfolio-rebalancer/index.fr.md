---
title: Rééquilibrage de portefeuille
description: Rapprochez un portefeuille que vous détenez déjà de ses cibles grâce aux liquidités que vous ajoutez, en tenant compte des frais et des coûts, sans passer d'ordres.
---

# ⚖️ Rééquilibrage de portefeuille

Le **Rééquilibrage de portefeuille** répond à une question :

> Compte tenu de ce que je détiens déjà et des liquidités que j'apporte, quels
> achats rapprochent l'ensemble de mon portefeuille le plus possible de ses
> cibles, et combien coûtent-ils ?

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="rebalancer-result" alt="Un plan calculé par le Rééquilibreur : l'en-tête avec les cadres Qualité du plan (Optimum prouvé) et Score, les badges de résultat, Modifier la configuration et Calculer un nouveau plan ; les Chiffres clés Vaut aujourd'hui, Vaudra après, Frais et commissions, Écart maximal à l'objectif, Resté en liquidités et Ordres, à côté de l'encadré Calcul ; et le tableau Allocation par ligne, avec la part aujourd'hui, la part cible et la part finale de chaque Actif">
</div>

Ouvrez **Outils** dans la barre latérale et cliquez sur la carte Rééquilibrage
de portefeuille : un planificateur guidé s'ouvre. Vous décrivez un scénario
étape par étape, appuyez sur **Calculer le plan** et obtenez un plan à évaluer.
C'est une simulation : rien n'est acheté et aucun ordre n'est envoyé à un
courtier.

Le rééquilibrage est le même planificateur que
l'[allocateur PAC](../pac-allocator/index.md), à une différence près qui change
tout le reste : il part des **positions que vous détenez**. Le PAC répartit les
nouveaux fonds comme si le portefeuille était vide ; le rééquilibrage prend en
compte conjointement vos positions, vos liquidités et vos versements, et
rapproche cet ensemble le plus possible des cibles. Pour cela, il achète et, si
vous choisissez **Investir et vendre**, il vend aussi (voir
[Stratégie](strategy.md#strategy){: #strategy }).

## 🗺️ Utilisation du planificateur

Le planificateur comporte les mêmes étapes que l'allocateur PAC, dans le même
ordre. L'étape **Change** n'apparaît que lorsque le scénario a besoin de taux de
change, et une étape de plus, **Fiscalité**, uniquement lorsque le plan peut
vendre. Les pages ci-dessous décrivent ce qui diffère ici ; lorsqu'une étape
fonctionne exactement comme dans le PAC, elles renvoient à
l'[allocateur PAC](../pac-allocator/index.md) au lieu de la répéter.

- 🎬 **[1. Scénario, liquidités, courtiers et positions](scenario.md)** — y compris [Actifs et positions](scenario.md#assets-and-positions){: #assets-and-positions }
- 🔀 **[2. Routes et cibles](routing-targets.md)** — où chaque actif est acheté, et ses [cibles](routing-targets.md#targets){: #targets }
- 🧠 **[3. Stratégie et calcul](strategy.md)** — Change, [Stratégie](strategy.md#strategy), Récapitulatif, et ce que fait le moteur
- 📊 **[4. Lire le résultat](result.md){: #reading-the-result }** — le plan, entrée par entrée et courtier par courtier

## ⚠️ Limites à connaître {: #limits }

- **Il nécessite un portefeuille de départ.** Sans positions, ou avec des
  positions qui ne valent rien, le calcul ne démarre pas : il indique que les
  positions manquent ou que le portefeuille actuel n'a aucune valeur. Pour
  planifier un nouvel investissement à partir d'un portefeuille vide, utilisez
  l'[allocateur PAC](../pac-allocator/index.md).
- **Avec Investir seulement, il ne vend jamais.** Une
  position au-dessus de sa cible le reste, même avec une cible de $0\%$ : le
  plan n'effectue que des achats, afin de rapprocher les autres lignes, donc une
  cible basse n'est pas un ordre de vente. Pour permettre au plan de vendre,
  choisissez **Investir et vendre**.
- **Les liquidités en dessous du seuil restent où elles sont.** Si investir une
  somme coûte plus que cela ne rapproche le portefeuille de ses cibles, comme le
  montre le tableau **Coût maximal acceptable**, le plan ne déplace pas cette
  somme. Pour que le plan investisse des écarts plus petits, choisissez une
  fidélité plus élevée, jusqu'à **La cible avant tout**.
- **La fidélité est un coût maximal acceptable, pas un plafond de dépense.**
  Elle indique combien le plan peut dépenser en coûts pour remettre à sa place
  une somme donnée ; au-delà, il laisse l'argent où il est. **Personnalisé**
  vous permet de saisir ce chiffre vous-même.
- **La cible avant tout n'a pas de maximum.** Elle paie n'importe quel coût pour
  se rapprocher, c'est pourquoi il n'a pas de colonne dans le tableau.
- **Aucun achat obligatoire.** L'**achat minimum** d'une route ne s'applique que
  si le plan y achète. Pour forcer un achat, fixez un minimum sur l'actif dans
  la colonne **Limites**, au-dessus de la valeur actuelle de l'actif.
- **Les transferts entre courtiers sont supposés gratuits et immédiats.** Si vos
  courtiers facturent un transfert, ou s'il prend plusieurs jours, le plan ne le
  sait pas.
- **Les positions ne peuvent pas être saisies.** Elles viennent uniquement de
  LibreFolio ; vous pouvez modifier une quantité copiée, mais pas ajouter une
  position à la main.

## 🚫 Ce que cet outil ne fait jamais

- il ne passe pas d'ordres, n'exécute pas de transactions et ne contacte aucun
  courtier ;
- il n'enregistre aucune transaction, n'écrit pas dans vos actifs ni dans vos
  positions, et ne modifie un courtier que par **Enregistrer dans le courtier**,
  après que vous avez confirmé la liste des modifications ;
- il ne lit pas votre portefeuille de lui-même : le calcul ne reçoit que le
  scénario envoyé depuis **Récapitulatif**, et le planificateur ne lit vos
  données LibreFolio que lorsque vous copiez quelque chose, ouvrez l'étape
  **Change** (pour ses taux **Auto**), ajoutez un courtier **positions
  seulement** au plan, ou enregistrez sur un courtier, puis de nouveau juste
  avant un calcul pour les valeurs copiées et les positions que vous n'avez pas
  modifiées ;
- son résultat est un plan à évaluer, pas un conseil ni une instruction.

## 🔒 Vos données financières

Comme dans le PAC, le calcul s'exécute sur le scénario soumis avec la requête et
n'enregistre rien. Votre brouillon ne vit que dans la page ouverte : quitter le
planificateur, recharger ou fermer l'onglet alors qu'un brouillon est en cours
vous demande de confirmer d'abord, et se déconnecter ou changer de compte le
supprime sans rien demander.

## 🔗 Voir aussi

- [Vue d'ensemble des outils](../index.md)
- [Allocateur PAC](../pac-allocator/index.md)
- [Préférences utilisateur](../../settings/preferences.md), y compris le mode confidentialité

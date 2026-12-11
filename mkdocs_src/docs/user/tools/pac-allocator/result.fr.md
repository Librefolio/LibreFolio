# 📊 Lire le résultat {: #reading-the-result }

Un plan calculé s'ouvre avec un en-tête : la date du scénario, la devise de
valorisation et la révision du brouillon, puis une rangée de badges. Chaque badge s'explique
lorsque vous le pointez, le touchez ou le mettez au focus. Un plan affiche aussi sa
**distance L2** par rapport aux cibles (le $D$ de l'étape **Stratégie**), combien est
**Non investi**, et combien de notes le calcul a laissées ; les notes sont listées juste en dessous,
sous **Notes sur le calcul**. **Modifier la configuration** vous ramène à l'étape
**Récapitulatif**, et **Calculer un nouveau plan** relance le calcul.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-result" alt="Un plan calculé : l'en-tête avec ses badges de résultat, la distance L2, Non investi et les notes, Modifier la configuration et Calculer un nouveau plan ; les Chiffres clés, chacun avec ses parties, à côté de l'encadré Calcul ; et le tableau Allocation par actif, avec la part cible de chaque actif à côté de sa part après le plan, sa valeur après le plan et sa valeur idéale, et les totaux">
</div>

Un calcul se termine par l'un de ces résultats :

| Résultat | Ce que cela signifie |
|---|---|
| **Plan disponible** | Un plan qui respecte toutes les contraintes. Un second badge indique ce qu'il vaut. **Optimum prouvé** : le solveur a prouvé, dans sa petite marge de calcul (qui augmente avec les montants), qu'aucun meilleur plan n'existe, objectif par objectif dans l'ordre de l'étape **Stratégie**, et la vérification exacte du plan correspond à ses nombres. **Optimalité non prouvée** : le solveur a atteint sa limite de temps ou de nœuds, ou ses propres nombres ne correspondent pas à la vérification exacte du plan ; c'est alors le meilleur plan trouvé, mais il n'est pas prouvé qu'il soit le meilleur. |
| **Aucune opération** | Avec les liquidités que vous avez choisies, aucun achat ne satisfait les contraintes : le plan consiste à ne rien faire. Aucun ordre, aucun change de devises et aucun financement. |
| **Infaisable avec ces contraintes** | Marqué **Infaisabilité prouvée** : aucune combinaison ne satisfait toutes les contraintes dures ensemble. Les contraintes impliquées sont listées (chaque **Achat obligatoire**, et les liquidités pouvant atteindre les courtiers), chacune avec un lien vers l'étape où vous pouvez la modifier. Le planificateur ne choisit pas laquelle assouplir, et aucun plan partiel n'est montré comme valide. |
| **Aucun plan dans les limites** | Le solveur n'a trouvé aucun plan avant d'atteindre sa limite. Ce n'est pas une preuve qu'il n'en existe aucun. Une recherche plus légère aide : moins d'actifs ou de routes, un **Achat maximum** plus bas, ou un **Incrément** plus grand. |
| **Données supplémentaires nécessaires** | Quelque chose manque. Votre brouillon est intact, et aucun actif n'est supprimé silencieusement : ajoutez l'information manquante ou supprimez l'actif vous-même. |
| **Entrée non valide** | Certaines données ne sont pas valides. |
| **Scénario non pris en charge** | Ce n'est pas une erreur dans vos données : l'outil ne gère pas encore ce cas. |

Chaque plan affiché a été revérifié en arithmétique décimale exacte,
indépendamment du solveur : c'est le badge **Vérifié en Decimal**. Un dernier
badge indique comment la recherche s'est terminée : **Terminé** (le solveur a terminé sa recherche
de lui-même), **Limite de temps**, ou **Limite de nœuds**. Lorsqu'un plan a été trouvé mais que la recherche
s'est arrêtée à une limite, un avertissement ajoute qu'un meilleur plan peut exister ; le résultat
reste complet et peut être consulté. Si l'arrondi à la plus petite unité d'une devise
laisse un courtier légèrement à court, un avertissement indique combien de liquidités supplémentaires ce
courtier a besoin pour exécuter le plan.

Les trois derniers résultats signifient que le calcul n'a pas pu démarrer sur vos
données : rien n'est calculé, et les problèmes trouvés sont listés, avec un lien vers
l'étape concernée lorsqu'il y en a une. **Détails** ajoute le code backend de chaque problème.

Les erreurs de plateforme, comme un timeout, une file pleine ou un worker planté, ne sont pas des
conclusions financières sur votre scénario : votre brouillon reste intact, réessayez plus tard. Si l'outil
est indisponible, voir [Paramètres → À propos → Diagnostics des plugins](../../settings/about/index.md).

## 🗂️ Comment un plan est présenté

Sous le résultat, un plan est présenté dans cet ordre :

1. **Chiffres clés** : le plan en quelques nombres, **Base des cibles**,
   **Investi après**, **Non investi**, **Liquidités choisies**, **Coûts**, et
   **Ordres**, chacun avec un **?** qui l'explique et, sous la valeur, les
   parties qui le composent. À côté, l'encadré **Calcul** montre combien de temps l'optimiseur a travaillé,
   le temps alloué à chaque objectif, et combien d'objectifs il a clos.
2. **Allocation par actif** : pour chaque actif, sa part cible à côté de sa part
   après le plan, avec sa valeur idéale $w_i\,R$, sa valeur après le plan
   $V_i$, l'écart par rapport à l'idéal $V_i - w_i\,R$, et la valeur achetée.
3. **Plan opérationnel** : les étapes à suivre, dans l'ordre. D'abord les liquidités
   (**Liquidités disponibles**, **Transfert**, **Versement**), puis les changes de devises
   que vous faites vous-même, puis un tableau d'ordres par courtier, avec
   l'**Instruction** à saisir chez le courtier, le **Prix**, le **Montant de l’ordre**,
   et les **Frais**. Une conversion que le courtier fait lui-même lors de l'achat
   n'a pas de nombre : elle apparaît au-dessus des ordres de ce courtier comme une
   **Conversion automatique**. Cette section n'est affichée que lorsque le plan a
   quelque chose à faire.
4. **Expositions – idéal vs réel** : cartes et barres par pays, type et secteur,
   construites à partir des compositions des actifs. Les graphiques ne modifient pas le
   plan.
5. **Soldes par courtier et devise** : comment chaque solde de trésorerie évolue, et ce
   qu'il reste.
6. **Preuve et solveur** : comment le résultat a été établi. Les badges de résultat, preuve
   et arrêt, la valeur exacte de chaque objectif, les étapes du solveur, et
   les temps backend.

**Allocation par actif** et **Plan opérationnel** s'ouvrent au départ ; les autres
sections s'ouvrent à la demande, et **Tout développer** / **Tout réduire** les ouvre ou les ferme
ensemble. Sans plan (**Infaisable avec ces contraintes** ou
**Aucun plan dans les limites**), **Preuve et solveur** est la seule section, et
les chiffres clés n'affichent que l'encadré **Calcul**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-result-plan" alt="Le Plan opérationnel : étapes numérotées, d'abord les virements et le dépôt qui amènent les liquidités à un courtier, puis un change de devises avec son taux, chacun avec son montant ; puis les ordres de ce courtier, avec Instruction, Prix, Montant de l'ordre et Frais ; et les ordres du courtier suivant">
</div>

Cliquez sur un ordre, ou sur son bouton **Détail**, pour ouvrir son détail : l'instruction,
la quantité économique, les prix utilisés (prix source, prix médian et prix appliqué
avec la marge sur le prix), le débit de liquidités et les frais, les conversions qui le paient, et
la priorité, la limite et les minimums de sa route.
**Afficher la provenance** liste l'origine de chaque valeur, **Copié** ou **Manuel**,
avec la date et l'heure de la copie ou de votre saisie.

**Preuve et durées**, en haut du résultat, ouvre **Preuve et solveur** et y fait défiler.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-result-proof" alt="La section Preuve et solveur : les badges Résultat, Preuve et Arrêt ; la valeur exacte de chaque objectif, dans l'ordre, avec le bris d'égalité final ; le tableau des Étapes du solveur ; les Temps backend ; et Où le temps a été passé, une barre des phases du calcul">
</div>

Chaque chiffre provient de la comptabilité du backend ; l'interface n'additionne rien.
Avec le mode confidentialité activé (voir [Préférences utilisateur](../../settings/preferences.md)),
le résultat masque ce qui révélerait combien vous possédez : chaque montant (chiffres clés,
valeurs, soldes, montants des ordres, frais et coûts, et les valeurs d'objectif et de solveur
mesurées en argent, la **distance L2** incluse), chaque quantité, et les limites d'achat
d'une route (**Achat minimum**, **Achat obligatoire**, **Achat maximum**). Les montants
dans les problèmes listés lorsqu'un calcul n'a pas pu démarrer sont aussi masqués. Les prix
de marché, taux de change, pourcentages (cibles, parts, poids d'exposition, spreads, et
marges), incréments, priorités, dénombrements, et dates restent visibles, car ils ne disent rien
sur ce que vous possédez.

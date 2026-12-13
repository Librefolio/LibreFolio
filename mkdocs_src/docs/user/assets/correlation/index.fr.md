# 🧪 Onglet Corrélation

L'onglet **Corrélation** de la [page Actifs](../index.md) pose les questions de l'onglet Risque à une **sélection d'actifs** que vous composez — des actifs que vous détenez, des actifs que vous ne faites que suivre, ou les positions d'un courtier.

Ouvrez-le depuis **Actifs** dans la barre latérale, puis l'onglet **Corrélation** dans la barre d'outils. Une sélection n'a pas de pondérations : l'onglet affiche donc des pourcentages et des ratios, jamais des montants. Pour votre argent, voir l'[onglet Risque](../../dashboard/risk/index.md) du Tableau de bord.

Chaque question ci-dessous a sa propre page, avec ses outils et la façon de les lire.

---

## 🧺 Composer la sélection {: #building-the-selection }

La carte en haut répond à la question *quels actifs sont comparés ?* Chaque pastille correspond à un actif sélectionné, et l'onglet mémorise votre sélection dans ce navigateur.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-asset-picker" alt="Le panneau + ouvert par-dessus la carte de sélection : recherche, filtres Type et Devise, deux actifs cochés avec Ajouter 2, et, en lecture seule, les actifs qui ne peuvent pas être analysés sur la période, chacun avec sa raison" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Outils présentés**

- **Vérification d'éligibilité** — si un actif dispose de suffisamment de cours sur la période pour être analysé → [Qualité des données](../../../financial-theory/technical-analysis/risk-metrics/data-quality/index.md)

**Comment le lire**

- **Ajoutez des actifs avec le +**, retirez-en un avec son **×**, ou modifiez-en plusieurs d'un coup avec **Tout sélectionner**, **Tout désélectionner**, **Inverser** et **Mes actifs** — jusqu'à **100 actifs**.
- **Mes actifs** ouvre un menu : **Toutes mes positions**, ou un courtier précis sous **Par courtier**. Votre choix remplace la sélection par les actifs détenus le dernier jour de la période.
- **Le compteur** — *3 dans l'analyse, sur 42 analysables* — compte les actifs sélectionnés en cours d'analyse, parmi tous ceux qui pourraient l'être sur la période définie dans la barre d'outils.
- **Une pastille en pointillés** ne peut pas être analysée sur cette période : elle reste sélectionnée, mais hors des résultats. **Une pastille ambre** est analysée, avec un avertissement. Survolez ou touchez une pastille pour en lire la raison.
- **Si la période laisse certains actifs sans cours**, un bandeau ambre propose **Utiliser la période où tous ont des cours**, ce qui décale les dates de la page pour tous les inclure.

---

## 🕸️ Corrélation {: #correlation }

Lesquels des actifs sélectionnés évoluent ensemble.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-correlation" alt="La section Corrélation avec cinq actifs : la matrice triangulaire avec sa légende, les cinq boutons d'ordre et les badges type, secteur et région ; Les plus semblables associent RE Loan Roma à RE Loan Milano à 0,94, quasi identiques, et la liste Ceux qui se compensent est vide" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

La matrice, ses boutons d'ordre et les deux listes de paires : [Corrélation](matrix.md)

---

## 📉 À quel point chacun de ces actifs a-t-il souffert ? {: #how-much-did-each-hurt }

Les pertes de chaque actif, côte à côte.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-hurt-table" alt="Le tableau À quel point chacun de ces actifs a-t-il souffert ? : une ligne par actif avec Mauvais jour, Mauvais mois, Pire chute et sa durée, Sous le pic maintenant et Hausse jusqu'au pic" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Les colonnes et comment les lire : [À quel point chacun de ces actifs a-t-il souffert ?](hurt.md)

---

## 📈 Comment chacun a-t-il évolué ? {: #how-did-each-move }

Les meilleurs moments de chaque actif, et à quoi ressemblaient ses journées.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-move-table" alt="Le tableau Comment chacun a-t-il évolué ? : une ligne par actif avec Meilleur jour, Meilleurs 30 jours et Plus forte remontée avec leurs dates, Gains / pertes, Jours positifs et Semi-écart." style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Les colonnes et comment les lire : [Comment chacun a-t-il évolué ?](move.md)

---

## ⚖️ Combien chacun de ces actifs a-t-il payé pour son risque ? {: #what-did-each-pay }

Le risque face au rendement, actif par actif, et face à un indice de référence.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-risk-return" alt="Combien chacun de ces actifs a-t-il payé pour son risque ? avec le S&P 500 comme indice de référence : sa ligne colorée en tête du tableau, la ligne de période, et le graphique avec les cercles des actifs, le losange de l'indice de référence et la ligne pointillée" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Le tableau, le graphique et le [choix de l'indice de référence](paid.md#choosing-the-benchmark){: #choosing-the-benchmark } : [Combien chacun de ces actifs a-t-il payé pour son risque ?](paid.md)

---

## ⏮️ Et si… ? {: #what-if }

Un épisode passé, rejoué sur chaque actif.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-replay" alt="Et si… ? après Lancer le rejeu : l'encadré des actifs écartés, regroupés par raison, avec le bouton qui rejoue la période plus courte, au-dessus du tableau avec Rendement et Effet" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Choisir l'épisode et lire le résultat : [Et si… ?](what-if.md)

---

## 🚩 Avertissements et données manquantes {: #each-section-speaks-for-itself }

Lorsque quelque chose ne va pas avec les données, l'onglet le signale une seule fois, juste sous la carte de sélection, et nomme les résultats concernés.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-notice" alt="Haut de l'onglet Corrélation : la bannière de qualité des données repliée, l'avertissement Certains résultats sont partiels avec ses badges Mesures concernées, et la bannière ambre de la section Corrélation Indisponible pour les données sélectionnées" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Outils présentés**

- **Qualité des données** — cours et taux de change manquants ou obsolètes, et les résultats qu'ils rendent partiels → [Qualité des données](../../../financial-theory/technical-analysis/risk-metrics/data-quality/index.md)

**Comment le lire**

- **La bannière de qualité des données** liste ce qu'il faut corriger, chaque problème avec son action, comme **Synchroniser les cours** ou **Synchroniser les taux**. Cliquez dessus pour ouvrir la liste.
- **Une paire de devises sans chemin de taux de change** a son propre bouton **Ajouter une paire FX** dans cette bannière, comme dans l'[onglet Risque](../../dashboard/risk/index.md#notices) ; l'analyse se recalcule d'elle-même une fois les taux de la paire téléchargés.
- **L'avertissement** en dessous nomme les résultats **partiels** et leur cause. Un résultat partiel affiche tout de même ses chiffres : lisez-les en gardant cette cause à l'esprit.
- **La bannière ambre propre à une section** signifie qu'un résultat n'a pas du tout été obtenu, souvent parce que la période est trop courte : choisissez-en une plus longue, ou synchronisez les cours.
- **Et si… ?** signale ses propres problèmes à l'intérieur de sa section.

---

## 🔎 Bon à savoir {: #reading-the-numbers }

- **Une seule période pour tous les actifs.** Chaque chiffre couvre les mêmes jours pour chaque actif sélectionné, afin que les lignes puissent être comparées. Un actif à l'historique plus court raccourcit cette période pour tous, et leurs chiffres changent : c'est attendu → [Qualité des données](../../../financial-theory/technical-analysis/risk-metrics/data-quality/alignment.md#alignment-what-missing-data-actually-costs)
- **Une seule devise.** Les rendements sont mesurés dans votre **devise par défaut**, définie dans les [Préférences](../../settings/preferences.md) (celle par défaut de l'instance si vous n'en avez jamais choisi), variations des taux de change incluses.
- **Un tiret n'est pas un zéro.** Le chiffre n'a pas pu être mesuré pour cet actif sur cette période ; survolez-le ou touchez-le pour en lire la raison.
- **Le taux sans risque**, à côté de **Comparé à**, est le même que sur toutes les pages de risque : ce que c'est et ce qu'il change → [Taux sans risque](../../dashboard/risk/index.md#risk-free-rate)
- **Une autre page, un autre chiffre.** Une autre page ou une autre sélection mesure sur des jours différents : ne comparez des chiffres que lorsqu'ils couvrent la même période.

---

## 🔗 Voir aussi {: #related }

- 📋 **[Liste des actifs](../index.md)** — l'onglet Actifs, sa barre d'outils et sa plage de dates
- 🛡️ **[Onglet Risque du Tableau de bord](../../dashboard/risk/index.md)** — les mêmes questions, pour votre propre portefeuille
- 📊 **[Métriques de risque](../../../financial-theory/technical-analysis/risk-metrics/index.md)** — la théorie derrière chaque section de cet onglet
- 🛠️ **[Détails techniques](../../../developer/frontend/components/features/risk-lab/index.md)** — pour les développeurs : comment cet onglet fonctionne à l'intérieur

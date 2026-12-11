# 🧪 Onglet Corrélation

L'onglet **Corrélation** de la [page Actifs](../index.md) pose les mêmes questions à une **sélection d'actifs** que vous composez — des actifs que vous détenez, des actifs que vous ne faites que suivre, ou les positions d'un courtier. Ouvrez-le depuis **Actifs** dans la barre latérale, puis l'onglet **Corrélation** dans la barre d'outils. Une sélection n'a pas de pondérations : l'onglet affiche donc des pourcentages et des ratios, jamais des montants. Pour votre argent, voir l'[onglet Risque](../../dashboard/risk/index.md) du Tableau de bord.

Chaque bloc ci-dessous suit le même schéma : la question à laquelle il répond, une capture d'écran, ses outils et comment les lire.

- 🧺 **[Composer la sélection](#building-the-selection)** — quels actifs sont comparés
- 🕸️ **[Corrélation](matrix.md){: #correlation }** — lesquels évoluent ensemble
- 📉 **[À quel point chacun de ces actifs a-t-il souffert ?](hurt.md){: #how-much-did-each-hurt }** — les pertes de chacun
- 📈 **[Comment chacun a-t-il évolué ?](move.md){: #how-did-each-move }** — les meilleurs moments de chacun, et à quoi ressemblaient ses journées
- ⚖️ **[Combien chacun de ces actifs a-t-il payé pour son risque ?](paid.md){: #what-did-each-pay }**<span id="choosing-the-benchmark"></span> — le risque face au rendement
- ⏮️ **[Et si… ?](what-if.md){: #what-if }** — un épisode passé, rejoué
- 🚩 **[Avertissements et données manquantes](#each-section-speaks-for-itself)** — ce qui manquait aux données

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

## 🚩 Avertissements et données manquantes {: #each-section-speaks-for-itself }

Lorsque quelque chose ne va pas avec les données, l'onglet le signale une seule fois, juste sous la carte de sélection, et nomme les résultats concernés.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-notice" alt="Haut de l'onglet Corrélation : la bannière de qualité des données repliée, l'avertissement Certains résultats sont partiels avec ses badges Mesures concernées, et la bannière ambre de la section Corrélation Indisponible pour les données sélectionnées" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Outils présentés**

- **Qualité des données** — cours et taux de change manquants ou obsolètes, et les résultats qu'ils rendent partiels → [Qualité des données](../../../financial-theory/technical-analysis/risk-metrics/data-quality/index.md)

**Comment le lire**

- **La bannière de qualité des données** liste ce qu'il faut corriger, chaque problème avec son action, comme **Synchroniser les cours** ou **Synchroniser les taux**. Cliquez dessus pour ouvrir la liste.
- **Une paire de devises sans chemin de taux de change** a son propre bouton dans cette bannière, un par paire (infobulle **Ajouter une paire FX**) : il ouvre la fenêtre **Ajouter une nouvelle paire de devises** directement sur place, déjà préremplie avec cette paire, et l'analyse se recalcule d'elle-même une fois la paire enregistrée et ses taux téléchargés → [Ajouter une paire de devises](../../fx/add-pair.md)
- **L'avertissement** en dessous nomme les résultats **partiels** et leur cause. Un résultat partiel affiche tout de même ses chiffres : lisez-les en gardant cette cause à l'esprit.
- **La bannière ambre propre à une section** signifie qu'un résultat n'a pas du tout été obtenu, souvent parce que la période est trop courte : choisissez-en une plus longue, ou synchronisez les cours.
- **Et si… ?** signale ses propres problèmes à l'intérieur de sa section.

---

## 🔎 Bon à savoir {: #reading-the-numbers }

- **Une seule période pour tous les actifs.** Chaque chiffre couvre les mêmes jours pour chaque actif sélectionné, afin que les lignes puissent être comparées. Un actif à l'historique plus court raccourcit cette période pour tous, et leurs chiffres changent : c'est attendu → [Qualité des données](../../../financial-theory/technical-analysis/risk-metrics/data-quality/alignment.md#alignment-what-missing-data-actually-costs)
- **Une seule devise.** Les rendements sont mesurés dans votre **devise par défaut**, définie dans les [Préférences](../../settings/preferences.md) (celle par défaut de l'instance si vous n'en avez jamais choisi), variations des taux de change incluses.
- **Un tiret n'est pas un zéro.** Le chiffre n'a pas pu être mesuré pour cet actif sur cette période ; survolez-le ou touchez-le pour en lire la raison.
- **Le taux sans risque**, à côté de **Comparé à**, est ce que vous pourriez gagner sans prendre de risque : 0 % tant que vous ne le définissez pas, appliqué lorsque vous appuyez sur Entrée ou quittez le champ. Les ratios de Sharpe et de Sortino comptent le rendement au-dessus de ce taux ; **Gains / pertes** et la semi-déviation le prennent comme point de départ, et leurs phrases nomment le taux utilisé. C'est une seule valeur pour toutes les pages de risque. Le ⓘ à côté suggère où en lire un : le dernier rendement d'un bon du Trésor à court terme → [Ratio de Sharpe](../../../financial-theory/technical-analysis/risk-metrics/sharpe-ratio.md)
- **Une autre page, un autre chiffre.** Une autre page ou une autre sélection mesure sur des jours différents : ne comparez des chiffres que lorsqu'ils couvrent la même période.

---

## 🔗 Voir aussi {: #related }

- 📋 **[Liste des actifs](../index.md)** — l'onglet Actifs, sa barre d'outils et sa plage de dates
- 🛡️ **[Onglet Risque du Tableau de bord](../../dashboard/risk/index.md)** — les mêmes questions, pour votre propre portefeuille
- 📊 **[Métriques de risque](../../../financial-theory/technical-analysis/risk-metrics/index.md)** — la théorie derrière chaque section de cet onglet
- 🛠️ **[Détails techniques](../../../developer/frontend/components/features/risk-lab/index.md)** — pour les développeurs : comment cet onglet fonctionne à l'intérieur

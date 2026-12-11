# 🧪 Onglet Corrélation

L'onglet **Corrélation** de la [page Actifs](index.md) pose les mêmes questions à une **sélection d'actifs** que vous composez — des actifs que vous détenez, des actifs que vous ne faites que suivre, ou les positions d'un courtier. Ouvrez-le depuis **Actifs** dans la barre latérale, puis l'onglet **Corrélation** dans la barre d'outils. Une sélection n'a pas de pondérations : l'onglet affiche donc des pourcentages et des ratios, jamais des montants. Pour votre argent, voir l'[onglet Risque](../dashboard/risk.md) du Tableau de bord.

Chaque bloc ci-dessous suit le même schéma : la question à laquelle il répond, une capture d'écran, ses outils et comment les lire.

- 🧺 **[Composer la sélection](#building-the-selection)** — quels actifs sont comparés
- 🕸️ **[Corrélation](#correlation)** — lesquels évoluent ensemble
- 📉 **[À quel point chacun de ces actifs a-t-il souffert ?](#how-much-did-each-hurt)** — les pertes de chacun
- 📈 **[Comment chacun a-t-il évolué ?](#how-did-each-move)** — les meilleurs moments de chacun, et à quoi ressemblaient ses journées
- ⚖️ **[Combien chacun de ces actifs a-t-il payé pour son risque ?](#what-did-each-pay)** — le risque face au rendement
- ⏮️ **[Et si… ?](#what-if)** — un épisode passé, rejoué
- 🚩 **[Avertissements et données manquantes](#each-section-speaks-for-itself)** — ce qui manquait aux données

---

## 🧺 Composer la sélection {: #building-the-selection }

La carte en haut répond à la question *quels actifs sont comparés ?* Chaque pastille correspond à un actif sélectionné, et l'onglet mémorise votre sélection dans ce navigateur.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-asset-picker" alt="Le panneau + ouvert par-dessus la carte de sélection : recherche, filtres Type et Devise, deux actifs cochés avec Ajouter 2, et, en lecture seule, les actifs qui ne peuvent pas être analysés sur la période, chacun avec sa raison" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Outils présentés**

- **Vérification d'éligibilité** — si un actif dispose de suffisamment de cours sur la période pour être analysé → [Qualité des données](../../financial-theory/technical-analysis/risk-metrics/data-quality/index.md)

**Comment le lire**

- **Ajoutez des actifs avec le +**, retirez-en un avec son **×**, ou modifiez-en plusieurs d'un coup avec **Tout sélectionner**, **Tout désélectionner**, **Inverser** et **Mes actifs** — jusqu'à **100 actifs**.
- **Mes actifs** ouvre un menu : **Toutes mes positions**, ou un courtier précis sous **Par courtier**. Votre choix remplace la sélection par les actifs détenus le dernier jour de la période.
- **Le compteur** — *3 dans l'analyse, sur 42 analysables* — compte les actifs sélectionnés en cours d'analyse, parmi tous ceux qui pourraient l'être sur la période définie dans la barre d'outils.
- **Une pastille en pointillés** ne peut pas être analysée sur cette période : elle reste sélectionnée, mais hors des résultats. **Une pastille ambre** est analysée, avec un avertissement. Survolez ou touchez une pastille pour en lire la raison.
- **Si la période laisse certains actifs sans cours**, un bandeau ambre propose **Utiliser la période où tous ont des cours**, ce qui décale les dates de la page pour tous les inclure.

---

## 🕸️ Corrélation {: #correlation }

Cette section répond à la question *lesquels évoluent ensemble ?* — pour repérer les actifs qui constituent en réalité le même pari, et ceux qui amortissent les autres.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-correlation" alt="La section Corrélation avec cinq actifs : la matrice triangulaire avec sa légende, les cinq boutons d'ordre et les badges type, secteur et région ; Les plus semblables associent RE Loan Roma à RE Loan Milano à 0,94, quasi identiques, et la liste Ceux qui se compensent est vide" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Outils présentés**

- **Coefficient de corrélation (ρ)** — à quel point deux actifs ont évolué ensemble, de −1 (toujours en sens opposé) à +1 (toujours ensemble) → [Corrélation](../../financial-theory/technical-analysis/risk-metrics/correlation.md#interpretation)
- **Tri par similarité** — l'ordre par défaut : les actifs étroitement liés se retrouvent côte à côte, de sorte que les groupes redondants apparaissent en blocs → [Corrélation](../../financial-theory/technical-analysis/risk-metrics/correlation.md#why-the-matrix-answers-am-i-diversified)

**Comment le lire**

- **Un carré par paire** : bleu quand les deux actifs évoluent ensemble, rouge quand ils vont en sens opposé, gris quand ils évoluent indépendamment. Survolez-le ou touchez-le pour obtenir la valeur en toutes lettres.
- **Partez des deux listes** : **Les plus semblables** désignent les paires qui constituent presque la même exposition ; **Ceux qui se compensent** désignent celles qui s'amortissent mutuellement. Une liste vide est en soi un résultat. Cliquez sur une paire pour la retrouver dans la matrice.
- **Un tiret n'est pas un zéro** : la paire n'a pas pu être mesurée — historique trop court, ou cours qui n'a jamais bougé.
- **Les boutons d'ordre** réorganisent la matrice ; ils ne modifient jamais une valeur. Les cinq sont toujours présents — par similarité, type, secteur, région et nom ; celui pour lequel la sélection n'a pas de données est grisé, et le toucher en explique la raison : aucun type, secteur ou région connu pour ces actifs, ou leurs détails encore en cours de chargement ou non chargés — rechargez la page pour réessayer.
- **Au-dessus de la matrice**, une ligne de badges par type, secteur et région indique ce que contient la sélection, chaque groupe avec le nombre d'actifs qu'il couvre.

---

## 📉 À quel point chacun de ces actifs a-t-il souffert ? {: #how-much-did-each-hurt }

Cette section place chaque actif sur la même échelle de dommage : ses pires pertes sur la période, et de combien il reste encore sous son pic.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-hurt-table" alt="Le tableau À quel point chacun de ces actifs a-t-il souffert ? : une ligne par actif avec Mauvais jour, Mauvais mois, Pire chute et sa durée, Sous le pic maintenant et Hausse jusqu'au pic" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Outils présentés**

- **Mauvais jour** — la perte moyenne sur les 5 % de jours les plus mauvais (CVaR à 95 %) → [VaR conditionnelle](../../financial-theory/technical-analysis/risk-metrics/conditional-value-at-risk.md)
- **Mauvais mois** — la même chose sur de véritables périodes d'un mois → [VaR conditionnelle](../../financial-theory/technical-analysis/risk-metrics/conditional-value-at-risk.md)
- **Pire chute** — la plus profonde baisse depuis un pic ; *a duré N j* compte les jours jusqu'à ce que l'actif y revienne, ou jusqu'à la fin de la période → [Perte maximale](../../financial-theory/technical-analysis/risk-metrics/max-drawdown.md)
- **Sous le pic maintenant** — de combien il se situe sous son plus haut niveau de la période → [Repli actuel](../../financial-theory/technical-analysis/risk-metrics/current-drawdown.md)
- **Hausse jusqu'au pic** — le gain nécessaire pour y revenir : 20 % en dessous demande +25 % → [Ce qu'il faut pour revenir](../../financial-theory/technical-analysis/risk-metrics/current-drawdown.md#what-it-takes-to-get-back)

**Comment le lire**

- **Chaque colonne a son propre horizon**, d'un jour à la période entière : comparez les actifs dans une colonne, n'additionnez jamais les colonnes.
- **Pas un classement** : le tableau s'ouvre dans l'ordre de votre sélection. Cliquez sur un titre de colonne pour trier, ou survolez-le (sur téléphone, appuyez longuement) pour savoir ce qu'il mesure.
- **Sur une période courte**, **Mauvais jour** et **Mauvais mois** peuvent rester vides alors que les colonnes de repli sont remplies : ils demandent plus d'historique.

---

## 📈 Comment chacun a-t-il évolué ? {: #how-did-each-move }

Cette section est le revers de la précédente : pour chaque actif sélectionné, ses meilleurs moments sur la période et à quoi ressemblaient ses journées.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-move-table" alt="Le tableau Comment chacun a-t-il évolué ? : une ligne par actif avec Meilleur jour, Meilleurs 30 jours et Plus forte remontée avec leurs dates, Gains / pertes, Jours positifs et Semi-écart." style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Outils présentés**

- **Meilleur jour** — la meilleure journée de la période, avec sa date sous le chiffre → [Meilleur jour](../../financial-theory/technical-analysis/risk-metrics/return-shape.md#best-day)
- **Meilleurs 30 jours** — les meilleurs 30 jours que l'actif a réellement traversés, d'un jour à un autre, avec les dates : le pendant de **Mauvais mois**, lu sur les mêmes fenêtres d'un mois qui se chevauchent. Ce chiffre peut être négatif : un actif qui n'a fait que baisser a tout de même une meilleure période de 30 jours → [Meilleurs 30 jours](../../financial-theory/technical-analysis/risk-metrics/return-shape.md#best-30-days)
- **Plus forte remontée** — la plus forte hausse d'un point bas vers un point haut ultérieur, avec ses dates et sa durée : le pendant de **Pire chute** → [Plus forte remontée](../../financial-theory/technical-analysis/risk-metrics/return-shape.md#largest-rally)
- **Gains / pertes** — pour chaque euro perdu lors des mauvais jours, combien ont été gagnés lors des bons jours : *1,22×* signifie 1,22 gagné pour 1 perdu. Un mauvais jour est un jour sous votre taux sans risque, 0 % tant que vous n'en avez pas défini un → [Gains contre pertes (Omega)](../../financial-theory/technical-analysis/risk-metrics/omega-ratio.md)
- **Jours positifs** — la part des jours en gain ; un jour exactement à zéro ne compte pas → [Jours positifs](../../financial-theory/technical-analysis/risk-metrics/return-shape.md#positive-days)
- **Semi-écart** — la semi-déviation : l'ampleur des variations de l'actif à la baisse, sur une base annuelle, dans la même unité que la volatilité → [Déviation à la baisse](../../financial-theory/technical-analysis/risk-metrics/sortino-ratio.md#downside-deviation)

Quatre colonnes supplémentaires sont masquées au départ : ouvrez le sélecteur de colonnes dans l'en-tête de la section, à côté de l'icône du manuel, pour les afficher.

- **Jour moyen ±** — le jour de hausse moyen et le jour de baisse moyen → [Jour moyen](../../financial-theory/technical-analysis/risk-metrics/return-shape.md#average-day)
- **Série positive** — la plus longue suite de jours consécutifs en gain, avec ses dates → [Série positive](../../financial-theory/technical-analysis/risk-metrics/return-shape.md#positive-streak)
- **Sous le pic, moy.** — de combien l'actif se situait sous son plus haut niveau lors d'un jour moyen de la période : tout le temps passé sous un pic, pas seulement la pire chute. Un actif qui n'a jamais baissé affiche 0,0 % → [Sous le pic, en moyenne](../../financial-theory/technical-analysis/risk-metrics/return-shape.md#average-drawdown)
- **Jours extrêmes** — combien de fois plus souvent sont survenus des jours très amples, à la hausse comme à la baisse, qu'une courbe en cloche ne le prédirait : *1×* correspond à la courbe en cloche, *2,4×* signifie des queues plus épaisses → [Jours extrêmes](../../financial-theory/technical-analysis/risk-metrics/return-shape.md#extreme-days)

**Comment le lire**

- **Comparez les actifs dans une colonne**, n'additionnez jamais les colonnes : un jour, 30 jours et la période entière sont des horizons différents.
- **Pas un classement** : le tableau s'ouvre dans l'ordre de votre sélection. Cliquez sur un titre de colonne pour trier, ou survolez-le (sur téléphone, appuyez longuement) pour savoir ce qu'il mesure.
- **Un tiret en dit la raison.** Survolez-le ou touchez-le : un actif qui n'a jamais gagné sur la période n'a ni meilleur jour, ni jour de hausse moyen, ni série positive ; un actif sans jour perdant n'a pas de jour de baisse moyen ; un actif sans jour sous votre taux sans risque n'a pas de **Gains / pertes** ; un actif dont le cours n'a jamais bougé n'a pas de **Jours extrêmes**.
- **Un actif qui n'a jamais monté** affiche **0,0 %** sous **Plus forte remontée**, sans dates : un zéro mesuré, pas un chiffre manquant.
- **Sur une période courte**, **Plus forte remontée** et **Sous le pic, moy.** peuvent être les seuls chiffres renseignés : les autres colonnes demandent plus d'historique.
- **Les mêmes jours que le tableau ci-dessus.** Chaque chiffre est mesuré sur la même période que *À quel point chacun de ces actifs a-t-il souffert ?*, et le choix d'un indice de référence sous *Comparé à* ne modifie jamais ce tableau.

---

## ⚖️ Combien chacun de ces actifs a-t-il payé pour son risque ? {: #what-did-each-pay }

Cette section met le risque face à la récompense — l'ampleur des variations de chaque actif et ce qu'il a rapporté en moyenne par an — dans un tableau et un graphique. Avec un indice de référence choisi sous *Comparé à*, elle montre aussi comment chaque actif a évolué avec lui.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-risk-return" alt="Combien chacun de ces actifs a-t-il payé pour son risque ? avec le S&P 500 comme indice de référence : sa ligne colorée en tête du tableau, la ligne de période, et le graphique avec les cercles des actifs, le losange de l'indice de référence et la ligne pointillée" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Outils présentés**

- **Volatilité** — l'ampleur des variations des rendements, sur une base annuelle → [Volatilité](../../financial-theory/technical-analysis/risk-metrics/volatility.md)
- **Rend. ann.** — le *rendement annuel moyen* : le rendement moyen de la période, ramené à une année → [Annualisation observée](../../financial-theory/technical-analysis/risk-metrics/observed-annualization.md)
- **Sortino** — le rendement obtenu par unité de variation à la baisse → [Ratio de Sortino](../../financial-theory/technical-analysis/risk-metrics/sortino-ratio.md)
- **Sharpe** — le rendement obtenu par unité de volatilité → [Ratio de Sharpe](../../financial-theory/technical-analysis/risk-metrics/sharpe-ratio.md)
- **Bêta** — avec un indice de référence : l'ampleur du mouvement de l'actif lorsque l'indice bougeait → [Bêta et rendement actif](../../financial-theory/technical-analysis/risk-metrics/beta-active-return.md#interpretation)
- **Corrélation** — avec un indice de référence : à quel point les deux ont évolué ensemble → [Choix de l'indice de référence](../../financial-theory/technical-analysis/risk-metrics/benchmark-selection.md#interpretation)
- **Droite risque/rendement** — avec un indice de référence : la ligne pointillée tracée à travers lui sur le graphique → [La droite risque/rendement](../../financial-theory/technical-analysis/risk-metrics/benchmark-selection.md#the-risk-return-line)

**Comment le lire**

- **Pas un classement** : le tableau s'ouvre avec la ligne de l'indice de référence, puis votre sélection dans son propre ordre. Cliquez sur un titre de colonne pour trier.
- **La ligne sous le tableau** donne la période exacte qui sous-tend les chiffres, et précise quand elle est plus courte que la vôtre — généralement à cause d'un actif à l'historique plus court.
- **Sur le graphique**, plus à droite signifie plus de variation et plus haut signifie plus de rendement moyen ; l'indice de référence est le losange. Un cercle au-dessus de la ligne pointillée a été mieux rémunéré pour son risque que l'indice de référence. Cliquez sur une ligne ou un cercle pour mettre cet actif en évidence dans les deux.

!!! warning "Le rendement annuel moyen n'est pas le rendement que vous avez vécu"

    Sur un actif très volatil, le rendement réellement vécu est plus faible : ne lisez pas la hauteur d'un point comme ce que l'actif a rapporté. Il provient en outre des seuls cours — coupons et dividendes ne sont pas encore inclus.

### 🎯 Choisir l'indice de référence {: #choosing-the-benchmark }

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-benchmark-picker" alt="Le sélecteur Comparé à ouvert : recherche, filtres Type et Devise, les actifs utilisables, puis, en lecture seule, ceux qui ne le sont pas sur cette période, chacun avec sa raison" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- **Un seul indice de référence pour toutes les pages de risque** : votre choix sous *Comparé à* s'applique aussi au Tableau de bord et aux pages de risque du courtier et de l'actif, afin qu'elles restent comparables.
- **Sa ligne ouvre le tableau**, avec un tiret sous **Bêta** et **Corrélation** : l'indice de référence n'est pas comparé à lui-même. Il peut aussi faire partie de vos actifs sélectionnés.
- **Les actifs qui ne peuvent pas être mesurés sur la période** sont listés à part dans le sélecteur, en lecture seule. Un indice de référence figurant parmi eux reste choisi mais n'est pas utilisé tant que vous n'avez pas choisi une période qui lui convient.

---

## ⏮️ Et si… ? {: #what-if }

Cette section répond à la question *comment chacun de ces actifs a-t-il traversé un véritable épisode passé ?* — une crise intégrée ou une période de votre choix, rejouée avec les rendements réels. Cliquez sur son titre pour l'ouvrir. Seul le rejeu historique est proposé : un choc hypothétique ou une simulation nécessiterait des pondérations.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-replay" alt="Et si… ? après Lancer le rejeu : l'encadré des actifs écartés, regroupés par raison, avec le bouton qui rejoue la période plus courte, au-dessus du tableau avec Rendement et Effet" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Outils présentés**

- **Rejeu historique** — le rendement réel de chaque actif sur une période passée → [Rejeu historique](../../financial-theory/technical-analysis/risk-metrics/historical-replay/index.md)

**Comment le lire**

- **Choisissez un préréglage**, comme la *Crise financière mondiale*, ou définissez la **Période**, puis appuyez sur **Lancer le rejeu**. Modifier la sélection ou les dates de la page efface le résultat.
- **Le tableau** affiche le **Rendement** de chaque actif, du pire au meilleur, avec une barre : rouge pour une perte, vert pour un gain. Il n'y a pas de total : une sélection n'a pas de pondérations à additionner.
- **Les actifs sans cours aux extrémités de la période** sont écartés et listés au-dessus du tableau, avec la raison. Lorsque c'est possible, un bouton rejoue la période plus courte dans laquelle ils ont tous des cours.

---

## 🚩 Avertissements et données manquantes {: #each-section-speaks-for-itself }

Lorsque quelque chose ne va pas avec les données, l'onglet le signale une seule fois, juste sous la carte de sélection, et nomme les résultats concernés.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-notice" alt="Haut de l'onglet Corrélation : la bannière de qualité des données repliée, l'avertissement Certains résultats sont partiels avec ses badges Mesures concernées, et la bannière ambre de la section Corrélation Indisponible pour les données sélectionnées" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Outils présentés**

- **Qualité des données** — cours et taux de change manquants ou obsolètes, et les résultats qu'ils rendent partiels → [Qualité des données](../../financial-theory/technical-analysis/risk-metrics/data-quality/index.md)

**Comment le lire**

- **La bannière de qualité des données** liste ce qu'il faut corriger, chaque problème avec son action, comme **Synchroniser les cours** ou **Synchroniser les taux**. Cliquez dessus pour ouvrir la liste.
- **Une paire de devises sans chemin de taux de change** a son propre bouton dans cette bannière, un par paire (infobulle **Ajouter une paire FX**) : il ouvre la fenêtre **Ajouter une nouvelle paire de devises** directement sur place, déjà préremplie avec cette paire, et l'analyse se recalcule d'elle-même une fois la paire enregistrée et ses taux téléchargés → [Ajouter une paire de devises](../fx/add-pair.md)
- **L'avertissement** en dessous nomme les résultats **partiels** et leur cause. Un résultat partiel affiche tout de même ses chiffres : lisez-les en gardant cette cause à l'esprit.
- **La bannière ambre propre à une section** signifie qu'un résultat n'a pas du tout été obtenu, souvent parce que la période est trop courte : choisissez-en une plus longue, ou synchronisez les cours.
- **Et si… ?** signale ses propres problèmes à l'intérieur de sa section.

---

## 🔎 Bon à savoir {: #reading-the-numbers }

- **Une seule période pour tous les actifs.** Chaque chiffre couvre les mêmes jours pour chaque actif sélectionné, afin que les lignes puissent être comparées. Un actif à l'historique plus court raccourcit cette période pour tous, et leurs chiffres changent : c'est attendu → [Qualité des données](../../financial-theory/technical-analysis/risk-metrics/data-quality/alignment.md#alignment-what-missing-data-actually-costs)
- **Une seule devise.** Les rendements sont mesurés dans votre **devise par défaut**, définie dans les [Préférences](../settings/preferences.md) (celle par défaut de l'instance si vous n'en avez jamais choisi), variations des taux de change incluses.
- **Un tiret n'est pas un zéro.** Le chiffre n'a pas pu être mesuré pour cet actif sur cette période ; survolez-le ou touchez-le pour en lire la raison.
- **Le taux sans risque**, à côté de **Comparé à**, est ce que vous pourriez gagner sans prendre de risque : 0 % tant que vous ne le définissez pas, appliqué lorsque vous appuyez sur Entrée ou quittez le champ. Les ratios de Sharpe et de Sortino comptent le rendement au-dessus de ce taux ; **Gains / pertes** et la semi-déviation le prennent comme point de départ, et leurs phrases nomment le taux utilisé. C'est une seule valeur pour toutes les pages de risque. Le ⓘ à côté suggère où en lire un : le dernier rendement d'un bon du Trésor à court terme → [Ratio de Sharpe](../../financial-theory/technical-analysis/risk-metrics/sharpe-ratio.md)
- **Une autre page, un autre chiffre.** Une autre page ou une autre sélection mesure sur des jours différents : ne comparez des chiffres que lorsqu'ils couvrent la même période.

---

## 🔗 Voir aussi {: #related }

- 📋 **[Liste des actifs](index.md)** — l'onglet Actifs, sa barre d'outils et sa plage de dates
- 🛡️ **[Onglet Risque du Tableau de bord](../dashboard/risk.md)** — les mêmes questions, pour votre propre portefeuille
- 📊 **[Métriques de risque](../../financial-theory/technical-analysis/risk-metrics/index.md)** — la théorie derrière chaque section de cet onglet
- 🛠️ **[Détails techniques](../../developer/frontend/components/features/risk-lab/index.md)** — pour les développeurs : comment cet onglet fonctionne à l'intérieur

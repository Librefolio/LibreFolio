# 🧠 Export IA du portefeuille

Exportez l'ensemble de votre portefeuille, tel que le tableau de bord l'affiche, afin d'interroger une IA sur sa structure, sa performance, un plan d'investissement récurrent, vos moins-values fiscales, ou sur la manière de gérer son risque. Les options et la procédure de collage se trouvent dans la [vue d'ensemble de l'export IA](index.md).

---

## 📍 Où le trouver

Dans le **Tableau de bord**, sélectionnez **Export IA** dans la barre d'outils, à côté de **Actualiser**. Il s'ouvre d'abord sur **Plan d'investissement récurrent**.

L'export suit le [tableau de bord](../dashboard/index.md) :

- les courtiers que vous **possédez** avec une part supérieure à 0 %, restreints par le filtre de courtiers lorsqu'il est actif ; les courtiers partagés avec vous en tant qu'éditeur ou lecteur sont exclus. Lorsqu'un filtre est actif, le prompt nomme tout de même tous les courtiers que vous possédez, y compris ceux qui sont exclus (voir [Confidentialité](index.md#privacy)) ;
- **votre part** de chaque courtier, dans les positions, les liquidités et les lots FIFO : pour un courtier que vous codétenez à 50 %, l'export en compte la moitié. Le panneau [Analyse des lots FIFO](../dashboard/positions/lots.md) de l'application affiche quant à lui les montants complets du courtier ; ses lots et ceux de l'export peuvent donc différer ;
- la devise du tableau de bord, la date d'export correspondant au dernier jour de sa plage de dates.

Le bouton s'active une fois que le tableau de bord a chargé vos courtiers, et reste désactivé si vous n'en possédez aucun avec une part supérieure à 0 %.

---

## 📤 Données de l'export

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="ai-export" data-name="dialog-dataset" alt="Le panneau Export IA ouvert sur le tableau de bord : Exporter les données choisi, Vue d'ensemble et historique du portefeuille comme jeu de données, le niveau de détail Standard, la période IA de 3 mois et le bouton Copier l'export IA" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

| Choix | Ce que vous obtenez |
| :--- | :--- |
| **Vue d'ensemble et historique du portefeuille** | Positions, liquidités, allocations, performance, flux, revenus, coûts enregistrés, une synthèse FIFO économique, un contexte de marché compact par actif et le repli |
| **Historique des actifs du portefeuille** | Prix détaillés, rendements, indicateurs, états et événements pour chaque actif que vous détenez, avec leur couverture |

---

## 🎯 Analyses

Chaque analyse de cette page répond selon la forme courte décrite dans la [vue d'ensemble](index.md#short-answers) : d'abord la réponse, en une page environ, puis quelques questions de suivi qu'il vaut la peine de poser.

| Analyse | Ce que fait l'IA |
| :--- | :--- |
| **Plan d'investissement récurrent** | Planifie des investissements récurrents à partir de vos chiffres : où l'argent nouveau est le plus utile, en une seule fois ou par étapes, et le plan qui s'ensuit |
| **Rééquilibrage du portefeuille** | Mesure l'écart entre votre portefeuille et les cibles que vous indiquez, si un mouvement en vaut le coût maintenant, et comment procéder |
| **Performance du portefeuille et moteurs de marché** | Explique ce qui a déterminé votre résultat sur la période, avec des actualités datées qu'elle vérifie sur le web pour les mouvements qui comptent : utilisez une IA capable de faire des recherches sur le web |
| **Stratégies de compensation des moins-values** | Montre ce que vos lots FIFO représentent pour vos moins-values fiscales, demande ce dont elle a besoin, puis compare les options possibles |
| **Stratégies de protection** | Indique si protéger le portefeuille a du sens maintenant et, seulement dans ce cas, avec quelle protection, sur quelle partie et de quelle ampleur |
| **Régime de marché et gestion des risques** | Indique dans quelle phase se trouve la partie la plus exposée du portefeuille et quelle ligne de conduite en matière de gestion des risques a le plus de sens maintenant |

??? note "📅 Plan d'investissement récurrent — ce que l'IA va vous demander"

    L'IA part de vos données et de ce que vous lui indiquez, et il lui est demandé de ne pas deviner votre budget, votre objectif, votre horizon, vos cibles ou votre tolérance au risque à partir de vos chiffres.

    Lorsqu'une information manque, il lui est demandé de fournir tout de même un plan de référence fondé sur les hypothèses les plus prudentes et de préciser ce qu'elle a supposé. Elle pose ensuite jusqu'à cinq questions qui changeraient le plan : le montant disponible maintenant, votre objectif et votre horizon, votre réserve d'urgence, la plus forte baisse que vous pouvez supporter, et si les ventes sont autorisées.

    Elle compare l'investissement en une seule fois à l'investissement par étapes. Le nombre d'unités et les ordres sont laissés à l'allocateur PAC de LibreFolio (voir [ci-dessous](#calculate-it-in-librefolio)).

??? note "🧾 Stratégies de compensation des moins-values — elle demande d'abord, puis compare"

    Vos moins-values fiscales viennent de vous, jamais des données : une moins-value réalisée dans LibreFolio peut déjà avoir été utilisée, avoir expiré, ou ne pas être fiscalement retenue. Il est demandé à l'IA de ne pas deviner votre pays ou votre régime fiscal à partir de votre devise, de vos courtiers ou de votre langue.

    - **Sans vos moins-values fiscales**, la première réponse est courte : ce que montrent vos lots, une cartographie des positions qui comptent (en plus-value, qui pourrait absorber une moins-value ; en moins-value). Elle pose ensuite jusqu'à cinq questions : votre pays de résidence fiscale et votre régime ; chaque moins-value encore utilisable, avec son montant, son échéance et son courtier ; ce que vous souhaitez en faire ; les positions qui ne doivent pas être vendues ; les ventes déjà prévues cette année.
    - **Avec elles**, elle recherche sur le web les règles de votre pays qui déterminent la réponse, chacune avec sa source et sa date.
    - **Elle compare ensuite les options possibles** : laisser expirer les moins-values, réaliser des plus-values pour les utiliser, ou réaliser des moins-values à dessein lorsque tel est votre objectif. Pour chaque option, elle indique ce que celle-ci utilise ou crée, d'ici quelle date, ce que cela coûte et ce que cela change dans votre portefeuille.

    Les lots FIFO relèvent du calcul économique de LibreFolio, et non de votre situation fiscale légale : l'IA qualifie une position de candidate, jamais de déductible, et vous invite à confirmer les règles auprès de votre courtier ou d'un conseiller. Une économie d'impôt est une raison parmi d'autres, et laisser expirer une moins-value peut être l'option raisonnable.

??? note "🛡️ Stratégies de protection — les éléments de risque qu'elle contient"

    L'IA répond d'abord par oui ou par non : protéger a-t-il du sens maintenant ? Elle en juge à partir de l'ampleur de la baisse du portefeuille et de chaque position depuis leurs sommets, de leur tendance, de la part du portefeuille réellement exposée, de vos liquidités disponibles et de la volatilité actuelle du marché le plus proche de vos positions exposées, qu'elle recherche sur le web.

    Ce n'est que si la réponse est oui qu'elle indique quelle protection, sur quelle partie, de quelle ampleur et à quel coût par rapport à vos liquidités disponibles, en évaluant des mesures simples (allègement, constitution d'un matelas de liquidités, bandes de rééquilibrage) avant tout instrument de couverture, et uniquement des instruments proposés par vos propres courtiers.

    L'export contient les mesures de risque propres à LibreFolio :

    - la **part du risque du portefeuille** portée par chaque position, à côté de son poids ;
    - la **perte d'un mauvais mois** (niveau de confiance de 95 %, horizon de 30 jours) ;
    - les **positions qui évoluent ensemble** : les paires les plus corrélées et les moins corrélées.

    Toutes couvrent les 12 mois précédant la date de l'export, quelle que soit la période d'IA que vous choisissez. Le mauvais mois apparaît deux fois :

    - **sur les positions actuelles**, comme si vous les aviez toujours détenues : ce qu'un mauvais mois pourrait vous coûter maintenant ;
    - **sur l'historique du portefeuille**, avec les positions et les liquidités que vous aviez réellement chaque jour : ce que vous avez traversé.

    L'IA décide d'après la première. Une position dépourvue d'une série de prix exploitable est exclue des mesures sur les positions actuelles, et les données précisent laquelle.

    !!! example "Des actions achetées il y a deux mois"

        Vous n'aviez presque que des liquidités, puis vous en avez placé la majeure partie en actions il y a 60 jours. Sur votre historique, le mauvais mois est une perte de 0,7 % ; sur les positions actuelles, elle est de 5,8 %.

    L'[onglet Risque](../dashboard/risk/index.md) affiche celle de l'historique du portefeuille, sur la période du tableau de bord : son chiffre peut donc être différent.

??? note "🧭 Régime de marché et gestion des risques — la phase et la ligne de conduite"

    L'IA identifie le groupe de positions qui porte la majeure partie du risque du portefeuille et indique dans quelle phase il se trouve : complaisance ou euphorie, tendance haussière saine, correction précoce, vague de ventes avancée, rebond ou phase mixte.

    Elle donne les deux faits qui étayent le mieux cette phase et celui qui la contredit. Puis elle choisit l'une de quatre lignes de conduite, ainsi que les niveaux qui changeraient la réponse :

    - **ne rien faire** (aucune action tactique, option par défaut) ;
    - **rééquilibrer, ou définir des bandes de pondération** ;
    - **conserver des liquidités par étapes**, en les investissant par tranches à des niveaux fixés à l'avance ;
    - **couvrir** le groupe exposé (le choix de la couverture et de son ampleur relève des Stratégies de protection).

    L'export contient les mêmes mesures de risque que les Stratégies de protection et la **volatilité récente sur les 60 derniers jours** à côté de celle sur une période allant jusqu'à un an : pour chaque position, et pour le portefeuille à la fois sur les positions actuelles et sur son historique. L'IA lit la phase sur les positions actuelles, car l'historique bouge aussi lorsque vous achetez, vendez ou déposez.

    Les niveaux de marché tels que le VIX ne sont **pas** fournis par LibreFolio : l'IA les recherche sur le web, utilisez donc un assistant capable d'effectuer des recherches. À défaut, il est demandé à l'IA de le signaler dès sa première ligne et de qualifier la phase de provisoire.

    Cette analyse demande à l'IA des suggestions financières : avant sa préparation, LibreFolio affiche l'[avis d'acceptation](index.md#acceptance-notice).

---

## 🧮 Calculez-le dans LibreFolio {: #calculate-it-in-librefolio }

Certaines analyses comportent, après les données, une section **Calculez-le dans LibreFolio** qui oriente l'IA, et donc vous, vers les outils propres à LibreFolio. Elle est rédigée dans la langue de votre interface, avec les libellés que vous voyez dans l'application.

| Analyse | Renvoie vers |
| :--- | :--- |
| **Plan d'investissement récurrent** | L'[allocateur PAC](../tools/pac-allocator/index.md), avec les valeurs à saisir étape par étape. Il est demandé à l'IA de ne pas calculer elle-même les unités et les ordres |
| **Rééquilibrage du portefeuille** | Le [rééquilibreur de portefeuille](../tools/portfolio-rebalancer/index.md), avec les valeurs à saisir étape par étape et le réglage de fidélité aux cibles adapté au plan |
| **Régime de marché et gestion des risques** | En bref, le rééquilibreur de portefeuille, l'allocateur PAC et l'analyse Stratégies de protection : leurs noms et où les trouver. L'IA ne vous oriente que vers l'outil dont sa ligne de conduite a besoin |

Les autres analyses ne comportent aucun renvoi.

---

## 🔗 Voir aussi

- 🧠 **[Vue d'ensemble de l'export IA](index.md)** — options, collage et confidentialité
- 📊 **[Tableau de bord](../dashboard/index.md)** — le périmètre suivi par cet export
- 🛠️ **[Outils](../tools/index.md)** — l'allocateur PAC et le rééquilibreur de portefeuille

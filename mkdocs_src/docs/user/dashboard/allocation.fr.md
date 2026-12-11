# 🥧 Onglet Allocation

L'onglet **Allocation** du [Tableau de bord](index.md) répond à une question : **où suis-je exposé, en ne regardant qu'une partie de mon portefeuille ?** Vous gardez les classes qui vous intéressent, vous retirez ce que vous ne voulez pas compter, et l'onglet montre comment cette partie se répartit par secteur, zone, type ou actif. Il se situe entre **Positions** et **Risque**, et chaque page de courtier possède le même onglet pour ce courtier seul.

- 🧮 **[Les trois encadrés](#three-boxes)** — ce qu'est le 100 %, ce que le filtre laisse de côté, ce qui est exclu
- 🎚️ **[Filtres](#filters)** — classes, ce qu'il faut retirer du 100 %, actifs individuels
- 🔀 **[Dimensions et vues](#dimensions-and-views)** — secteur, zone, type ou actif ; maintenant ou dans le temps
- 📋 **[Le tableau](#table)** — les tranches, les actifs qui les composent, ce qui est exclu
- 🧩 **[La matrice Classe × dimension](#matrix)** — où se situe la sélection dans le portefeuille global
- 📌 **[Bon à savoir](#good-to-know)** — périmètre, confidentialité, ce qui est mémorisé

Pour un aperçu rapide de votre allocation dans l'onglet Vue d'ensemble, voir le [Panneau Allocation](charts/allocation-panel.md) : son badge **Analyser** ouvre cet onglet. La carte d'allocation de l'onglet [Positions](positions/index.md) porte le même badge et ouvre cet onglet sur la dimension **Actif**.

<div class="screenshot-container" style="max-width: 900px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="allocation-tab" alt="L'onglet Allocation : les trois encadrés en haut (Base du 100 %, Hors filtre, Exclu du 100 %), les filtres à côté du graphique, le diagramme en anneau avec la base en son centre, et le tableau des tranches en dessous" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🧮 Les trois encadrés {: #three-boxes }

Chaque euro de votre valeur nette tombe exactement dans l'un des trois endroits, et les trois encadrés en haut de l'onglet les affichent :

| Encadré | Ce qu'il contient |
|-----|---------------|
| **Base du 100 %** | La partie que vous examinez : le montant que le graphique et le tableau répartissent en tranches, avec sa part du portefeuille global et une barre qui la dessine. |
| **Hors filtre** | Ce que votre filtre de classes laisse de côté : chaque actif d'une classe que vous avez désactivée et vos liquidités lorsque la classe **Liquidités** est désactivée, listés classe par classe. |
| **Exclu du 100 %** | Ce que vous avez retiré vous-même (un actif entier, ou la partie **Sans donnée** ou **Autre** des tranches) et deux montants que LibreFolio ne peut pas placer dans la dimension courante, chacun avec sa raison. |

**Base + Hors filtre + Exclu du 100 % = votre valeur nette** au dernier jour de la période, le même chiffre que celui de la [carte KPI](kpi-cards.md) Valeur nette. Sans filtre activé, la base est le portefeuille entier et les deux autres encadrés indiquent *Rien*.

Les deux montants que LibreFolio ne peut pas placer sont des lignes fixes, pas des choix :

- **Titres en transit entre courtiers** — les unités qui ont quitté un courtier et ne sont pas encore arrivées chez l'autre n'ont pas d'actif ce jour-là, donc pas de secteur, de zone ni de type. Elles sont toujours affichées comme exclues.
- **Les liquidités n'ont pas de pays** — dans la dimension **Zone**, les liquidités n'appartiennent à aucun pays ; lorsque la classe **Liquidités** est activée, elles sont donc affichées comme exclues.

Sur un téléphone, les trois encadrés n'en font qu'un : la base, sa barre, et une ligne avec les deux autres montants.

---

## 🎚️ Filtres {: #filters }

<div class="screenshot-container" style="max-width: 420px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="allocation-filters" alt="Le panneau de filtres avec ses trois panneaux repliables : Classes, avec un interrupteur et un montant pour chaque classe ; Hors du 100 %, avec les interrupteurs Non classé et Autre ; et Actifs inclus, avec un interrupteur pour chaque actif" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Sur un grand écran, les filtres forment une colonne à côté du graphique ; sur un téléphone, ils s'ouvrent depuis le bouton **Filtres** au-dessus de celui-ci, avec le nombre de choix actifs sur le bouton, et chaque choix apparaît aussi sous forme de puce que vous pouvez retirer d'un clic. Chaque modification recalcule tout l'onglet.

### 🏷️ Classes {: #filters-classes }

Une **classe** correspond à ce qu'un actif *contient*, et non à l'étiquette qu'il porte : un ETF d'actions compte comme **Actions**, un ETF d'obligations comme **Obligations**, et ainsi de suite pour les matières premières, l'immobilier et les cryptomonnaies. Un ETF sans contenu déclaré reste sous **ETF**, et vos liquidités relèvent des **Liquidités**. Seules les classes que vous détenez sur la période sont listées, chacune avec son total au dernier jour et un interrupteur ; le compteur en haut indique combien sont conservées.

**Deux niveaux.** Une classe qui contient plus d'un type d'actif s'ouvre d'un clic : en dessous, chaque type avec son montant et son propre interrupteur — **Actions** s'ouvre sur *ETF d'actions* et *Action*, **Biens immobiliers** sur *ETF immobilier* et *Crowdfunding immobilier*.

- L'interrupteur d'une **classe** active ou désactive tous ses types, et une classe activée prend aussi les types que vous achèterez plus tard.
- Lorsque seule une partie de ses types est activée, la classe est **mixte** : son interrupteur est à mi-position, avec un tiret. Un clic depuis cet état l'active entièrement.

Le même interrupteur figure sur le titre de chaque panneau, pour tout ce que le panneau liste.

### ❔ Non classé {: #filters-outside }

La partie des tranches qui ne dit rien de votre portefeuille. Tout est activé au départ ; désactivez une entrée pour la retirer de la base, là où la dimension courante la place :

| Entrée | Ce qu'elle est | Où elle existe |
|-------|------------|-----------------|
| **Sans donnée** | La source ne fournit pas le secteur, le pays ou le type | Secteur, Zone et Type |
| **Autre** | La source indique elle-même « Autre » | Secteur uniquement |

Le panneau n'affiche que les entrées qui existent dans la dimension que vous consultez, et se masque lorsqu'il n'y en a aucune (la dimension **Actif** n'en a aucune). **Liquidités** ne se trouve pas ici : c'est une classe, activée et désactivée avec les autres.

### 🔎 Actifs inclus {: #filters-assets }

Chaque actif des types qui sont activés, avec un interrupteur : en désactiver un retire l'actif entier de la base, et sa valeur passe dans **Exclu du 100 %**. Au-delà de 10 actifs, une zone de recherche vous permet d'en trouver un par nom ou par ticker, et l'interrupteur du titre du panneau agit alors sur les actifs affichés.

**Retirer les filtres** remet tout en place. Vos choix sont mémorisés pour chaque page : le Tableau de bord et chaque page de courtier ont les leurs, si bien qu'une sélection faite sur un courtier ne modifie jamais un autre. La première fois que vous ouvrez une page, elle affiche le portefeuille entier.

---

## 🔀 Dimensions et vues {: #dimensions-and-views }

**Regrouper par** choisit ce par quoi les tranches se répartissent, avec un bouton pour chaque dimension et son icône. Les noms restent à côté des icônes tant qu'ils tiennent ; sur un téléphone étroit, seules les icônes restent, et s'arrêter sur l'une d'elles, ou un appui long, affiche son nom.

| Dimension | Tranches |
|-----------|--------|
| **Secteur** | Secteurs d'activité, avec **Liquidités** pour vos liquidités |
| **Zone** | Pays, dessinés sur une carte du monde colorée selon la sélection : une ligne sous la carte explique ce que signifient les couleurs (100 % correspond à la base). Les liquidités n'ont pas de pays et constituent une ligne exclue fixe |
| **Type** | Les types d'actifs que vous détenez, plus **Liquidités** |
| **Actif** | Une tranche par actif |

L'onglet s'ouvre sur **Secteur** et **Maintenant** ; la dimension et la vue ne sont pas mémorisées, seuls les filtres le sont.

- **Maintenant** — la répartition au dernier jour de la période : un anneau avec la base inscrite en son centre, ou la carte pour **Zone**. Survoler une tranche affiche son pourcentage et son montant.
- **Historique** — la même sélection sur la période, dessinée en paliers : chaque tranche conserve sa valeur jusqu'au changement suivant. Pratique pour voir comment la partie que vous avez choisie a évolué. Si la sélection ne contenait rien sur la période, l'onglet l'indique.

Lorsque les résultats ont la place pour les deux graphiques — environ 670 pixels : un grand écran, ou une tablette tenue à la verticale, où les filtres se trouvent derrière le bouton **Filtres** — **Maintenant** et **Historique** sont dessinés côte à côte et les deux boutons qui permettent de basculer entre eux disparaissent. Sur un ordinateur portable, la colonne de filtres occupe une partie de cet espace, si bien qu'un écran jusqu'à environ 1300 pixels de large ne garde qu'un graphique. L'historique peut arriver un moment après l'anneau. Sur un écran plus étroit, il y a un graphique et les boutons, et la vue choisie revient lorsque la fenêtre se rétrécit à nouveau.

Si la base est nulle ou négative, aucune part ne peut être calculée et l'onglet l'indique au lieu de dessiner des tranches égales. Un solde de trésorerie négatif (un découvert) ne peut pas non plus être dessiné sur l'anneau : une note affiche son montant, qui reste dans le tableau.

---

## 📋 Le tableau {: #table }

Sous le graphique, une ligne par tranche, de la plus grande à la plus petite :

| Colonne | Ce qu'elle affiche |
|--------|---------------|
| *La dimension* | Le secteur, le pays, le type ou l'actif |
| **Montant** | La valeur de la tranche |
| **% de la sélection** | Sa part de la base : cette colonne totalise 100 % |
| **% du portefeuille** | Sa part du portefeuille global : cette colonne totalise la part de la base |
| **Actifs** | Combien d'actifs composent la tranche |

Cliquez sur une ligne pour ouvrir les actifs qui la composent, chacun avec son montant et sa part de la tranche ; cliquez à nouveau pour la refermer.

**Trouver une tranche dans le tableau.** Double-cliquez (ou appuyez deux fois) sur un pays de la carte, ou sur une tranche de l'anneau, et le tableau ouvre sa ligne. Dans l'autre sens, en passant la souris sur une ligne, son pays ou sa tranche est dessiné comme si la souris était dessus.

- **Colonnes.** Faites glisser le bord d'un en-tête pour élargir ou rétrécir une colonne ; le bouton en forme d'œil au-dessus du tableau masque les colonnes et modifie leur ordre. Votre disposition est mémorisée, identique sur le Tableau de bord et sur chaque page de courtier.
- **Noms longs** défilent d'eux-mêmes lorsqu'ils ne tiennent pas.
- **La ligne d'un actif** — un actif sous une tranche, un actif de la dimension **Actif**, un actif que vous avez exclu — possède un menu (**⋮**, ou clic droit) : **Voir l'actif** ouvre sa page.

Ce qui est exclu reste en bas, barré et sans part : les actifs et les catégories que vous avez retirés, puis les lignes fixes (**Les liquidités n'ont pas de pays**, **Titres en transit entre courtiers**).

---

## 🧩 La matrice Classe × Dimension {: #matrix }

Sous le tableau, une grille avec une ligne par classe et une colonne par catégorie de la dimension choisie plus haut : **Secteur** ou **Zone**. Il n'y a pas de matrice pour **Type** et **Actif**, où chaque catégorie n'appartient qu'à une seule classe.

<div class="screenshot-container" style="max-width: 900px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="allocation-matrix" alt="La matrice Classe par Secteur à la première ouverture : une ligne pour chaque classe, une colonne pour chaque secteur, chaque cellule affichant sa part du portefeuille global dans une teinte proportionnelle à son poids, avec les cellules conservées par la sélection encadrées" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- Chaque cellule est une **part du portefeuille global**, quels que soient les filtres ; un point signifie que la cellule est vide. La teinte ne fait que représenter le poids de la cellule par rapport à la plus lourde.
- Les **cellules encadrées** constituent la sélection : les classes activées, en tout ou en partie, dans les colonnes que vous n'avez pas retirées. Vous voyez ainsi où se situe votre sélection dans l'ensemble.
- **Cliquez sur une cellule** (ou sur un nom de classe) pour ne conserver que cette classe ; cliquez à nouveau sur la même classe pour les rétablir toutes.
- **Cliquez sur la colonne Sans donnée ou Autre** pour la retirer du 100 %, et cliquez à nouveau pour la remettre.
- Ce qui n'a pas de colonne — les liquidités dans la géographie, les titres en transit — est listé sous la grille, si bien que la grille et cette ligne totalisent votre valeur nette.

La matrice est affichée sous le tableau dans **Maintenant** comme dans **Historique**.

---

## 📌 Bon à savoir {: #good-to-know }

- **Périmètre.** L'onglet du Tableau de bord couvre vos courtiers détenus à votre quote-part de propriété, sur la plage de dates, le filtre de courtiers et la devise du Tableau de bord. La page d'un courtier le compte **en entier**, quelle que soit votre quote-part, comme le reste de sa page. Voir [Partage de courtier](../brokers/sharing.md).
- **La période.** La répartition est celle du **dernier jour** de la période ; les listes de classes et d'actifs couvrent chaque actif détenu un jour quelconque de la période, si bien qu'un actif vendu entre-temps peut encore être listé (avec un montant nul).
- **Confidentialité.** L'interrupteur de confidentialité masque tous les montants, y compris celui au centre de l'anneau ; les pourcentages restent visibles.
- **Actualisation.** Le bouton **Actualiser** de la page recalcule aussi cet onglet.
- **D'où viennent les chiffres.** Chaque montant et chaque pourcentage est calculé par le backend à partir des mêmes chiffres que le reste du Tableau de bord ; l'onglet ne fait que les dessiner.

!!! note "Pas un conseil financier"

    L'onglet décrit la composition de votre portefeuille. Il ne vous dit pas quoi acheter, vendre ni rééquilibrer.

---

## 🔗 Voir aussi {: #related }

- 📊 **[Tableau de bord](index.md)** — les autres onglets, la plage de dates, la devise et le filtre de courtiers
- 🥧 **[Graphiques](charts/allocation-panel.md)** — le Panneau Allocation de la Vue d'ensemble, avec son badge **Analyser**
- 🔍 **[Positions et analyse](positions/index.md)** — les positions derrière les tranches
- 🏦 **[Courtiers](../brokers/index.md)** — la page de chaque courtier, avec son propre onglet Allocation

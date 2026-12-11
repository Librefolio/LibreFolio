# 📊 Tableau de bord

Le tableau de bord est le **centre de commande de votre portefeuille** — un écran unique qui vous indique ce que vaut votre portefeuille, quelles sont ses performances et comment votre argent est réparti.

<div class="lf-screenshot-carousel" data-carousel="carousel-dashboard-main" data-carousel-interval="6000" data-show-titles="true" style="margin: 1rem 0 2rem 0;">
  <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="dashboard" data-name="main" data-title="📈 Vue principale (absolue)" alt="Tableau de bord — mode absolu">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="main-pct" data-title="📈 Vue principale (pourcentage)" alt="Tableau de bord — mode pourcentage">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="allocation-type-now" data-title="📊 Allocation" alt="Tableau de bord — Allocation">
</div>

## 🗂️ Disposition en onglets

L'interface du tableau de bord est organisée en cinq onglets principaux, vous permettant de passer entre différents niveaux de détail :

1. **Vue d'ensemble** (par défaut) : indicateurs clés, soldes de trésorerie et graphiques visuels de votre portefeuille.
2. **[Positions](positions/index.md)** : positions ouvertes, poids et analyse détaillée des lots fiscaux (FIFO).
3. **[Allocation](allocation.md)** : où vous êtes exposé, en ne regardant qu'une partie de votre portefeuille : filtres par classe, actif et catégorie d'exposition, un graphique ou une carte, un tableau et une matrice classe par dimension.
4. **[Risque](#risk-tab)** : le panneau **Risque du portefeuille**, qui répond à cinq questions sur le risque de votre portefeuille.
5. **Transactions** : les opérations de la plage de dates et du périmètre de courtiers sélectionnés, sous forme de liste paginée qui fonctionne comme l'onglet Transactions d'un courtier : **Rapports importés**, **Voir dans les transactions**, les colonnes, **Importer** et **Ajouter une transaction** au-dessus, les actions de ligne et la barre de sélection, et le crayon dans la visionneuse d'une transaction (double-cliquez sur une ligne ; sur téléphone, appuyez longuement dessus puis choisissez **Voir**). Avec un seul courtier dans le filtre, **Importer** et **Ajouter une transaction** démarrent sur celui-ci ; avec plusieurs, vous choisissez le courtier dans le formulaire. **Rapports importés** affiche une section par courtier du filtre. Un transfert d'actif associé à un courtier auquel vous n'avez qu'un accès en lecture n'a pas de case à cocher. Voir [Transactions](../transactions/index.md) pour le guide complet.

---

## 📈 Onglet Vue d'ensemble

L'onglet Vue d'ensemble est la page d'accueil par défaut. Il est structuré en sections comme suit :

| Section | Description |
|---------|-------------|
| **[Cartes KPI](kpi-cards.md)** | Synthèse de la valeur nette, du P&L période et des indicateurs de taux de rendement. |
| **Soldes de trésorerie** | Soldes liquides regroupés par devise dans le périmètre de courtiers actif. |
| **[Graphique de croissance](charts/growth.md)** | Valeur du portefeuille dans le temps, en trois vues : valeurs absolues (Abs), taux de rendement (%) et argent réellement gagné (P&L). |
| **[Panneau d'allocation](charts/allocation-panel.md)** | Graphiques en anneau et graphiques historiques empilés, regroupés par type, secteur, zone ou actif. |

### 🪙 Soldes de trésorerie

Juste sous les cartes KPI, le panneau **Soldes de trésorerie** affiche votre trésorerie liquide totale agrégée par devise. Par exemple, si vous détenez des USD chez le courtier A et des EUR chez le courtier B, les deux soldes sont affichés côte à côte.

Lorsque vous appliquez un filtre de courtiers, les soldes de trésorerie se mettent à jour automatiquement pour ne refléter que les liquidités détenues chez les courtiers sélectionnés.

---

## 🛡️ Onglet Risque {: #risk-tab }

L'onglet Risque contient le panneau **Risque du portefeuille**, qui répond à cinq questions sur le risque de votre portefeuille : **Combien cela peut-il me coûter ?**, **Comment évolue-t-il ?**, **Suis-je aussi diversifié que je le pense ?**, **Suis-je payé pour ce risque ?** et **Et si… ?** Il couvre chaque courtier que vous possédez avec une part supérieure à 0 %, ou uniquement les courtiers que le filtre de courtiers conserve, et suit la plage de dates et la devise cible du tableau de bord : lorsqu'un filtre est actif, un sous-titre indique que le risque est celui de ce sous-ensemble de courtiers. Voir [Onglet Risque](risk/index.md) pour les blocs et les outils qu'ils affichent.

---

## 🎛️ Plage de dates, filtres et export IA

En haut à droite du tableau de bord, plusieurs contrôles vous permettent de personnaliser votre vue :

- **Plage temporelle** — des préréglages de **1W** à **All**, ou une plage personnalisée via le sélecteur de dates.
- **Filtre de courtiers** — filtre les indicateurs sur un ou plusieurs courtiers spécifiques, sur chaque onglet, Risque inclus.
- **Devise cible** — convertit dynamiquement tous les actifs et soldes de trésorerie en une seule devise sélectionnée pour une vue agrégée. La liste propose votre devise par défaut et les devises de vos paires FX configurées — les deux extrémités de chaque paire. Une devise qu'une [route en chaîne](../fx/add-pair.md) ne fait que traverser n'est pas proposée : la synchronisation d'une chaîne ne stocke que le taux de sa propre paire, donc LibreFolio n'a aucun taux pour convertir vers cette devise. Pour rendre une devise disponible, donnez-lui sa propre paire : choisissez **Créer un forex…** en bas de la liste, ou cochez **Créer aussi les paires intermédiaires** lorsque vous ajoutez une paire via une route en chaîne.
- **Export IA** (:material-brain:) — ouvre un export vers le presse-papiers. Choisissez **Exporter les données** pour les seuls faits sélectionnés, ou **Demander une analyse** pour les faits plus une question ciblée et une structure de réponse, puis sélectionnez le **niveau de détail** (Compact, Standard ou Complet). L'instantané côté backend suit le filtre de courtiers, la plage de dates et la devise cible en vigueur ; LibreFolio ne contacte aucun service d'IA. Voir [Export IA du portefeuille](../ai-export/portfolio.md) ou la [présentation de l'Export IA](../ai-export/index.md).

La plage temporelle, le filtre de courtiers et la devise cible restent tels que vous les avez définis pour le reste de votre session dans cet onglet de navigateur — un rechargement de page les conserve aussi — et sont réinitialisés lorsque vous vous déconnectez. La plage temporelle est partagée avec les autres pages qui en ont une (les pages Actifs et FX, leurs pages de détail et la page de chaque courtier), donc un changement effectué là-bas apparaît ici aussi. À côté d'**Export IA**, le bouton **Actualiser** (:material-refresh:) recalcule tout à la demande : voir [Revenir et actualiser](#coming-back-and-refreshing).

!!! tip "Le périmètre compte"

    Lorsque vous filtrez sur un seul courtier, les virements *vers d'autres courtiers* deviennent des flux externes pour ce périmètre. Cela affecte les calculs du [Capital versé](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital/index.md) et du [P&L](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl/index.md).

!!! note "Le partage affecte ces chiffres"

    Le tableau de bord ne compte que les courtiers que vous **possédez** avec une part supérieure à 0 %, et chaque montant qui en provient est **mis à l'échelle de votre part de propriété** : un Propriétaire avec une part de 50 % voit la moitié de la valeur, des revenus et du P&L de ce courtier comptés dans les totaux. Les courtiers où vous êtes **Éditeur** ou **Lecteur** — rôles qui impliquent toujours une part de 0 % par règle — sont exclus, comme ceux que vous possédez avec une part de 0 % : ils sont absents des totaux, du filtre de courtiers, de l'onglet Positions (vue Période et panneau des lots inclus), de l'onglet Risque et de l'onglet Transactions. Vous les voyez sur leur propre page de courtier, qui compte le courtier **en entier** pour chaque rôle. Voir [Partage de courtier](../brokers/sharing.md) pour les détails.

La page d'un courtier est ce même tableau de bord sur un seul courtier, avec l'onglet **Info** propre à ce courtier : voir [La page d'un courtier est le tableau de bord sur un seul courtier](../brokers/index.md#broker-page-is-dashboard).

---

## 🔄 Revenir et actualiser {: #coming-back-and-refreshing }

Revenez au tableau de bord — depuis la barre latérale, ou avec le bouton retour **←** d'une page d'actif — et il affiche aussitôt ce qu'il affichait quand vous l'avez quitté : les cartes KPI, les graphiques, l'onglet Positions avec sa vue Période et le panneau [Analyse des lots FIFO](positions/lots.md), et l'onglet Risque. Il n'y a aucun espace réservé de chargement, et les chiffres KPI apparaissent directement à leur valeur au lieu de compter à partir de zéro. Si vous avez modifié la plage temporelle sur une autre page entre-temps, le tableau de bord s'ouvre sur cette plage à la place.

- **Si rien n'a changé entre-temps**, c'est tout : LibreFolio ne recalcule rien.
- **Si quelque chose a changé** — par exemple une transaction ; des prix, des taux ou des événements saisis à la main ou apportés par une synchronisation ; un actif modifié ou fusionné ; un changement sur l'un de vos courtiers ou sur votre accès à celui-ci ; ou le prix live qu'une page d'actif vérifie pendant qu'elle est ouverte — les anciens chiffres restent à l'écran pendant que LibreFolio recalcule en arrière-plan, puis les nombres passent aux nouvelles valeurs. Une synchronisation de prix ou de taux qui n'a rien apporté de nouveau n'est pas un changement.

Le bouton **Actualiser** recalcule tout, même quand rien n'a changé : les chiffres, la vue Période, le panneau des lots et l'onglet Risque. Ce que vous voyez reste à l'écran pendant ce temps.

Si un recalcul échoue, les chiffres déjà à l'écran restent et un message vous en informe. Sur l'onglet Risque, cela ne vaut que pour les chiffres de la période et de la devise que vous consultez : si vous passez à une période ou à une devise pour laquelle l'onglet n'a pas encore de chiffres et que le calcul échoue, il affiche *Les données de risque n'ont pas pu être chargées.* à la place de ses niveaux, plutôt que les chiffres de votre choix précédent.

---

## 🌡️ Bannière de qualité des données {: #data-quality-banner }

Quand un prix ou un taux de change manque ou est ancien à la date de fin, une bannière au-dessus des cartes KPI indique quels actifs ou quelles paires sont concernés, et comment y remédier : [Bannière de qualité des données](data-quality.md).

---

## 🔗 Dans cette section

- 💰 **[Cartes KPI](kpi-cards.md)** — La valeur nette, le P&L période et les rendements expliqués
- 📊 **[Graphiques](charts/index.md)** — Le graphique de croissance et le panneau d'allocation expliqués
- 🌡️ **[Bannière de qualité des données](data-quality.md)** — prix et taux manquants ou anciens, et que faire
- 🔍 **[Positions et analyse](positions/index.md)** — Positions ouvertes, vues tableau vs carte, et analyse détaillée des lots fiscaux FIFO.
- 🥧 **[Allocation](allocation.md)** — Filtrez votre portefeuille et voyez où cette partie est exposée, par secteur, zone, type ou actif.

## 🔗 Théorie associée

- **[NAV / Valeur nette](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/nav.md)**
- **[Valeur comptable](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/book-value.md)**
- **[P&L période](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl/index.md)**
- **[Capital versé et P&L total](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital/index.md)**
- **[Présentation des indicateurs de performance](../../financial-theory/technical-analysis/performance-metrics/index.md)**

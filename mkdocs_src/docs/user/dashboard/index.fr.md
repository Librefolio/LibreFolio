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
2. **[Positions et analyse](positions.md)** : positions ouvertes, poids et analyse détaillée des lots fiscaux (FIFO).
3. **[Allocation](allocation.md)** : où vous êtes exposé, en ne regardant qu'une partie de votre portefeuille : filtres par classe, actif et catégorie d'exposition, un graphique ou une carte, un tableau et une matrice classe par dimension.
4. **[Risque](#risk-tab)** : le panneau **Risque du portefeuille**, qui répond à quatre questions sur le risque de votre portefeuille.
5. **Transactions** : les opérations de la plage de dates et du périmètre de courtiers sélectionnés, sous forme de liste paginée qui fonctionne comme l'onglet Transactions d'un courtier : **Rapports importés**, **Voir dans les transactions**, les colonnes, **Importer** et **Ajouter une transaction** au-dessus, les actions de ligne et la barre de sélection, et le crayon dans la visionneuse d'une transaction (double-cliquez sur une ligne ; sur téléphone, appuyez longuement dessus puis choisissez **Voir**). Avec un seul courtier dans le filtre, **Importer** et **Ajouter une transaction** démarrent sur celui-ci ; avec plusieurs, vous choisissez le courtier dans le formulaire. **Rapports importés** affiche une section par courtier du filtre. Un transfert d'actif associé à un courtier auquel vous n'avez qu'un accès en lecture n'a pas de case à cocher. Voir [Transactions](../transactions/index.md) pour le guide complet.

---

## 📈 Onglet Vue d'ensemble

L'onglet Vue d'ensemble est la page d'accueil par défaut. Il est structuré en sections comme suit :

| Section | Description |
|---------|-------------|
| **[Cartes KPI](kpi-cards.md)** | Synthèse de la valeur nette, du P&L période et des indicateurs de taux de rendement. |
| **Soldes de trésorerie** | Soldes liquides regroupés par devise dans le périmètre de courtiers actif. |
| **[Graphique de croissance](charts.md#portfolio-growth-chart)** | Valeur du portefeuille dans le temps, en trois vues : valeurs absolues (Abs), taux de rendement (%) et argent réellement gagné (P&L). |
| **[Panneau d'allocation](charts.md#allocation-panel)** | Graphiques en anneau et graphiques historiques empilés, regroupés par type, secteur et zone géographique. |

### 🪙 Soldes de trésorerie

Juste sous les cartes KPI, le panneau **Soldes de trésorerie** affiche votre trésorerie liquide totale agrégée par devise. Par exemple, si vous détenez des USD chez le courtier A et des EUR chez le courtier B, les deux soldes sont affichés côte à côte.

Lorsque vous appliquez un filtre de courtiers, les soldes de trésorerie se mettent à jour automatiquement pour ne refléter que les liquidités détenues chez les courtiers sélectionnés.

---

## 🛡️ Onglet Risque {: #risk-tab }

L'onglet Risque contient le panneau **Risque du portefeuille**, qui répond à quatre questions sur le risque de votre portefeuille : **Combien cela peut-il me coûter ?**, **Suis-je aussi diversifié que je le pense ?**, **Suis-je payé pour ce risque ?** et **Et si… ?** Il couvre chaque courtier que vous possédez avec une part supérieure à 0 %, ou uniquement les courtiers que le filtre de courtiers conserve, et suit la plage de dates et la devise cible du tableau de bord : lorsqu'un filtre est actif, un sous-titre indique que le risque est celui de ce sous-ensemble de courtiers. Voir [Onglet Risque](risk.md) pour les blocs et les outils qu'ils affichent.

---

## 🎛️ Plage de dates, filtres et export IA

En haut à droite du tableau de bord, plusieurs contrôles vous permettent de personnaliser votre vue :

- **Plage temporelle** — des préréglages de **1W** à **All**, ou une plage personnalisée via le sélecteur de dates.
- **Filtre de courtiers** — filtre les indicateurs sur un ou plusieurs courtiers spécifiques, sur chaque onglet, Risque inclus.
- **Devise cible** — convertit dynamiquement tous les actifs et soldes de trésorerie en une seule devise sélectionnée pour une vue agrégée. La liste propose votre devise par défaut et les devises de vos paires FX configurées — les deux extrémités de chaque paire. Une devise qu'une [route en chaîne](../fx/add-pair.md) ne fait que traverser n'est pas proposée : la synchronisation d'une chaîne ne stocke que le taux de sa propre paire, donc LibreFolio n'a aucun taux pour convertir vers cette devise. Pour rendre une devise disponible, donnez-lui sa propre paire : choisissez **Créer un forex…** en bas de la liste, ou cochez **Créer aussi les paires intermédiaires** lorsque vous ajoutez une paire via une route en chaîne.
- **Export IA** (:material-brain:) — ouvre un export vers le presse-papiers. Choisissez **Exporter les données** pour les seuls faits sélectionnés, ou **Demander une analyse** pour les faits plus une question ciblée et une structure de réponse, puis sélectionnez le **niveau de détail** (Compact, Standard ou Complet). L'instantané côté backend suit le filtre de courtiers, la plage de dates et la devise cible en vigueur ; LibreFolio ne contacte aucun service d'IA. Voir [Export IA du portefeuille](../ai-export/portfolio.md) ou la [présentation de l'Export IA](../ai-export/index.md).

La plage temporelle, le filtre de courtiers et la devise cible restent tels que vous les avez définis pour le reste de votre session dans cet onglet de navigateur — un rechargement de page les conserve aussi — et sont réinitialisés lorsque vous vous déconnectez. La plage temporelle est partagée avec les autres pages qui en ont une (les pages Actifs et FX, leurs pages de détail et la page de chaque courtier), donc un changement effectué là-bas apparaît ici aussi. À côté d'**Export IA**, le bouton **Actualiser** (:material-refresh:) recalcule tout à la demande : voir [Revenir et actualiser](#coming-back-and-refreshing).

!!! tip "Le périmètre compte"

    Lorsque vous filtrez sur un seul courtier, les virements *vers d'autres courtiers* deviennent des flux externes pour ce périmètre. Cela affecte les calculs du [Capital versé](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital.md) et du [P&L](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl.md).

!!! note "Le partage affecte ces chiffres"

    Le tableau de bord ne compte que les courtiers que vous **possédez** avec une part supérieure à 0 %, et chaque montant qui en provient est **mis à l'échelle de votre part de propriété** : un Propriétaire avec une part de 50 % voit la moitié de la valeur, des revenus et du P&L de ce courtier comptés dans les totaux. Les courtiers où vous êtes **Éditeur** ou **Lecteur** — rôles qui impliquent toujours une part de 0 % par règle — sont exclus, comme ceux que vous possédez avec une part de 0 % : ils sont absents des totaux, du filtre de courtiers, de l'onglet Positions (vue Période et panneau des lots inclus), de l'onglet Risque et de l'onglet Transactions. Vous les voyez sur leur propre page de courtier, qui compte le courtier **en entier** pour chaque rôle. Voir [Partage de courtier](../brokers/sharing.md) pour les détails.

La page d'un courtier est ce même tableau de bord sur un seul courtier, avec l'onglet **Info** propre à ce courtier : voir [La page d'un courtier est le tableau de bord sur un seul courtier](../brokers/index.md#broker-page-is-dashboard).

---

## 🔄 Revenir et actualiser {: #coming-back-and-refreshing }

Revenez au tableau de bord — depuis la barre latérale, ou avec le bouton retour **←** d'une page d'actif — et il affiche aussitôt ce qu'il affichait quand vous l'avez quitté : les cartes KPI, les graphiques, l'onglet Positions avec sa vue Période et le panneau [Analyse des lots FIFO](positions.md#fifo-lots-analysis), et l'onglet Risque. Il n'y a aucun espace réservé de chargement, et les chiffres KPI apparaissent directement à leur valeur au lieu de compter à partir de zéro. Si vous avez modifié la plage temporelle sur une autre page entre-temps, le tableau de bord s'ouvre sur cette plage à la place.

- **Si rien n'a changé entre-temps**, c'est tout : LibreFolio ne recalcule rien.
- **Si quelque chose a changé** — par exemple une transaction ; des prix, des taux ou des événements saisis à la main ou apportés par une synchronisation ; un actif modifié ou fusionné ; un changement sur l'un de vos courtiers ou sur votre accès à celui-ci ; ou le prix live qu'une page d'actif vérifie pendant qu'elle est ouverte — les anciens chiffres restent à l'écran pendant que LibreFolio recalcule en arrière-plan, puis les nombres passent aux nouvelles valeurs. Une synchronisation de prix ou de taux qui n'a rien apporté de nouveau n'est pas un changement.

Le bouton **Actualiser** recalcule tout, même quand rien n'a changé : les chiffres, la vue Période, le panneau des lots et l'onglet Risque. Ce que vous voyez reste à l'écran pendant ce temps.

Si un recalcul échoue, les chiffres déjà à l'écran restent et un message vous en informe. Sur l'onglet Risque, cela ne vaut que pour les chiffres de la période et de la devise que vous consultez : si vous passez à une période ou à une devise pour laquelle l'onglet n'a pas encore de chiffres et que le calcul échoue, il affiche *Les données de risque n'ont pas pu être chargées.* à la place de ses niveaux, plutôt que les chiffres de votre choix précédent.

---

## 🌡️ Bannière de qualité des données {: #data-quality-banner }

Si des prix ou des taux de change manquent à la date de fin, une bannière apparaît en haut pour expliquer quels actifs n'ont pas pu être valorisés.
<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="data-quality-banner" alt="Bannière de qualité des données du tableau de bord avec des liens par actif">
</div>
 Les actifs sans fournisseur de prix (saisis manuellement, comme les projets de crowdfunding immobilier) sont valorisés au prix de leur dernier achat ou de leur dernière vente, sauf si vous saisissez vous-même un prix plus récent — c'est intentionnel et cela ne génère aucun avertissement. Un actif qui a bien un fournisseur de prix mais n'a toujours pas de prix de marché à la date de fin, plus de deux semaines après votre premier achat, est valorisé entre-temps au prix de son dernier achat ou de sa dernière vente lui aussi, et la bannière le liste : une obligation achetée à l'émission, avant sa première cotation, par exemple.

Un ajustement enregistre ce que les unités ont coûté, jamais un prix. Un transfert d'actif aussi, à une exception près : pour un actif qui n'a encore rien d'autre — pas de prix de marché, pas d'achat ni de vente, pas d'ajustement, pas de sortie antérieure — le coût que vous avez indiqué pour un transfert d'actif entrant compte comme son prix, une estimation, jusqu'à ce qu'un vrai prix ou une vraie opération le remplace. Un tel actif est valorisé à ce coût converti au taux de change de chaque jour, de sorte que sa valeur évolue avec le taux, et la bannière le traite comme un actif valorisé à son dernier achat ou à sa dernière vente : pour un actif doté d'un fournisseur de prix, il est listé plus de deux semaines après l'arrivée du transfert d'actif, s'il n'a toujours pas de prix de marché. Un actif coté déplacé entre vos courtiers conserve son prix de marché. Un actif que vous détenez sans aucun prix — pas de prix de marché, pas d'achat ni de vente et pas de tel transfert d'actif, comme celui que vous avez reçu via un ajustement — est valorisé à ce qu'il vous a coûté, quand ce coût est connu, sans plus-value ni moins-value latente. Pour un actif manuel, c'est intentionnel et cela ne génère aucun avertissement ; pour un actif doté d'un fournisseur de prix, à partir de plus de deux semaines après sa première acquisition, la bannière le liste comme *valorisé au coût* jusqu'à ce qu'il obtienne un prix.

La bannière vous avertit également lorsqu'un actif que vous détenez a un fournisseur de prix mais que son dernier prix date de **plus d'une semaine** à la date de fin : cliquez sur **Synchroniser les prix** pour récupérer les prix manquants, et l'avertissement disparaît une fois qu'ils sont à jour. Les actifs manuels ne sont jamais signalés de cette façon, puisqu'il n'y a rien à synchroniser.

Il en va de même pour les **taux de change obsolètes**. Lorsque le portefeuille est valorisé à la date de fin avec un taux de change dont le dernier taux stocké date de **plus d'une semaine**, une ligne d'avertissement liste les paires de devises concernées, avec un seul bouton **Synchroniser les taux** pour toutes. Si la synchronisation réussit mais que le fournisseur n'a pas encore de taux plus récent, une alerte le signale — *Le fournisseur n'a pas encore de taux plus récents pour USD → EUR : réessayez plus tard* — au lieu d'un simple message de succès ; réessayez plus tard, et la ligne disparaît dès qu'un taux plus récent est stocké.

Elle liste aussi les actifs dont le **coût d'achat est manquant** : un transfert d'actif ou un ajustement qui a apporté des unités sans coût de base. LibreFolio ne peut pas savoir ce que ces unités ont coûté, il les compte donc pour zéro dans votre coût d'achat et affiche le coût moyen et le P&L latent de cette position comme indisponibles (`—`). Pour corriger cela, retrouvez ce transfert d'actif ou cet ajustement parmi vos [transactions](../transactions/index.md) et renseignez son coût de base.

Elle vous avertit également à propos des **codes de devise qui ne sont pas des codes ISO** : un nombre ou un nom, comme `978` ou `EURO`, qu'une version antérieure de LibreFolio a enregistré tel que vous l'avez saisi. LibreFolio n'enregistre désormais que des codes comme `EUR`, donc les montants exprimés dans une telle valeur ne peuvent pas être convertis, et une ligne qui la contient ne peut plus être enregistrée après une modification tant que son code n'est pas corrigé. L'avertissement nomme la valeur et le code qu'elle représente (`978` est `EUR`), et ne liste aucun taux de change à ajouter pour elle, puisque aucun ne serait utile. Lorsque la valeur est votre propre devise par défaut, il vous invite à la choisir à nouveau dans **Paramètres › Préférences**. Votre administrateur peut lister toutes ces valeurs avec `./dev.py db currencies` ([Outils d'administration en CLI](../../admin/cli_tools.md), « Codes de devise qui ne sont pas des codes ISO »).

Elle signale aussi, sans vous demander de corriger quoi que ce soit, les **transferts d'actifs entre courtiers que vous détenez à des parts différentes** : chaque côté est compté à la part de son propre courtier, donc ce qui quitte un courtier et ce qui arrive à l'autre diffèrent, et LibreFolio compte cette différence comme une plus-value ou une moins-value.

Les taux de change sont vérifiés pour chaque transaction jusqu'à la date de fin — chaque achat, chaque vente et chaque mouvement de liquidités est converti au taux de sa propre date — et, pour valoriser ce que vous détenez, à chaque jour de la période affichée : vos titres, et aussi les liquidités que vous gardez dans une autre devise, valorisées chaque jour au taux de ce jour. Lorsqu'une paire FX configurée avec un fournisseur n'a **aucun taux** pour certaines de ces dates, la bannière la liste avec l'étendue des dates manquantes. LibreFolio convertit un montant avec le dernier taux à sa date ou antérieur, aussi ancien soit-il, donc ces dates se situent *avant* le premier taux stocké de la paire — souvent bien avant la période affichée, car chaque transaction passée compte dans des totaux comme votre P&L total et votre coût d'achat. Cliquez sur **Synchroniser les taux** pour les remplir :

- LibreFolio télécharge cette étendue de dates avec **une semaine supplémentaire de chaque côté** (jamais au-delà d'aujourd'hui), quelle que soit la période affichée par le tableau de bord. La semaine supplémentaire couvre les week-ends et les jours fériés, où les fournisseurs ne publient rien : un tel jour au bord de l'étendue prend alors le taux du jour ouvré précédent.
- Une fois le téléchargement terminé, le tableau de bord s'actualise et un message rapporte le résultat pour chaque paire.
- Si le téléchargement aboutit mais que les mêmes paires sont encore signalées, le fournisseur n'a pas de taux pour les dates toujours manquantes — typiquement parce qu'elles précèdent le début de son historique. Le message devient alors un avertissement qui le dit : saisissez ces taux à la main dans l'[éditeur de données](../fx/detail/data-editor.md) de la paire.

Les paires à taux manuels uniquement (sans fournisseur) reçoivent un avertissement qui leur est propre : le bouton **Voir FX** de cet avertissement ouvre la page de la première paire qu'il liste, où vous ajoutez les taux vous-même.

!!! tip "Remplir tout l'historique d'une paire d'un coup"

    Ouvrez la [page FX](../fx/index.md), choisissez la plage **All** et cliquez sur [Tout synchroniser](../fx/sync.md) : LibreFolio télécharge tout ce que les fournisseurs publient pour vos paires, jusqu'à aujourd'hui. Une paire que vous ajoutez avec un fournisseur le fait d'elle-même — voir [Ajouter une paire de devises](../fx/add-pair.md).

---

## 🔗 Dans cette section

- 💰 **[Cartes KPI](kpi-cards.md)** — La valeur nette, le P&L période et les rendements expliqués
- 📊 **[Graphiques](charts.md)** — Le graphique de croissance et le panneau d'allocation expliqués
- 🔍 **[Positions et analyse](positions.md)** — Positions ouvertes, vues tableau vs carte, et analyse détaillée des lots fiscaux FIFO.
- 🥧 **[Allocation](allocation.md)** — Filtrez votre portefeuille et voyez où cette partie est exposée, par secteur, zone, type ou actif.

## 🔗 Théorie associée

- **[NAV / Valeur nette](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/nav.md)**
- **[Valeur comptable](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/book-value.md)**
- **[P&L période](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl.md)**
- **[Capital versé et P&L total](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital.md)**
- **[Présentation des indicateurs de performance](../../financial-theory/technical-analysis/performance-metrics/index.md)**

# 💼 Actifs

Les actifs sont les instruments que vous détenez ou que vous suivez : actions, ETF, obligations, crypto ou un compte d'épargne avec intérêts programmés. La page **Actifs** les liste tous, chacun avec un petit graphique de prix, et permet d'ouvrir la page de détail de n'importe lequel d'entre eux.

<div class="lf-screenshot-carousel" data-carousel="carousel-assets-list" data-carousel-interval="6000" data-show-titles="true" style="margin: 1rem 0 2rem 0;">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="assets" data-name="list" data-title="🔲 Vue en grille de cartes" alt="Page de liste des actifs (grille)">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="assets" data-name="list-table" data-title="📋 Vue tableau de données" alt="Page de liste des actifs (tableau)">
</div>

## 📌 Qu'est-ce qu'un actif ?

Chaque actif possède :

- **un nom et des identifiants** — ISIN, ticker ou autres codes ;
- **un type** — action, ETF, obligation, crypto, matière première… ([types d'actifs](../../financial-theory/instruments/asset-types/index.md)) ;
- **une devise** — celle dans laquelle ses prix sont cotés ;
- **un fournisseur de prix**, facultatif — il télécharge le prix actuel et l'historique à votre place ([Fournisseurs](providers/index.md)) ;
- **une distribution sectorielle et géographique**, facultative ;
- **des événements** — dividendes, divisions, intérêts… ([Événements sur les actifs](detail/events.md)).

Les actifs sont partagés par tous les utilisateurs de ce LibreFolio : ce sont vos transactions qui déterminent lesquels sont les vôtres.

## 📋 Parcourir la liste

Ouvrez **Actifs** dans la barre latérale, puis :

- **Choisissez une disposition** — les deux boutons à côté de **Ajouter un actif** basculent entre des cartes avec un petit graphique (**Afficher en cartes**) et un tableau triable (**Afficher en tableau**). Votre choix est mémorisé dans ce navigateur.
- **Choisissez la période** — la plage de dates définit la période des graphiques des cartes et de la variation qu'ils affichent. Lorsque le graphique d'une carte regroupe les jours en semaines ou en mois parce que la zone de tracé est trop étroite pour autant de jours, un petit badge **Hebdomadaire** ou **Mensuel** en haut à gauche l'indique, comme sur le [graphique de la page de détail](detail/chart.md). Dans le tableau, les colonnes **Δ** donnent la variation sur un jour, sur toute la plage — **Δ Abs** dans la devise de l'actif et **Δ %**, la même variation que les cartes — et sur chaque période, de 1S à 5A, qui tient dans la plage. Un actif sans variation affiche **—** et se trie en dernier.
- **Le jour d'où part une variation** — survolez la variation d'une carte pour le voir.
- **Voyez le risque de chaque actif** — dans le tableau, la colonne **Perte maximale** donne la plus forte baisse de chaque actif sur la période, dans la devise de la page. **Volatilité**, **Rendement annualisé**, **Sharpe**, **Sortino**, **Pire journée**, **Meilleure journée** et **Plus forte hausse** attendent dans le menu des colonnes. Chaque ligne est mesurée sur son seul actif, à votre taux sans risque : le même chiffre que l'[onglet Risque](detail/index.md#risk-scenarios) de cet actif avec la même période, la même devise et le même taux. Une ligne encore en cours de mesure affiche **…** ; un chiffre qui ne peut pas être mesuré affiche **—**, et son infobulle en explique la raison (par exemple, un historique insuffisant sur la période). Les deux se trient en dernier.
- **Filtrez** — saisissez un texte dans le champ **Rechercher des actifs...** pour filtrer par nom, et choisissez une ou plusieurs devises et un ou plusieurs types dans les deux menus ; le ✕ efface la recherche et les deux menus.
- **Affichez les actifs archivés** — la liste n'affiche au départ que les actifs dont l'interrupteur **Actif** est activé : activez **Inactif** pour y ajouter les actifs archivés, ou désactivez **Actif** pour ne voir que ces derniers.

Cliquez sur une carte ou sur une ligne pour ouvrir la **[page de détail](detail/index.md)** de l'actif. Là, les flèches **‹ ›** parcourent les actifs dans l'ordre où cette liste les affiche, filtres et tri compris.

??? note "📉 Abs, % ou Rendement glissant sur les cartes — vue en grille uniquement"

    Le sélecteur de la barre d'outils propose trois options : l'icône de courbe, la même que sur les cartes, pour les prix absolus (son infobulle indique **Afficher en absolu**), **%** (la variation sur la période) et l'icône de calendrier pour le **Rendement glissant**. Votre choix s'applique à toutes les cartes, à leur graphique et à leur variation, et il est mémorisé dans ce navigateur, pour votre utilisateur, avec les paramètres du graphique.

    Le bouton de vue d'une carte passe à la vue suivante, **%** → **Rendement glissant** → **Abs** → **%**, et affiche la vue vers laquelle il va. Une carte conserve son propre choix, même après un rechargement, jusqu'à ce que vous modifiiez à nouveau la barre d'outils : cela réinitialise toutes les cartes sur la vue de la barre d'outils.

    En **Rendement glissant**, une carte trace le rendement glissant de l'actif, le même rendement à fenêtre calendaire que le mode **Rendement glissant** de la [page de détail de l'actif](detail/index.md), et, par-dessus, les rendements glissants des comparaisons d'actifs enregistrées sur cette carte. Les autres indicateurs restent enregistrés, simplement masqués dans cette vue. Le prix et la variation en haut de la carte ne changent pas. Si l'historique de l'actif est plus court que la fenêtre, la carte affiche un court message à la place du graphique.

    La fenêtre glissante se choisit dans les [Paramètres du graphique](../fx/chart-settings.md) : 1S, 1M, 3M, 1A ou une fenêtre personnalisée. Tant que vous n'en avez pas choisi une, elle est automatique : le plus grand préréglage qui tient dans la période affichée dans la liste, si bien qu'une plage de 3 mois utilise 3M et qu'une plage d'un an ou plus utilise 1A.

    La [page de détail](detail/index.md) de l'actif s'ouvre dans la vue de sa carte, et avec la fenêtre de rendement glissant de la carte. Une vue choisie à cet endroit devient celle de la carte.

??? note "⚙️ L'apparence des graphiques des cartes"

    Le bouton **Paramètres** dans la barre d'outils définit l'apparence et les superpositions de tous les graphiques d'actifs d'un coup, et son application remplace les paramètres propres à chaque actif, pages de détail comprises. Le ⚙️ d'une carte ne modifie que cette carte. Voir [Paramètres du graphique](../fx/chart-settings.md).

### 🗂️ Vos actifs, les actifs des autres utilisateurs, les actifs surveillés

Les deux dispositions divisent la liste en trois panneaux au maximum, chacun avec son compteur ; un panneau vide n'est pas affiché.

| Panneau | Ce qu'il contient |
|---|---|
| **Vos actifs** | Actifs détenus actuellement dans l'un de vos courtiers |
| **Actifs des autres utilisateurs** | Actifs détenus actuellement uniquement par d'autres utilisateurs — dans des courtiers qui ne sont pas les vôtres |
| **Surveillés** | Actifs que personne ne détient actuellement — jamais achetés ou déjà vendus, gardés sous surveillance |

Ce qui compte, c'est la position **aujourd'hui** : lorsque vous vendez toute votre position, l'actif passe dans *Actifs des autres utilisateurs* si quelqu'un d'autre le détient encore, et dans *Surveillés* sinon. Les courtiers partagés avec vous en tant qu'**Éditeur** ou **Lecteur** comptent comme des courtiers d'autres utilisateurs, et une position ramenée à un reliquat négligeable compte comme non détenue.

Dans la vue tableau, chaque panneau est un tableau avec sa propre pagination ; redimensionner, déplacer ou masquer une colonne s'applique aux trois.

## 🔄 Garder les prix à jour

- **Tout synchroniser** ouvre une fenêtre où **Démarrer** télécharge les derniers prix de chaque actif doté d'un fournisseur et, dans la même opération, lit les [enrichisseurs](detail/profile/realign.md#refresh-all) de chaque actif qui en possède ; **Tout recharger** recharge la liste à partir de ce que LibreFolio a stocké. Survolez **Paramètres**, **Tout synchroniser** ou **Tout recharger** pendant une demi-seconde pour lire ce que fait le bouton. Lorsque la période contient déjà des prix stockés pour certains des actifs, la fenêtre vous le signale avant de démarrer : la synchronisation les remplace par les valeurs du fournisseur, vos modifications manuelles comprises. Dans l'onglet **[Corrélation](correlation/index.md)**, ces boutons deviennent **Synchroniser la sélection**, qui télécharge aussi les taux de change qui servent à convertir les actifs sélectionnés, et **Tout recharger**, qui recalcule toutes les analyses.
- **Prix live** — tant que la plage de dates se termine aujourd'hui, les prix se rafraîchissent d'eux-mêmes : toutes les minutes sur cette page, toutes les 30 secondes sur la page d'un actif. Un prix devient vert lorsqu'il a monté depuis le rafraîchissement précédent, rouge lorsqu'il a baissé ; lorsque le marché est fermé, vous voyez la dernière clôture, sans couleur. Pour épargner le serveur et les fournisseurs de prix, le rafraîchissement se met en pause tant que l'onglet du navigateur est en arrière-plan, et après deux minutes sans utilisation de la page : un petit libellé **Mises à jour en pause** apparaît alors en haut de la page. Il n'y a rien à cliquer : dès que vous revenez sur l'onglet, bougez la souris ou appuyez sur une touche, les prix se rafraîchissent à nouveau d'eux-mêmes.
- **En arrière-plan**, le serveur rafraîchit les prix selon un calendrier défini par votre administrateur ([Planificateur de données de marché](../../admin/settings/scheduler.md#market-data-scheduler)). Le Tableau de bord affiche les prix stockés.

## 🖱️ Agir sur un actif

Chaque carte a ses propres boutons ; dans le tableau, le **⋮** en fin de ligne, ou un clic droit (sur téléphone, un appui long sur la ligne), ouvre les mêmes actions :

- **Modifier** — dans le tableau, ouvre l'éditeur de l'actif directement sur place, avec tout ce qu'affiche le bouton **Modifier** de la page de détail, sans quitter la liste ([Créer et modifier](create-edit/index.md)).
- **Synchroniser** — télécharge les prix de l'actif pour la période sélectionnée et, lorsque l'actif a des [enrichisseurs](detail/profile/realign.md#refresh-all), les lit aussi. Cela nécessite un fournisseur, et le tableau bloque aussi cette action pour un actif archivé.
- **Recharger** — recharge ses prix à partir de ce que LibreFolio a stocké.
- **Fusionner avec…** — intègre un doublon à un autre actif, qui conserve tout ([Créer et modifier](create-edit/index.md)).
- **Supprimer** — supprime un actif qu'aucune transaction n'utilise, avec son fournisseur, ses prix et ses événements (dividendes, divisions…).

Dans le tableau, cochez plusieurs lignes pour les **Modifier** ([plusieurs à la fois](create-edit/bulk-edit.md)), les **Synchroniser**, les **Recharger** ou les **Supprimer** ensemble, dans la barre en bas de l'écran. Chaque action indique sur combien d'actifs elle porte : **Synchroniser** ne prend que les actifs dotés d'un fournisseur, et n'apparaît pas quand aucun n'en a ; **Recharger** ne recharge que les prix des actifs sélectionnés.

??? warning "🗑️ Quand un actif ne peut pas être supprimé"

    Un actif n'est pas supprimé tant que **la moindre** transaction l'utilise, même une transaction dans un courtier auquel vous n'avez pas accès. Le résultat indique combien de transactions l'utilisent, avec un lien **Transactions** filtré sur cet actif. Cette page n'affiche que les courtiers auxquels vous avez accès, elle peut donc lister moins de transactions que le décompte.

    Lorsque la liste compte déjà des transactions pour l'actif, sa confirmation s'ouvre directement sur ce résultat, sans bouton **Supprimer** : il n'y a rien à confirmer. Sinon, le résultat apparaît après votre confirmation, et LibreFolio vérifie encore avant de supprimer.

## 🧭 Fonctionnalités

### ➕ [Créer et modifier](create-edit/index.md)

Créez un actif, connectez-le à un fournisseur de prix et tenez ses informations à jour.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="create-wizard-modal" alt="Créer un actif depuis l'assistant" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 🧪 [Onglet Corrélation](correlation/index.md)

Comparez une sélection d'actifs côte à côte — matrice de corrélation, pertes, risque face au rendement et rejeu historique, en pourcentages uniquement.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-correlation" alt="La section Corrélation avec cinq actifs : la matrice triangulaire avec sa légende, les cinq boutons d'ordre et les badges type, secteur et région ; Les plus semblables associent RE Loan Roma à RE Loan Milano à 0,94, quasi identiques, et la liste Ceux qui se compensent est vide" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 📊 [Page de détail d'un actif](detail/index.md)

Le graphique de prix avec ses signaux, mesures et événements, l'éditeur de données et la classification.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-chart" alt="Page de détail d'un actif" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 🔌 [Fournisseurs](providers/index.md)

Des prix automatiques depuis Yahoo Finance, justETF, Borsa Italiana, CoinGecko, le CSS Scraper ou le moteur d'investissement programmé.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="search-premium" alt="La fenêtre Ajouter un Actif : Rechercher en Ligne « sample world equity » avec les puces des fournisseurs qui ont répondu, deux résultats de Borsa Italiana parmi les sources Premium, les sources non premium repliées en dessous, puis les détails de l'actif et l'Attribution du Fournisseur" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🔗 Voir aussi

- 📚 **[Théorie financière — Types d'actifs](../../financial-theory/instruments/asset-types/index.md)** — Action, ETF, Obligation, Crypto, etc.
- 💱 **[Taux de change](../fx/index.md)** — Taux de change utilisés pour la conversion entre devises
- 🛠️ **[Prix live](../../developer/frontend/components/features/live-ticker.md)** — Pour les développeurs : comment les pages interrogent les prix live

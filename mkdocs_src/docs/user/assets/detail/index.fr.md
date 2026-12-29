# 🔍 Page de détail d'un actif

Cliquez sur un actif dans la [page Actifs](../index.md) pour ouvrir sa propre page : son historique de prix, les outils pour l'analyser et les données qui le sous-tendent.

<div class="screenshot-container" style="max-width: 800px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-chart" alt="Page de détail d'un actif" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

La page comporte trois onglets : **Vue d'ensemble**, décrite ci-dessous, **[Profil](profile/index.md)** et **[Risque & Scénarios](#risk-scenarios)**.

---

## 🧭 Ce que montre la Vue d'ensemble

De haut en bas :

### 📊 [Signaux](signals.md)

Tracez l'un des **24 indicateurs techniques**, un autre actif ou une paire de devises, ou une courbe de référence sur le graphique.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-signals" alt="Panneau des signaux de l'actif" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 📈 [Graphique interactif](chart.md)

L'historique des prix, ou le **[Rendement glissant](chart.md#rolling-return)** sur une fenêtre de votre choix (1S, 1M, 3M, 1A ou une durée personnalisée). Zoomez, déplacez la vue et convertissez-le en une autre devise.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-chart-rolling-return" alt="Graphique d'un actif en mode Rendement glissant avec la fenêtre 1Y et un actif de comparaison" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### ✏️ [Éditeur de données](data-editor.md)

Ajoutez, corrigez ou supprimez des prix et des événements, un par un ou depuis un fichier CSV.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-editor" alt="Éditeur de données de l'actif" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 📐 [Mesures](measures.md)

Cliquez sur deux points du graphique pour lire la variation entre eux.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-measures" alt="Panneau de mesures de l'actif" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 🗂️ [Classification](classification.md)

La distribution sectorielle et géographique, en haut de l'onglet **Profil**, avec la description de l'actif, les chiffres clés et les détails.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-classification" alt="Panneau de classification de l'actif" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 👤 [Profil](profile/index.md)

L'onglet **Profil** dans son ensemble : ce qu'est l'actif, les enrichisseurs qui le lisent une fois par semaine, **Réaligner**, **Modifier les données**, les dernières modifications et l'historique de chaque élément.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-profile-changes" alt="Le panneau Dernières modifications : le coût annuel lu par justETF, corrigé à la main, puis lu de nouveau" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 📅 [Événements](events.md)

Dividendes, divisions, intérêts et autres événements de l'actif, tracés comme des marqueurs sur le graphique.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-events" alt="Graphique d'actif avec un marqueur d'événement survolé" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🛡️ Risque & Scénarios {: #risk-scenarios }

Une radiographie de cet actif, dessinée avec les mêmes blocs que l'[onglet Risque](../../dashboard/risk/index.md) du Tableau de bord, sur la période et dans la devise affichées par la page. Ses blocs :

- 📉 **[Combien cela peut-il faire mal ?](../../dashboard/risk/hurt.md)** — les pertes que cet actif a réellement connues : une mauvaise journée, trente mauvaises journées, la pire chute, de combien il se situe aujourd'hui sous son sommet.
- 📈 **[Comment se comporte-t-il ?](../../dashboard/risk/move.md)** — les jumeaux verts : la meilleure journée, trente bonnes journées, la plus forte hausse, et à quoi ressemblaient ses journées.
- 🔮 **[Et si… ?](../../dashboard/risk/what-if.md)** — une crise passée rejouée sur l'actif, résumée en une phrase ; un choc par secteur ou par région ; sur une obligation, une hausse ou une baisse des taux ; une simulation.

Comme sur le Tableau de bord, un écran étroit affiche une question à la fois et un écran large a une barre avec leurs noms.

Le **taux sans risque** sous la ligne de période (sur les autres pages de risque, il se trouve à côté de **Comparer avec**) est celui du Tableau de bord et de toutes les pages de risque : le modifier ici le modifie là-bas → [onglet Risque](../../dashboard/risk/index.md#risk-free-rate).

Ce qui diffère du Tableau de bord :

- **Votre position** : lorsque vous détenez l'actif, les montants portent sur la valeur de votre position aujourd'hui, tous courtiers confondus, et une ligne au-dessus des blocs indique de quelle valeur il s'agit. Lorsque vous ne le détenez pas, les blocs n'affichent que des pourcentages.
- **Pas de bloc de diversification** : un seul actif n'a rien à diversifier.
- **Pas de comparaison avec une référence** : [Suis-je payé pour ce risque ?](../../dashboard/risk/paid.md) n'apparaît pas ici, car un actif face à une référence ne mérite pas un tableau ; cela reste sur le Tableau de bord, sur la page d'un courtier et dans le [laboratoire d'ensembles d'actifs](../correlation/index.md).
- **Hausse ou baisse des taux** : lorsque le profil de l'actif contient une duration modifiée (sur une obligation, Borsa Italiana la publie), *Et si… ?* propose un outil **Taux en hausse ou en baisse**. Choisissez **Les taux montent** ou **Les taux baissent**, d'un demi-point, d'un point ou de deux points : il indique de combien environ le prix bougerait — la duration multipliée par la variation, avec le signe opposé — et, lorsque vous détenez l'actif, ce que cela représente sur votre position. Il indique la duration utilisée, sa source et le jour où elle a été relevée ; lorsque cette duration n'a pas été confirmée depuis plus de 30 jours, il précise aussi qu'elle n'est pas à jour et quand elle a été confirmée pour la dernière fois, comme le fait l'onglet **Profil**. Il s'agit d'une estimation au premier ordre : elle ignore la convexité et les coupons que vous recevez, elle est donc plus précise pour de petites variations. Sur une obligation dont le profil n'a pas de duration, une ligne le signale et renvoie à l'onglet **Profil**.
- **Prix issus d'un plan** : sur un investissement programmé et sur un actif de type *Financement participatif*, *Financement participatif immobilier* ou *Actif détenu*, une note indique que les prix proviennent du plan et non du marché — la volatilité et la VaR disent alors à quel point le plan est régulier, et non à quel point l'actif est risqué.
- **Les boutons de la barre d'outils** : l'onglet n'a pas son propre bouton **Synchroniser** — les boutons **Synchroniser** et **Recharger** de la barre d'outils le mettent à jour aussi ; **Plage de dates** et **Convertir en** définissent sa période et sa devise. Un message signalant des données manquantes peut néanmoins proposer son propre bouton **Synchroniser**.

---

## 🔧 En-tête et barre d'outils

- **←** ramène à la liste, ou à la page d'où vous venez, en une seule étape, même après avoir navigué avec les flèches.
- **L'actif** — une pastille (verte si actif, rouge si archivé), son nom, son type et sa devise, un badge **⇄ Transactions** avec leur nombre lorsqu'il en a, et son badge du fournisseur (ou **✏️ Manuel**). Lorsque l'actif a une page web — celle que vous lui avez définie, ou à défaut celle du fournisseur —, le badge du fournisseur affiche ↗ et l'ouvre dans un nouvel onglet.
- **‹ n/N ›** — l'actif précédent ou suivant, en conservant les mêmes dates (voir l'encadré ci-dessous).
- Sur un téléphone, ← et ‹ n/N › partagent la ligne du haut, le nom occupe la suivante et les badges suivent.
- **Plage de dates** et **Convertir en** — la période et la devise du [graphique](chart.md). Survolez la variation à côté du prix pour voir le jour d'où elle part.
- **Export IA** — copie les données de l'actif pour un assistant IA ([Export IA d'un actif](../../ai-export/asset.md)).
- **Modifier** (✏️) — ouvre le formulaire de l'actif ([Créer & Modifier](../create-edit/index.md)).
- **Synchroniser** (🔄) — télécharge les derniers prix, avec ceux des actifs comparés et les taux de change dont le graphique a besoin ; il affiche **Recalculer** pour un investissement programmé. Indisponible pour un actif sans fournisseur ou pour un actif archivé.
- **Recharger** (↻) — recharge les données de la page à partir de ce que LibreFolio a stocké.

??? info "🧭 Quel ordre suivent les flèches ‹ ›"

    - **Ouvert depuis la page Actifs** : la liste telle que vous l'avez laissée — sa recherche, ses filtres, sa vue en grille ou en tableau et, dans le tableau, son tri et ses filtres de colonnes.
    - **Ouvert de toute autre manière** (un lien ou un favori, un rechargement, le Tableau de bord, les Transactions…), ou pour un actif que cette liste n'affiche pas : tous les actifs dans l'ordre par défaut de la page Actifs, les archivés uniquement lorsque l'actif que vous avez ouvert est archivé.
    - Le compteur (par exemple 3/12) indique où vous vous trouvez. Les flèches s'arrêtent aux deux extrémités et disparaissent lorsqu'il n'y a qu'un seul actif à parcourir.

---

## 🔗 Voir aussi

- ➕ **[Créer & Modifier](../create-edit/index.md)** — Créer et configurer des actifs
- 📋 **[Vue d'ensemble des actifs](../index.md)** — Retour à la page de la liste des actifs

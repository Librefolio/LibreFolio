# 💱 Taux de change (change de devises)

LibreFolio convertit vos montants entre devises grâce aux taux conservés ici. Chaque paire de devises télécharge ses taux auprès d'une banque centrale (l'ECB, la FED et [bien d'autres](providers/index.md)), ou conserve les taux que vous saisissez vous-même.

---

## 📋 La page de liste FX

Ouvrez **Taux de change** depuis la barre latérale pour voir vos paires de devises :

<div class="lf-screenshot-carousel" data-carousel="carousel-fx-list" data-carousel-interval="6000" data-show-titles="true" style="margin: 1rem 0 2rem 0;">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="fx" data-name="list" data-title="🔲 Vue en grille de cartes" alt="Page de liste FX (grille)">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="fx" data-name="list-table" data-title="📋 Vue en tableau de données" alt="Page de liste FX (tableau)">
</div>

Chaque paire affiche ses drapeaux (par ex. 🇪🇺 EUR → 🇺🇸 USD), son **dernier taux**, la variation sur la période sélectionnée et un mini-graphique. Lorsque le graphique regroupe les taux par semaine ou par mois parce que la zone de tracé est trop étroite pour autant de jours, un badge **Hebdomadaire** ou **Mensuel** en haut à gauche l'indique, comme sur la [page de détail](detail/chart.md). Un badge ✏️ **Manuel** signale les paires sans fournisseur. Cliquez sur une paire pour ouvrir sa [page de détail](detail/index.md).

### 🔀 Cartes ou tableau

- L'interrupteur de vue à côté de **Ajouter une paire** bascule entre les cartes et le tableau ; LibreFolio se souvient de votre choix.
- Dans le tableau, les colonnes **Δ** affichent la variation sur le dernier jour, sur la période et, pour les périodes longues, de 1 semaine à 5 ans. **Colonnes** ajoute des colonnes masquées, comme les **Fournisseurs** de chaque paire.
- Sélectionnez des lignes pour agir sur plusieurs paires à la fois, depuis la barre au-dessus du tableau (elle passe en bas lorsque vous faites défiler), ou faites un clic droit sur une ligne (sur téléphone, maintenez le doigt appuyé). Chaque action indique le nombre de paires concernées : **Synchroniser** ne s'applique qu'aux paires dotées d'un fournisseur.

### 🔍 Filtrer par devise

Choisissez une devise dans **Filtrer par devise** pour n'afficher que ses paires, et une **Seconde devise** pour réduire la liste à une seule paire ; ✕ efface les deux.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="fx" data-name="list-filtered" alt="Liste FX filtrée" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 🧰 Actions de la page et des paires

- Le sélecteur de **période** en haut définit la plage de chaque graphique et de chaque variation ; en vue cartes, l'icône de courbe (infobulle **Afficher en valeur absolue**), **%** et l'icône de calendrier (**Rendement glissant**) affichent toutes les cartes sous forme de taux, de variation en % ou de rendement glissant. La liste s'ouvre sur **Abs** ; une fois que vous avez choisi une vue, elle est mémorisée dans ce navigateur.
- Le bouton de vue d'une carte alterne entre **%** → **Rendement glissant** → **Abs** et indique la vue vers laquelle il bascule. La carte conserve son propre choix d'un rechargement à l'autre jusqu'à ce que vous modifiiez la barre d'outils, ce qui réinitialise toutes les cartes. En **Rendement glissant**, une carte trace le rendement glissant du taux tel que la carte affiche la paire (inversée avec ⇄ : le rendement du taux inversé), et par-dessus, les rendements glissants des paires FX comparées sur cette carte. Le taux et sa variation en haut restent inchangés, et si l'historique est trop court, la carte affiche un court message à la place du graphique. La fenêtre glissante est celle définie dans les [paramètres du graphique](chart-settings.md).
- Une carte trace les comparaisons enregistrées dans ses [paramètres du graphique](chart-settings.md), avec une autre paire FX ou avec un actif. La courbe d'un actif correspond à son prix dans la devise de l'actif ; comparez-la donc dans la vue **%** ; les prix se chargent une seule fois pour toutes les cartes qui comparent un actif.
- **Tout synchroniser** télécharge les nouveaux taux ([Synchronisation](sync.md)) ; **Tout recharger** relit les taux stockés. **Paramètres** définit l'apparence de chaque carte ([paramètres du graphique](chart-settings.md)). Survolez l'un de ces trois boutons pendant une demi-seconde pour découvrir son rôle.
- Sur une carte, ⇄ inverse la direction affichée (USD → EUR au lieu de EUR → USD) ; les boutons du bas ouvrent ses propres paramètres du graphique, permettent de **Synchroniser** ou de **Recharger** la carte, ou de la supprimer.

!!! warning "La suppression d'une paire supprime ses taux"

    La suppression d'une paire retire ses paramètres de fournisseur **ainsi que tous ses taux stockés**, après confirmation.

---

## 🔮 Et ensuite ?

### ➕ [Ajouter une paire](add-pair.md)

Créez une paire avec une route directe ou en chaîne.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="fx" data-name="add-pair-routes" alt="Ajouter une paire — routes directes" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 🔄 [Synchronisation](sync.md)

Téléchargez les taux, manuellement ou de façon planifiée.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="fx" data-name="sync-progress" alt="Progression de la synchronisation" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 📊 [Page de détail d'une paire](detail/index.md)

Graphique, signaux, mesures, éditeur de taux et fournisseurs.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="fx" data-name="detail-chart" alt="Graphique de détail FX" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### ⚙️ [Paramètres du graphique](chart-settings.md)

Apparence du graphique et signaux superposés.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="fx" data-name="chart-settings" alt="Fenêtre des paramètres du graphique" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 🔌 [Fournisseurs](providers/index.md)

Les banques centrales interrogées par LibreFolio, une page chacune.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="fx" data-name="provider-config" alt="Configuration du fournisseur" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

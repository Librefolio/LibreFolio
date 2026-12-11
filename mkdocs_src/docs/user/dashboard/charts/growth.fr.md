# 📈 Graphique de croissance du portefeuille {: #portfolio-growth-chart }

Le graphique de croissance montre comment votre portefeuille a évolué sur la période sélectionnée : la bascule **Abs / % / P&L** dans son coin supérieur droit alterne entre valeurs absolues, taux de rendement et argent réellement gagné.

Sur une longue période, le graphique regroupe les jours pour rester lisible : en semaines, puis en mois, et, pour un historique de plusieurs décennies, en années. Un badge **Hebdomadaire**, **Mensuel** ou **Annuel** en haut à gauche du graphique indique lequel. Quand rien n'est regroupé, il n'y a pas de badge.

Le graphique mémorise votre dernière vue, sous-vue P&L comprise, dans ce navigateur et pour chaque utilisateur, et la partage avec les pages de courtier. Il démarre sur **Abs**. Sans données de taux de rendement, **%** est grisé et le graphique affiche **Abs**, mais conserve votre choix : **%** revient dès qu'il y a des données à tracer — après un changement de période ou de courtier, ou la prochaine fois que vous ouvrez le graphique — sauf si vous choisissez une autre vue entre-temps.

<div class="lf-screenshot-carousel" data-carousel="carousel-growth" data-carousel-interval="5000" data-show-titles="true" style="margin: 1.5rem 0 2.5rem 0;">
  <div class="lf-screenshot-carousel-item is-active chart-crop-container" data-title="📈 Mode absolu" alt="Graphique de croissance — Mode absolu">
     <img class="gallery-img" data-category="dashboard" data-name="main" alt="Graphique de croissance — Mode absolu">
  </div>
  <div class="lf-screenshot-carousel-item chart-crop-container" data-title="📈 Mode pourcentage" alt="Graphique de croissance — Mode pourcentage">
     <img class="gallery-img" data-category="dashboard" data-name="main-pct" alt="Graphique de croissance — Mode pourcentage">
  </div>
</div>

**Masquer les montants** (le bouton en forme d'œil dans la barre supérieure) transforme chaque montant de l'axe et des infobulles en `•••` ; les signes, les devises, les lignes et les couleurs restent. Voir [Mode confidentialité](../../settings/preferences.md#privacy-mode).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="privacy-masked" alt="Le tableau de bord avec Masquer les montants activé : le bouton œil barré dans l'en-tête, les montants des cartes KPI et des Soldes de trésorerie affichés en ••• avec leur signe et leur devise, les pourcentages toujours lisibles, et l'axe Croissance du portefeuille masqué" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 💶 Abs — valeurs absolues

| Élément | Couleur | Signification |
|---------|-------|---------|
| Aire — **Coût d'achat** | Bleu | Ce que vous ont coûté les positions que vous détenez (coût moyen × quantité) |
| Aire — **Rendements** | Émeraude | Rendements détenus en liquidités (dividendes, intérêts, plus-values réalisées non encore réinvesties, gains de change sur les liquidités que vous détenez dans une autre devise) |
| Aire — **Capital** | Vert-gris | Dépôts pas encore investis, détenus en liquidités |
| Ligne — **[Valeur nette](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/nav.md)** | Vert foncé, trait plein | Valeur totale du portefeuille aux prix de marché actuels |
| Ligne — **[Capital versé](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital/index.md)** | Gris, trait pointillé | Capital externe net apporté au fil du temps |

**L'écart entre les deux lignes est votre P&L total** : tous les gains engrangés depuis l'origine (latents, réalisés, intérêts, dividendes, et gains ou pertes de change sur les liquidités détenues dans une autre devise) moins les frais et les impôts. L'infobulle affiche les deux lignes, le P&L total en vert ou en rouge, et la décomposition : **Actifs au coût** (l'aire bleue, actifs transférés entre vos courtiers compris), **Rendements** et **Capital**.

**Les actifs valorisés à leur prix d'achat**, comme les prêts P2P sans prix de marché live, maintiennent la NAV proche du Coût d'achat, si bien que l'écart peut être mince : lisez le **P&L total** dans l'infobulle.

**Argent provenant d'un courtier hors de la vue.** Sur la page d'un courtier, ou avec le filtre de courtier activé, l'argent reçu d'un courtier hors de la vue est du **Capital**, comme le serait un dépôt — ou de nouveau des **Rendements**, s'il rapporte des rendements que vous aviez retirés auparavant. L'argent envoyé à un courtier hors de la vue sort d'abord du **Capital**, puis des **Rendements**, comme le ferait un retrait. Il en va de même pour la moitié d'un transfert dont l'autre moitié a été supprimée ou dissociée, dans toutes les vues.

🔗 **Théorie** : [Capital versé et P&L total](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital/index.md) · [Décomposition des liquidités](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/cash-pools.md#three-pool-cash-model)

## 📉 % — taux de rendement

Chaque ligne est le rendement accumulé depuis le début de la période sélectionnée :

| Série | Ce qu'elle montre |
|--------|--------------|
| **[MWRR cumulé](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/mwrr.md)** | Votre rendement personnel pondéré par les flux, tenant compte du calendrier des dépôts |
| **[TWRR](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md)** | Rendement pur de la stratégie d'actifs, sans tenir compte du moment de vos dépôts |
| **[ROI](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/roi.md)** | Rendement brut sur le capital net investi |

L'écart entre le MWRR et le TWRR est l'[Effet timing](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/timing-effect.md). La ligne MWRR présente un trou les jours sans MWRR — une valeur nulle ou négative, ou des retraits nets qui ne laissent aucun capital investi — selon la même règle que les cartes MWRR ([MWRR](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/mwrr.md)). La ligne TWRR présente un trou les jours où votre portefeuille vaut zéro ou moins, par exemple après que vous avez tout vendu et retiré les liquidités, selon la même règle que la carte TWRR ; après de nouveaux dépôts, elle reprend là où elle s'était arrêtée. Une période sans dépôt ni retrait ne comporte aucun jour avec TWRR ; la ligne est donc vide ([Quand aucun TWRR n'est affiché](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md#when-no-twrr)). La ligne ROI n'a pas de trou. Quand le dernier jour de la période n'en a pas, la [bannière de qualité des données](../index.md#data-quality-banner) indique *Le MWRR ne peut pas être calculé pour cette période*.

---

## 〰️ Comment les lignes sont tracées {: #line-shape }

Chaque graphique relie ses points selon l'une de trois formes : **Segments** (par défaut, une ligne droite entre deux points), **Escalier** (chaque valeur se maintient jusqu'à la suivante) ou **Courbe lissée** (une ligne douce qui ne passe jamais au-dessus ni en dessous des deux points voisins, de sorte qu'elle ne trace aucune valeur qui n'a jamais existé). Vous choisissez la forme à la première page de la visite de bienvenue, puis dans **Paramètres → Préférences** ; elle est conservée avec votre compte et s'applique à tous les graphiques, dans chaque navigateur depuis lequel vous vous connectez, jusqu'à ce que vous donniez à un graphique sa propre forme. Tant que vous n'en avez pas choisi une, elle suit la valeur par défaut de l'administrateur. Sur les pages de détail d'un actif et de FX, les paramètres du graphique comportent aussi une ligne **Forme de la ligne**, pour donner à ce graphique sa propre forme. La forme ne change que la façon dont les points sont reliés : la valeur d'un jour dans l'infobulle est toujours celle que le rapport contient pour ce jour. Là où un graphique affiche des semaines ou des mois, les points ne sont pas des marches : **Escalier** y trace donc des segments.

---

## 🔗 Voir aussi

- 💰 **[Cartes KPI](../kpi-cards.md)** — Valeur nette, P&L période, Rendements
- 💼 **[NAV / Valeur nette](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/nav.md)**
- 💸 **[Capital versé et P&L total](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital/index.md)**
- 📈 **[TWRR](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md)** · **[MWRR](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/mwrr.md)** · **[Effet timing](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/timing-effect.md)**
- 🛠️ **[Fonctionnement interne des graphiques](../../../developer/frontend/components/charts/index.md)** — pour les développeurs : comment ces graphiques sont construits

---

*[⬅️ Retour à la vue d'ensemble du tableau de bord](../index.md)*

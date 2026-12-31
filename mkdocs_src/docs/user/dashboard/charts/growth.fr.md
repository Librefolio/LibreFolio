# 📈 Graphique de croissance du portefeuille {: #portfolio-growth-chart }

Comment le portefeuille a-t-il progressé ? La bascule **Abs / % / P&L** répond en argent, en taux de rendement ou en argent réellement gagné ([vue P&L](pnl.md)).

<div class="lf-screenshot-carousel" data-carousel="carousel-growth" data-carousel-interval="5000" data-show-titles="true" style="margin: 1.5rem 0 2.5rem 0;">
  <div class="lf-screenshot-carousel-item is-active chart-crop-container" data-title="📈 Mode absolu" alt="Graphique de croissance — Mode absolu">
     <img class="gallery-img" data-category="dashboard" data-name="main" alt="Graphique de croissance — Mode absolu : les aires Coût d'achat, Rendements et Capital, la ligne de la Valeur nette et la ligne pointillée du Capital versé">
  </div>
  <div class="lf-screenshot-carousel-item chart-crop-container" data-title="📈 Mode pourcentage" alt="Graphique de croissance — Mode pourcentage">
     <img class="gallery-img" data-category="dashboard" data-name="main-pct" alt="Graphique de croissance — Mode pourcentage : les lignes MWRR, TWRR et ROI à partir de 0 % au début de la période">
  </div>
</div>

- **Votre vue est mémorisée** — avec la sous-vue P&L, dans ce navigateur et pour chaque utilisateur, et les pages de courtier la partagent. Le graphique démarre sur **Abs**.
- **Pas de données de taux de rendement** — **%** est grisé et le graphique affiche **Abs**, mais conserve votre choix : **%** revient dès qu'il y a des données à tracer (une autre période ou un autre courtier, ou la prochaine fois que vous ouvrez le graphique), sauf si vous choisissez une autre vue entre-temps.
- **Une longue période** est regroupée en semaines, puis en mois, et, pour un historique de plusieurs décennies, en années ; un badge **Hebdomadaire**, **Mensuel** ou **Annuel** indique lequel.
- **Masquer les montants** (le bouton en forme d'œil dans la barre supérieure) transforme chaque montant de l'axe et des infobulles en `•••` ; les signes, les devises, les lignes et les couleurs restent. Voir [Mode confidentialité](../../settings/preferences.md#privacy-mode).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="privacy-masked" alt="Le tableau de bord avec Masquer les montants activé : le bouton œil barré dans l'en-tête, les montants des cartes KPI et des Soldes de trésorerie affichés en ••• avec leur signe et leur devise, les pourcentages toujours lisibles, et l'axe Croissance du portefeuille masqué" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 💶 Abs — valeurs absolues

| Série | Signification |
|--------|---------|
| **Coût d'achat** (aire) | Ce que vous ont coûté les positions que vous détenez (coût moyen × quantité) |
| **Rendements** (aire) | Rendements détenus en liquidités (dividendes, intérêts, plus-values réalisées non encore réinvesties, gains de change sur les liquidités que vous détenez dans une autre devise) |
| **Capital** (aire) | Dépôts pas encore investis, détenus en liquidités |
| **[Valeur nette](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/nav.md)** (ligne) | Valeur totale du portefeuille aux prix de marché actuels |
| **[Capital versé](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital/index.md)** (ligne pointillée) | Capital externe net apporté au fil du temps |

**L'écart entre les deux lignes est votre P&L total** : tous les gains engrangés depuis l'origine (latents, réalisés, intérêts, dividendes, et gains ou pertes de change sur les liquidités détenues dans une autre devise) moins les frais et les impôts. L'infobulle l'affiche en vert ou en rouge, avec les trois aires sous les noms **Actifs au coût** (actifs transférés entre vos courtiers compris), **Rendements** et **Capital**.

- **Les actifs valorisés à leur prix d'achat**, comme les prêts P2P sans prix de marché live, maintiennent la NAV proche du Coût d'achat, si bien que l'écart peut être mince : lisez le **P&L total** dans l'infobulle.
- **L'argent provenant d'un courtier hors de la vue** (la page d'un courtier, ou le filtre de courtier activé) est du **Capital**, comme le serait un dépôt — ou de nouveau des **Rendements**, s'il rapporte des rendements que vous aviez retirés auparavant.
- **L'argent envoyé à un courtier hors de la vue** sort d'abord du **Capital**, puis des **Rendements**, comme le ferait un retrait. Il en va de même, dans toutes les vues, pour la moitié d'un transfert dont l'autre moitié a été supprimée ou dissociée.

🔗 **Théorie** : [Capital versé et P&L total](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital/index.md) · [Décomposition des liquidités](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/cash-pools.md#three-pool-cash-model)

---

## 📉 % — taux de rendement

Chaque ligne est le rendement accumulé depuis le début de la période sélectionnée :

| Série | Ce qu'elle montre |
|--------|--------------|
| **[MWRR cumulé](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/mwrr.md)** | Votre rendement personnel pondéré par les flux, tenant compte du calendrier des dépôts |
| **[TWRR](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md)** | Rendement pur de la stratégie d'actifs, sans tenir compte du moment de vos dépôts |
| **[ROI](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/roi.md)** | Rendement brut sur le capital net investi |

L'écart entre le MWRR et le TWRR est l'[Effet timing](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/timing-effect.md) : ce que le moment de vos dépôts a ajouté ou retiré.

??? info "📉 Jours sans ligne"

    - Le **MWRR** présente un trou les jours sans MWRR, selon la même règle que les cartes MWRR ([MWRR](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/mwrr.md)) : une valeur nulle ou négative, des retraits nets qui ne laissent aucun capital investi, ou une valeur inconnue. Après que vous avez tout vendu et retiré les liquidités, il reste en revanche plat.
      Quand le dernier jour de la période n'en a pas, la [bannière de qualité des données](../index.md#data-quality-banner) indique *Le MWRR ne peut pas être calculé pour cette période*.
    - Le **TWRR** présente un trou les jours où vos dettes dépassent ce que vous détenez, selon la même règle que la carte TWRR. Après que vous avez tout vendu et retiré les liquidités, il reste plat, et les nouveaux dépôts repartent de là. Une période sans dépôt ni retrait ne comporte aucun jour avec TWRR ; la ligne est donc vide ([Quand aucun TWRR n'est affiché](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md#when-no-twrr)).
    - Le **ROI** n'a pas de trou.

---

## 🔎 Vos transactions sur le graphique {: #operations }

De petits repères sur la ligne montrent les jours où vous avez acheté, vendu ou encaissé quelque chose : vous voyez ainsi comment allait le portefeuille à ce moment-là. Ils apparaissent dans **Abs**, dans **%**, et dans la **Ligne** et les **Chandeliers** de P&L.

<div class="lf-screenshot-carousel" style="margin: 1.5rem 0 2.5rem 0;">
  <div class="lf-screenshot-carousel-item is-active chart-crop-container" alt="Le graphique Croissance du portefeuille en mode P&L, vue Ligne : les repères ronds des achats, des dividendes et des intérêts sur la ligne, une entrée de légende par type, et la liste ouverte des achats sous un repère">
     <img class="gallery-img" data-category="dashboard" data-name="growth-operations" alt="Le graphique Croissance du portefeuille en mode P&L, vue Ligne : les repères ronds des achats, des dividendes et des intérêts sur la ligne, une entrée de légende par type, et la liste ouverte des achats sous un repère">
  </div>
</div>

1. Laissez la souris sur un repère, ou touchez-le : la liste de ces transactions s'ouvre, cinq au plus puis *et N de plus*.
2. Zoomez pour séparer les repères réunis parce que leurs jours sont trop proches.
3. Cliquez sur un type dans la légende pour masquer ou afficher seulement ses repères. Le bouton aux deux flèches à côté d'**Abs**, *Transactions sur le graphique*, les masque ou les affiche tous.

| Repère | Transaction | Au départ |
|------|-------------|----------|
| Triangle vers le haut | Achat | Affiché |
| Triangle vers le bas | Vente | Affiché |
| Pièces | Dividende | Affiché |
| Signe pour cent | Intérêts | Affiché |
| Cadeau | Récompense en nature | Affiché |
| Flèche entrante | Dépôt | Masqué |
| Flèche sortante | Retrait | Masqué |

- **Un repère par type et par jour** — deux achats du même jour en partagent un ; un achat et un dividende sont placés l'un au-dessus de l'autre.
- **Chaque ligne est la transaction telle que vous l'avez enregistrée**, dans sa devise ; la liste n'a pas de total.
- **Vos choix sont mémorisés** dans ce navigateur, pour chaque utilisateur.
- **Aucun repère** pour les frais, les taxes, les changes de devises, les transferts et les ajustements.
- **Dans Revenus**, le bouton est désactivé : les barres montrent déjà le même argent.

---

## 〰️ Comment les lignes sont tracées {: #line-shape }

Chaque graphique relie ses points selon l'une de trois formes :

- **Segments** (par défaut) — une ligne droite entre deux points ;
- **Escalier** — chaque valeur se maintient jusqu'à la suivante ;
- **Courbe lissée** — une ligne douce qui ne passe jamais au-dessus ni en dessous des deux points voisins, de sorte qu'elle ne trace aucune valeur qui n'a jamais existé.

Vous choisissez la forme à la première page de la visite de bienvenue, puis dans **Paramètres → Préférences**. Elle est conservée avec votre compte et s'applique à tous les graphiques, dans chaque navigateur depuis lequel vous vous connectez ; tant que vous n'en avez pas choisi une, elle suit la valeur par défaut de l'administrateur. Sur les pages de détail d'un actif et de FX, la ligne **Forme de la ligne** des paramètres du graphique donne à ce graphique sa propre forme.

La forme ne change que la façon dont les points sont reliés : la valeur d'un jour dans l'infobulle est toujours celle que le rapport contient pour ce jour. Là où un graphique affiche des semaines ou des mois, les points ne sont pas des marches : **Escalier** y trace donc des segments.

---

## 🔗 Voir aussi

- 💰 **[Cartes KPI](../kpi-cards.md)** — Valeur nette, P&L période, Rendements
- 💼 **[NAV / Valeur nette](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/nav.md)**
- 💸 **[Capital versé et P&L total](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital/index.md)**
- 📈 **[TWRR](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md)** · **[MWRR](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/mwrr.md)** · **[Effet timing](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/timing-effect.md)**
- 🛠️ **[Fonctionnement interne des graphiques](../../../developer/frontend/components/charts/index.md)** — pour les développeurs : comment ces graphiques sont construits

---

*[⬅️ Retour à la vue d'ensemble du tableau de bord](../index.md)*

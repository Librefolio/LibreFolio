# 📊 Graphiques

Sous les cartes KPI, le graphique **Croissance du portefeuille** et le panneau **Allocation des actifs** montrent le parcours de votre portefeuille et sa composition. Les deux suivent la plage temporelle et le filtre de courtier du tableau de bord, et la page d'un courtier les affiche pour ce courtier uniquement.

---

## 📈 Graphique de croissance du portefeuille {: #portfolio-growth-chart }

Le graphique de croissance montre comment votre portefeuille a évolué sur la période sélectionnée : la bascule **Abs / % / P&L** dans son coin supérieur droit alterne entre valeurs absolues, taux de rendement et argent réellement gagné.

Sur une longue période, le graphique regroupe les jours pour rester lisible : en semaines, puis en mois, et, pour un historique de plusieurs décennies, en années. Un badge **Hebdomadaire**, **Mensuel** ou **Annuel** en haut à gauche du graphique indique lequel. Quand rien n'est regroupé, il n'y a pas de badge.

### 〰️ Comment les lignes sont tracées {: #line-shape }

Chaque graphique relie ses points selon l'une de trois formes : **Segments** (par défaut, une ligne droite entre deux points), **Escalier** (chaque valeur se maintient jusqu'à la suivante) ou **Courbe lissée** (une ligne douce qui ne passe jamais au-dessus ni en dessous des deux points voisins, de sorte qu'elle ne trace aucune valeur qui n'a jamais existé). Vous choisissez la forme à la première page de la visite de bienvenue, puis dans **Paramètres → Préférences** ; elle est conservée avec votre compte et s'applique à tous les graphiques, dans chaque navigateur depuis lequel vous vous connectez, jusqu'à ce que vous donniez à un graphique sa propre forme. Tant que vous n'en avez pas choisi une, elle suit la valeur par défaut de l'administrateur. Sur les pages de détail d'un actif et de FX, les paramètres du graphique comportent aussi une ligne **Forme de la ligne**, pour donner à ce graphique sa propre forme. La forme ne change que la façon dont les points sont reliés : la valeur d'un jour dans l'infobulle est toujours celle que le rapport contient pour ce jour. Là où un graphique affiche des semaines ou des mois, les points ne sont pas des marches : **Escalier** y trace donc des segments.

Le graphique mémorise votre dernière vue, sous-vue P&L comprise, dans ce navigateur et pour chaque utilisateur, et la partage avec les pages de courtier. Il démarre sur **Abs**. Sans données de taux de rendement, **%** est grisé et le graphique affiche **Abs**, mais conserve votre choix : **%** revient dès qu'il y a des données à tracer — après un changement de période ou de courtier, ou la prochaine fois que vous ouvrez le graphique — sauf si vous choisissez une autre vue entre-temps.

<div class="lf-screenshot-carousel" data-carousel="carousel-growth" data-carousel-interval="5000" data-show-titles="true" style="margin: 1.5rem 0 2.5rem 0;">
  <div class="lf-screenshot-carousel-item is-active chart-crop-container" data-title="📈 Mode absolu" alt="Graphique de croissance — Mode absolu">
     <img class="gallery-img" data-category="dashboard" data-name="main" alt="Graphique de croissance — Mode absolu">
  </div>
  <div class="lf-screenshot-carousel-item chart-crop-container" data-title="📈 Mode pourcentage" alt="Graphique de croissance — Mode pourcentage">
     <img class="gallery-img" data-category="dashboard" data-name="main-pct" alt="Graphique de croissance — Mode pourcentage">
  </div>
</div>

**Masquer les montants** (le bouton en forme d'œil dans la barre supérieure) transforme chaque montant de l'axe et des infobulles en `•••` ; les signes, les devises, les lignes et les couleurs restent. Voir [Mode confidentialité](../settings/preferences.md#privacy-mode).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="privacy-masked" alt="Le tableau de bord avec Masquer les montants activé : le bouton œil barré dans l'en-tête, les montants des cartes KPI et des Soldes de trésorerie affichés en ••• avec leur signe et leur devise, les pourcentages toujours lisibles, et l'axe Croissance du portefeuille masqué" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 💶 Abs — valeurs absolues

| Élément | Couleur | Signification |
|---------|-------|---------|
| Aire — **Coût d'achat** | Bleu | Ce que vous ont coûté les positions que vous détenez (coût moyen × quantité) |
| Aire — **Rendements** | Émeraude | Rendements détenus en liquidités (dividendes, intérêts, plus-values réalisées non encore réinvesties, gains de change sur les liquidités que vous détenez dans une autre devise) |
| Aire — **Capital** | Vert-gris | Dépôts pas encore investis, détenus en liquidités |
| Ligne — **[Valeur nette](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/nav.md)** | Vert foncé, trait plein | Valeur totale du portefeuille aux prix de marché actuels |
| Ligne — **[Capital versé](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital.md)** | Gris, trait pointillé | Capital externe net apporté au fil du temps |

**L'écart entre les deux lignes est votre P&L total** : tous les gains engrangés depuis l'origine (latents, réalisés, intérêts, dividendes, et gains ou pertes de change sur les liquidités détenues dans une autre devise) moins les frais et les impôts. L'infobulle affiche les deux lignes, le P&L total en vert ou en rouge, et la décomposition : **Actifs au coût** (l'aire bleue, actifs transférés entre vos courtiers compris), **Rendements** et **Capital**.

**Les actifs valorisés à leur prix d'achat**, comme les prêts P2P sans prix de marché live, maintiennent la NAV proche du Coût d'achat, si bien que l'écart peut être mince : lisez le **P&L total** dans l'infobulle.

**Argent provenant d'un courtier hors de la vue.** Sur la page d'un courtier, ou avec le filtre de courtier activé, l'argent reçu d'un courtier hors de la vue est du **Capital**, comme le serait un dépôt — ou de nouveau des **Rendements**, s'il rapporte des rendements que vous aviez retirés auparavant. L'argent envoyé à un courtier hors de la vue sort d'abord du **Capital**, puis des **Rendements**, comme le ferait un retrait. Il en va de même pour la moitié d'un transfert dont l'autre moitié a été supprimée ou dissociée, dans toutes les vues.

🔗 **Théorie** : [Capital versé et P&L total](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital.md) · [Décomposition des liquidités](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital.md#three-pool-cash-model)

### 📉 % — taux de rendement

Chaque ligne est le rendement accumulé depuis le début de la période sélectionnée :

| Série | Ce qu'elle montre |
|--------|--------------|
| **[MWRR cumulé](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/mwrr.md)** | Votre rendement personnel pondéré par les flux, tenant compte du calendrier des dépôts |
| **[TWRR](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md)** | Rendement pur de la stratégie d'actifs, sans tenir compte du moment de vos dépôts |
| **[ROI](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/roi.md)** | Rendement brut sur le capital net investi |

L'écart entre le MWRR et le TWRR est l'[Effet timing](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/timing-effect.md). La ligne MWRR présente un trou les jours sans MWRR — une valeur nulle ou négative, ou des retraits nets qui ne laissent aucun capital investi — selon la même règle que les cartes MWRR ([MWRR](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/mwrr.md)). La ligne TWRR présente un trou les jours où votre portefeuille vaut zéro ou moins, par exemple après que vous avez tout vendu et retiré les liquidités, selon la même règle que la carte TWRR ; après de nouveaux dépôts, elle reprend là où elle s'était arrêtée. Une période sans dépôt ni retrait ne comporte aucun jour avec TWRR ; la ligne est donc vide ([Quand aucun TWRR n'est affiché](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md#when-no-twrr)). La ligne ROI n'a pas de trou. Quand le dernier jour de la période n'en a pas, la [bannière de qualité des données](index.md#data-quality-banner) indique *Le MWRR ne peut pas être calculé pour cette période*.

### 💰 P&L — l'argent que vous avez gagné {: #pnl-mode }

**P&L** trace votre **P&L total** (NAV moins capital versé) : combien d'argent le portefeuille a réellement gagné depuis l'origine. Zoomer ne remet pas le compte à zéro.

Une seconde bascule, en haut à gauche du tracé, choisit comment le dessiner (icônes seules sur un graphique étroit) :

| Vue | Ce qu'elle dessine | La question à laquelle elle répond |
|------|---------------|------------------------|
| **Ligne** | Le P&L accumulé sous forme d'une seule ligne | Comment mon résultat a-t-il évolué au fil du temps ? |
| **Chandeliers** | Un chandelier par période, d'un jour à une année | Quelle a été l'amplitude du mouvement à l'intérieur de chaque période ? |
| **Revenus** | Des barres des liquidités qui ont réellement circulé | D'où vient l'argent, et combien m'a-t-il coûté ? |

#### Ligne — P&L accumulé {: #pnl-line }

- La ligne est **verte au-dessus de zéro et rouge en dessous**.
- Une **ligne grise pointillée** marque le P&L du premier jour de la vue : l'écart avec elle correspond à ce que vous avez gagné ou perdu depuis le bord gauche.

<div class="lf-screenshot-carousel" style="margin: 1.5rem 0 2.5rem 0;">
  <div class="lf-screenshot-carousel-item is-active chart-crop-container" alt="Le graphique Croissance du portefeuille en mode P&L, vue Ligne : la ligne du P&L total en vert, la ligne grise pointillée au P&L du premier jour de la vue, et une ligne pointillée par courtier">
     <img class="gallery-img" data-category="dashboard" data-name="growth-pnl-line" alt="Le graphique Croissance du portefeuille en mode P&L, vue Ligne : la ligne du P&L total en vert, la ligne grise pointillée au P&L du premier jour de la vue, et une ligne pointillée par courtier">
  </div>
</div>

**Lignes par courtier.** Avec deux courtiers ou plus dans le périmètre, chaque courtier reçoit une ligne pointillée et une ligne d'infobulle avec sa quote-part du total ; les quotes-parts s'additionnent au total chaque jour. La ligne d'un courtier est le P&L réalisé pendant que la valeur se trouvait chez ce courtier : déplacer de l'argent ou des titres entre deux de vos courtiers n'est ni un gain ni une perte, aucune ligne ne saute donc à l'arrivée d'un transfert.

- **En transit** — jusqu'à l'arrivée du transfert, la valeur et ses variations de prix ou de taux de change restent chez le courtier qu'elle a quitté.
- **Parts de propriété différentes** — quand les deux courtiers ont des [parts de propriété](../brokers/sharing.md) différentes, la ligne du courtier receveur conserve une marche le jour de l'arrivée : la même marche que celle affichée par le total.
- **Aucune valeur le jour de l'arrivée** — si un taux de change manque, ou si le titre n'a pas encore de prix et qu'aucun coût n'a été enregistré à son arrivée, le saut subsiste : rien n'est deviné. Un titre sans aucun prix est valorisé au coût que le courtier receveur enregistre pour lui, la valeur que LibreFolio lui attribue à cet endroit ; si une partie de ce que ce courtier a payé pour l'actif était déjà inconnue, sa propre ligne absorbe l'écart.
- **Courtiers hors de la vue** — sur la page d'un courtier, ou avec le filtre de courtier activé, les titres envoyés à ou reçus d'un courtier hors de la vue comptent comme du capital à leur valeur de marché ce jour-là — à leur coût s'ils n'ont aucun prix — et non comme un gain ou une perte ; l'argent compte comme un dépôt ou un retrait. Quand l'autre courtier d'un transfert est supprimé, la moitié restante n'est plus un transfert : les titres deviennent un ajustement, compté comme du capital à leur coût plutôt qu'à leur valeur de marché, et l'argent un dépôt ou un retrait (voir [Modifier ou supprimer un courtier](../brokers/index.md)). Seuls les titres envoyés dont le coût moyen nécessite un taux de change manquant restent un transfert, compté à la valeur de marché.

Avec un seul courtier, ou sur la page d'un courtier, seul le total est tracé.

🔗 **Théorie** : [Transferts internes dans les lignes par courtier](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital.md#internal-transfers-broker-lines)

#### Chandeliers — l'amplitude à l'intérieur de la période {: #pnl-candles }

Chaque période de la [largeur que vous choisissez](#pnl-width) devient un **chandelier** composé de valeurs de P&L, et non de prix. Sa **clôture** est exactement le P&L total que la vue **Ligne** affiche pour ce jour.

<div class="lf-screenshot-carousel" style="margin: 1.5rem 0 2.5rem 0;">
  <div class="lf-screenshot-carousel-item is-active chart-crop-container" alt="Le graphique Croissance du portefeuille en mode P&L, vue Chandeliers avec la largeur 3D : les chandeliers de P&L synthétiques, les boutons de largeur de 3D à 6M dans le coin supérieur droit du tracé, les libellés de période sur l'axe, et la mention Synthétique sous le graphique">
     <img class="gallery-img" data-category="dashboard" data-name="growth-pnl-candles" alt="Le graphique Croissance du portefeuille en mode P&L, vue Chandeliers avec la largeur 3D : les chandeliers de P&L synthétiques, les boutons de largeur de 3D à 6M dans le coin supérieur droit du tracé, les libellés de période sur l'axe, et la mention Synthétique sous le graphique">
  </div>
</div>

!!! warning "Les plus hauts et les plus bas sont hypothétiques"

    Le haut et le bas d'un chandelier additionnent le plus haut et le plus bas quotidiens de chaque actif, qui n'ont pas été atteints au même moment : cet état du portefeuille n'a peut-être jamais existé, comme l'indique la mention sous le graphique (*Synthétique — les plus hauts/plus bas inter-actifs sont hypothétiques et non simultanés*). Lisez-les comme l'amplitude que le portefeuille *aurait pu* atteindre.

Attendez-vous aussi à :

- **Aucun volume** — le P&L d'un portefeuille n'a pas de volume échangé.
- **Corps fins, longues mèches** — l'ouverture et la clôture sont généralement proches tandis que l'amplitude cumulée est large.
- **Lacunes** — un jour où un actif détenu n'a pas pu être valorisé n'affiche aucun chandelier, plutôt qu'un chandelier deviné.

L'infobulle donne la période, l'**Ouverture**, la **Clôture**, le **Plus haut** et le **Plus bas**, plus une ligne par courtier quand deux courtiers ou plus sont dans le périmètre.

#### Revenus — les liquidités qui ont réellement circulé {: #pnl-income }

La vue **Revenus** laisse les valorisations de côté et trace vos flux de trésorerie réels. Chaque barre est la **somme** des flux de sa période, sur trois colonnes au maximum :

| Colonne | Barres | Ce qu'elle représente |
|--------|------|--------------------|
| Revenus et coûts | **Dividende** · **Intérêts** au-dessus de zéro, **Frais et impôts** en dessous | Ce que le portefeuille vous a versé, et ce que l'activité vous a coûté |
| Dépôts | **Dépôt** | De l'argent frais que vous avez apporté (les retraits ne sont pas dessinés) |
| Achats | **Coût d'achat**, en deux zones : **Nouveau capital** en bas, **Réinvesti** en haut | Ce que vous avez dépensé en achats, réparti selon l'origine de l'argent |

<div class="lf-screenshot-carousel" style="margin: 1.5rem 0 2.5rem 0;">
  <div class="lf-screenshot-carousel-item is-active chart-crop-container" alt="Le graphique Croissance du portefeuille en mode P&L, vue Revenus en 1M : des groupes mensuels de barres pour les Intérêts, les Frais et impôts sous zéro, le Dépôt et le Coût d'achat">
     <img class="gallery-img" data-category="dashboard" data-name="growth-pnl-income" alt="Le graphique Croissance du portefeuille en mode P&L, vue Revenus en 1M : des groupes mensuels de barres pour les Intérêts, les Frais et impôts sous zéro, le Dépôt et le Coût d'achat">
  </div>
</div>

Comment le lire :

- **Nouveau capital ou réinvesti.** Un achat dépense d'abord les rendements déjà détenus en liquidités chez ce courtier (**Réinvesti**, en vert comme dans **Abs**) ; le reste est du **Nouveau capital** (en bleu). L'argent transféré vers ou depuis un courtier hors de la vue modifie ces liquidités comme le ferait un dépôt ou un retrait, comme dans **Abs** ci-dessus. Les ventes ne sont jamais dessinées.
- **Les signes sont conservés.** Une correction négative sur un dividende passé réduit la barre de dividende ; les frais et impôts restent sous zéro.
- **Cela correspond aux KPI.** Pour les mêmes dates et courtiers, **Dividende**, **Intérêts** et **Récompense** s'additionnent exactement à la ligne **Revenus** de la [carte P&L période](kpi-cards.md#card-1-period-pl).
- **Une seule entrée de légende.** Les deux zones d'achat portent le nom **Coût d'achat** : un clic masque les deux, ainsi que l'aire du même nom dans la vue **Abs**.
- **Taux de change manquants.** Un montant qui ne peut pas être converti à sa date est écarté, et non compté comme zéro ; la [bannière de qualité des données](index.md#data-quality-banner) le signale.

!!! warning "Les barres d'achat ne sont pas le KPI Coût d'achat"

    Les barres sont un **flux** : ce que vous avez dépensé en achats à chaque période. La ligne **Coût d'achat** de la [carte Valeur nette](kpi-cards.md#card-3-net-worth) est un **niveau** : ce que vous ont coûté les positions que vous détenez encore à la date de fin. Les ventes et les achats antérieurs comptent dans le KPI mais n'ont pas de barre.

#### Largeur des chandeliers — de 1D à 1Y {: #pnl-width }

Dans **Chandeliers** et **Revenus**, les boutons du coin supérieur droit du tracé, de **1D** à **1Y**, définissent la durée couverte par un chandelier, ou un groupe de barres. Le graphique affiche toujours toute la plage, et le zoom ne change jamais la largeur.

- **Périodes calendaires.** **1W** va du lundi au dimanche, **1M** est un mois calendaire, **3M** un trimestre, **6M** un semestre, **1Y** une année ; **3D** et **2W** sont des blocs de jours fixes.
- **Libellés de l'axe.** Chaque libellé nomme le début de sa période, même si la plage ne la couvre qu'en partie ; les mois et les années n'apparaissent que là où ils changent, et les libellés trop serrés s'inclinent ou se raréfient.
- **Seules les largeurs qui tiennent** dans le graphique et dans la plage sont proposées ; **Revenus** commence à **1W**.
- **Largeur de départ.** **Chandeliers** prend la largeur la plus fine disponible ; **Revenus** s'ouvre sur **1M**, ou sur la largeur disponible la plus proche, à chaque fois que vous y entrez. Recharger la page réinitialise la largeur.
- **Les périodes partielles sont estompées.** Une période dans laquelle la plage commence en cours de route, ou une dernière période écourtée par une plage se terminant dans le passé, est dessinée estompée, et son infobulle indique *Partielle : N jours sur M*. Sinon, la période en cours est dessinée entière, avec *En cours : N jours sur M*.

---

## 🥧 Panneau de l'allocation {: #allocation-panel }

Le panneau **Allocation des actifs** montre comment votre portefeuille se répartit, aujourd'hui et au fil du temps. Choisissez une dimension avec les boutons **Type**, **Secteur**, **Zone** et **Actif**, chacun accompagné de son icône (la même que dans l'[onglet Allocation](allocation.md#dimensions-and-views)) : quand la carte est trop étroite pour les noms, seules les icônes restent, et s'arrêter sur l'une d'elles, ou un appui long, affiche son nom. Choisissez une vue avec les deux boutons du coin supérieur droit : le camembert pour **Maintenant**, le graphique en aires pour **Historique**.

<div class="lf-screenshot-carousel" data-carousel="carousel-alloc" data-carousel-interval="5000" data-show-titles="true" style="margin: 1.5rem 0 2.5rem 0;">
  <div class="lf-screenshot-carousel-item is-active alloc-crop-container" data-title="Type (actuel)" alt="Allocation par Type — Actuelle">
     <img class="gallery-img" data-category="dashboard" data-name="allocation-type-now" alt="Allocation par Type — Actuelle">
  </div>
  <div class="lf-screenshot-carousel-item alloc-crop-container" data-title="Secteur (actuel)" alt="Allocation par Secteur — Actuelle">
     <img class="gallery-img" data-category="dashboard" data-name="allocation-sector-now" alt="Allocation par Secteur — Actuelle">
  </div>
  <div class="lf-screenshot-carousel-item alloc-crop-container" data-title="Zone (actuelle)" alt="Allocation par zone géographique — Actuelle">
     <img class="gallery-img" data-category="dashboard" data-name="allocation-geo-now" alt="Allocation par zone géographique — Actuelle">
  </div>
  <div class="lf-screenshot-carousel-item alloc-crop-container" data-title="Type (historique)" alt="Historique de l'allocation par Type">
     <img class="gallery-img" data-category="dashboard" data-name="allocation-type-history" alt="Historique de l'allocation par Type">
  </div>
  <div class="lf-screenshot-carousel-item alloc-crop-container" data-title="Secteur (historique)" alt="Historique de l'allocation par Secteur">
     <img class="gallery-img" data-category="dashboard" data-name="allocation-sector-history" alt="Historique de l'allocation par Secteur">
  </div>
  <div class="lf-screenshot-carousel-item alloc-crop-container" data-title="Zone (historique)" alt="Historique de l'allocation par zone géographique">
     <img class="gallery-img" data-category="dashboard" data-name="allocation-geo-history" alt="Historique de l'allocation par zone géographique">
  </div>
</div>

### 🗂️ Quatre dimensions

| Dimension | Ce qu'elle montre |
|-----|--------------|
| **Type** | Ce qu'est chaque position détenue — son [type d'actif](../../financial-theory/instruments/asset-types/index.md), comme Action, ETF, Obligation, Fonds ou Crypto — plus **Liquidités** pour votre trésorerie. Les sous-types comptent avec leur [famille](../../financial-theory/instruments/asset-types/index.md#families-and-subtypes), comme un **ETF actions** avec vos autres ETF. |
| **Secteur** | Secteur d'activité : 💻 Technologie, 🏦 Finance, 💊 Santé, etc. |
| **Zone** | Où vos actifs sont investis, pays par pays, selon la distribution géographique de chaque actif |
| **Actif** | Le poids de chaque actif pris individuellement : une part par actif, avec **Liquidités** pour votre trésorerie. Voir [Actif](#allocation-by-asset). |

### 🕰️ Maintenant et Historique

- **Maintenant** — l'allocation au dernier jour de la plage sélectionnée : un diagramme en anneau pour **Type**, **Secteur** et **Actif**, une carte du monde pour **Zone**. Survolez une part ou un pays pour obtenir son pourcentage et son montant ; par type, l'infobulle affiche aussi le type d'actif sous forme de badge (Liquidités, votre trésorerie, n'en a pas). Par type, le diagramme peut comporter [deux anneaux](#allocation-type-rings).
- **Historique** — un graphique en aires empilées à 100 % montrant l'évolution de l'allocation au fil du temps, pratique pour voir le rééquilibrage. Par type, chaque famille forme une aire ; survoler une date liste ses sous-types, comme *ETF générique* et *ETF actions*.

Le panneau mémorise la vue et l'onglet dans ce navigateur, pour chaque utilisateur, et les partage avec les pages de courtier.

Pour n'examiner qu'une partie de votre portefeuille, avec des filtres, un tableau et une matrice des classes par dimension, cliquez sur le badge **Analyser** à droite du panneau : il termine la rangée des onglets quand le panneau est assez large, sinon il se place avant les boutons de vue. Il ouvre l'[onglet Allocation](allocation.md).

### 🧩 Actif {: #allocation-by-asset }

Quels actifs individuels pèsent le plus ? **Actif** décompose le portefeuille actif par actif plutôt que par catégorie.

- **Maintenant** — un camembert avec le poids de chaque actif au dernier jour de la plage sélectionnée. Chaque part affiche l'icône de son actif — la sienne, ou celle de son type quand il n'en a pas ou qu'elle ne peut pas être chargée ; la trésorerie affiche celle des Liquidités. Il n'y a pas de légende : survolez une part pour lire le type d'actif, sous forme de badge, puis le nom, le pourcentage et le montant.
- **Historique** — l'évolution de la distribution par actif au fil du temps. **Les positions clôturées sont incluses**, un actif que vous avez vendu apparaît donc encore les jours où vous le déteniez.
- **Les couleurs** suivent le poids d'aujourd'hui : l'actif le plus lourd reçoit la première couleur, puis les autres par ordre de poids, puis les actifs clôturés, le plus récemment clôturé en premier. Le camembert, l'historique et les lignes du [Rendement des positions](positions.md#return-of-the-positions) utilisent la même couleur pour le même actif.

### 🍩 Deux anneaux par type {: #allocation-type-rings }

Dès que vous détenez un actif doté d'un sous-type, comme un **ETF actions** ou un **Crowdfunding immobilier**, le diagramme en anneau **Maintenant** de **Type** dessine deux anneaux :

- **Anneau intérieur** — une part par famille, avec son icône quand la place le permet : tous vos ETF (l'**ETF** générique et tous ses sous-types) ensemble, **Crowdfund** avec **Crowdfunding immobilier**, et tous les autres types, y compris **Liquidités**, chacun de son côté. Ce sont les familles que le [menu Type](../assets/create-edit.md#choosing-the-asset-type) de l'actif regroupe.
- **Anneau extérieur** — plus fin et détaché, il décompose chaque famille comportant un sous-type en ses membres, dans des nuances de la couleur de la famille, avec un libellé là où il y a de la place. Le membre générique s'appelle *ETF générique* ou *Crowdfund générique*.
- **Survolez** une part pour obtenir son pourcentage et son montant ; sur l'anneau extérieur, une dernière ligne commençant par **↳** donne le pourcentage de toute la famille.
- **La légende** ne liste que les familles : cliquer sur l'une d'elles masque ses parts sur les deux anneaux.

Sans aucun sous-type, le diagramme en anneau conserve un seul anneau.

### 💵 La trésorerie en tant que Liquidités

Votre trésorerie constitue la part **Liquidités** de **Type**, **Secteur** et **Actif** ; la carte **Zone** l'exclut, car la trésorerie n'appartient à aucun pays. Avec le filtre de courtier activé, le panneau n'affiche que les actifs et la trésorerie des courtiers sélectionnés.

### ➖ Trésorerie négative {: #allocation-negative-cash }

Le pourcentage de chaque part est son montant divisé par la somme de toutes les parts, trésorerie comprise ; une trésorerie négative modifie donc les pourcentages :

- **Trésorerie sous zéro, actifs au-dessus** — par exemple 1 500 € d'actions avec une trésorerie à −500 € en découvert : les parts totalisent 1 000 €, donc **Liquidités** affiche −50 % et les actions 150 %. Les pourcentages totalisent toujours 100 %.
- **Plus rien à répartir** — quand les parts totalisent zéro ou moins, aucune part n'a de pourcentage : 500 € d'actions achetées avec un découvert de −500 €, ou un portefeuille que vous avez vidé, dont l'unique part est **Liquidités** à zéro. Chaque part affiche `—` au lieu d'un pourcentage et conserve son montant, et le graphique n'a rien à tracer et le dit. Dans **Historique**, un jour où les parts totalisent zéro ou moins n'a pas de pourcentages non plus.
- **Un minuscule reliquat** de 0,00001 unité ou moins, qu'une vente de presque toutes les unités peut laisser, n'est pas une position : il n'a pas de part.

---

## 🔗 Voir aussi

- 💰 **[Cartes KPI](kpi-cards.md)** — Valeur nette, P&L période, Rendements
- 💼 **[NAV / Valeur nette](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/nav.md)**
- 💸 **[Capital versé et P&L total](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital.md)**
- 📈 **[TWRR](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md)** · **[MWRR](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/mwrr.md)** · **[Effet timing](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/timing-effect.md)**
- 🛠️ **[Fonctionnement interne des graphiques](../../developer/frontend/components/charts/index.md)** — pour les développeurs : comment ces graphiques sont construits

---

*[⬅️ Retour à la vue d'ensemble du tableau de bord](index.md)*

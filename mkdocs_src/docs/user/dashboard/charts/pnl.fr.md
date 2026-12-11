# 💰 P&L — l'argent que vous avez gagné {: #pnl-mode }

**P&L** trace votre **P&L total** (NAV moins capital versé) : combien d'argent le portefeuille a réellement gagné depuis l'origine. Zoomer ne remet pas le compte à zéro.

Une seconde bascule, en haut à gauche du tracé, choisit comment le dessiner (icônes seules sur un graphique étroit) :

| Vue | Ce qu'elle dessine | La question à laquelle elle répond |
|------|---------------|------------------------|
| **Ligne** | Le P&L accumulé sous forme d'une seule ligne | Comment mon résultat a-t-il évolué au fil du temps ? |
| **Chandeliers** | Un chandelier par période, d'un jour à une année | Quelle a été l'amplitude du mouvement à l'intérieur de chaque période ? |
| **Revenus** | Des barres des liquidités qui ont réellement circulé | D'où vient l'argent, et combien m'a-t-il coûté ? |

## Ligne — P&L accumulé {: #pnl-line }

- La ligne est **verte au-dessus de zéro et rouge en dessous**.
- Une **ligne grise pointillée** marque le P&L du premier jour de la vue : l'écart avec elle correspond à ce que vous avez gagné ou perdu depuis le bord gauche.

<div class="lf-screenshot-carousel" style="margin: 1.5rem 0 2.5rem 0;">
  <div class="lf-screenshot-carousel-item is-active chart-crop-container" alt="Le graphique Croissance du portefeuille en mode P&L, vue Ligne : la ligne du P&L total en vert, la ligne grise pointillée au P&L du premier jour de la vue, et une ligne pointillée par courtier">
     <img class="gallery-img" data-category="dashboard" data-name="growth-pnl-line" alt="Le graphique Croissance du portefeuille en mode P&L, vue Ligne : la ligne du P&L total en vert, la ligne grise pointillée au P&L du premier jour de la vue, et une ligne pointillée par courtier">
  </div>
</div>

**Lignes par courtier.** Avec deux courtiers ou plus dans le périmètre, chaque courtier reçoit une ligne pointillée et une ligne d'infobulle avec sa quote-part du total ; les quotes-parts s'additionnent au total chaque jour. La ligne d'un courtier est le P&L réalisé pendant que la valeur se trouvait chez ce courtier : déplacer de l'argent ou des titres entre deux de vos courtiers n'est ni un gain ni une perte, aucune ligne ne saute donc à l'arrivée d'un transfert.

- **En transit** — jusqu'à l'arrivée du transfert, la valeur et ses variations de prix ou de taux de change restent chez le courtier qu'elle a quitté.
- **Parts de propriété différentes** — quand les deux courtiers ont des [parts de propriété](../../brokers/sharing.md) différentes, la ligne du courtier receveur conserve une marche le jour de l'arrivée : la même marche que celle affichée par le total.
- **Aucune valeur le jour de l'arrivée** — si un taux de change manque, ou si le titre n'a pas encore de prix et qu'aucun coût n'a été enregistré à son arrivée, le saut subsiste : rien n'est deviné. Un titre sans aucun prix est valorisé au coût que le courtier receveur enregistre pour lui, la valeur que LibreFolio lui attribue à cet endroit ; si une partie de ce que ce courtier a payé pour l'actif était déjà inconnue, sa propre ligne absorbe l'écart.
- **Courtiers hors de la vue** — sur la page d'un courtier, ou avec le filtre de courtier activé, les titres envoyés à ou reçus d'un courtier hors de la vue comptent comme du capital à leur valeur de marché ce jour-là — à leur coût s'ils n'ont aucun prix — et non comme un gain ou une perte ; l'argent compte comme un dépôt ou un retrait. Quand l'autre courtier d'un transfert est supprimé, la moitié restante n'est plus un transfert : les titres deviennent un ajustement, compté comme du capital à leur coût plutôt qu'à leur valeur de marché, et l'argent un dépôt ou un retrait (voir [Modifier ou supprimer un courtier](../../brokers/index.md)). Seuls les titres envoyés dont le coût moyen nécessite un taux de change manquant restent un transfert, compté à la valeur de marché.

Avec un seul courtier, ou sur la page d'un courtier, seul le total est tracé.

🔗 **Théorie** : [Transferts internes dans les lignes par courtier](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital/broker-lines.md#internal-transfers-broker-lines)

## Chandeliers — l'amplitude à l'intérieur de la période {: #pnl-candles }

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

## Revenus — les liquidités qui ont réellement circulé {: #pnl-income }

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
- **Cela correspond aux KPI.** Pour les mêmes dates et courtiers, **Dividende**, **Intérêts** et **Récompense** s'additionnent exactement à la ligne **Revenus** de la [carte P&L période](../kpi-cards.md#card-1-period-pl).
- **Une seule entrée de légende.** Les deux zones d'achat portent le nom **Coût d'achat** : un clic masque les deux, ainsi que l'aire du même nom dans la vue **Abs**.
- **Taux de change manquants.** Un montant qui ne peut pas être converti à sa date est écarté, et non compté comme zéro ; la [bannière de qualité des données](../index.md#data-quality-banner) le signale.

!!! warning "Les barres d'achat ne sont pas le KPI Coût d'achat"

    Les barres sont un **flux** : ce que vous avez dépensé en achats à chaque période. La ligne **Coût d'achat** de la [carte Valeur nette](../kpi-cards.md#card-3-net-worth) est un **niveau** : ce que vous ont coûté les positions que vous détenez encore à la date de fin. Les ventes et les achats antérieurs comptent dans le KPI mais n'ont pas de barre.

## Largeur des chandeliers — de 1D à 1Y {: #pnl-width }

Dans **Chandeliers** et **Revenus**, les boutons du coin supérieur droit du tracé, de **1D** à **1Y**, définissent la durée couverte par un chandelier, ou un groupe de barres. Le graphique affiche toujours toute la plage, et le zoom ne change jamais la largeur.

- **Périodes calendaires.** **1W** va du lundi au dimanche, **1M** est un mois calendaire, **3M** un trimestre, **6M** un semestre, **1Y** une année ; **3D** et **2W** sont des blocs de jours fixes.
- **Libellés de l'axe.** Chaque libellé nomme le début de sa période, même si la plage ne la couvre qu'en partie ; les mois et les années n'apparaissent que là où ils changent, et les libellés trop serrés s'inclinent ou se raréfient.
- **Seules les largeurs qui tiennent** dans le graphique et dans la plage sont proposées ; **Revenus** commence à **1W**.
- **Largeur de départ.** **Chandeliers** prend la largeur la plus fine disponible ; **Revenus** s'ouvre sur **1M**, ou sur la largeur disponible la plus proche, à chaque fois que vous y entrez. Recharger la page réinitialise la largeur.
- **Les périodes partielles sont estompées.** Une période dans laquelle la plage commence en cours de route, ou une dernière période écourtée par une plage se terminant dans le passé, est dessinée estompée, et son infobulle indique *Partielle : N jours sur M*. Sinon, la période en cours est dessinée entière, avec *En cours : N jours sur M*.

---

## 🔗 Voir aussi

- 💰 **[Cartes KPI](../kpi-cards.md)** — Valeur nette, P&L période, Rendements
- 💼 **[NAV / Valeur nette](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/nav.md)**
- 💸 **[Capital versé et P&L total](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital/index.md)**
- 📈 **[TWRR](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md)** · **[MWRR](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/mwrr.md)** · **[Effet timing](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/timing-effect.md)**
- 🛠️ **[Fonctionnement interne des graphiques](../../../developer/frontend/components/charts/index.md)** — pour les développeurs : comment ces graphiques sont construits

---

*[⬅️ Retour à la vue d'ensemble du tableau de bord](../index.md)*

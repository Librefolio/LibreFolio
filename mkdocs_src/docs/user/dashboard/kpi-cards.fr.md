# 💰 Cartes KPI

Les trois cartes en haut du Tableau de bord répondent d'un coup d'œil à trois questions : **combien ai-je gagné sur cette période**, **à quel point mon argent a-t-il travaillé**, et **combien vaut mon portefeuille**.

Elles suivent la plage temporelle et le filtre de courtier en haut de la page, et la page d'un courtier affiche les mêmes cartes pour ce seul courtier. L'icône **?** dans le coin d'une carte ouvre sa section ci-dessous.

<div class="screenshot-container" style="max-width: 700px; margin: 1.5rem auto 2rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="kpi-top" alt="Le haut du Tableau de bord : les contrôles de période, de devise et de courtier, puis les trois cartes KPI — P&L période avec ses quatre lignes, Rendements avec l'effet timing et quatre rendements, Valeur nette avec ses lignes et ses barres">
</div>

- 📉 **[Carte 1 — P&L période](#card-1-period-pl)** — l'argent que vos investissements ont gagné sur la période
- 📈 **[Carte 2 — Rendements](#card-2-returns)** — vos rendements en pourcentage, et ce que votre timing leur a fait
- 💰 **[Carte 3 — Valeur nette](#card-3-net-worth)** — ce que vous possédez, et votre gain depuis le début

!!! note "Les courtiers partagés comptent pour votre part"

    Le Tableau de bord additionne les courtiers que vous **possédez** avec une part supérieure à 0 %, chacun au prorata de cette part : un propriétaire à 50 % voit la moitié de la valeur et du P&L du courtier. Les courtiers où vous êtes éditeur ou lecteur ne sont pas comptés ici ; leur propre page les affiche, avec leurs montants complets. Voir [Partage de courtiers](../brokers/sharing.md).

---

## 📉 Carte 1 — P&L période {: #card-1-period-pl }

Combien d'argent vos investissements ont-ils gagné sur la période sélectionnée ? La carte **P&L période** y répond, en excluant l'argent que vous avez vous-même apporté ou retiré.

<div class="kpi-card-crop-container card-period-pnl">
    <img class="gallery-img" data-category="dashboard" data-name="kpi-top" alt="Carte P&L période">
</div>

**Indicateurs affichés**

- **P&L période** — le grand chiffre : $\text{NAV}_{\text{end}} - \text{NAV}_{\text{start}} - \text{Net flows}$, les flux nets étant le capital que vous avez apporté ou retiré → [P&L période](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl/index.md)
- **La ligne en dessous** — par exemple `-1,141 € (-1.95%)` : de combien votre P&L total a bougé depuis hier, et cette variation en pourcentage de la valeur du portefeuille d'hier (panneau ci-dessous)
- **Variation non réalisée** — l'évolution du gain ou de la perte latents de vos positions sur la période, effet de change inclus → [P&L période](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl/index.md)
- **Ventes** — la plus-value ou moins-value réalisée sur les ventes de la période, par rapport au coût moyen des unités vendues → [Prix de revient unitaire (PRU)](../../financial-theory/technical-analysis/performance-metrics/weighted-average-cost.md). Un ajustement qui retire des unités compte comme une vente sans contrepartie : une perte à hauteur de ce que ces unités ont coûté ([Ajustements sortants](../../financial-theory/instruments/transaction-types/adjustment.md#outgoing-adjustments))
- **Revenus** — ce que vos actifs et vos liquidités vous ont versé : dividendes, intérêts (coupons et intérêts P2P inclus) et [Récompenses](../../financial-theory/instruments/transaction-types/reward.md) à leur valeur au moment de la réception ; son infobulle donne les trois chiffres → [Dividendes et intérêts](../../financial-theory/instruments/transaction-types/dividend-interest.md)
- **Frais et impôts** — commissions et impôts enregistrés comme transactions ; survolez la ligne pour voir la ventilation → [Frais et impôts](../../financial-theory/instruments/transaction-types/fee.md)

**Comment la lire**

- **Le vert est un gain, le rouge une perte** — et un dépôt ou un retrait n'est ni l'un ni l'autre.
- **Les quatre lignes expliquent le grand chiffre.** Ce qu'elles ne peuvent pas voir figure dans la [vue Période](positions/period.md) :
    - **Effet de change sur les liquidités** — ce que les taux de change ont fait aux liquidités que vous détenez dans une autre devise, une ligne pour chaque courtier dont les liquidités ont été affectées par les taux ;
    - **Transferts à la valeur de marché** — lorsque vous ne regardez qu'une partie de vos courtiers, les titres transférés vers ou depuis un courtier hors de votre sélection comptent à leur valeur de marché du jour, une ligne pour chaque courtier concerné ([comment ça marche](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl/other-effects.md#transfers-at-market-value)) ;
    - **Résidu autre / de réconciliation** — le reste, comme des actifs passant d'un de vos courtiers à un autre le premier ou le dernier jour.
- **La barre la plus longue** correspond à la ligne qui a le plus influé sur votre résultat.

??? info "📏 La ligne sous le grand chiffre — comment elle est calculée"

    C'est la variation de votre P&L total — votre gain ou perte depuis le début — d'hier à aujourd'hui, *aujourd'hui* étant la date de fin de la période. Le pourcentage la compare à la valeur nette d'hier — la valeur de l'ensemble du portefeuille — prise sans son signe :

    $$
    \Delta = \text{Total P}\&\text{L}_{\text{today}} - \text{Total P}\&\text{L}_{\text{yesterday}} \qquad \text{percentage} = \frac{\Delta}{\left|\text{Net Worth}_{\text{yesterday}}\right|} \times 100
    $$

    - **Le signe et la couleur suivent la variation**, même lorsque le P&L total est une perte : de `-558,10 €` à `-466,79 €` pour une valeur nette de 10 000 €, la ligne affiche `+91,31 € (+0,91 %)`.
    - **La base est le portefeuille, non le P&L total** : proche de zéro, un P&L total transformerait la même variation en un pourcentage énorme qui ne dirait rien.
    - **Elle n'est absente que lorsque la période se termine le premier jour de votre portefeuille** : il n'y a pas de jour précédent auquel se comparer. Le pourcentage est omis lorsque la valeur nette d'hier est exactement nulle ; une journée sans variation affiche `0,00 %`.
    - **Le lundi**, la ligne couvre tout le week-end, puisqu'une journée sans marché conserve les prix du dernier jour de bourse.

### 💱 Variation non réalisée par devise {: #unrealized-change-by-currency }

Survolez **Variation non réalisée** pour la ventiler par devise de cotation de vos actifs — ici avec l'euro comme devise d'affichage :

| Ligne | Ce qu'elle montre |
|-----|---------------|
| 📈 **Actifs en USD** | Ce que vos actifs en dollars ont fait *en dollars* — leur propre variation de prix — comptabilisée au taux de change du jour |
| 💱 **Taux USD → EUR** | Ce que le taux de change a fait à ce que vous avez payé pour eux |
| ❔ **USD, non ventilé** | Uniquement lorsque, le premier ou le dernier jour, certains de ces actifs n'avaient pas de taux ou avaient un coût d'achat incomplet : leur variation, en un seul bloc |

Il y a une ligne 📈 pour chaque devise, euro inclus, et une ligne 💱 pour chaque devise autre que votre devise d'affichage ; ensemble, les lignes totalisent **exactement** la variation non réalisée.

Un actif sans aucun prix est valorisé à ce qu'il vous a coûté : ce jour-là, il n'a ni gain ni perte latents et n'ajoute rien à aucune ligne.

??? example "Un ETF américain sur un tableau de bord en euros"

    Pendant la période, vous avez acheté 10 unités pour 400 €, alors qu'elles valaient 500 USD. À la fin de la période, elles valent 550 USD, et 1 USD = 0,75 €. L'infobulle affiche :

    - 📈 **Actifs en USD** : (550 − 500) × 0.75 = **+37,50 €** — votre ETF a gagné 10 % en dollars ;
    - 💱 **Taux USD → EUR** : 500 × 0.75 − 400 = **−25,00 €** — le dollar a perdu de la valeur face à l'euro ;
    - ensemble, la **Variation non réalisée** : 550 × 0.75 − 400 = **+12,50 €**.

🔗 **Théorie** : [Variation non réalisée par devise](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl/by-currency.md#unrealized-change-by-currency) — les formules derrière chaque ligne

---

## 📈 Carte 2 — Rendements {: #card-2-returns }

À quel point votre argent a-t-il travaillé, quelle que soit la taille de votre portefeuille ? La carte **Rendements** répond en pourcentages, et son grand chiffre vous dit si votre timing vous a aidé.

<div class="kpi-card-crop-container card-returns">
    <img class="gallery-img" data-category="dashboard" data-name="kpi-top" alt="Carte Rendements">
</div>

**Indicateurs affichés**

- **Effet timing** — le grand chiffre, en points de pourcentage (pp) : $\text{MWRR}_{\text{cumulative}} - \text{TWRR}$ → [Effet timing](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/timing-effect.md)
- **ROI** — le gain de la période rapporté au capital investi : ce que valait le portefeuille au début de la période, plus les dépôts et moins les retraits effectués depuis. Lorsque la plage commence avant votre première transaction, votre premier dépôt compte aussi comme capital, de sorte que le ROI est le même que sur tout votre historique → [ROI simple](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/roi.md#dashboard-period-roi)
- **TWRR** — la performance de vos choix d'actifs, quel que soit le timing de vos dépôts → [TWRR](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md)
- **MWRR cumulé** et **MWRR annualisé** — votre rendement personnel, timing des dépôts inclus, sur la période et en taux annuel → [MWRR](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/mwrr.md)

**Comment la lire**

- **Timing favorable** (vert) : vous aviez tendance à déposer avant la hausse des prix. **Timing défavorable** (rouge) : vous aviez tendance à déposer aux sommets. Proche de zéro, l'effet timing affiche **Timing neutre**, ni vert ni rouge.
- **Le TWRR juge la stratégie, le MWRR votre résultat personnel** — comme pour un gérant de fonds et un investisseur.
- **Les quatre lignes couvrent toute la période**.
- **`—` indique l'absence de valeur** : un rendement que LibreFolio ne peut pas calculer pour la période.
    - **Le MWRR** affiche `—` lorsque votre portefeuille vaut zéro ou moins à la fin de la période, par exemple après avoir tout vendu et retiré les liquidités ([MWRR](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/mwrr.md)). Le TWRR reste alors au rendement que vous aviez atteint ([Un portefeuille que vous avez vidé](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md#emptied)).
    - **Le TWRR** affiche `—` lorsque vos dettes dépassent ce que vous détenez, ou lorsque la période ne contient aucun dépôt ni retrait ([Quand aucun TWRR n'est affiché](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md#when-no-twrr)).
    - **L'effet timing** a besoin des deux : quand l'un manque, il affiche un `—` gris, sans libellé de timing.
    - **Le ROI n'est jamais `—`** : sans capital investi sur la période, il affiche `0,00 %`.
- **Après avoir tout vendu et retiré les liquidités**, le ROI est votre gain ou votre perte sur tout l'argent que vous avez versé, ici et sur la carte Valeur nette ([Un portefeuille que vous avez vidé](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/roi.md#emptied)).

---

## 💰 Carte 3 — Valeur nette {: #card-3-net-worth }

Combien vaut votre portefeuille à la fin de la période, et combien a-t-il gagné depuis que vous avez commencé ? La carte **Valeur nette** répond, liquidités incluses.

<div class="kpi-card-crop-container card-net-worth">
    <img class="gallery-img" data-category="dashboard" data-name="kpi-top" alt="Carte Valeur nette">
</div>

**Indicateurs affichés**

- **Valeur nette** — le grand chiffre : les titres à la valeur de marché, plus les liquidités, plus tout ce qui est en transit entre vos courtiers → [NAV / Valeur nette](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/nav.md)
- **La ligne en dessous** — par exemple `-1,141 € (-1.95%)` : votre P&L total depuis le début, et entre parenthèses le ROI, c'est-à-dire le P&L total en pourcentage du capital que vous avez investi (panneau ci-dessous)
- **Valeur de marché** — ce que valent aux prix du marché les actifs que vous détenez → [NAV / Valeur nette](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/nav.md)
- **Coût d'achat** — ce que vous ont coûté les positions que vous détenez encore, chaque achat étant valorisé au taux de change de sa propre date → [Valeur comptable](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/book-value.md)
- **Liquidités** — les liquidités chez vos courtiers ; survolez-les pour séparer le capital que vous avez versé des rendements que vous avez réalisés → [Poches de liquidités](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/cash-pools.md#three-pool-cash-model)
- **Capital versé (période)** — les dépôts moins les retraits sur la période, vert vers la droite et rouge vers la gauche ; survolez pour voir les totaux → [Capital versé](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital/index.md)

$$
\text{Total P}\&\text{L} = \text{Net Worth} - \text{Capital put in since the start}
$$

Ce capital correspond à tous les dépôts moins tous les retraits, plus le coût d'achat des titres que vous avez apportés sans liquidités, comme une position d'ouverture ; le ROI entre parenthèses divise le P&L total par ce capital.

**Comment la lire**

- **Date de fin ou période ?** Le grand chiffre et les trois premières lignes sont des valeurs à la date de fin ; le Capital versé (période) ne compte que les mouvements entre le début et la fin.
- **Le petit caret** sur une barre marque sa valeur au début de la période (survolez-le) ; la Valeur de marché passe au rouge lorsqu'elle finit sous sa valeur de début.
- **La Valeur nette inclut les liquidités**, contrairement à la « valeur des titres » d'un relevé bancaire.
- **Le P&L total n'est pas une variation quotidienne** : pour le pouls du jour, voir la petite ligne de la Carte 1.

---

## 🔗 Voir aussi

- 🔍 **[Positions et analyse](positions/index.md)** — les mêmes résultats, position par position
- 📊 **[Graphiques](charts/index.md)** — la vue **P&L** du graphique Croissance suit votre P&L total dans le temps
- 📐 **[Vue d'ensemble des métriques de performance](../../financial-theory/technical-analysis/performance-metrics/index.md)** — chaque métrique de ces cartes, avec sa formule
- 🛠️ **[Détails techniques](../../developer/frontend/pages/index.md#dashboard)** — pour les développeurs : d'où viennent les chiffres des cartes

---

*[⬅️ Retour à la vue d'ensemble du tableau de bord](index.md)*

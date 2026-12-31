# 📈 Période — ce que chaque position a rapporté {: #performance }

Quelles positions ont gagné ou perdu de l'argent sur la période, et comment ? **Période** liste chaque position de la période, ouverte ou
clôturée depuis, les plus fortes variations en premier. LibreFolio la calcule la première fois que vous l'ouvrez, ce qui peut prendre un instant.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="positions-performance-table" alt="L'onglet Positions de Période, vue tableau : une ligne par position de la période avec son P&L période décomposé en variation non réalisée, ventes, revenus et frais" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 📊 Colonnes

- **P&L période**, décomposé comme sur la [carte P&L période](../kpi-cards.md#card-1-period-pl) en **Variation non réalisée**,
  **Ventes**, **Revenus** et **Coûts** →
  [P&L période](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl/index.md)
- **Annualisé** : le résultat de la période exprimé en taux annuel, sur la durée pendant laquelle la position a été détenue dans la période →
  [Rendement annualisé net](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/net-annualized-return.md)
- **Δ1** / **Δ1%** pour les positions ouvertes et, masqués au départ, **Valeur initiale**, **Valeur finale**, **Lot ouvert le plus ancien** et
  **Statut**

!!! example "Une position détenue sur toute la période"

    Une position qui valait 1 000 € au début vaut 1 080 € à la fin et a versé 20 € de dividendes. Son P&L période
    est de +100 € : **Variation non réalisée** +80 €, **Revenus** +20 €.

## 👁️ Comment le lire {: #how-to-read-it }

- Les **positions clôturées** sont en italique, ou portent un badge **Clôturée** dans le graphique. Pour n'afficher qu'un seul type, affichez
  **Statut** et filtrez dessus.
- Le **P&L période d'une position** peut différer de son gain depuis l'origine : seule la période compte.
- **Valeur initiale** et **Valeur finale** sont calculées de la même manière que la **Valeur** dans **Portefeuille**, de sorte que les lignes, ajoutées aux
  **Autres effets de la période**, correspondent à la [carte P&L période](../kpi-cards.md#card-1-period-pl).
- **Un `—` dans Variation non réalisée** signifie qu'une valeur n'a pas pu être calculée, par exemple un taux de change ou un coût
  d'achat manquant : ce n'est pas un zéro.
- Les **titres déplacés entre deux de vos courtiers** partagent leur résultat : le courtier émetteur conserve ce qu'ils ont fait jusqu'à
  leur arrivée, le courtier récepteur ce qu'ils ont fait ensuite. Le total ne change pas.
- **Les pourcentages**, dans la carte et dans **Annualisé**, portent sur la valeur initiale plus tout ce qui est entré dans la
  position pendant la période. Une vente n'en retire rien, et un achat compte autant le premier jour que le dernier.
- **Dans la carte**, les gains s'empilent à droite de zéro et les pertes à gauche, le résultat net fermant la ligne.

??? info "`—` dans Annualisé"

    Une position clôturée dans la période après y avoir été détenue moins de 30 jours affiche `—` : trop court pour qu'un taux annuel
    ait un sens.

---

## 🧩 Autres effets de la période

Ce qui n'appartient à aucune position a ses propres lignes :

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="positions-fx-on-cash" alt="Le tableau Autres effets de la période sous la liste de la Période : effet de change sur les liquidités de deux courtiers, chacun avec sa catégorie et son P&L période" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

| Ligne | Ce qu'elle contient |
|---|---|
| **Revenu non alloué** / **Coûts non alloués** | Revenus et coûts enregistrés sans actif |
| **Effet de change sur les liquidités** | L'effet des taux de change sur les liquidités que vous détenez dans une autre devise, une ligne par courtier dont les liquidités ont bougé |
| **Transferts à la valeur de marché** | Lorsque vous ne consultez qu'une partie de vos courtiers : le gain des titres déplacés vers ou depuis un courtier hors de votre sélection, réalisé avant leur transfert ([Transferts à la valeur de marché](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl/other-effects.md#transfers-at-market-value)) |
| **Autre / résidu de réconciliation** | Ce qui reste (voir ci-dessous) |

??? info "Ce qui entre dans le résidu de réconciliation"

    - Un change de devises assorti d'un coût.
    - La variation du taux de change des liquidités en transit entre deux de vos courtiers.
    - Des titres en transit entre eux le premier ou le dernier jour de la période.
    - Une vente exclue des **Ventes** parce qu'un taux de change ou un coût d'achat manque.
    - Le coût d'achat d'un minuscule reliquat, 0,00001 unité ou moins, qu'une vente de presque toutes les unités peut laisser.

    → [Effet de change sur les liquidités](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl/other-effects.md#fx-on-cash)

??? tip "🙈 Masquer les montants — ce que le graphique montre encore"

    Avec **Masquer les montants** activé (le bouton en forme d'œil dans la barre supérieure), les montants et l'axe du graphique deviennent `•••`, comme dans
    `+€•••`. Les signes, les devises, les pourcentages, la longueur des barres et les couleurs restent, si bien que vous voyez toujours qui a gagné ou perdu. Voir
    [Mode confidentialité](../../settings/preferences.md#privacy-mode).

---

## 🔗 Voir aussi

- 📋 **[Positions](holdings.md)** — ce que vous détenez à la date de fin
- 💰 **[Cartes KPI](../kpi-cards.md)** — le P&L période de l'ensemble du portefeuille

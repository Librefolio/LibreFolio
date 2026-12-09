# 📈 Période — ce que chaque position a rapporté {: #performance }

Quelles positions ont gagné ou perdu de l’argent sur la période, et comment ? **Période** liste toutes les positions de la période, ouvertes ou clôturées depuis, en commençant par les plus fortes variations. LibreFolio la calcule la première fois que vous l’ouvrez, cela peut donc prendre un instant.

**Indicateurs affichés**

- **P&L période**, décomposé comme sur la [carte P&L période](../kpi-cards.md#card-1-period-pl) en **Variation non réalisée**, **Ventes**, **Revenus** et **Coûts** → [P&L période](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl.md)
- **Annualisé** — le résultat de la période en taux annuel, sur la durée pendant laquelle la position a été détenue dans la période ; `—` pour une position clôturée dans la période après moins de 30 jours de détention, trop court pour qu’un taux annuel ait un sens → [Rendement annualisé net](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/net-annualized-return.md)
- **Δ1** / **Δ1%** pour les positions ouvertes et, masqués par défaut, **Valeur de début**, **Valeur de fin**, **Plus ancien lot ouvert** et **Statut**
- **Autres effets de la période** — ce qui n’appartient à aucune position : **Revenus non alloués** et **Coûts non alloués**, enregistrés sans actif ; **Effet de change sur les liquidités**, ce que les taux de change ont fait pendant la période sur les liquidités que vous détenez dans une autre devise, avec une ligne uniquement pour un courtier dont les liquidités ont bougé ; **Transferts à la valeur de marché**, lorsque vous ne regardez qu’une partie de vos courtiers, le gain réalisé avant le franchissement de la limite par les titres transférés vers ou depuis un courtier hors de votre sélection, une ligne par courtier ([Transferts à la valeur de marché](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl.md#transfers-at-market-value)) ; et les **Autres / résidu de rapprochement**, ce qui reste — une devise échangée moyennant un coût, l’évolution du taux de change des liquidités en transit entre deux de vos courtiers, des titres en transit entre eux le premier ou le dernier jour de la période, une vente exclue des **Ventes** faute de taux ou de coût d’achat, ou le coût d’achat d’un minuscule reliquat — 0,00001 unité ou moins, qu’une vente de presque toutes les unités peut laisser et qui ne compte pas comme une position → [Effet de change sur les liquidités](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl.md#fx-on-cash)

**Comment le lire**

- **Les positions clôturées** sont en italique, ou portent un badge **Clôturée** dans le graphique ; pour n’en lister qu’un type, affichez **Statut** et filtrez-le.
- **Dans la Carte**, les gains s’empilent à droite de zéro et les pertes à gauche, le résultat net fermant la ligne ; chaque pourcentage se compare à la valeur de début de la position.
- **Le P&L période d’une position** peut différer de son gain depuis l’origine : seule la période compte.
- **Valeur de début** et **Valeur de fin** sont calculées comme la **Valeur** dans **Portefeuille** — mêmes prix, un actif sans prix à ce qu’il vous a coûté, le taux de change de chaque jour —, de sorte que les lignes plus les **Autres effets de la période** totalisent la [carte P&L période](../kpi-cards.md#card-1-period-pl). Un **`—`** dans **Variation non réalisée** signifie qu’une valeur n’a pas pu être calculée, par exemple un taux de change ou un coût d’achat manquant : ce n’est pas un zéro.
- **Les titres déplacés entre deux de vos courtiers** pendant la période répartissent leur résultat : la ligne du courtier émetteur conserve ce qu’ils ont fait jusqu’à leur arrivée, celle du courtier récepteur ce qu’ils ont fait ensuite ; le total ne change pas.

??? tip "🙈 Masquer les montants — ce que le graphique montre encore"

    Lorsque **Masquer les montants** est activé (le bouton en forme d’œil dans la barre supérieure), les montants et l’axe du graphique deviennent `•••`, comme dans `+€•••`. Les signes, les devises, les pourcentages, les longueurs de barres et les couleurs restent, vous voyez donc toujours qui a gagné ou perdu, et combien par rapport aux autres. Voir [Mode confidentialité](../../settings/preferences.md#privacy-mode).

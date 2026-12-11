# 📐 Agrégation du portefeuille {: #5-portfolio-aggregation }

*§5 du modèle du [Moteur de portefeuille](index.md).*

$$
\mathrm{MV}(t) = \sum_{(a,b) \in S} \mathrm{MV}(a,b,t)
$$

$$
\mathrm{NAV}(t) = \mathrm{MV}(t) + \mathrm{Cash}(t) + \mathrm{InTransit}(t)
$$

$$
\mathrm{Book}(t) = \mathrm{OCB}(t) + \mathrm{Cash}(t) + \mathrm{InTransitBook}(t)
$$

$$
\mathrm{UGL}(t) = \mathrm{NAV}(t) - \mathrm{Book}(t)
$$

$\mathrm{MV}(t)$ et $\mathrm{OCB}(t)$ parcourent les positions détenues à $t$ ([§3](position-state.md#3-position-state)) : la poussière, au seuil ou en dessous, n'est ni dans l'un ni dans l'autre, donc ni dans la NAV ni dans la valeur comptable.

$\mathrm{Cash}(t)$ est la trésorerie de chaque courtier, conservée dans les devises dans lesquelles elle a été enregistrée et valorisée au taux de $t$ :

$$
\mathrm{Cash}(t) = \sum_{b \in S} \sum_{c} N_{b,c}(t) \cdot \mathrm{fx}(c, C^*, t)
$$

où $N_{b,c}(t)$ est le solde du courtier $b$ dans la devise $c$ après ses mouvements datés du jour $t$ ou avant, mis à l'échelle par la [part de propriété](../../../../user/brokers/sharing.md) du courtier. $\mathrm{fx}(c, C^*, t)$ est le dernier taux du jour $t$ ou avant ($1$ pour $c = C^*$).

Le même terme figure dans la NAV et dans la valeur comptable, donc l'effet de taux de change sur la trésorerie s'annule dans l'UGL : il est comptabilisé comme résultat de change ([§6](cash-pools.md#6-three-pool-cash-model-per-broker-k_b-r_b-w)) et appartient au P&L total.

## 🔀 Deux chiffres du P&L latent {: #two-unrealized-figures }

$\mathrm{InTransit}(t)$ et $\mathrm{InTransitBook}(t)$ contiennent la même trésorerie en transit, et les titres circulant entre deux courtiers de $S$ à la valeur de marché, $\mathrm{MV}^{\mathrm{tr}}(t)$, dans le premier et au coût historique, $\mathrm{CB}^{\mathrm{tr}}(t)$, dans le second. La trésorerie s'annule, donc avec $\mathrm{OCB}(t)$ le coût de base des positions détenues ([§3](position-state.md#3-position-state)) :

$$
\mathrm{UGL}(t) = \bigl[\mathrm{MV}(t) - \mathrm{OCB}(t)\bigr] + \bigl[\mathrm{MV}^{\mathrm{tr}}(t) - \mathrm{CB}^{\mathrm{tr}}(t)\bigr]
$$

Le moteur rapporte deux chiffres de P&L latent :

| Chiffre | Définition | Où il apparaît |
|--------|-----------|----------------|
| P&L latent du portefeuille | $\mathrm{UGL}(t) = \mathrm{NAV}(t) - \mathrm{Book}(t)$, titres en transit inclus | `unrealized_gain_loss` du résumé et des points d'historique du rapport de portefeuille (`POST /portfolio/report`) et des résumés de portefeuille et de courtier de l'export IA ; [Valeur comptable — P&L latent](book-value.md) |
| P&L latent de période | $\mathrm{MV}(t) - \mathrm{OCB}(t)$ à chaque frontière de période, positions détenues uniquement | `period_unrealized_gain_loss_start`, `_end`, `_delta` et leur ventilation par devise ; la **Variation non réalisée** du tableau de bord ; le $\Delta\mathrm{UGL}$ du [P&L période](period-pnl/index.md) et les lignes par position du [§7](period-contribution.md#7-period-contribution) |

Ils ne diffèrent que par les titres en transit : un jour où aucun ne circule, ils sont égaux. Un titre en transit à une frontière de période est dans la NAV, donc dans le P&L période, mais dans l'état d'aucune position : sa part du résultat est dans le résidu du [§7](period-contribution.md#7-period-contribution), pas dans $\Delta\mathrm{UGL}$.

## 🏦 Le courtier dans son ensemble {: #whole-broker }

Chaque montant du courtier $b$ — ses quantités, sa trésorerie et ses flux — compte à la [part de propriété](../../../../user/brokers/sharing.md) $s_b$ du courtier : la part d'un propriétaire, $1$ pour un éditeur ou un lecteur.

La vue **courtier dans son ensemble**, destinée à la page courtier, fixe $s_b = 1$ pour chaque courtier, comme un éditeur le voit, quelle que soit la part de l'utilisateur. Le tableau de bord conserve la part du propriétaire.

!!! example "Un courtier détenu à 30 %"

    Un courtier valant 10 000 € détenu à 30 % vaut 3 000 € sur le tableau de bord et 10 000 € dans son ensemble. Détenu à 0 %, il vaut 0 € et 10 000 €.

Pour un courtier unique, les ratios sont identiques dans les deux vues : chaque flux et chaque valeur est multiplié par la même constante $s_b$, qui s'annule dans le TWRR, le MWRR, le ROI simple, les pondérations et les pourcentages de période. Seuls les montants changent.


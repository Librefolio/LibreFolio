# 📐 Contribution de période et P&L réalisé

## 📐 7. Contribution de période {: #7-period-contribution }

Pour la période $[t_0, t_1]$, par position $(a,b)$ :

$$
\Delta\mathrm{UGL}(a,b) = \mathrm{UGL}(a,b,t_1) - \mathrm{UGL}(a,b,t_0) + T(a,b)
$$

$$
\mathrm{P\&L}(a,b) = \Delta\mathrm{UGL}(a,b) + \mathrm{Realized}(a,b) + \mathrm{Income}(a,b) - \mathrm{FeesTaxes}(a,b)
$$

Ensemble des positions de contribution :

$$
\mathcal{P} = \text{positions avec activité ACHAT/VENTE/AJUSTEMENT/TRANSFERT D'ACTIF/RÉCOMPENSE ou quantité aux bornes}
$$

$\mathrm{UGL}(a,b,t)$ est l'état de position du [§3](position-state.md#3-position-state) à la fin du jour $t$, celui que le portefeuille agrège ([§5](portfolio-aggregation.md#5-portfolio-aggregation)) : la marque du [§2](position-state.md#2-valuation-price) — une marque dérivée d'une opération retraitée à travers toute division ultérieure —, le coût de base lorsque l'actif n'a aucune marque du tout, le taux de change de $t$ lui-même. Une position non détenue à $t$ compte 0. Une position détenue à $t$ dont $\mathrm{UGL}(a,b,t)$ est inconnu — aucun taux, un coût incomplet — rend $\Delta\mathrm{UGL}(a,b)$ inconnu, jamais le côté connu moins zéro. Quand chaque ligne est connue, les lignes s'additionnent au changement du portefeuille, celui des positions détenues — le P&L latent de période du [§5](portfolio-aggregation.md#two-unrealized-figures), titres en transit exclus :

$$
\sum_{(a,b) \in \mathcal{P}} \Delta\mathrm{UGL}(a,b) = \Delta\mathrm{UGL} = \bigl[\mathrm{MV}(t_1) - \mathrm{OCB}(t_1)\bigr] - \bigl[\mathrm{MV}(t_0) - \mathrm{OCB}(t_0)\bigr]
$$

L'identité tient aussi avec la poussière : une ligne et l'état de portefeuille du [§3](position-state.md#3-position-state) utilisent le même seuil, donc une position laissée avec $10^{-5}$ unités ou moins n'est détenue d'aucun côté — aucune valeur, aucun P&L latent, dans aucune ligne et pas dans $\Delta\mathrm{UGL}$. Son coût quitte le coût de base ouvert sans être vendu, donc il n'est ni dans $\Delta\mathrm{UGL}$ ni dans le P&L réalisé : il finit dans le résidu de la période (ci-dessous).

**Transferts d'actifs internes.** $T(a,b)$ répartit le résultat d'un titre déplacé entre deux courtiers de $S$ : chaque courtier répond de sa propre portion. Pour chaque TRANSFERT D'ACTIF lié de $a$ du courtier $s$ au courtier $d$ qui part après $t_0$ et arrive le jour $t_1$ ou avant, avec $V$ la valeur des unités déplacées le jour de l'arrivée ([§3](position-state.md#3-position-state)) et $C$ le coût historique que le pool de l'expéditeur a abandonné pour elles ([§4](position-state.md#4-wac-iterative-update)) :

$$
T(a,s) \mathrel{+}= V - C, \qquad T(a,d) \mathrel{-}= V - C
$$

L'expéditeur répond des unités jusqu'à leur arrivée, transit inclus, le destinataire depuis leur arrivée ; les termes s'annulent, donc le total est inchangé. Un transfert d'actif déjà en transit à $t_0$, encore en transit à $t_1$, ou avec $V$ ou $C$ inconnu n'ajoute rien : les valeurs aux bornes tiennent.

??? example "Exemple : 10 unités déplacées du courtier A au courtier B"

    A détient 10 unités achetées à 80 ($C = 800$). Le prix est 100 à $t_0$, 120 le jour où elles passent à B ($V = 1\,200$), 150 à $t_1$ :

    $$
    \Delta\mathrm{UGL}(a,A) = 0 - (1\,000 - 800) + (1\,200 - 800) = +200
    $$

    $$
    \Delta\mathrm{UGL}(a,B) = (1\,500 - 800) - 0 - (1\,200 - 800) = +300
    $$

    A répond de 100 → 120, B de 120 → 150 : +500 au total, le $\Delta\mathrm{UGL}$ du portefeuille ($700 - 200$). Sans $T$, A afficherait −200 et B +700.

Le P&L période au niveau du portefeuille expose aussi un résidu :

$$
\mathrm{Other} =
\mathrm{P\&L}_{period} - \Delta\mathrm{UGL} - \mathrm{Realized} - \mathrm{Income} + \mathrm{FeesTaxes}
$$

Comme l'UGL ne peut pas contenir le résultat de change sur les liquidités ([§5](portfolio-aggregation.md#5-portfolio-aggregation)), Other se décompose en le résultat de change de chaque courtier sur la période et ce qui reste :

$$
\mathrm{Other} = \sum_{b \in S} \mathrm{FXonCash}_b + \mathrm{Residual}
$$

Les frais/revenus non alloués sans `asset_id` sont regroupés par courtier comme autres effets de période, tout comme $\mathrm{FXonCash}_b$ : une ligne par courtier détenant des liquidités étrangères, affichée lorsque son résultat n'est pas nul. Voir [P&L période — Effet de change sur les liquidités](period-pnl/other-effects.md#fx-on-cash).

Quand chaque ligne est connue, les lignes et les autres effets de période reconstituent ensemble $\mathrm{P\&L}_{period}$. Comme les lignes sont valorisées comme le portefeuille l'est, le résidu ne contient aucune différence de valorisation entre elles, seulement ce qu'aucune position ne détient : ce qui circule entre deux courtiers, le coût d'un change de devises, une cession exclue du P&L réalisé, le coût de la poussière.

??? example "Exemple : une vente qui laisse 0,00001 unité"

    10 unités sont achetées à 100 000 avant la période, et le prix est 100 000 à $t_0$ : la NAV est 1 000 000 et le P&L latent est de 0. Dans la période, 9,99999 unités sont vendues à 120 000 pour 1 199 998,80 : le P&L réalisé est $9{,}99999 \times 20\,000 = 199\,999{,}80$, et il reste 0,00001 unité ; le prix est aussi 120 000 à $t_1$, donc elles valent 1,20 pour un coût de 1,00. C'est de la poussière : elles ne sont dans aucune ligne et pas dans la NAV, donc le $\Delta\mathrm{UGL}$ de la ligne et celui du portefeuille valent tous deux 0, et la NAV à $t_1$ est la trésorerie de la vente. $\mathrm{P\&L}_{period} = 1\,199\,998{,}80 - 1\,000\,000 = 199\,998{,}80$, et

    $$
    \mathrm{Other} = 199\,998{,}80 - 0 - 199\,999{,}80 = -1{,}00
    $$

    le coût de la poussière. Valorisée dans la NAV, la poussière aurait mis $1{,}20 - 1{,}00 = 0{,}20$ dans le $\Delta\mathrm{UGL}$ du portefeuille qu'aucune ligne n'aurait eu.

---

## 📐 8. P&L réalisé {: #8-realized-gain-loss }

Sur une cession de $|q_s|$ unités d'une position $(a,b)$ à la date $t$ — une vente, ou un ajustement sortant non lié à une division :

$$
C = |q_s| \cdot w_{\text{pre}}(a,b)
$$

$$
\mathrm{Realized} = P \cdot \mathrm{fx}(c_P, C^*, t) - C
$$

$P$ est ce pour quoi les unités partent, dans sa devise $c_P$ : le produit d'une vente, dans la devise de sa trésorerie ; $0$ pour un ajustement sortant, qui n'a aucune valeur quel que soit le coût de base porté par la ligne ([Ajustements sortants](../../../instruments/transaction-types/adjustment.md#outgoing-adjustments)), de sorte qu'il réalise $-C$. $w_{\text{pre}}$ est le PRU en $C^*$ **avant** la réduction du pool (même valeur que celle utilisée par la règle de vente à 3 pools ci-dessus) : les unités partent à leur coût historique, sans conversion à $t$, tandis que $P$ se convertit à $t$. Une cession dont $P$ ne peut être converti, ou prélevée d'une position dont le coût est incomplet, est exclue du P&L réalisé.

Un ajustement sortant ne déplace aucune trésorerie, donc aucun pool du [§6](cash-pools.md#6-three-pool-cash-model-per-broker-k_b-r_b-w) ne change, et aucun capital non plus : la ligne de base du capital ne bouge pas ([Capital versé — Ajustements sortants](deposited-capital/outgoing-adjustments.md#outgoing-adjustments)).


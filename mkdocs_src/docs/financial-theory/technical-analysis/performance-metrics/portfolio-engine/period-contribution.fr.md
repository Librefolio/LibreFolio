# 📐 Contribution de période et plus-value/moins-value réalisée

## 📐 Contribution de période {: #7-period-contribution }

*§7 du modèle du [moteur de portefeuille](index.md).*

Pour la période $[t_0, t_1]$, par position $(a,b)$ :

$$
\Delta\mathrm{UGL}(a,b) = \mathrm{UGL}(a,b,t_1) - \mathrm{UGL}(a,b,t_0) + T(a,b)
$$

$$
\mathrm{PnL}(a,b) = \Delta\mathrm{UGL}(a,b) + \mathrm{Realized}(a,b) + \mathrm{Income}(a,b) - \mathrm{FeesTaxes}(a,b)
$$

Ensemble des positions de contribution :

$$
\mathcal{P} = \text{positions avec une activité BUY/SELL/ADJUSTMENT/TRANSFER/REWARD ou une quantité aux bornes}
$$

$\mathrm{UGL}(a,b,t)$ est l’état de position du [§3](position-state.md#3-position-state) à la fin du jour $t$, celui que le portefeuille agrège ([§5](portfolio-aggregation.md#5-portfolio-aggregation)). Il utilise le prix de référence du [§2](position-state.md#2-valuation-price) (un prix de référence dérivé d’une transaction, ajusté pour toute division ultérieure), le coût de base lorsque l’actif n’a aucun prix de référence, et le taux de change de $t$ lui-même.

- Une position non détenue à $t$ compte pour 0.
- Une position détenue à $t$ dont $\mathrm{UGL}(a,b,t)$ est inconnu — aucun taux, un coût incomplet — rend $\Delta\mathrm{UGL}(a,b)$ inconnu, jamais le côté connu moins zéro.

Lorsque chaque ligne est connue, les lignes s’additionnent pour donner la variation des positions détenues : le P&L latent de la période du [§5](portfolio-aggregation.md#two-unrealized-figures), les titres en transit étant exclus :

$$
\sum_{(a,b) \in \mathcal{P}} \Delta\mathrm{UGL}(a,b) = \Delta\mathrm{UGL} = \bigl[\mathrm{MV}(t_1) - \mathrm{OCB}(t_1)\bigr] - \bigl[\mathrm{MV}(t_0) - \mathrm{OCB}(t_0)\bigr]
$$

L’identité tient aussi avec les résidus infimes. Une ligne et l’état de position du [§3](position-state.md#3-position-state) utilisent le même seuil, donc une position dont il reste $10^{-5}$ unités ou moins n’est détenue ni d’un côté ni de l’autre : aucune valeur, aucun P&L latent, dans aucune ligne et pas dans $\Delta\mathrm{UGL}$.

Son coût est retiré du coût de base ouvert sans vente ; il se retrouve donc dans le résidu de la période (ci-dessous).

**Transferts internes.** $T(a,b)$ répartit le résultat d’un titre déplacé entre deux courtiers de $S$ : chaque courtier répond de son propre segment.

Il compte chaque TRANSFER lié de $a$ du courtier $s$ vers le courtier $d$ qui part après $t_0$ et arrive au plus tard à $t_1$. $V$ est la valeur des unités déplacées le jour d’arrivée ([§3](position-state.md#3-position-state)), $C$ le coût historique dont le pool de l’expéditeur s’est dessaisi pour elles ([§4](position-state.md#4-wac-iterative-update)) :

$$
T(a,s) \mathrel{+}= V - C, \qquad T(a,d) \mathrel{-}= V - C
$$

L’expéditeur répond des unités jusqu’à leur arrivée, transit inclus, le destinataire à partir de leur arrivée ; les termes s’annulent, donc le total reste inchangé. Un transfert déjà en transit à $t_0$, encore en transit à $t_1$, ou dont $V$ ou $C$ est inconnu n’ajoute rien : les valeurs aux bornes restent inchangées.

??? example "Exemple : 10 unités déplacées du courtier A au courtier B"

    A détient 10 unités achetées à 80 ($C = 800$). Le prix est de 100 à $t_0$, 120 le jour où elles sont transférées vers B ($V = 1{,}200$), 150 à $t_1$ :

    $$
    \Delta\mathrm{UGL}(a,A) = 0 - (1{,}000 - 800) + (1{,}200 - 800) = +200
    $$

    $$
    \Delta\mathrm{UGL}(a,B) = (1{,}500 - 800) - 0 - (1{,}200 - 800) = +300
    $$

    A répond de 100 → 120, B de 120 → 150 : +500 au total, le $\Delta\mathrm{UGL}$ du portefeuille ($700 - 200$). Sans $T$, A afficherait −200 et B +700.

Le P&L période au niveau du portefeuille expose également un résidu :

$$
\mathrm{Other} =
\mathrm{PnL}_{period} - \Delta\mathrm{UGL} - \mathrm{Realized} - \mathrm{Income} + \mathrm{FeesTaxes}
$$

L’UGL ne peut contenir ni le résultat de change sur les liquidités ([§5](portfolio-aggregation.md#5-portfolio-aggregation)), ni le gain des titres qui ont franchi la frontière de la vue à la valeur de marché. Other se décompose donc en résultat de change sur les liquidités de chaque courtier, en transferts de chaque courtier valorisés à la valeur de marché, et en ce qui reste :

$$
\mathrm{Other} = \sum_{b \in S} \mathrm{FXonCash}_b + \sum_{b \in S} \mathrm{TMV}_b + \mathrm{Residual}
$$

Ces deux éléments sont affichés par courtier parmi les [autres effets de période](period-pnl/other-effects.md), avec les frais et revenus qui n’ont pas d’`asset_id` ; la ligne d’un courtier apparaît lorsque son résultat n’est pas nul.

Lorsque chaque ligne est connue, les lignes et les autres effets de période bouclent ensemble $\mathrm{PnL}_{period}$.

Les lignes sont valorisées comme l’est le portefeuille, le résidu ne contient donc aucun écart de valorisation entre elles. Il ne contient que ce qu’aucune position ne détient : ce qui circule entre deux courtiers, le coût d’un change de devises, une cession laissée hors de Realized, le coût des résidus infimes.

??? example "Exemple : une vente qui laisse 0,00001 unités"

    10 unités sont achetées à 100 000 avant la période, et le prix est de 100 000 à $t_0$ : la NAV est de 1 000 000 et le P&L latent est de 0.

    Au cours de la période, 9,99999 unités sont vendues à 120 000 pour 1 199 998,80 : Realized est de $9.99999 \times 20{,}000 = 199{,}999.80$. Les 0,00001 unités restantes valent 1,20 à $t_1$, pour un coût de 1,00.

    Ce sont des résidus infimes : dans aucune ligne et pas dans la NAV, donc le $\Delta\mathrm{UGL}$ de la ligne et celui du portefeuille valent tous deux 0, et la NAV à $t_1$ correspond aux liquidités de la vente. $\mathrm{PnL}_{period} = 1{,}199{,}998.80 - 1{,}000{,}000 = 199{,}998.80$, et

    $$
    \mathrm{Other} = 199{,}998.80 - 0 - 199{,}999.80 = -1.00
    $$

    le coût des résidus infimes. Valorisés dans la NAV, les résidus infimes auraient ajouté $1.20 - 1.00 = 0.20$ au $\Delta\mathrm{UGL}$ du portefeuille qu’aucune ligne ne portait.

---

## 📐 Plus-value/moins-value réalisée {: #8-realized-gain-loss }

*§8 du modèle du [moteur de portefeuille](index.md).*

Lors d’une cession de $|q_s|$ unités depuis la position $(a,b)$ à la date $t$ — un SELL, ou un ADJUSTMENT sortant non lié à une division :

$$
C = |q_s| \cdot w_{\text{pre}}(a,b)
$$

$$
\mathrm{Realized} = P \cdot \mathrm{fx}(c_P, C^*, t) - C
$$

- $P$ est ce que les unités rapportent en sortant, dans sa devise $c_P$ : le produit d’un SELL, dans la devise de ses liquidités. Un ADJUSTMENT sortant n’a aucune valeur quel que soit le coût de base porté par la ligne, donc $P = 0$ et il réalise $-C$ ([Ajustements sortants](../../../instruments/transaction-types/adjustment.md#outgoing-adjustments)).
- $w_{\text{pre}}$ est le PRU en $C^*$ **avant** la réduction du pool, la même valeur que celle utilisée par la [règle SELL des pools de liquidités](cash-pools.md#6-three-pool-cash-model-per-broker-k_b-r_b-w). Les unités sortent à leur coût historique, sans conversion à $t$, tandis que $P$ est converti à $t$.
- Une cession dont le produit $P$ ne peut pas être converti, ou qui est prélevée sur une position dont le coût est incomplet, est exclue de Realized.

Un ADJUSTMENT sortant ne déplace aucune liquidité, donc aucun pool du [§6](cash-pools.md#6-three-pool-cash-model-per-broker-k_b-r_b-w) ne change, et aucun capital non plus : la base de référence du capital ne bouge pas ([Capital versé — Ajustements sortants](deposited-capital/outgoing-adjustments.md#outgoing-adjustments)).

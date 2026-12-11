# 📐 Valorisation et état de la position

## 📐 Prix de valorisation {: #2-valuation-price }

*§2 du modèle du [Moteur de portefeuille](index.md).*

$$
\operatorname{mark}(a,t)=
\begin{cases}
\text{MARKET}(a,t) & \text{cotation actif-système du même jour}\\
\operatorname{avg}(\text{TRADE}(a,t)) & \text{observations d'achat/vente du même jour, ou estimations de coût de transfert}\\
\text{dernière observation avant }t & \text{reportée (LOCF)}\\
\varnothing & \text{aucune observation à la date }t\text{ ou avant}
\end{cases}
$$

- Le résolveur unifié est le cerveau unique de valorisation : `MARKET → TRADE_AVG → CARRIED → MISSING`.
- Les cotations de marché et les opérations d'achat/vente sont des observations. Un ajustement ne l'est jamais, entrant ou sortant, avec ou sans coût de base : son coût de base est un coût, pas ce que l'actif valait ce jour-là.
- Le coût d'un transfert d'actif entrant (son coût de base unitaire, dans la devise du coût de base) est une observation TRADE estimée. Il ne compte que tant que l'actif n'a, ce jour-là ou avant, ni cotation de marché ni autre opération : ni achat ni vente, ni ajustement, ni transfert d'actif sortant. Les autres transferts d'actifs entrants ne l'interrompent pas.
- Cette estimation est reportée jusqu'à ce qu'une cotation ou une opération réelle la remplace, et ne prévaut jamais sur elles : un titre coté déplacé entre courtiers conserve sa cotation reportée ([Coût de transfert comme estimation](price-resolution.md#transfer-cost-estimate)).
- `CARRIED` est le report de la dernière observation (last-observation-carried-forward). Il transmet la métadonnée d'obsolescence `days_back`.
- `estimated=True` signifie d'origine TRADE. Une cotation MARKET reportée et obsolète est obsolète, pas estimée.
- Les marques restent en devise native ; chaque consommateur convertit vers $C^*$ à la date de valorisation $t$.
- Le taux de change du coût de base reste fixé à la date de transaction.
- La trésorerie reste dans la devise dans laquelle elle a été enregistrée, courtier par courtier, et est valorisée au taux de $t$ ([§5](portfolio-aggregation.md#5-portfolio-aggregation)) ; chaque mouvement de trésorerie est toujours comptabilisé, et chaque flux de trésorerie externe entre dans le capital, au taux de sa propre date.
- Le PRU n'est **jamais** utilisé comme prix de valorisation. Une position dont l'actif n'a aucune marque du tout ($\varnothing$) est comptée à son coût de base, comme une estimation déclarée, pas comme un prix ([§3](#3-position-state)).

Voir [Résolution des prix](price-resolution.md) pour le contrat du résolveur et la sémantique de qualité des données.

---

## 📐 État de position {: #3-position-state }

*§3 du modèle du [Moteur de portefeuille](index.md).*

Une position $(a, b)$ est **détenue** à $t$ lorsque sa quantité dépasse le seuil de poussière $\varepsilon = 10^{-5}$ unités : $q(a,b,t) > \varepsilon$. Pour chaque position détenue :

$$
\mathrm{MV}(a,b,t) =
\begin{cases}
\dfrac{q(a,b,t)}{qbq(a)}\cdot \operatorname{mark}(a,t)\cdot \mathrm{fx}\bigl(\mathrm{ccy}_{mark}, C^*, t\bigr) & \operatorname{mark}(a,t) \neq \varnothing\\
\mathrm{CB}(a,b,t) & \operatorname{mark}(a,t) = \varnothing \text{ et le coût de } (a,b) \text{ est complet}
\end{cases}
$$

$$
\mathrm{CB}(a,b,t) = q(a,b,t) \cdot w(a,b,t)
$$

$$
\mathrm{UGL}(a,b,t) = \mathrm{MV}(a,b,t) - \mathrm{CB}(a,b,t)
$$

Où $w(a,b,t)$ est le [prix de revient unitaire (PRU)](../weighted-average-cost.md) de la position $(a,b)$ à la date $t$, maintenu en $C^*$ aux taux historiques ([§4](#4-wac-iterative-update)) : le coût de base ne prend aucun taux de change à $t$, donc pour un actif étranger, l'effet de taux de change fait partie de $\mathrm{UGL}$.

Le second cas couvre un actif sans aucune observation à ce jour : ni cotation, ni achat ni vente, ni estimation de coût de transfert le jour $t$ ou avant. Une participation reçue via des ajustements, ou via des transferts d'actifs sans coût de base, est le cas habituel.

- **Valorisée au coût.** La source de valorisation est `ESTIMATED_AT_COST` : une estimation déclarée, pas un prix. Elle ne rapporte aucun prix unitaire et ne bouge pas avec les taux de change, donc son $\mathrm{UGL}$ est nul, sans effet de prix ni effet de taux de change.
- **Jour par jour, sans anticipation.** À partir de la première observation, la marque l'emporte, même ancienne et reportée.
- **Coût incomplet.** Une position dont le coût est incomplet ([§4](#4-wac-iterative-update)) n'a pas de valeur de marché un tel jour (`MISSING`) et est exclue de $\mathrm{MV}(t)$.

Les sources de valorisation se classent donc `MARKET_PRICE` > `LAST_TRADE_PRICE` > `ESTIMATED_AT_COST` > `MISSING` ([Résolution des prix](price-resolution.md)).

Une quantité de $\varepsilon$ unités ou moins est de la **poussière** (dust), ce qu'une vente de presque toutes les unités peut laisser derrière elle. Elle n'est pas détenue : pas d'état de position, donc pas de valeur de marché, pas de coût de base, pas de tranche d'allocation et pas d'instantané. Une poussière sans marque ne rend pas la journée incomplète.

Le même seuil décide quelles positions les lignes de performance prennent en compte ([§7](period-contribution.md#7-period-contribution)), afin que le portefeuille et ses lignes comptent les mêmes positions. Ce qu'il advient du coût de la poussière est en [§7](period-contribution.md#7-period-contribution).

---

## 📐 Mise à jour itérative du PRU {: #4-wac-iterative-update }

*§4 du modèle du [Moteur de portefeuille](index.md).*

Maintenu par position $(a,b)$ avec un état de pool $(\hat{q}, \hat{c})$, le coût $\hat{c}$ conservé en $C^*$ :

**Acquisition** (qté $> 0$, montant $P$ payé en devise $c$ à la date $d$) :

$$
\hat{q}_{\text{new}} = \hat{q} + q_{\text{tx}}, \quad
\hat{c}_{\text{new}} = \hat{c} + P \cdot \mathrm{fx}(c, C^*, d), \quad
w = \frac{\hat{c}_{\text{new}}}{\hat{q}_{\text{new}}}
$$

$P$ est la trésorerie payée pour un achat, ou le coût de base unitaire forcé multiplié par $q_{\text{tx}}$ pour un transfert d'actif ou un ajustement ; $\mathrm{fx}(C^*, C^*, d) = 1$.

Lorsqu'aucun taux n'existe le jour $d$ ou avant, ou que l'acquisition n'a pas de coût de base, la quantité entre et le coût n'entre pas. Le coût de la position est signalé comme incomplet plutôt que compté à zéro.

**Réduction** (qté $< 0$) :

$$
w_{\text{pre}} = \frac{\hat{c}}{\hat{q}}, \quad
\hat{q}_{\text{new}} = \hat{q} - |q_{\text{tx}}|, \quad
\hat{c}_{\text{new}} = \hat{q}_{\text{new}} \cdot w_{\text{pre}}
$$

**Division** (liée à un événement de division) : $\hat{q}$ change, $\hat{c}$ ne change pas.

!!! info "Ordre"

    Pour une même date : les ajouts sont traités avant les réductions. Cela garantit qu'une vente lit le PRU correct, y compris les achats du même jour.
    Le revenu de trésorerie de la date (dividendes, intérêts) vient avant les deux, afin qu'un revenu réinvesti le même jour — un
    réinvestissement automatique du courtier — atteigne le pool de rendements $R$ avant l'achat qui le dépense.


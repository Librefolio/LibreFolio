# 🔀 Transferts internes dans les lignes par courtier {: #internal-transfers-broker-lines }

Avec deux courtiers ou plus dans le périmètre, le [graphique P&L](../../../../../user/dashboard/charts/pnl.md#pnl-line) trace une ligne par courtier. Chaque courtier $b \in S$ a sa propre NAV, son propre capital et son propre P&L.

<div class="screenshot-container chart-crop-container" style="max-width: 900px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="growth-pnl-line" alt="Le graphique de croissance du portefeuille en mode P&L, vue en lignes : la ligne du P&L total en vert, la ligne grise pointillée au P&L du premier jour visible et une ligne pointillée par courtier">
</div>

Les lignes pointillées des courtiers s'additionnent à la ligne du P&L total, y compris les jours où de l'argent ou des titres passent d'un courtier à l'autre : un transfert déplace du capital d'une ligne à l'autre, pas du profit.

$$
\mathrm{PnL}_b(t) = \mathrm{NAV}_b(t) - C_b(t)
$$

$$
\mathrm{NAV}_b(t) = \mathrm{MV}_b(t) + \mathrm{Cash}_b(t) + \mathrm{InTransit}_b(t)
$$

$$
C_b(t) = \sum_{\tau \leq t}\mathrm{ExternalCashFlow}_b(\tau) + \sum_{\tau \leq t}\mathrm{InKindCapital}_b(\tau) + \sum_{\tau \leq t}\mathrm{Internal}_b(\tau)
$$

$\mathrm{InTransit}_b$ est la valeur en transit qui a quitté $b$, et $\mathrm{Internal}_b$ est la part de $b$ dans les transferts internes décrits ci-dessous. Comme $\sum_b \mathrm{NAV}_b = \mathrm{NAV}$ et que les flux internes s'annulent chaque jour, les lignes s'additionnent pour donner les chiffres du périmètre :

$$
\sum_{b \in S}\mathrm{Internal}_b(t) = 0
\quad\Rightarrow\quad
\sum_{b \in S} C_b(t) = \mathrm{CapitalBaseline}(t),
\qquad
\sum_{b \in S}\mathrm{PnL}_b(t) = \mathrm{TotalPnL}(t)
$$

La ligne d'un courtier est donc le P&L gagné pendant que la valeur se trouvait chez ce courtier, ou qu'elle voyageait depuis celui-ci. Ce n'est pas la plus-value latente des positions détenues par le courtier.

## 📐 Le flux interne

Une **paire interne** est un CASH\_TRANSFER, FX\_CONVERSION ou TRANSFER lié dont les deux jambes se trouvent toutes deux dans $S$, sur deux courtiers différents : l'expéditeur $A$ (la jambe sortante) et le destinataire $B$ (la jambe entrante). Elle produit un flux, le **jour d'arrivée** $t_{arr}$, à la date de la jambe la plus tardive :

$$
\mathrm{Internal}_A(t_{arr}) = -X,
\qquad
\mathrm{Internal}_B(t_{arr}) = +X,
\qquad
X = s_A \cdot V(t_{arr})
$$

$s_A$ est la [quote-part de propriété](../../../../../user/brokers/sharing.md) de l'expéditeur et $V(t_{arr})$ la valeur totale que l'arrivée apporte à $B$ ce jour-là, valorisée exactement comme la NAV la valorise :

| Paire | $V(t_{arr})$ |
|------|--------------|
| CASH\_TRANSFER | Le montant reçu, converti au taux $\mathrm{fx}(c, C^*, t_{arr})$ |
| FX\_CONVERSION entre courtiers | La jambe reçue, convertie de la même manière : $-1{,}000$ USD chez $A$ → $+900$ EUR chez $B$ donne $V = 900$ EUR, et le coût de conversion reste dans la ligne de $A$ |
| TRANSFER de titres | $\mathrm{MV}$ de la quantité reçue au [prix de valorisation](../position-state.md#2-valuation-price) de $t_{arr}$, le dernier prix connu étant reporté s'il n'y en a aucun ce jour-là. En l'absence de tout prix à $t_{arr}$ ou avant, le coût de base que les unités ajoutent à la position de $B$ — le coût enregistré sur la jambe de $B$, converti à la date de cette jambe —, puisque la NAV valorise une position sans prix à son coût ([§3](../position-state.md#3-position-state)) |

Avec des quote-parts égales, $X$ correspond exactement à ce que l'arrivée ajoute à $\mathrm{NAV}_B$, donc aucune des deux lignes ne saute.

La $\mathrm{CapitalBaseline}$ du périmètre n'est pas touchée, car un mouvement interne n'est pas du capital externe : la NAV, la CapitalBaseline, le TotalPnL et ses bougies, le ROI, le TWRR, le MWRR et les liquidités sont identiques à ce qu'ils seraient sans le flux. Seule la répartition de la base entre les courtiers change.

## ✈️ Valeur en transit

Lorsque les jambes tombent à des dates différentes, la valeur voyage du jour de départ $t_{dep}$ au jour précédant $t_{arr}$. Pendant ce temps, elle fait partie de $\mathrm{InTransit}_A$, à la quote-part $s_A$ de l'expéditeur.

Elle est valorisée chaque jour : les liquidités au taux de change du jour, les titres au prix de valorisation du jour (au coût enregistré sur le transfert si le titre n'a aucun prix).

Aucun flux n'a lieu pendant que la valeur voyage, donc ses variations de prix et de taux de change restent dans la ligne de $A$, y compris la variation propre au jour d'arrivée ; la ligne de $B$ part de la valeur reçue.

!!! example "Des dollars en voyage pendant trois jours"

    $A$ reçoit un dépôt de 1,000 USD au jour 0 à 0.90 EUR par USD ($C_A = 900$) et envoie les dollars au jour 1 ; $B$ les reçoit au jour 4.

    | Jour | 1 | 2 | 3 | 4 |
    |---|---|---|---|---|
    | EUR par USD | 0.90 | 0.91 | 0.92 | 0.93 |
    | Ligne de $A$ | 0 | +10 | +20 | +30 |
    | Ligne de $B$ | 0 | 0 | 0 | 0 |

    Au jour 4, $X = 930$ et $C_A = 900 - 930 = -30$. Une fois arrivés, les dollars constituent les liquidités de $B$, réévaluées chaque jour, donc à partir du jour 5, la ligne de $B$ évolue avec le taux : à 0.94, elle affiche +10.

## 🧩 Cas particuliers {: #special-cases }

- **Quote-parts de propriété différentes.** $X$ utilise $s_A$, comme la valeur en transit, tandis que l'arrivée ajoute $s_B \cdot V(t_{arr})$ à $\mathrm{NAV}_B$. La ligne de $B$ conserve un écart résiduel de $(s_B - s_A)\,V(t_{arr})$ le jour d'arrivée, et le TotalPnL présente le même écart, avec ou sans le flux.
- **Valeur inconnue le jour d'arrivée.** $V(t_{arr})$ ne peut pas être calculée quand un taux de change manque, ou quand le titre n'a aucune observation à $t_{arr}$ ou avant ($\operatorname{mark} = \varnothing$) et que le coût sur la jambe de $B$ est inconnu (aucun coût de base, ou un coût de base sans taux de change). Alors $X = 0$.

    Rien n'est deviné : le saut subsiste, et la valeur du titre apparaît dans la ligne du courtier qui le détient à partir de son premier prix.
- **Aucun prix du tout.** Un titre sans observation à $t_{arr}$ ou avant se déplace au coût que son arrivée ajoute à la position de $B$, que le coût de $B$ soit complet ou non. Ce coût est celui enregistré sur la jambe de $B$, ou le PRU de l'expéditeur lorsque le transfert est enregistré avec un coût de base automatique.
    - Lorsque le coût de $B$ est complet, c'est la valeur à laquelle la $\mathrm{NAV}_B$ prend les unités, donc avec des quote-parts égales, la ligne de $B$ ne saute pas.
    - Le coût n'a pas besoin d'être égal à la valeur que les unités avaient chez $A$ avant leur départ (le coût de base propre de $A$, ou rien lorsque ce coût était incomplet). La différence finit dans la ligne de $A$, et le TotalPnL la présente aussi.
    - Lorsque le coût de $B$ est incomplet, parce que $B$ détenait déjà des unités de coût inconnu, la position de $B$ n'a pas de valeur dans la NAV, qui est incomplète. La ligne de $B$ absorbe l'écart, son propre coût inconnu, et la ligne de $A$ est la même qu'avec un coût complet chez $B$.
- **Frais.** Ils ne font pas partie de $X$. Une ligne FEE de 5 enregistrée chez l'expéditeur, ou les mêmes 5 sous forme d'écart entre les jambes ($-1{,}000$ envoyés, $+995$ reçus, donc $X = 995$), reste dans la ligne de $A$ comme une perte de 5.
- **Paires sur un même courtier.** Deux jambes chez le même courtier, comme une conversion de devise au sein d'un même compte, n'ont besoin d'aucun flux : la valeur ne quitte jamais la ligne.
- **Paires d'ADJUSTMENT.** Ce ne sont pas des paires internes : chaque jambe suit sa propre règle ([Ce qui compte](index.md#what-counts)). Le capital du destinataire augmente du coût que sa jambe ajoute ; la jambe de l'expéditeur n'a pas de valeur, donc son capital ne bouge pas et elle réalise une perte égale à son PRU ([Ajustements sortants](outgoing-adjustments.md#outgoing-adjustments)).
    - Avec la configuration de l'[exemple ci-dessous](#example-securities-in-transit) et les deux jambes au jour 2, la jambe reçue à un coût de 10 : la ligne de $A$ chute à $-100$ et celle de $B$ affiche $+20$, donc le TotalPnL passe de $+20$ à $-80$.
    - Pour déplacer des unités entre deux courtiers sans cette perte, liez les deux ajustements en une paire TRANSFER.

## 📦 Exemple — Titres en transit {: #example-securities-in-transit }

Tous les montants sont en EUR, quote-parts 100 %. $A$ reçoit un dépôt de 100 et achète 10 unités à 10 au jour 0. Le prix est de 10, 11, 12, 13, 14, 15 aux jours 0 à 5. $A$ envoie les 10 unités au jour 1, et $B$ les reçoit au jour 3.

**Vue combinée** (les deux courtiers dans $S$) :

| Jour | Prix | $\mathrm{NAV}_A$ | $C_A$ | $\mathrm{PnL}_A$ | $\mathrm{NAV}_B$ | $C_B$ | $\mathrm{PnL}_B$ | TotalPnL |
|-----|-------|------------------|-------|------------------|------------------|-------|------------------|----------|
| 0 | 10 | 100 | 100 | 0 | 0 | 0 | 0 | 0 |
| 1 | 11 | 110 (en transit) | 100 | +10 | 0 | 0 | 0 | +10 |
| 2 | 12 | 120 (en transit) | 100 | +20 | 0 | 0 | 0 | +20 |
| 3 | 13 | 0 | −30 | +30 | 130 | 130 | 0 | +30 |
| 4 | 14 | 0 | −30 | +30 | 140 | 130 | +10 | +40 |
| 5 | 15 | 0 | −30 | +30 | 150 | 130 | +20 | +50 |

Au jour 3, le flux $X = 10 \times 13 = 130$ déplace le capital de $A$ vers $B$. $A$ conserve les +30 gagnés pendant que les unités étaient chez $A$ ou en transit (10 → 13), et $B$ gagne à partir de 13.

$C_A$ devient négatif parce que $A$ a transmis plus de valeur (130) que le capital qu'il a reçu (100) : la différence constitue son gain.

Le TotalPnL est identique avec ou sans le flux ; sans celui-ci, au jour 3, la ligne de $A$ chuterait à $0 - 100 = -100$ et celle de $B$ sauterait à $130 - 0 = +130$.

**Vues d'un seul courtier** :

| Jour | $B$ seul : $C_B$ | $B$ seul : $\mathrm{PnL}_B$ | $A$ seul : $C_A$ | $A$ seul : $\mathrm{PnL}_A$ |
|-----|------------------|-----------------------------|------------------|-----------------------------|
| 0 | — | — | 100 | 0 |
| 1 | — | — | −10 | +10 |
| 2 | — | — | −10 | +10 |
| 3 | 130 | 0 | −10 | +10 |
| 4 | 130 | +10 | −10 | +10 |
| 5 | 130 | +20 | −10 | +10 |

La vue propre de $B$ commence à sa première transaction et correspond à $B$ dans la vue combinée.

Dans la vue propre de $A$, les unités partent au jour 1 à $10 \times 11 = 110$, donc $C_A = 100 - 110 = -10$ et la ligne reste à +10 : la variation de 11 à 13 pendant le transit n'y figure pas, et $+30 - (130 - 110) = +10$.

Si on la comptait comme un gain ou une perte plutôt que comme du capital, le même transfert placerait $A$ seul à −100 dès le jour 1 et $B$ seul à +130 au jour 3.

## 💶 Exemple — Liquidités entre deux courtiers

$A$ reçoit un dépôt de 5,000. Plus tard, $A$ envoie 1,000 à $B$, les deux jambes le même jour.

| Cas | $\mathrm{NAV}_A$ | $C_A$ | $\mathrm{PnL}_A$ | $\mathrm{NAV}_B$ | $C_B$ | $\mathrm{PnL}_B$ | TotalPnL |
|------|------------------|-------|------------------|------------------|-------|------------------|----------|
| Après le dépôt | 5,000 | 5,000 | 0 | 0 | 0 | 0 | 0 |
| Après le transfert | 4,000 | 4,000 | 0 | 1,000 | 1,000 | 0 | 0 |
| $B$ reçoit 995 (frais 5) | 4,000 | 4,005 | −5 | 995 | 995 | 0 | −5 |
| $B$ détenu à 50 % | 4,000 | 4,000 | 0 | 500 | 1,000 | −500 | −500 |
| Sans le flux | 4,000 | 5,000 | −1,000 | 1,000 | 0 | +1,000 | 0 |

La dernière ligne correspond au même transfert lu sans le flux interne : le mouvement apparaît comme une perte pour $A$ et un gain pour $B$. Avec $B$ détenu à 50 %, l'écart de −500 est le résidu $(s_B - s_A)\,V = (0.5 - 1) \times 1{,}000$, et le TotalPnL le présente aussi.

---

## 🔗 Voir aussi

- 🔍 [Vues filtrées](filtered-views.md) — une jambe de transfert dont l'autre jambe est hors des courtiers sélectionnés
- 💸 [Capital versé et P&L total](index.md) — ce qui compte comme capital
- 📊 [Modèle de trésorerie à trois pools](../cash-pools.md) — le côté trésorerie d'un transfert

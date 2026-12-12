# 🧩 Autres effets de la période

Deux parties de l’Autre de la période ([P&L période](index.md#decomposition)) appartiennent à un courtier, et non à une position. La vue Période du tableau des Positions les affiche sur des lignes propres, parmi les autres effets de la période, une par courtier.

<div class="screenshot-container" style="max-width: 900px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="positions-fx-on-cash" alt="Positions — effet de change sur les liquidités">
</div>

## 💵 Effet de change sur les liquidités {: #fx-on-cash }

Pour chaque courtier $b$ détenant des liquidités dans une devise autre que $C^*$, sur la période $(t_0, t_1]$, $t_0$ étant l’état d’ouverture :

$$
\mathrm{FXonCash}_b = \sum_{c \neq C^*} \Bigl[N_{b,c}(t_1)\,\mathrm{fx}(c, C^*, t_1) - N_{b,c}(t_0)\,\mathrm{fx}(c, C^*, t_0)\Bigr] - \sum_{\substack{m \in (t_0, t_1] \\ \mathrm{ccy}(m) \neq C^*}} s_m \cdot \mathrm{amount}_m \cdot \mathrm{fx}(\mathrm{ccy}(m), C^*, d_m)
$$

$N_{b,c}(t)$ est le solde que $b$ détient dans la devise $c$ à $t$, pondéré par la part du courtier, et $\mathrm{fx}$ le dernier taux à cette date ou avant. La seconde somme porte sur les mouvements de $b$ dans une devise étrangère datés dans la période : chaque montant, pondéré par la part $s_m$, au taux de sa propre date $d_m$.

Le premier terme est la variation de valeur des liquidités étrangères, le second ce que les mouvements ont apporté ou retiré : la différence est ce que les taux de change ont fait aux liquidités détenues par le courtier. Elle est égale aux résultats de change que le moteur comptabilise les jours de variation de taux de la période ([§6](../cash-pools.md#exchange-result-on-foreign-cash)). Les liquidités en $C^*$ n’en ont pas.

??? example "Exemple : des dollars chez un courtier sur un tableau de bord en euros"

    Un courtier détient 1 000 USD pendant toute la période, tandis que le taux passe de 0,90 à 0,92 EUR par USD :

    $$
    \mathrm{FXonCash} = 1\,000 \times 0{,}92 - 1\,000 \times 0{,}90 = +20 \text{ EUR}
    $$

    Avec un dépôt de 500 USD au milieu de la période à 0,91, et 0,92 à la fin :

    $$
    \mathrm{FXonCash} = 1\,500 \times 0{,}92 - 1\,000 \times 0{,}90 - 500 \times 0{,}91 = 1\,380 - 900 - 455 = +25 \text{ EUR}
    $$

    Le dépôt est entré dans le capital à 455 € ; les +25 € correspondent à ce que les dollars ont gagné face à l’euro pendant que le courtier les détenait.

## 🔀 Transferts à la valeur de marché {: #transfers-at-market-value }

Dans une vue qui ne sélectionne que certains courtiers, une jambe de transfert dont l’autre côté est hors de la vue constitue un capital en nature à sa valeur de marché à sa date, tandis que le coût de la position suit le mouvement ([Capital versé](../deposited-capital/index.md)). Cela couvre les titres envoyés à un courtier non sélectionné, reçus d’un tel courtier, ou un transfert sans contrepartie.

Le gain accumulé par les unités chez l’autre courtier ne figure donc ni dans $\Delta\mathrm{UGL}$ ni dans le Réalisé : c’est la seconde partie d’Autre. Pour chaque courtier $b$ de la vue, sur les jambes $\ell$ datées dans $(t_0, t_1]$ :

$$
\mathrm{TMV}_b = \sum_{\ell \in (t_0, t_1]} \bigl(\mathrm{Cost}_\ell - \mathrm{Capital}_\ell\bigr)
$$

$\mathrm{Capital}_\ell$ est la valeur de marché que la jambe ajoute au capital (positive lorsqu’elle est reçue, négative lorsqu’elle est envoyée) et $\mathrm{Cost}_\ell$ le coût qu’elle déplace dans la position (même signe), tous deux en $C^*$ à la part du courtier. Pour des unités de valeur de marché $\mathrm{MV}$ et de coût $C$ :

| Jambe | $\mathrm{Capital}$ | $\mathrm{Cost}$ | Contribution |
|-----|---------|------|--------------|
| Envoyée hors de la vue | $-\mathrm{MV}$ | $-C$ | $+(\mathrm{MV} - C)$ |
| Reçue de l’extérieur de la vue | $+\mathrm{MV}$ | $+C$ | $-(\mathrm{MV} - C)$ |

La vue de l’expéditeur considère le gain accumulé par les unités pendant que celui-ci les détenait comme son propre résultat. La vue du destinataire part de la valeur à laquelle elles arrivent, de sorte que ce qu’elles ont gagné auparavant ne constitue pas son résultat et est retiré.

Un chiffre inférieur au seuil d’arrondi n’est pas affiché, et le résidu diminue du montant affiché. Avec les deux courtiers sélectionnés, rien ne change : la paire est interne, et les unités ne font que répartir le résultat entre les deux lignes ([Contribution par position](per-position.md)).

??? example "Exemple : des unités achetées chez un courtier et envoyées à un autre"

    10 unités achetées à 50 chacune (coût 500 €) chez le courtier A sont envoyées au courtier B alors qu’elles valent 800 €.

    - **Vue sur A uniquement :** les unités sortent avec 800 € de capital et emportent 500 € de coût : $\mathrm{TMV}_A = -500 + 800 = +300$ EUR.
    - **Vue sur B uniquement :** les unités arrivent avec 800 € de capital et 500 € de coût : $\mathrm{TMV}_B = 500 - 800 = -300$ EUR.
    - **Vue sur A et B :** aucune ligne de ce type.


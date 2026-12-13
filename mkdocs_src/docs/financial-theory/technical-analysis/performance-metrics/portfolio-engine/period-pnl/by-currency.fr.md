# 💱 Variation non réalisée par devise {: #unrealized-change-by-currency }

$\Delta\mathrm{UGL}$ est réparti selon la devise $A$ dans laquelle les actifs sont valorisés. Pour les positions en devise $A$ au jour $t$, soit

| Symbole | Signification |
|--------|---------|
| $\mathrm{MV}_A(t)$ | Leur valeur de marché en $C^*$, au prix et au taux du jour |
| $\mathrm{Cost}^{A}_A(t)$ | Leur coût historique en $A$ |
| $\mathrm{Cost}^{*}_A(t)$ | Leur coût historique en $C^*$ |
| $r_A(t) = \mathrm{fx}(A, C^*, t)$ | Le taux de change du jour |

Le coût de chaque acquisition en $A$ provient de son coût en $C^*$ à la date d’acquisition, $c^{A} = c^{*} \cdot \mathrm{fx}(C^*, A, d)$ (ou du montant payé, lorsqu’il est payé en $A$). La plus ou moins-value latente se scinde alors exactement en un **effet de l’actif** et un **effet de change** :

$$
E^{\text{asset}}_A(t) = \mathrm{MV}_A(t) - \mathrm{Cost}^{A}_A(t)\, r_A(t)
$$

$$
E^{\text{fx}}_A(t) = \mathrm{Cost}^{A}_A(t)\, r_A(t) - \mathrm{Cost}^{*}_A(t)
$$

$$
E^{\text{asset}}_A(t) + E^{\text{fx}}_A(t) = \mathrm{MV}_A(t) - \mathrm{Cost}^{*}_A(t) = \mathrm{UGL}_A(t)
$$

Pour une cotation exprimée en $A$, $\mathrm{MV}_A(t) = \frac{q}{qbq} \cdot \mathrm{mark}_A(t) \cdot r_A(t)$, donc l’effet de l’actif est la variation propre des actifs dans leur devise, convertie au taux du jour :

$$
E^{\text{asset}}_A(t) = \Bigl(\frac{q}{qbq} \cdot \mathrm{mark}_A(t) - \mathrm{Cost}^{A}_A(t)\Bigr)\, r_A(t)
$$

L’effet de change est nul le jour de chaque achat. Pour $A = C^*$, $r = 1$ et $\mathrm{Cost}^{A} = \mathrm{Cost}^{*}$ : l’effet de change disparaît, et les actifs déjà dans la devise de référence n’ont qu’un effet de l’actif.

Une position dans une devise $A \neq C^*$ qui ne peut pas être scindée au jour $t$ — pas de valeur de marché, pas de taux $r_A(t)$, ou un coût incomplet dans l’une ou l’autre devise — ajoute au contraire l’intégralité de $\mathrm{MV} - \mathrm{Cost}^{*}$ (avec $\mathrm{MV} = 0$ lorsqu’elle n’a pas de valeur de marché) à une part **non scindée** $E^{\text{unsplit}}_A(t)$. Les positions en $C^*$ comptent toujours dans l’effet de l’actif.

Une position valorisée à son coût parce que son actif n’a aucune cotation ([Moteur de portefeuille — §3](../position-state.md#3-position-state)) a $\mathrm{MV} = \mathrm{Cost}^{*}$ et n’ajoute à aucune part : la scinder inventerait un effet de l’actif et un effet de change de signes opposés.

Les lignes de la période sont les variations entre les deux états limites de la période — le dernier état à $t_0$ ou avant (zéro s’il n’y en a pas) et l’état à $t_1$ —, les deux mêmes états que $\Delta\mathrm{UGL}$ :

$$
\Delta E^{k}_A = E^{k}_A(t_1) - E^{k}_A(t_0), \qquad k \in \{\text{asset}, \text{fx}, \text{unsplit}\}
$$

$$
\sum_{A}\ \sum_{k} \Delta E^{k}_A = \Delta\mathrm{UGL} \quad \text{exactement}
$$

??? example "Exemple : un ETF américain sur un tableau de bord en euros"

    10 unités achetées pour 400 € alors qu’elles valaient 500 USD, donc $\mathrm{Cost}^{*} = 400$ EUR et $\mathrm{Cost}^{A} = 500$ USD.

    | Jour | Valeur en USD | $r_{USD}$ | VM en EUR | $E^{\text{asset}}$ | $E^{\text{fx}}$ | $\mathrm{UGL}$ |
    |-----|-------|-----------|---------------|--------------------|-----------------|----------------|
    | $t_0$ | 520 USD | 0{,}78 | 405{,}60 | $(520-500) \times 0{,}78 = 15{,}60$ | $500 \times 0{,}78 - 400 = -10{,}00$ | 5{,}60 |
    | $t_1$ | 550 USD | 0{,}75 | 412{,}50 | $(550-500) \times 0{,}75 = 37{,}50$ | $500 \times 0{,}75 - 400 = -25{,}00$ | 12{,}50 |

    $$
    \Delta E^{\text{asset}} = +21{,}90, \qquad \Delta E^{\text{fx}} = -15{,}00, \qquad \Delta\mathrm{UGL} = +6{,}90 \text{ EUR}
    $$

    L’ETF a gagné en dollars (+21,90 €), le dollar a perdu du terrain face à l’euro (−15,00 €) : ensemble, les +6,90 € de variation non réalisée de la période.


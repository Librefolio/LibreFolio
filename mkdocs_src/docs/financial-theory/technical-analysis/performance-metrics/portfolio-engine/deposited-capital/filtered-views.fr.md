# 🔍 Vues filtrées

Dans une vue ne contenant que certains courtiers, une jambe TRANSFER dont l'autre jambe est hors de $S$ — ou manquante, ou jamais liée — ne peut pas former de paire interne. Elle constitue du capital en nature à la valeur de marché à sa propre date : $+\mathrm{MV}$ pour les titres reçus, $-\mathrm{MV}$ pour les titres envoyés, à la quote-part de ce courtier — au coût pour un titre sans aucun prix, comme ci-dessus — et rien si le titre ne peut pas être valorisé ce jour-là. Contrairement à un flux interne, elle déplace la CapitalBaseline de la vue, donc le TotalPnL, le ROI, le TWRR et le MWRR de la vue la traitent comme du capital, à l'image d'un ADJUSTMENT en nature. Une jambe CASH\_TRANSFER ou FX\_CONVERSION dans la même position est de la trésorerie externe à hauteur de son montant, comme un dépôt ou un retrait, et elle déplace les [poches de trésorerie](../cash-pools.md#three-pool-cash-model) comme le ferait ce dépôt ou ce retrait : la répartition de la trésorerie de la vue entre capital apporté et rendements générés, ainsi que le financement de ses achats ultérieurs, la suivent.

Lorsque le courtier détenant l'autre jambe est supprimé, la jambe restante devient ce qui reste après la séparation de la paire, et les jambes laissées par les anciennes versions sont converties de la même manière au démarrage : les titres deviennent un ADJUSTMENT — une jambe reçue en capital en nature au coût lorsqu'elle porte un coût de base (tableau ci-dessus), et non plus à la valeur de marché ; une jambe envoyée devient un ADJUSTMENT sortant sans valeur, qui réalise une perte égale au coût de ses unités ([Ajustements sortants](outgoing-adjustments.md#outgoing-adjustments)) — et les liquidités deviennent un DEPOSIT ou un WITHDRAWAL. Les lignes converties suivent les mêmes règles dans toutes les vues, y compris la vue complète.

Comparaison entre la vue propre d'un courtier et la vue combinée :

- **Le destinataire seul correspond à sa ligne combinée.** Dans la vue propre de $B$, les titres reçus constituent du capital à leur valeur de marché à $t_{arr}$, qui est le $X$ de la vue combinée. Cela vaut avec des quote-parts égales et un prix que les deux vues peuvent voir : un prix qui provient uniquement de transactions chez $A$ n'est pas visible dans la vue propre de $B$.
- **L'expéditeur seul perd les variations en transit.** Dans la vue propre de $A$, son capital baisse le jour du départ de $s_A \cdot V(t_{dep})$, tandis que dans la vue combinée, la valeur reste chez $A$ jusqu'à son arrivée.

En notant $\mathrm{PnL}_A^{(S)}$ la ligne de $A$ dans la vue de périmètre $S$, à partir du jour de départ :

$$
\mathrm{PnL}_A^{(A)}(t) = \mathrm{PnL}_A^{(A,B)}(t) - s_A\bigl[V(\min(t, t_{arr})) - V(t_{dep})\bigr]
$$

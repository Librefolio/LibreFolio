# 🔍 Vues filtrées {: #filtered-views }

Dans une vue ne comprenant que certains courtiers, une jambe TRANSFER dont l'autre jambe est hors de $S$ — ou manquante, ou jamais liée — ne peut pas former une paire interne.

- **Titres.** La jambe est un capital en nature à la valeur de marché à sa propre date, à la quote-part de ce courtier : $+\mathrm{MV}$ pour les titres reçus, $-\mathrm{MV}$ pour les titres envoyés. Un titre sans aucun prix est compté au coût, comme dans [Cas particuliers](broker-lines.md#special-cases) ; celui qui ne peut pas être valorisé ce jour-là ne compte pour rien.
- **Capital, et non résultat.** Contrairement à un flux interne, la jambe déplace la CapitalBaseline de la vue, de sorte que le TotalPnL, le ROI, le TWRR et le MWRR de la vue traitent cette jambe comme du capital, comme un ADJUSTMENT en nature.
- **Trésorerie.** Une jambe CASH\_TRANSFER ou FX\_CONVERSION dans la même position est de la trésorerie externe à hauteur de son montant, comme un dépôt ou un retrait. Elle déplace les [pools de trésorerie](../cash-pools.md#three-pool-cash-model) comme le ferait ce dépôt ou ce retrait, de sorte que la répartition de la trésorerie de la vue, ainsi que le financement de ses achats ultérieurs, suivent ce mouvement.

Lorsque le courtier détenant l'autre jambe est supprimé, la jambe restante devient ce que laisse une scission de la paire. Les titres deviennent un ADJUSTMENT.

- Une jambe reçue constitue un capital en nature au coût lorsqu'elle comporte un coût de base ([Ce qui compte](index.md#what-counts)).
- Une jambe envoyée est un ADJUSTMENT sortant sans valeur, qui réalise le coût de ses unités sous forme de perte ([Ajustements sortants](outgoing-adjustments.md#outgoing-adjustments)).
- La trésorerie devient un DEPOSIT ou un WITHDRAWAL.

Les lignes converties suivent les mêmes règles dans chaque vue, y compris la vue complète.

??? info "Données d'une version antérieure"

    Un courtier supprimé par une version antérieure pouvait laisser l'autre jambe d'une paire sans son partenaire. LibreFolio convertit une telle jambe au démarrage, de la même manière qu'une suppression le fait aujourd'hui.

Comparaison de la vue propre d'un courtier avec la vue combinée :

- **Le destinataire seul correspond à sa ligne combinée.** Dans la vue propre de $B$, les titres reçus sont du capital à leur valeur de marché à $t_{arr}$, qui est le $X$ de la vue combinée.
    - Cela vaut avec des quotes-parts égales et un prix que les deux vues peuvent voir : un prix provenant uniquement de transactions chez $A$ n'est pas visible dans la vue propre de $B$.
- **L'expéditeur seul perd les mouvements en transit.** Dans la vue propre de $A$, son capital diminue le jour du départ de $s_A \cdot V(t_{dep})$, tandis que dans la vue combinée, la valeur reste avec $A$ jusqu'à ce qu'elle arrive.

En notant $\mathrm{PnL}_A^{(S)}$ la ligne de $A$ dans la vue de périmètre $S$, à partir du jour du départ :

$$
\mathrm{PnL}_A^{(A)}(t) = \mathrm{PnL}_A^{(A,B)}(t) - s_A\bigl[V(\min(t, t_{arr})) - V(t_{dep})\bigr]
$$

---

## 🔗 Voir aussi

- 🔀 [Transferts dans les lignes de courtiers](broker-lines.md) — un transfert entre deux courtiers sélectionnés déplace du capital, pas du profit
- 💸 [Capital versé et PnL total](index.md) — ce qui compte comme capital
- 📊 [Modèle de trésorerie à trois pools](../cash-pools.md) — où va la trésorerie externe

# 🎯 Contribution par position {: #per-asset-contribution }

Chaque ligne de la vue Période est une position $(a,b)$, un actif chez un courtier, avec sa propre part du P&L de la période. Les règles formelles se trouvent dans [§7 Contribution de la période](../period-contribution.md#7-period-contribution).

<div class="screenshot-container" style="max-width: 900px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="positions-performance-table" alt="Vue du tableau de la période">
</div>

$$
\mathrm{PnL}(a,b) = \Delta\mathrm{UGL}(a,b) + \mathrm{Realized}(a,b) + \mathrm{Income}(a,b) - \mathrm{FeesTaxes}(a,b)
$$

Les lignes incluent **chaque position ayant une activité** dans la période — un BUY, SELL, ADJUSTMENT, TRANSFER ou REWARD — ou avec une quantité à l'une ou l'autre borne :

$$
\mathcal{P} = \text{positions ayant une activité BUY/SELL/ADJUSTMENT/TRANSFER/REWARD ou une quantité à l'une des bornes}
$$

---

## 📏 Valeurs de début et de fin

Les valeurs de début et de fin d'une position correspondent à l'évaluation de cette position par le portefeuille lui-même à la fin de $t_0$ et de $t_1$, les deux états de $\Delta\mathrm{UGL}$ ([§3](../position-state.md#3-position-state)) :

- son prix de valorisation ([§2](../position-state.md#2-valuation-price)) : une cotation de marché ou, à défaut, un prix BUY/SELL — ou, pour un actif sans autre donnée à ce stade, le coût d'un transfert entrant à titre d'estimation —, un prix de transaction étant retraité pour tenir compte de toute division ultérieure ;
- son coût de base, pour une position dont l'actif n'a aucune valorisation (`ESTIMATED_AT_COST`) ;
- converties au taux de change du jour même de la borne.

Lorsque chaque ligne est connue, $\sum_{(a,b)} \Delta\mathrm{UGL}(a,b) = \Delta\mathrm{UGL}$. Les lignes, auxquelles s'ajoutent les autres effets de la période — revenus et coûts non alloués, effet de change sur les liquidités, transferts à la valeur de marché, le résidu —, bouclent $\mathrm{PnL}_{\text{period}}$, et la rubrique Autres ne présente aucune différence de valorisation.

- **Poussière.** Une position dont il reste $10^{-5}$ unités ou moins n'est détenue ni par une ligne ni par le portefeuille ; elle ne change donc rien à l'identité ([§3](../position-state.md#3-position-state)). Son coût figure dans le [résidu](index.md#decomposition).
- **Transfert interne.** Un titre déplacé entre deux de vos courtiers au cours de la période scinde son résultat : la ligne du courtier émetteur comptabilise les unités jusqu'à leur arrivée, celle du courtier récepteur à partir de leur arrivée. Le total reste inchangé ; un transfert déjà en transit à $t_0$, ou encore en transit à $t_1$, conserve les valeurs de borne simples ([§7](../period-contribution.md#7-period-contribution)).
- **Valeurs inconnues.** Une position détenue à une borne où la plus-value/moins-value latente est inconnue — un taux de change manquant, un coût incomplet — a un $\Delta\mathrm{UGL}(a,b)$ inconnu, jamais le côté connu moins zéro.

---

## 📈 Rendement annualisé de la période

Le pourcentage de la période, ses parties et le rendement annualisé reposent sur une seule base : la valeur de début de la
position, en taille, plus tout ce qui y est entré pendant la période. Une vente ne retire rien. Un achat de 900 sur une position
qui vaut 100 donne une base de 1 000. Ce qui compte comme entrée, et à quelle valeur :
[Rendement net annualisé — Vue de la période](../net-annualized-return.md#period-view).

Le rendement annualisé ramène ce pourcentage à une année sur la durée pendant laquelle la position a été détenue dans la période :

- **détenue à $t_1$** : de la plus tardive entre $t_0$ et son plus ancien lot ouvert, jusqu'à $t_1$ ;
- **clôturée dans la période** : de la plus tardive entre $t_0$ et sa première ouverture, jusqu'au jour où ses dernières unités
  sont sorties ; la période entière quand certaines sont sorties d'une manière que le résultat ne compte pas et que la
  position était détenue à $t_0$
  ([Positions clôturées dans la période](../net-annualized-return.md#closed-in-period)).

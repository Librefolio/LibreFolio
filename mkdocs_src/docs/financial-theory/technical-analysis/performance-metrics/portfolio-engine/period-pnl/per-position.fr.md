# 🎯 Contribution par actif {: #per-asset-contribution }

<span id="contribution-par-actif"></span>

Pour chaque position $(a,b)$ :

$$
\mathrm{PnL}(a,b) = \Delta\mathrm{UGL}(a,b) + \mathrm{Realized}(a,b) + \mathrm{Income}(a,b) - \mathrm{FeesTaxes}(a,b)
$$

L’ensemble des positions inclut **toute l’activité** de la période :

$$
\mathcal{P} = \text{positions avec activité BUY/SELL/ADJUSTMENT/TRANSFER/REWARD ou quantité à la limite}
$$

Les valeurs de début et de fin d’une position sont la valorisation qu’en fait le portefeuille lui-même à la fin de $t_0$ et de $t_1$, les deux états de $\Delta\mathrm{UGL}$ ([Moteur de portefeuille — §3](../position-state.md#3-position-state)) :

- sa cotation ([§2](../position-state.md#2-valuation-price)) : une cotation de marché, ou sinon un prix d’achat ou de vente — ou, pour un actif sans autre élément encore, le coût d’un transfert entrant à titre d’estimation —, un prix de transaction étant retraité en fonction de toute division ultérieure ;
- son coût de base, pour une position dont l’actif n’a aucune cotation (`ESTIMATED_AT_COST`) ;
- converties au taux de change du jour limite lui-même.

Les lignes s’additionnent donc pour former le portefeuille : lorsque chaque ligne est connue, $\sum_{(a,b)} \Delta\mathrm{UGL}(a,b) = \Delta\mathrm{UGL}$, et les lignes plus les autres effets de la période — revenus et coûts non alloués, effet de change sur les liquidités, transferts à la valeur de marché, le résidu — bouclent $\mathrm{PnL}_{\text{period}}$. Autre ne contient aucune différence de valorisation. Une position laissée avec $10^{-5}$ unités ou moins — du dust — n’est détenue ni par une ligne ni par le portefeuille, elle ne change donc rien dans l’identité ([§3](../position-state.md#3-position-state)) ; son coût figure dans le résidu (ci-dessus).

- **Transfert interne.** Un titre déplacé entre deux de vos courtiers au cours de la période répartit son résultat : la ligne du courtier émetteur répond des unités jusqu’à leur arrivée, celle du courtier récepteur à partir de leur arrivée, et le total reste inchangé. Un transfert déjà en transit à $t_0$, ou encore en transit à $t_1$, conserve les valeurs limites simples ([§7](../period-contribution.md#7-period-contribution)).
- **Valeurs inconnues.** Une position détenue à une limite dont la plus ou moins-value latente y est inconnue — un taux de change manquant, un coût incomplet — a un $\Delta\mathrm{UGL}(a,b)$ inconnu, jamais la partie connue moins zéro.

Le rendement annualisé de la période borne le début de sa fenêtre à la plus tardive entre la date de début demandée et la date du lot ouvert le plus ancien. Il utilise $|\mathrm{StartValue}|$ comme base d’annualisation, en se repliant sur le coût de base de fin pour les positions ouvertes en cours de période. Voir [Rendement net annualisé](../net-annualized-return.md).

Une position clôturée dans la période — plus rien à $t_1$ — s’annualise différemment : sur le coût historique des unités qui l’ont quittée pendant la période — vendues, ou transférées vers un autre courtier du périmètre — sur la durée pendant laquelle elle a été détenue en son sein, depuis la plus tardive entre $t_0$ et sa première ouverture jusqu’au jour où ses dernières unités l’ont quittée. Son pourcentage de période conserve $|\mathrm{StartValue}|$ comme base. Voir [Rendement net annualisé — Positions clôturées dans la période](../net-annualized-return.md#closed-in-period).

🔗 Voir **[Moteur de portefeuille — §7 Contribution de la période](../period-contribution.md#7-period-contribution)** pour plus de détails.


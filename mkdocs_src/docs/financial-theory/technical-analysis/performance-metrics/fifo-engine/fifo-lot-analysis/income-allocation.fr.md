# 💸 Allocation des revenus entre les lots {: #income-allocation-across-lots }

Les dividendes et intérêts liés à un actif (ainsi que la valeur d’un REWARD, revenu en nature, alloué comme un dividende) sont alloués **au prorata entre les lots LONG éligibles à la veille de la date du revenu (D-1)**, et uniquement entre les lots détenus **chez le courtier payeur**.

Règle d’allocation exacte :

$$
w_i(D) = \frac{\text{EligibleQty}_i(D)}{\sum_j \text{EligibleQty}_j(D)}, \qquad
\text{EligibleQty}_i(D) = \text{OpenQty}_i(D-1)
$$

$$
\text{Income}_i = \text{Convert}(I, ccy, D)\cdot w_i(D)
$$

Où :

- $I$ = montant du revenu reçu à la date $D$
- $\text{Convert}(I, ccy, D)$ = revenu converti dans la devise cible à la date $D$
- $\text{EligibleQty}_i(D)$ = quantité du lot $i$ ouverte chez le **courtier payeur** à $D-1$ (la quantité ayant quitté
  ce courtier en transit compte toujours comme y trouvant son origine)
- seuls les lots LONG participent au dénominateur

La règle **D-1** préserve la cohérence du jour de référence : un achat effectué *le jour* de la date du revenu ne donne pas droit à cette
distribution, et un lot vendu la veille non plus. Les lots éligibles plus importants reçoivent une part plus élevée ;
les lots détenus chez d’autres courtiers, ou pas encore (ou plus) éligibles, ne reçoivent rien.

Le revenu conserve son signe : une correction négative d’un dividende ou d’un paiement d’intérêts réduit le revenu du lot, comme
c’est le cas dans le tableau de bord.

**Payé après la clôture de la position.** Le droit à un dividende revient à qui détient l’actif à la date de
détachement, qui précède le paiement. Quand aucun lot n’est éligible à D-1, un dividende ou un intérêt va aux lots que le
courtier payeur détenait à la fin du **dernier jour où il en détenait**, avec les mêmes poids, si le paiement arrive au
plus 90 jours après ce jour. Au-delà, il s’agit plus souvent d’une erreur de données, comme un mauvais actif, que d’un
paiement en retard.

!!! example "Un dividende payé après la vente"

    Détachement le 10 mars, tout vendu le 20 mars, 40,00 € payés le 5 avril. Le 4 avril, aucun lot n’est détenu. À la
    fin du 19 mars, le lot A détenait 10 unités et le lot B 30 : A reçoit 10,00 €, B 30,00 €.

!!! info "Aucun lot éligible"

    Si aucun lot n’est éligible à D-1 chez le courtier payeur, ni un jour des 90 précédant le paiement, le revenu est conservé comme **revenu orphelin au niveau de l’actif** : jamais supprimé, jamais affecté au mauvais lot.

!!! tip "Règle de conservation"

    Les montants alloués aux lots se recomposent exactement en le total converti de l’événement de revenu. Le revenu est distribué, non créé.

<div class="screenshot-container">
    <img class="gallery-img" data-category="dashboard" data-name="fifo-lots-custody-modal" alt="Modale de détail du lot — la ligne Revenus de l’actif affiche le dividende ou l’intérêt au prorata alloué à ce lot précis, aux côtés du badge Estimation au coût lorsque la valeur actuelle du lot est estimée au coût">
</div>

La ligne **Revenus de l’actif** de la modale de détail du lot correspond exactement à $\text{Income}_i$ dans la formule ci-dessus — la part au prorata reçue par ce lot précis. Lorsque la valeur actuelle du lot est estimée au coût — son actif n’a aucun prix à la date de fin —, la même modale affiche également le badge **Estimation au coût** de la section précédente.


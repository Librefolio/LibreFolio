# 📈 Comment cela évolue-t-il ? {: #how-does-it-move }

L'autre face de *Combien cela peut-il me coûter ?* : les meilleurs moments de la période, et à quoi ressemblaient les journées. Chaque carte est le jumeau vert d'une carte rouge ci-dessus, mesuré sur les mêmes journées.

**Outils affichés**

- **La meilleure journée** — la meilleure journée de la période, et sa date ; en dessous, la **Journée moyenne** : la journée moyenne à la hausse et la journée moyenne à la baisse → [Meilleure journée](../../../financial-theory/technical-analysis/risk-metrics/return-shape.md#best-day), [Journée moyenne](../../../financial-theory/technical-analysis/risk-metrics/return-shape.md#average-day)
- **Trente bons jours** — la meilleure période de 30 jours que le portefeuille a réellement traversée, d'un jour à l'autre, et sa date : le jumeau de *La pire période de 30 jours*. Ce chiffre peut être négatif : un portefeuille qui n'a fait que baisser a tout de même sa meilleure période → [Meilleurs 30 jours](../../../financial-theory/technical-analysis/risk-metrics/return-shape.md#best-30-days)
- **La plus forte hausse** — la plus forte progression d'un plus bas à un sommet ultérieur, quand elle a commencé et pris fin, et combien de temps elle a duré : le jumeau de *La pire chute*. En dessous, la **Série positive** : la plus longue suite de jours consécutifs avec un gain → [Plus forte hausse](../../../financial-theory/technical-analysis/risk-metrics/return-shape.md#largest-rally), [Série positive](../../../financial-theory/technical-analysis/risk-metrics/return-shape.md#positive-streak)
- **À quoi ressemblaient les journées** — **gains face aux pertes** (Oméga) : pour chaque 1 perdu lors des mauvais jours, combien ont été gagnés lors des bons (*1,25×* signifie 1,25 gagné pour chaque 1 perdu ; un mauvais jour est un jour sous votre taux sans risque, 0 % tant que vous ne l'avez pas défini) → [Gains face aux pertes (Oméga)](../../../financial-theory/technical-analysis/risk-metrics/omega-ratio.md). En dessous :
    - **Journées positives** — la part des journées avec un gain ; une journée exactement à zéro ne compte pas → [Journées positives](../../../financial-theory/technical-analysis/risk-metrics/return-shape.md#positive-days)
    - **Semi-déviation** — l'ampleur des variations du portefeuille à la baisse, sur une base annuelle, écrite à côté de la variation totale dont elle fait partie : *9,8 % à la baisse · sur une variation de 13,9 % sur la période* signifie que les baisses pèsent moins que les hausses. Les deux proviennent des mêmes journées que les cartes → [Déviation à la baisse](../../../financial-theory/technical-analysis/risk-metrics/sortino-ratio.md#downside-deviation)
    - **Sous le sommet, en moyenne** — à quelle distance sous son plus haut niveau le portefeuille se trouvait lors d'une journée moyenne : tout le temps passé sous un sommet, pas seulement la pire chute → [Sous le sommet, en moyenne](../../../financial-theory/technical-analysis/risk-metrics/return-shape.md#average-drawdown)
    - **Journées extrêmes** — combien de fois plus souvent des journées très amples, à la hausse ou à la baisse, sont survenues par rapport à ce qu'une courbe en cloche donnerait : *1×* correspond à la courbe en cloche, au-dessus les queues sont plus épaisses → [Journées extrêmes](../../../financial-theory/technical-analysis/risk-metrics/return-shape.md#extreme-days)

**Comment le lire**

- **Le montant** à côté de la meilleure journée, des trente bons jours et de la plus forte hausse est ce gain appliqué à votre valeur nette aujourd'hui ; la plus forte hausse l'indique, comme la pire chute.
- **Un tiret en explique la raison** : une période sans journée gagnante n'a pas de meilleure journée, ni de journée moyenne à la hausse, ni de série ; une période sans journée perdante n'a pas de journée moyenne à la baisse ; une période sans journée sous votre taux sans risque n'a pas de gains face aux pertes ; la ligne sous le chiffre en donne la raison.
- **Une hausse de 0,0 %**, sans dates, signifie que le portefeuille n'a jamais remonté depuis un plus bas au cours de la période : un zéro mesuré, pas un chiffre manquant.
- **La volatilité, le rendement annualisé, le Sharpe et le Sortino** ne sont pas répétés ici : ils figurent dans le tableau de *Suis-je rémunéré pour ce risque ?*, mesurés sur le portefeuille tel que vous le détenez aujourd'hui, tandis que ce bloc lit la période telle que vous l'avez vécue ; la variation indiquée à côté de la semi-déviation peut donc différer de la volatilité de ce tableau, et l'infobulle de la semi-déviation le dit. Sur la page d'un actif, les deux correspondent à la même série.

---

*[⬅️ Retour à l'onglet Risque](index.md)*

# 📈 Comment cela évolue-t-il ? {: #how-does-it-move }

L'autre face de *Combien cela peut-il me coûter ?* : les meilleurs moments de la période, et à quoi ressemblaient les journées. Chaque carte est le jumeau vert d'une carte rouge de [Combien cela peut-il me coûter ?](hurt.md), mesuré sur les mêmes journées.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-move" alt="Le bloc Comment cela évolue-t-il ? : les cartes La meilleure journée avec sa date et la journée moyenne à la hausse et à la baisse, Trente bons jours avec ses dates, La plus forte hausse avec ses dates, sa durée et la série positive, et À quoi ressemblaient les journées avec gains face aux pertes, journées positives, semi-déviation, sous le sommet en moyenne et journées extrêmes" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Outils affichés**

- **La meilleure journée** — la meilleure journée de la période, et sa date ; en dessous, la **Journée moyenne** : la journée moyenne à la hausse et la journée moyenne à la baisse → [Meilleure journée](../../../financial-theory/technical-analysis/risk-metrics/return-shape.md#best-day), [Journée moyenne](../../../financial-theory/technical-analysis/risk-metrics/return-shape.md#average-day)
- **Trente bons jours** — la meilleure période de 30 jours que le portefeuille a réellement traversée, d'un jour à l'autre, et sa date : le jumeau de *La pire période de 30 jours*. Ce chiffre peut être négatif : un portefeuille qui n'a fait que baisser a tout de même sa meilleure période → [Meilleurs 30 jours](../../../financial-theory/technical-analysis/risk-metrics/return-shape.md#best-30-days)
- **La plus forte hausse** — la plus forte progression d'un plus bas à un sommet ultérieur, quand elle a commencé et pris fin, et combien de temps elle a duré : le jumeau de *La pire chute* → [Plus forte hausse](../../../financial-theory/technical-analysis/risk-metrics/return-shape.md#largest-rally). En dessous :
    - **Série positive** — la plus longue suite de jours consécutifs avec un gain → [Série positive](../../../financial-theory/technical-analysis/risk-metrics/return-shape.md#positive-streak)
- **À quoi ressemblaient les journées** — **gains face aux pertes** (Oméga) : *1,25×* signifie 1,25 gagné les bons jours pour chaque 1 perdu les mauvais. Un mauvais jour est un jour sous votre [taux sans risque](index.md#risk-free-rate), 0 % tant que vous n'en avez pas défini un → [Gains face aux pertes (Oméga)](../../../financial-theory/technical-analysis/risk-metrics/omega-ratio.md). En dessous :
    - **Journées positives** — la part des journées avec un gain ; une journée exactement à zéro ne compte pas → [Journées positives](../../../financial-theory/technical-analysis/risk-metrics/return-shape.md#positive-days)
    - **Semi-déviation** — l'ampleur des variations du portefeuille à la baisse, sur une base annuelle, à côté de la variation totale : *9,8 % à la baisse · sur une variation de 13,9 % sur la période* signifie que les baisses pèsent moins que les hausses → [Déviation à la baisse](../../../financial-theory/technical-analysis/risk-metrics/sortino-ratio.md#downside-deviation)
    - **Sous le sommet, en moyenne** — à quelle distance sous son plus haut niveau le portefeuille se trouvait lors d'une journée moyenne : tout le temps passé sous un sommet, pas seulement la pire chute → [Sous le sommet, en moyenne](../../../financial-theory/technical-analysis/risk-metrics/return-shape.md#average-drawdown)
    - **Journées extrêmes** — combien de fois plus souvent des journées très amples, à la hausse ou à la baisse, sont survenues par rapport à ce qu'une courbe en cloche donnerait : *1×* correspond à la courbe en cloche, au-dessus les queues sont plus épaisses → [Journées extrêmes](../../../financial-theory/technical-analysis/risk-metrics/return-shape.md#extreme-days)

**Comment le lire**

- **Le montant** à côté de la meilleure journée, des trente bons jours et de la plus forte hausse est ce gain appliqué à votre valeur nette aujourd'hui ; la plus forte hausse l'indique, comme la pire chute.
- **Un tiret en explique la raison** : une période sans journée gagnante n'a pas de meilleure journée, ni de journée moyenne à la hausse, ni de série ; une période sans journée perdante n'a pas de journée moyenne à la baisse ; une période sans journée sous votre taux sans risque n'a pas de gains face aux pertes ; la ligne sous le chiffre en donne la raison.
- **Une hausse de 0,0 %**, sans dates, signifie que le portefeuille n'a jamais remonté depuis un plus bas au cours de la période : un zéro mesuré, pas un chiffre manquant.
- **La volatilité, le rendement annualisé, le Sharpe et le Sortino** figurent dans le tableau de [Suis-je rémunéré pour ce risque ?](paid.md), mesurés sur le portefeuille tel que vous le détenez aujourd'hui. Ce bloc lit la période telle que vous l'avez vécue.
- **La variation à côté de la semi-déviation** peut donc différer de la volatilité de ce tableau, et son infobulle le dit. Sur la page d'un actif, les deux correspondent à la même série.

---

*[⬅️ Retour à l'onglet Risque](index.md)*

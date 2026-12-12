# 💸 Coûts et métriques nettes {: #costs-and-net-metrics }

Les `FEE` et `TAX` liés à l’actif sont alloués entre les lots selon une **cascade déterministe d’appariement des opérations**, puis
soustraits pour produire des chiffres **nets** parallèlement aux chiffres bruts.

## 🧭 Allocation déterministe des coûts

```mermaid
flowchart TD
    C["Des FEE ou TAX de l’actif"] --> L{"Liés à une ligne ?"}
    L -->|"à un achat ou une vente"| T["Les lots que cette transaction<br>a ouverts ou clôturés"]
    L -->|"à un dividende ou un intérêt"| I["Les lots qui ont produit<br>le revenu, au prorata"]
    L -->|"non"| P["Pool de coûts du jour :<br>cascade d’appariement ci-dessous"]
```

Une **charge liée** — des frais ou un impôt que vous avez rattaché à l’opération d’achat ou de vente qui en a occasionné le paiement — va directement aux
lots que cette transaction a ouverts ou clôturés, quelle que soit sa date. Une commission sur l’achat du matin reste sur le lot du matin ;
un impôt sur les plus-values enregistré trois jours après une vente est affecté aux lots que cette vente a clôturés.

Le lien rend la cible certaine : la charge n’est jamais partagée avec les autres opérations du jour. Une charge liée dont la transaction
est hors de l’analyse (après sa date de fin) reste non allouée, en tant que coût orphelin avec son propre avertissement, jusqu’à ce que la
transaction entre dans l’analyse.

Des frais ou un impôt liés à un **dividende ou à un intérêt** — des frais de recouvrement, une retenue à la source — suivent ce revenu.
Ils sont alloués entre les lots qui l’ont produit, les lots ouverts la veille du revenu, proportionnellement à leurs
quantités, exactement comme le [revenu lui-même](income-allocation.md#income-allocation-across-lots).

- Lorsqu’aucun lot n’a produit le revenu, la charge liée reste un coût orphelin avec lui, avec son propre avertissement.
- Lorsque le revenu est postérieur à la fin de l’analyse, la charge attend, comme pour une transaction.

!!! example "Un dividende et ses frais de recouvrement"

    Un dividende de 50 € avec le lot A détenant 10 unités et le lot B 30 la veille donne 12,50 € à A et 37,50 € à B. Des frais de
    recouvrement de 1 € qui y sont liés donnent 0,25 € à A et 0,75 € à B, même si un achat le même jour a ouvert un troisième lot.

Une charge liée n’entre jamais dans le coût de base de l’achat pour lequel elle a été payée. Le coût du lot, le prix moyen et le P&L
brut restent ceux de ce qui a été acheté ; la charge figure parmi les frais ou impôts du lot ($\text{Fees}_i$, $\text{Taxes}_i$ dans
[Brut vs net](#gross-vs-net)), de sorte que seuls les chiffres nets changent.

Une commission de 9 € sur un achat de 10 unités pour 500 € donne un lot qui a coûté 500 € (50 € par unité) et supporte 9 € de
frais.

Les autres charges forment un pool de coûts (même courtier, même jour, même type, même devise), apparié à la première cible non vide
dans cet ordre :

| Coût | Ordre d’appariement |
|------|----------------|
| `FEE` | transactions du jour → transactions de la veille → positions ouvertes → orphelin de l’actif |
| `TAX` | revenus du jour → transactions du jour → revenus de la veille → transactions de la veille → positions ouvertes → orphelin de l’actif |

Au sein d’une transaction appariée, le coût **est reporté sur les lots précis touchés par cette transaction** — le coût d’un achat est affecté au
lot qu’il a ouvert, le coût d’une vente est affecté aux lots qu’elle a consommés selon la méthode affichée — de sorte que l’attribution des coûts ne
contredit jamais l’appariement lui-même. Les montants sont convertis dans la devise cible et stockés sous forme de valeurs positives.

!!! tip "Conservation"

    Pour chaque pool, $\sum_i \text{Cost}_i + \text{Orphan} = \text{Convert}(\text{pool}, ccy, D)$. Un coût qui ne trouve
    aucun lot éligible (par exemple des frais enregistrés après la clôture complète de la position) devient un **coût orphelin au niveau de l’actif**
    plutôt que d’être supprimé ou imposé à un lot sans rapport.

## ⚖️ Brut vs net {: #gross-vs-net }

Une fois les coûts attribués par lot, LibreFolio présente à la fois la performance brute et la performance nette :

$$
\text{NetTotalPnL}_i = \text{TotalPnL}_i - \text{Fees}_i - \text{Taxes}_i
$$

$$
\text{NetTotalReturn}_i = \frac{\text{NetTotalPnL}_i}{\text{OpeningValue}_i}
$$

où $\text{TotalPnL}_i$ **inclut** déjà les revenus (P&L de marché + P&L réalisé + revenus de l’actif). La série d’historique
de valeur par lot indique quant à elle un P&L net *en capital uniquement*, $\text{pnl}_i - \text{Fees}_i - \text{Taxes}_i$,
qui **exclut** les revenus — chaque ligne nette reflète sa propre contrepartie brute diminuée des coûts.

Le rendement annualisé du lot utilise le rendement **net**, et non le rendement brut :

$$
\mathrm{AnnualizedReturn}_i =
\left(1+\mathrm{NetTotalReturn}_i\right)^{365/d_i}-1
$$

avec $d_i$ allant de la date d’ouverture à la date de clôture pour les lots clôturés, ou à la date de fin de l’analyse pour les lots ouverts. Les fenêtres de moins de 30 jours ne renvoient aucune valeur annualisée ; voir [Rendement annualisé net](../../portfolio-engine/net-annualized-return.md).

!!! example "Chiffres de référence"

    ACHAT 10×100, VENTE 4×120, prix actuel 110, dividende 50, frais 8, impôts 5 :
    P&L total brut $= 60 + 80 + 50 = 190$ ; P&L total net $= 190 - 13 = 177$ ; sur une valeur d’ouverture de 1000, cela représente un
    rendement total de **19 %** brut contre **17,7 %** net.

Les coûts avec `asset_id = null` ne font **pas** partie de cette vue au niveau du lot — ils sont au niveau du portefeuille et traités
par le [moteur de portefeuille](../../portfolio-engine/roi.md). Voir
[Frais et impôts](../../../../instruments/transaction-types/fee.md) pour la théorie au niveau de l’instrument.


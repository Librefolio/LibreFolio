# 📊 P&L période (gains et pertes)

## 💡 Qu’est-ce que le P&L période ?

Le résultat monétaire absolu (gain ou perte) généré par votre portefeuille sur $[t_0, t_1]$, ajusté des flux de trésorerie externes. Le tableau de bord l'affiche sur la carte **P&L Période**.

<div class="kpi-card-crop-container card-period-pnl">
    <img class="gallery-img" data-category="dashboard" data-name="kpi-top" alt="Carte P&L Période">
</div>

---

## 🧮 Formule

$$
\boxed{\mathrm{PnL}_{\text{period}} = \mathrm{NAV}(t_1)-\mathrm{NAV}(t_0)-\Delta \mathrm{CapitalBaseline}_{[t_0,t_1]}}
$$

Le delta de la base de capital provient de `cumulative_external_cash_flow`, il inclut donc les flux de trésorerie et le capital en nature valorisé des ajustements/transferts. Un ajustement sortant n’a pas de valeur et ne retire rien ([Capital versé — Ajustements sortants](../deposited-capital/outgoing-adjustments.md#outgoing-adjustments)).

---

## 🧮 Décomposition {: #decomposition }

$$
\mathrm{PnL}_{\text{period}} = \Delta\mathrm{UGL} + \mathrm{Realized} + \mathrm{Income} - \mathrm{FeesTaxes} + \mathrm{Other}
$$

| Composante | Définition |
|-----------|-----------|
| $\Delta\mathrm{UGL}$ | Variation de la plus ou moins-value latente sur la période : valeur de marché − coût de base des positions ouvertes détenues à chaque limite, les titres en transit étant exclus ([la variation non réalisée de la période](../portfolio-aggregation.md#two-unrealized-figures)) — pour les actifs valorisés dans une autre devise, y compris l’effet du taux de change sur leur coût historique |
| Réalisé | Somme de (produit de cession − coût historique des unités cédées) pour les ventes de la période et les ajustements sortants non liés à une division, dont le produit de cession est nul ; les produits de cession sont convertis à la date de la transaction ([Moteur de portefeuille — §8](../period-contribution.md#8-realized-gain-loss)) |
| Revenus | DIVIDENDE + INTÉRÊT + REWARD de la période. Un REWARD est un revenu reçu en unités, sans liquidités : il est valorisé à `cost_basis_override` × quantité ; un REWARD sans valeur est un revenu inconnu, pas zéro |
| Frais et impôts | FEE + TAX de la période |
| Autre | Ce qui boucle l’identité : le résultat de change sur les liquidités détenues dans une autre devise (effet de change sur les liquidités), le gain accumulé par les titres hors de la vue avant d’en franchir la limite (transferts à la valeur de marché), plus un résidu |

```mermaid
flowchart LR
    P["P&L période"] --> U["ΔUGL"]
    P --> RZ["Réalisé"]
    P --> I["Revenus"]
    P --> F["− Frais et taxes"]
    P --> O["Autre"]
    O --> FX["Effet de change<br>sur les liquidités, par courtier"]
    O --> T["Transferts à la valeur de marché,<br>par courtier"]
    O --> RS["Résidu"]
```

Autre est calculé comme :

$$
\mathrm{Other} = \mathrm{PnL}_{\text{period}} - \Delta\mathrm{UGL} - \mathrm{Realized} - \mathrm{Income} + \mathrm{FeesTaxes}
$$

Comme le coût de base conserve ses taux de change historiques (voir [Valeur comptable](../book-value.md)), l’effet des taux de change sur les actifs étrangers fait partie de $\Delta\mathrm{UGL}$, et non d’Autre.

Les liquidités détenues dans une autre devise sont différentes : la NAV et la Valeur comptable les valorisent toutes deux au taux de chaque jour, de sorte que leur effet de change s’annule dans la plus ou moins-value latente. C’est la première partie d’Autre, l’[effet de change sur les liquidités](other-effects.md#fx-on-cash) de chaque courtier. La seconde partie est celle des [transferts à la valeur de marché](other-effects.md#transfers-at-market-value), également par courtier :

$$
\mathrm{Other} = \sum_{b \in S} \mathrm{FXonCash}_b + \sum_{b \in S} \mathrm{TMV}_b + \mathrm{Residual}
$$

Le résidu contient ce que ni les quatre composantes, ni le résultat de change sur les liquidités, ni les transferts à la valeur de marché ne peuvent capturer :

- la variation du taux de change des liquidités pendant qu’elles circulent entre deux courtiers : en transit, elles n’appartiennent au solde d’aucun courtier ;
- le coût d’un change de devises, chez un courtier ou entre deux : −1 000 USD valant 920 € au taux du jour, échangés contre +900 €, donnent −20 €, ce qui n’est ni des frais ni une vente ;
- la valeur des actifs qui circulent entre deux courtiers un jour limite ;
- une vente exclue du Réalisé parce que son produit de cession n’a pas pu être converti, ou une vente ou un ajustement sortant exclu parce que le coût de sa position est incomplet ;
- le coût du dust : une vente qui laisse $10^{-5}$ unités ou moins dans une position retire ce qui reste du coût de base des positions ouvertes sans le vendre, de sorte que son coût ne figure ni dans $\Delta\mathrm{UGL}$ ni dans le Réalisé ([un exemple](../period-contribution.md#7-period-contribution)).

## 📝 Exemple

- NAV à $t_0$ : 27 000 €
- Augmentation de la base de capital sur la période : 1 000 €
- NAV à $t_1$ : 33 000 €

$$
\mathrm{PnL} = 33\,000 - 27\,000 - 1\,000 = +5\,000 \text{ EUR}
$$

---

## 🔗 Voir aussi

- 🧩 [Autres effets de la période](other-effects.md) — effet de change sur les liquidités et transferts à la valeur de marché, par courtier
- 💱 [Variation latente par devise](by-currency.md) — effet de l’actif et effet de change
- 🎯 [Contribution par position](per-position.md) — les lignes de la vue Période
- 💼 [NAV](../nav.md) — point d’aboutissement de chaque formule de P&L
- 📖 [Valeur comptable](../book-value.md) — coût de base historique derrière la plus ou moins-value latente
- 💸 [Capital versé](../deposited-capital/index.md) — P&L total depuis l’origine
- ⚙️ [Moteur de portefeuille](../index.md) — modèle mathématique complet
- 📈 [Vue d’ensemble des indicateurs de performance](../../index.md) — tous les indicateurs de performance en un coup d’œil

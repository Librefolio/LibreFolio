# 🏁 Règlement à l’échéance

Un événement de **règlement à l’échéance** marque la fin d’un instrument financier à terme fixe — l’émetteur rembourse le principal (valeur nominale) à l’investisseur, et aucun autre calcul de prix n’a lieu.

---

## 📖 Définition

L’échéance est la date à laquelle un instrument de dette (obligation, billet, certificat de dépôt, prêt à terme) atteint son terme contractuel. À cette date :

1. Le **principal** (valeur nominale / valeur au pair) est remboursé à l’investisseur
2. Tout **paiement d’intérêts final** est effectué (le cas échéant)
3. L’instrument **cesse d’exister** — plus aucun calcul de prix ni négociation

### Instruments avec date d’échéance

| Instrument | Échéance typique | Règlement |
|------------|-----------------|------------|
| **Bons du Trésor** | 4 semaines – 1 an | Valeur nominale à l’échéance |
| **Obligations d’État** | 2 – 30 ans | Valeur nominale + coupon final |
| **Obligations d’entreprise** | 1 – 30 ans | Valeur nominale + coupon final |
| **Certificats de dépôt** | 1 mois – 5 ans | Principal + intérêts courus |
| **Dépôts à terme** | 1 mois – 5 ans | Principal + intérêts |
| **Prêts P2P** | 1 – 5 ans | Principal restant |

---

## 📉 Impact sur le prix de marché

À mesure qu’une obligation s’approche de son échéance, son prix de marché converge vers la **valeur nominale** (le pair), indépendamment du fait qu’elle se négocie à prime ou à décote :

$$
\lim_{d \to \text{maturity}} P(d) = \text{Face Value}
$$

Ce phénomène est appelé **pull to par** :

- **Obligations à prime** (prix > pair) : le prix diminue progressivement vers le pair
- **Obligations à décote** (prix < pair) : le prix augmente progressivement vers le pair

!!! example "Exemple : échéance d’une obligation d’État"

    Une obligation d’État à 10 ans d’une valeur nominale de 1 000 € et d’un coupon annuel de 3 % :

    - **À l’émission** (2015) : prix = 1 000 € (pair)
    - **En cours de vie** (2020) : prix = 1 050 € (prime, car les taux de marché ont baissé)
    - **À l’approche de l’échéance** (2024) : prix = 1 005 € (convergence vers le pair)
    - **À l’échéance** (2025-01-15) : l’investisseur reçoit :
        - 1 000 € (remboursement de la valeur nominale)
        - 30 € (coupon annuel final)
        - Total : 1 030 €

!!! example "Exemple : obligation zéro-coupon"

    Une obligation zéro-coupon d’une valeur nominale de 1 000 $ achetée à 850 $ :

    - **À l’achat** : prix = 850 $ (décote)
    - **À l’échéance** : l’investisseur reçoit 1 000 $
    - **Rendement implicite** : 150 $ (1 000 $ − 850 $)
    - Aucun paiement d’intérêts intermédiaires — tout le rendement provient du règlement à l’échéance

---

## 📊 Après l’échéance

Une fois qu’un événement de règlement à l’échéance est enregistré dans LibreFolio :

- La **série de prix de l’actif se termine** à la date d’échéance
- Le montant du règlement constitue le **point de données final**
- L’actif peut rester dans le système pour une analyse historique, mais ne recevra plus de nouvelles données de prix

!!! note "Exception : intérêts de retard après l’échéance"

    Les actifs évalués par le fournisseur d’**investissement programmé** peuvent être configurés avec
    des **intérêts de retard** : après la fin de la dernière période programmée, une période de grâce
    configurable (en jours) s’applique d’abord, puis un taux de pénalité continue de courir au-delà de
    l’échéance. Dans ce cas, la série de prix ne s’arrête pas à l’échéance. La
    série ne se termine que si la configuration des intérêts de retard a **generate interest**
    activé : le fournisseur ajoute alors un `MATURITY_SETTLEMENT` à la dernière date d’échéance
    différée et la série s’arrête après celle-ci. Sans cela, l’accumulation ne
    se termine jamais — voir [fournisseur d’investissement programmé](../../../user/assets/providers/scheduled-investment.md#late-interest).

---

## 🧮 Comment LibreFolio gère le règlement à l’échéance

Dans LibreFolio, un événement `MATURITY_SETTLEMENT` est enregistré avec :

- **Date** : la date d’échéance
- **Montant** : le montant remboursé ce jour-là (généralement la valeur nominale / le principal ; voir la note sur l’investissement programmé ci-dessous pour savoir comment le fournisseur le définit)
- **Devise** : la devise du règlement
- **Notes** : description facultative (par ex. « obligation du Trésor à 10 ans arrivée à échéance »)

Pour le fournisseur d’**investissement programmé**, il n’existe pas de paramètre distinct de date d’échéance : la date d’échéance est la valeur `end_date` de la **dernière période de l’échéancier**. Le fournisseur crée automatiquement un `MATURITY_SETTLEMENT` à cette date uniquement si la dernière période a **generate interest** activé et si les **intérêts de retard** sont désactivés. Son montant correspond à ce qui reste après le coupon de ce jour : le principal lorsque le coupon final est versé ce jour-là (le coupon est un événement `INTEREST` distinct), ou la valeur accumulée à cette date lorsqu’aucun coupon n’est versé. Avec un règlement en place, aucune accumulation supplémentaire n’a lieu après l’échéance :

$$
\text{price}(d) = \begin{cases}
\text{initial\_value} + \text{accrued}(d) - \Sigma\text{INT} + \Sigma\text{ADJ} & \text{if } d < \text{maturity} \\
\text{settlement\_amount} & \text{if } d \geq \text{maturity}
\end{cases}
$$

Sans ce règlement (dernière période avec generate interest désactivé, ou intérêts de retard activés sans leur propre generate interest), la formule ne s’applique pas et aucun événement de règlement n’existe.

---

## 🔗 Voir aussi

- 📅 **[Vue d’ensemble des événements d’actif](index.md)** — Tous les types d’événements
- 📈 **[Intérêt](interest.md)** — Paiements de coupons périodiques avant l’échéance
- 📆 **[Conventions de décompte des jours](../../fundamentals/day-count.md)** — Comment les intérêts courus sont calculés entre les dates de coupon
- 📊 **[Ajustement de prix](price-adjustment.md)** — Variations de valeur non monétaires avant l’échéance

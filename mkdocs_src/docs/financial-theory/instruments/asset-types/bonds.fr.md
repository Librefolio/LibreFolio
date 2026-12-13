# ![](../../../static/icons/asset-types/bond.png){: width="32" style="vertical-align: middle;" } Obligations

Une **obligation** est un titre à revenu fixe représentant un prêt d'un investisseur à un emprunteur (gouvernement ou entreprise). L'emprunteur paie des intérêts périodiques (**coupons**) et rembourse le principal (**valeur nominale**) à l'échéance.

---

## 🔑 Caractéristiques principales

| Propriété | Détail |
|----------|--------|
| **Code dans LibreFolio** | `BOND` |
| **Valorisation** | Prix de marché exprimé en pourcentage de la valeur nominale (p. ex. 98,50 = 98,5 % du pair). Dans LibreFolio, il s'agit du champ **Unités par prix unitaire** de l'actif (`quote_base_quantity`) : la valeur par défaut d'une obligation est de 100 (celle des autres types est de 1), et vous pouvez la modifier. La valeur d'une position est `quantité / Unités par prix unitaire × prix` |
| **Devise** | Libellée dans la devise d'émission |
| **Coupons** | Taux fixe ou variable, versés semestriellement ou annuellement |
| **Échéance** | Date fixe à laquelle le principal est remboursé |
| **Fournisseurs typiques** | Yahoo Finance, Borsa Italiana, Investissement programmé, ou prix saisis à la main dans l'[Éditeur de données](../../../user/assets/detail/data-editor.md) |

---

## 📊 Concepts de valorisation des obligations

### 💵 Valeur nominale (pair)

Le montant que l'émetteur remboursera à l'échéance — généralement 1 000 $ ou 1 000 € par obligation.

### 📈 Taux de coupon

Le taux d'intérêt annuel versé sur la valeur nominale :

$$
\text{Coupon annuel} = \text{Valeur nominale} \times \text{Taux de coupon}
$$

### 📊 Rendement à l'échéance (YTM)

Le rendement total attendu si l'obligation est détenue jusqu'à l'échéance, en tenant compte du prix d'achat, des paiements de coupons et de la valeur nominale à l'échéance. La formule du YTM est une **approximation mathématique** largement utilisée de la manière dont le marché valorise les obligations en réponse aux variations des taux d'intérêt, et sert de fondement à de nombreux autres indicateurs obligataires :

$$
P = \sum_{t=1}^{n} \frac{C}{(1 + y)^t} + \frac{F}{(1 + y)^n}
$$

où $P$ = prix, $C$ = coupon, $F$ = valeur nominale, $y$ = YTM, $n$ = périodes.

### 📉 Prix sale vs prix propre

- **Prix propre** : le prix coté, hors intérêts courus
- **Prix sale** : prix propre + intérêts courus (ce que vous payez réellement)

$$
\text{Prix sale} = \text{Prix propre} + \text{Intérêts courus}
$$

Les intérêts courus dépendent de la [convention de décompte des jours](../../fundamentals/day-count.md).

---

## 📈 Relation prix–rendement

Les prix des obligations évoluent **en sens inverse** des rendements :

- Lorsque les taux d'intérêt augmentent → les prix des obligations baissent
- Lorsque les taux d'intérêt baissent → les prix des obligations augmentent

Cela s'explique par le fait que les obligations existantes à coupons plus faibles deviennent moins attractives que les nouvelles obligations émises à des taux plus élevés.

---

## 🔗 Voir aussi

- 📈 **[Événements d'intérêts](../asset-events/interest.md)** — Paiements de coupons et intérêts courus
- 🏁 **[Règlement à l'échéance](../asset-events/maturity-settlement.md)** — Remboursement du capital à l'échéance
- 📊 **[Ajustement de prix](../asset-events/price-adjustment.md)** — Valorisation au prix du marché et dépréciations
- 📅 **[Conventions de décompte des jours](../../fundamentals/day-count.md)** — Comment les intérêts courus sont calculés

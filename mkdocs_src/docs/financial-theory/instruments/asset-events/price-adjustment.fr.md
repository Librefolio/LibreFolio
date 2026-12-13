# 📊 Ajustement de prix

Un événement d'**ajustement de prix** représente une variation non monétaire de la juste valeur d'un actif — comme une dépréciation, une correction mark-to-market, une décote ou une revalorisation.

---

## 📖 Définition

Les ajustements de prix capturent des variations de valeur qui **ne sont pas causées par des transactions de marché** et **n'impliquent aucun flux de trésorerie** pour l'investisseur. Il s'agit de modifications algébriques (positives ou négatives) de la juste valeur calculée de l'actif.

Ces événements concernent surtout les actifs qui ne disposent pas d'une cotation de marché continue — comme la dette privée, les instruments illiquides ou les actifs suivis via le fournisseur d'investissement programmé.

### Scénarios courants

| Scénario | Montant | Description |
|----------|--------|-------------|
| **Dépréciation** | Négatif | Réduction de la valeur comptable due à une perte de valeur |
| **Mark-to-market** | +/− | Réévaluation périodique pour refléter la juste valeur actuelle |
| **Décote** | Négatif | Réduction forcée (par exemple, lors d'une restructuration de dette) |
| **Revalorisation** | Positif | Révision à la hausse de la juste valeur après des événements positifs |
| **Ajustement de la NAV** | +/− | Correction de la valeur nette pour les fonds fermés |

---

## 📉 Impact sur le prix de marché

Pour les **actifs valorisés par le marché** (actions, ETF), les ajustements de prix sont rares et généralement informatifs — le prix de marché reflète déjà l'événement.

Pour les **actifs évalués par modèle**, l'ajustement modifie directement le prix calculé. Aujourd'hui, seul le fournisseur **d'investissement programmé** applique les événements `PRICE_ADJUSTMENT` à un prix ; un actif évalué manuellement ne les utilise pas pour modifier son prix. Entre deux coupons payés, les ajustements s'accumulent :

$$
\text{price}(d) = \text{base{\_}value}(d) + \sum_{i : d_i \leq d} \text{PRICE{\_}ADJUSTMENT}_i
$$

Lorsqu'une période verse des intérêts automatiquement (`generate_interest`), chaque coupon automatique remet l'ajustement courant à zéro, de sorte que seuls les ajustements datés après le dernier coupon payé sont encore pris en compte.

!!! example "Exemple : dépréciation d'une obligation"

    Une obligation d'entreprise initialement valorisée à 1 000 € est partiellement dépréciée après que l'émetteur a signalé des difficultés financières.

    - **Avant l'ajustement** : valeur calculée = 1 000 €
    - **Événement d'ajustement de prix** : montant = −200
    - **Après l'ajustement** : valeur calculée = 800 €

    Il ne s'agit pas d'une transaction de marché — c'est une correction du modèle de juste valeur.

!!! example "Exemple : décote sur un prêt P2P"

    Un prêt P2P de 5 000 € subit une décote de 20 % lors d'une restructuration de dette.

    - **Événement d'ajustement de prix** : montant = −1 000
    - **Nouvelle juste valeur** : 4 000 €

---

## 📊 Quand utiliser les ajustements de prix

Utilisez `PRICE_ADJUSTMENT` lorsque :

- ✅ La juste valeur de l'actif change sans transaction de marché
- ✅ Vous devez enregistrer une dépréciation ou une perte de valeur
- ✅ L'actif est évalué par modèle (investissement programmé) et nécessite une correction manuelle
- ✅ Une restructuration de dette affecte le montant du principal

Ne l'utilisez **pas** pour :

- ❌ Les variations régulières du prix de marché (elles sont capturées par les points de données de prix)
- ❌ Les paiements en espèces (utilisez plutôt `DIVIDEND` ou `INTEREST`)
- ❌ Les variations du nombre de parts (utilisez plutôt `SPLIT`)

---

## 🧮 Comment LibreFolio gère les ajustements de prix

Dans LibreFolio, un événement `PRICE_ADJUSTMENT` est enregistré avec :

- **Date** : la date d'effet de l'ajustement
- **Montant** : la variation algébrique (positive pour une augmentation, négative pour une diminution)
- **Devise** : la devise de l'ajustement
- **Notes** : description du motif (par exemple, « Dépréciation partielle due à un défaut de l'émetteur »)

Pour le fournisseur **d'investissement programmé**, les ajustements de prix font partie de la formule de base, qui s'applique depuis le dernier coupon payé (ou depuis le début lorsqu'aucun n'a été payé) :

$$
\text{price}(d) = \text{initial{\_}value} + \text{accrued{\_}interest}(d) - \sum \text{INTEREST} + \sum \text{PRICE{\_}ADJUSTMENT}
$$

Ici, les sommes portent sur les événements manuels `INTEREST` et `PRICE_ADJUSTMENT` de l'échéancier. Un coupon généré automatiquement n'est pas un terme distinct : il remet à zéro à la fois les intérêts courus et les ajustements, et le jour suivant repart de la valeur initiale.

---

## 🔗 Voir aussi

- 📅 **[Vue d'ensemble des événements d'actif](index.md)** — Tous les types d'événements
- 📈 **[Intérêt](interest.md)** — Versements d'intérêts périodiques
- 🏁 **[Règlement à l'échéance](maturity-settlement.md)** — Remboursement final du capital

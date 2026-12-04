# 💸 Types de transactions

LibreFolio enregistre chaque événement financier sous forme de transaction. Comprendre ces types est essentiel pour un suivi précis du portefeuille et une déclaration fiscale correcte.

## 📋 Transactions simples

Elles s’effectuent indépendamment sur un seul compte courtier.

| | Type | Code | Description | Liquidités | Actif | |
|:---:|:---|:---|---|:---:|:---:|:---:|
| ![](../../../static/icons/transactions/buy.png){: width="32" } ![](../../../static/icons/transactions/sell.png){: width="32" } | **Achat / Vente** | `BUY` / `SELL` | Achat ou vente d’un actif. | ⬇️⬆️ | ⬆️⬇️ | [📖](buy-sell.md) |
| ![](../../../static/icons/transactions/deposit.png){: width="32" } ![](../../../static/icons/transactions/withdrawal.png){: width="32" } | **Dépôt / Retrait** | `DEPOSIT` / `WITHDRAWAL` | Ajout ou retrait de liquidités sur un compte courtier. | ⬆️⬇️ | — | [📖](deposit-withdrawal.md) |
| ![](../../../static/icons/transactions/dividend.png){: width="32" } ![](../../../static/icons/transactions/interest.png){: width="32" } | **Dividende / Intérêt** | `DIVIDEND` / `INTEREST` | Rendement reçu d’actions ou d’actifs à revenu fixe. | ⬆️ | — | [📖](dividend-interest.md) |
| ![](../../../static/icons/transactions/fee.png){: width="32" } ![](../../../static/icons/transactions/tax.png){: width="32" } | **Frais / Impôt** | `FEE` / `TAX` | Coûts associés aux opérations, à la tenue de compte ou aux impôts. | ⬇️ | — | [📖](fee.md) |
| ![](../../../static/icons/transactions/adjustment.png){: width="32" } | **Ajustement** | `ADJUSTMENT` | Correction manuelle des soldes. | — | ± | [📖](adjustment.md) |
| ![](../../../static/icons/transactions/reward.png){: width="32" } | **Récompense** | `REWARD` | Unités reçues en nature (staking, airdrop, action gratuite) : revenu évalué à leur valeur au moment de la réception. | — | ⬆️ | [📖](reward.md) |

## 🔀 Transactions composites

Elles représentent des mouvements **entre** comptes ou devises. Elles produisent deux écritures liées qui s’équilibrent.

| | Type | Code | Description | Liquidités | Actif | |
|:---:|:---|:---|---|:---:|:---:|:---:|
| ![](../../../static/icons/transactions/transfer.png){: width="32" } | **Transfert d’actif** | `TRANSFER` | Déplacement de titres entre courtiers. | — | ⬆️⬇️ | [📖](transfer.md) |
| ![](../../../static/icons/transactions/cash-transfer.png){: width="32" } | **Virement** | `CASH_TRANSFER` | Virement entre courtiers. | ⬆️⬇️ | — | [📖](cash-transfer.md) |
| ![](../../../static/icons/transactions/fx-conversion.png){: width="32" } | **Conversion FX** | `FX_CONVERSION` | Change de devises chez un courtier. | ⬆️⬇️ | — | [📖](fx-conversion.md) |

---

## 🔗 Voir aussi

- 📊 **[Types d’actifs](../asset-types/index.md)** — Les instruments sur lesquels portent ces transactions
- 📅 **[Événements d’actifs](../asset-events/index.md)** — Événements globaux vs transactions personnelles
- 💰 **[Fiscalité](../../fundamentals/taxation.md)** — Implications fiscales des transactions

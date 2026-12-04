# 💸 Tipi di transazione

LibreFolio registra ogni evento finanziario come una transazione. Comprendere questi tipi è fondamentale per un monitoraggio accurato del portafoglio e per la rendicontazione fiscale.

## 📋 Transazioni singole

Queste operano in modo indipendente su un singolo conto presso un broker.

| | Tipo | Codice | Descrizione | Liquidità | Asset | |
|:---:|:---|:---|---|:---:|:---:|:---:|
| ![](../../../static/icons/transactions/buy.png){: width="32" } ![](../../../static/icons/transactions/sell.png){: width="32" } | **Acquisto / Vendita** | `BUY` / `SELL` | Acquisto o vendita di un asset. | ⬇️⬆️ | ⬆️⬇️ | [📖](buy-sell.md) |
| ![](../../../static/icons/transactions/deposit.png){: width="32" } ![](../../../static/icons/transactions/withdrawal.png){: width="32" } | **Deposito / Prelievo** | `DEPOSIT` / `WITHDRAWAL` | Aggiunta o rimozione di liquidità da un conto presso un broker. | ⬆️⬇️ | — | [📖](deposit-withdrawal.md) |
| ![](../../../static/icons/transactions/dividend.png){: width="32" } ![](../../../static/icons/transactions/interest.png){: width="32" } | **Dividendo / Interesse** | `DIVIDEND` / `INTEREST` | Rendimento ricevuto da asset azionari o a reddito fisso. | ⬆️ | — | [📖](dividend-interest.md) |
| ![](../../../static/icons/transactions/fee.png){: width="32" } ![](../../../static/icons/transactions/tax.png){: width="32" } | **Commissione / Imposta** | `FEE` / `TAX` | Costi associati a operazioni, mantenimento del conto o imposte. | ⬇️ | — | [📖](fee.md) |
| ![](../../../static/icons/transactions/adjustment.png){: width="32" } | **Rettifica** | `ADJUSTMENT` | Correzione manuale dei saldi. | — | ± | [📖](adjustment.md) |
| ![](../../../static/icons/transactions/reward.png){: width="32" } | **Ricompensa** | `REWARD` | Unità ricevute in natura (staking, airdrop, azione gratuita): reddito al loro valore al momento della ricezione. | — | ⬆️ | [📖](reward.md) |

## 🔀 Transazioni composte

Queste rappresentano movimenti **tra** conti o valute. Producono due registrazioni collegate che si compensano a vicenda.

| | Tipo | Codice | Descrizione | Liquidità | Asset | |
|:---:|:---|:---|---|:---:|:---:|:---:|
| ![](../../../static/icons/transactions/transfer.png){: width="32" } | **Trasferimento asset** | `TRANSFER` | Trasferimento di titoli tra broker. | — | ⬆️⬇️ | [📖](transfer.md) |
| ![](../../../static/icons/transactions/cash-transfer.png){: width="32" } | **Giroconto** | `CASH_TRANSFER` | Bonifico tra broker. | ⬆️⬇️ | — | [📖](cash-transfer.md) |
| ![](../../../static/icons/transactions/fx-conversion.png){: width="32" } | **Conversione FX** | `FX_CONVERSION` | Cambio valuta all'interno di un broker. | ⬆️⬇️ | — | [📖](fx-conversion.md) |

---

## 🔗 Correlati

- 📊 **[Tipi di asset](../asset-types/index.md)** — Gli strumenti su cui agiscono queste transazioni
- 📅 **[Eventi sugli asset](../asset-events/index.md)** — Eventi globali rispetto alle transazioni personali
- 💰 **[Tassazione](../../fundamentals/taxation.md)** — Implicazioni fiscali delle transazioni

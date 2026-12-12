# 💸 Tipi di transazione

LibreFolio registra ogni evento finanziario come una transazione. Comprendere questi tipi è fondamentale per un monitoraggio accurato del portafoglio e per la rendicontazione fiscale.

## 📋 Transazioni singole

Queste operano in modo indipendente su un singolo conto presso un broker.

<div class="lf-screenshot-carousel" data-carousel="tx-single" data-carousel-interval="4000" data-show-titles="true">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="transactions" data-name="form-modal" data-title='<img src="/LibreFolio/static/icons/transactions/buy.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> BUY' alt="Acquisto">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-sell" data-title='<img src="/LibreFolio/static/icons/transactions/sell.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> SELL' alt="Vendita">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-deposit" data-title='<img src="/LibreFolio/static/icons/transactions/deposit.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> DEPOSIT' alt="Deposito">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-withdrawal" data-title='<img src="/LibreFolio/static/icons/transactions/withdrawal.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> WITHDRAWAL' alt="Prelievo">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-dividend" data-title='<img src="/LibreFolio/static/icons/transactions/dividend.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> DIVIDEND' alt="Dividendo">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-interest" data-title='<img src="/LibreFolio/static/icons/transactions/interest.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> INTEREST' alt="Interesse">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-fee" data-title='<img src="/LibreFolio/static/icons/transactions/fee.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> FEE' alt="Commissione">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-tax" data-title='<img src="/LibreFolio/static/icons/transactions/tax.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> TAX' alt="Imposta">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-adjustment" data-title='<img src="/LibreFolio/static/icons/transactions/adjustment.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> ADJUSTMENT' alt="Rettifica">
</div>

Il modulo della transazione cambia i suoi campi con il tipo: ogni tipo chiede solo ciò che muove.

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

<div class="lf-screenshot-carousel" data-carousel="tx-composite" data-carousel-interval="4000" data-show-titles="true">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="transactions" data-name="form-modal-transfer" data-title='<img src="/LibreFolio/static/icons/transactions/transfer.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> TRANSFER' alt="Trasferimento asset">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-cash-transfer" data-title='<img src="/LibreFolio/static/icons/transactions/cash-transfer.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> CASH_TRANSFER' alt="Giroconto">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-fxconversion" data-title='<img src="/LibreFolio/static/icons/transactions/fx-conversion.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> FX_CONVERSION' alt="Conversione FX">
</div>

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

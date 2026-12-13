# 💸 Tipos de transacción

LibreFolio registra cada evento financiero como una transacción. Comprender estos tipos es crucial para un seguimiento preciso de la cartera y una declaración de impuestos correcta.

## 📋 Transacciones simples

Estas operan de forma independiente en una única cuenta de bróker.

<div class="lf-screenshot-carousel" data-carousel="tx-single" data-carousel-interval="4000" data-show-titles="true">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="transactions" data-name="form-modal" data-title='<img src="/LibreFolio/static/icons/transactions/buy.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> BUY' alt="Compra">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-sell" data-title='<img src="/LibreFolio/static/icons/transactions/sell.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> SELL' alt="Venta">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-deposit" data-title='<img src="/LibreFolio/static/icons/transactions/deposit.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> DEPOSIT' alt="Depósito">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-withdrawal" data-title='<img src="/LibreFolio/static/icons/transactions/withdrawal.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> WITHDRAWAL' alt="Retiro">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-dividend" data-title='<img src="/LibreFolio/static/icons/transactions/dividend.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> DIVIDEND' alt="Dividendo">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-interest" data-title='<img src="/LibreFolio/static/icons/transactions/interest.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> INTEREST' alt="Interés">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-fee" data-title='<img src="/LibreFolio/static/icons/transactions/fee.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> FEE' alt="Comisión">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-tax" data-title='<img src="/LibreFolio/static/icons/transactions/tax.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> TAX' alt="Impuesto">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-adjustment" data-title='<img src="/LibreFolio/static/icons/transactions/adjustment.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> ADJUSTMENT' alt="Ajuste">
</div>

El formulario de la transacción cambia sus campos según el tipo: cada tipo pide solo lo que mueve.

| | Tipo | Código | Descripción | Efectivo | Activo | |
|:---:|:---|:---|---|:---:|:---:|:---:|
| ![](../../../static/icons/transactions/buy.png){: width="32" } ![](../../../static/icons/transactions/sell.png){: width="32" } | **Compra / Venta** | `BUY` / `SELL` | Compra o venta de un activo. | ⬇️⬆️ | ⬆️⬇️ | [📖](buy-sell.md) |
| ![](../../../static/icons/transactions/deposit.png){: width="32" } ![](../../../static/icons/transactions/withdrawal.png){: width="32" } | **Depósito / Retiro** | `DEPOSIT` / `WITHDRAWAL` | Añadir o retirar efectivo de una cuenta de bróker. | ⬆️⬇️ | — | [📖](deposit-withdrawal.md) |
| ![](../../../static/icons/transactions/dividend.png){: width="32" } ![](../../../static/icons/transactions/interest.png){: width="32" } | **Dividendo / Interés** | `DIVIDEND` / `INTEREST` | Rendimiento recibido de activos de renta variable o renta fija. | ⬆️ | — | [📖](dividend-interest.md) |
| ![](../../../static/icons/transactions/fee.png){: width="32" } ![](../../../static/icons/transactions/tax.png){: width="32" } | **Comisión / Impuesto** | `FEE` / `TAX` | Costes asociados a operaciones, mantenimiento de la cuenta o impuestos. | ⬇️ | — | [📖](fee.md) |
| ![](../../../static/icons/transactions/adjustment.png){: width="32" } | **Ajuste** | `ADJUSTMENT` | Corrección manual de saldos. | — | ± | [📖](adjustment.md) |
| ![](../../../static/icons/transactions/reward.png){: width="32" } | **Recompensa** | `REWARD` | Unidades recibidas en especie (staking, airdrop, acción gratuita): ingreso por su valor en el momento de la recepción. | — | ⬆️ | [📖](reward.md) |

## 🔀 Transacciones compuestas

Estas representan movimientos **entre** cuentas o divisas. Generan dos asientos vinculados que se compensan entre sí.

<div class="lf-screenshot-carousel" data-carousel="tx-composite" data-carousel-interval="4000" data-show-titles="true">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="transactions" data-name="form-modal-transfer" data-title='<img src="/LibreFolio/static/icons/transactions/transfer.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> TRANSFER' alt="Transferencia de activos">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-cash-transfer" data-title='<img src="/LibreFolio/static/icons/transactions/cash-transfer.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> CASH_TRANSFER' alt="Transferencia de fondos">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-fxconversion" data-title='<img src="/LibreFolio/static/icons/transactions/fx-conversion.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> FX_CONVERSION' alt="Conversión FX">
</div>

| | Tipo | Código | Descripción | Efectivo | Activo | |
|:---:|:---|:---|---|:---:|:---:|:---:|
| ![](../../../static/icons/transactions/transfer.png){: width="32" } | **Transferencia de activos** | `TRANSFER` | Traslado de valores entre brókers. | — | ⬆️⬇️ | [📖](transfer.md) |
| ![](../../../static/icons/transactions/cash-transfer.png){: width="32" } | **Transferencia de fondos** | `CASH_TRANSFER` | Transferencia bancaria entre brókers. | ⬆️⬇️ | — | [📖](cash-transfer.md) |
| ![](../../../static/icons/transactions/fx-conversion.png){: width="32" } | **Conversión FX** | `FX_CONVERSION` | Cambio de divisas dentro de un bróker. | ⬆️⬇️ | — | [📖](fx-conversion.md) |

---

## 🔗 Relacionado

- 📊 **[Tipos de activos](../asset-types/index.md)** — Los instrumentos sobre los que actúan estas transacciones
- 📅 **[Eventos de activos](../asset-events/index.md)** — Eventos globales frente a transacciones personales
- 💰 **[Fiscalidad](../../fundamentals/taxation.md)** — Implicaciones fiscales de las transacciones

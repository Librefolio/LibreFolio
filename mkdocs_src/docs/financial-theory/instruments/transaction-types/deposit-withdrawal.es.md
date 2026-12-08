# 💶 ![](../../../static/icons/transactions/deposit.png){: width="32" style="vertical-align: middle;" } Depósito y retiro ![](../../../static/icons/transactions/withdrawal.png){: width="32" style="vertical-align: middle;" }

<div class="screenshot-container">
    <img class="gallery-img" data-category="transactions" data-name="form-modal-deposit" alt="Formulario de transacción — Depósito">
</div>

Los **depósitos** y los **retiros** registran los movimientos de efectivo dentro y fuera de una cuenta de bróker. No implican ningún activo — solo cambia el saldo de efectivo.

---

## 🔑 Propiedades clave

| Propiedad | Depósito | Retiro |
|----------|---------|------------|
| **Código** | `DEPOSIT` | `WITHDRAWAL` |
| **Efecto sobre el efectivo** | ⬆️ Aumenta el saldo | ⬇️ Disminuye el saldo |
| **Efecto sobre los activos** | — | — |
| **Evento fiscal** | No | No |

---

## 💡 Por qué son importantes

Los depósitos y los retiros no cambian el valor de mercado de tu cartera, pero son fundamentales para la **medición del rendimiento**:

- **Rentabilidad ponderada por el dinero (MWR)**: tiene en cuenta el momento y el tamaño de los flujos de efectivo — se ve directamente afectada por los depósitos y los retiros
- **Rentabilidad ponderada por el tiempo (TWR)**: elimina el efecto de los flujos de efectivo para medir el rendimiento "puro" de la cartera

Sin un seguimiento preciso de los depósitos y los retiros, es imposible distinguir entre los rendimientos *generados* por la cartera y los rendimientos *provocados* por añadir o retirar efectivo.

Matiz sobre la importación desde el bróker: una exportación que solo incluye valores puede omitir los movimientos de efectivo de la cuenta bancaria que financiaron las operaciones o recibieron el producto de las ventas. En ese caso, un plugin puede generar automáticamente las contrapartidas en efectivo para mantener neutral el efectivo importado del bróker: `DEPOSIT + BUY` para una compra con efectivo, o `SELL + WITHDRAWAL` para una venta/reembolso. Crédit Agricole ya no funciona así: su plugin importa un conjunto de informes, la exportación de valores ("Lista Movimenti Deposito Titoli") y la exportación de la cuenta ("Lista Movimenti Conto"), cargadas juntas. Cada cupón, compra, reembolso y vencimiento se importa una vez y se empareja con el efectivo que declara la exportación de la cuenta, por lo que no se genera ningún `DEPOSIT` ni `WITHDRAWAL` de compensación para los movimientos emparejados. El saldo inicial de la exportación de la cuenta en Excel establece el efectivo de partida, y un período sin exportación de la cuenta se convierte en una corrección de efectivo propuesta.

!!! tip "Más información"

    Consulta **[📈 Rentabilidad y tasas de crecimiento](../../fundamentals/returns.md)** para conocer las fórmulas y la metodología.

---

## 🔗 Temas relacionados

- 📈 **[Rentabilidad y tasas de crecimiento](../../fundamentals/returns.md)** — cálculo de TWR frente a MWR
- 🛒 **[Compra y venta](buy-sell.md)** — Transacciones que utilizan efectivo depositado

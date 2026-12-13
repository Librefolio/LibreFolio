# ![](../../../static/icons/transactions/dividend.png){: width="32" style="vertical-align: middle;" } Dividendos e intereses ![](../../../static/icons/transactions/interest.png){: width="32" style="vertical-align: middle;" }

<div class="screenshot-container">
    <img class="gallery-img" data-category="transactions" data-name="form-modal-dividend" alt="Formulario de transacción — DIVIDEND">
</div>

Los **dividendos** y los **intereses** representan el rendimiento generado por los activos de su cartera. Son pagos en efectivo que se reciben sin vender el activo subyacente.

---

## 🔑 Propiedades clave

| Propiedad | Dividendo | Interés |
|----------|----------|----------|
| **Código** | `DIVIDEND` | `INTEREST` |
| **Efecto sobre el efectivo** | ⬆️ Aumenta el saldo | ⬆️ Aumenta el saldo |
| **Efecto sobre el activo** | — (cantidad sin cambios) | — (principal sin cambios) |
| **Evento fiscal** | Sí (renta gravable) | Sí (renta gravable) |

---

## 💡 Cuándo usarlas

Utilice estas transacciones cuando llegue efectivo a su cuenta de bróker como rendimiento de un activo:

- **Dividendo**: Rentas procedentes de renta variable (acciones, ETF de reparto).
- **Interés**: Rentas procedentes de instrumentos de renta fija (bonos, cuentas de ahorro, préstamos P2P, crowdfunding).

*No las utilice para la devolución del principal (por ejemplo, la liquidación del vencimiento de un bono).* Un rendimiento pagado en **unidades de un activo** en lugar de efectivo (staking, un airdrop) es una [Recompensa](reward.md).

---

## 💰 Dividendos en detalle

### Evento vs Transacción

| Concepto | Evento de dividendo | Transacción de dividendo |
|---------|---------------|---------------------|
| **Alcance** | Global — afecta al precio del activo | Personal — afecta a su cartera |
| **Ejemplo** | "Apple declaró $0.25/acción" | "Recibí $12.50 de mis 50 acciones" |
| **Registrado por** | Proveedor o manualmente (Editor de datos) | Informe del bróker (importación BRIM) |
| **Impacto en el gráfico** | Marcador triangular (▲) en el gráfico de precios | No visible en el gráfico |

### Importe del dividendo

El importe recibido depende del número de acciones poseídas en la **fecha de registro**:

$$
\text{Dividendo recibido} = \text{Acciones poseídas} \times \text{Dividendo por acción}
$$

### Retención fiscal

Muchas jurisdicciones aplican una **retención fiscal** sobre los dividendos —especialmente en acciones extranjeras. El impuesto se deduce en origen:

$$
\text{Dividendo neto} = \text{Dividendo bruto} \times (1 - \tau_{\text{retención}})
$$

El importe retenido suele registrarse como una transacción `TAX` independiente en LibreFolio, manteniendo separados el dividendo bruto y el impuesto retenido a efectos de informes.

---

## 📈 Fuentes de intereses

| Fuente | Descripción | Frecuencia |
|--------|-------------|-----------|
| **Cupones de bonos** | Pagos a tipo fijo o variable | Semestral / Anual |
| **Intereses de ahorro** | Intereses sobre depósitos en efectivo | Mensual / Trimestral |
| **Pagos de préstamos P2P** | Parte de intereses de los reembolsos de préstamos | Mensual |
| **Rendimientos de crowdfunding** | Rendimientos a tipo fijo en proyectos | Variable |

!!! tip "Teoría y fórmulas"

    Para las matemáticas del devengo de intereses (simple vs compuesto, convenciones de recuento de días, métricas de rendimiento), consulte:

    - **[📈 Eventos de interés](../asset-events/interest.md)** — Mecánica del devengo e impacto en el precio
    - **[📅 Convenciones de recuento de días](../../fundamentals/day-count.md)** — Cómo se calculan los períodos de interés

---

## 🔗 Relacionados

- 💰 **[Eventos de dividendo](../asset-events/dividend.md)** — Cómo afectan los dividendos a los precios de los activos
- 📈 **[Eventos de interés](../asset-events/interest.md)** — Mecánica del devengo y de los cupones
- 🔬 **[Análisis de lotes FIFO](../../technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis/income-allocation.md#income-allocation-across-lots)** — Cómo se asigna la renta de forma proporcional entre los lotes abiertos
- 💰 **[Fiscalidad](../../fundamentals/taxation.md)** — Tratamiento fiscal del rendimiento
- 🏛️ **[Bonos](../asset-types/bonds.md)** — El principal activo que devenga intereses
- 📈 **[Acciones](../asset-types/stocks.md)** — La principal clase de activos que paga dividendos

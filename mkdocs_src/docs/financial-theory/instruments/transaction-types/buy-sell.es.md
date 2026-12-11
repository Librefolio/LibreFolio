# ![](../../../static/icons/transactions/buy.png){: width="32" style="vertical-align: middle;" } Compra y venta ![](../../../static/icons/transactions/sell.png){: width="32" style="vertical-align: middle;" }

<div class="lf-screenshot-carousel" data-carousel="buy-sell" data-carousel-interval="4000" data-show-titles="true">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="transactions" data-name="form-modal" data-title='<img src="/LibreFolio/static/icons/transactions/buy.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> COMPRA' alt="Compra">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-sell" data-title='<img src="/LibreFolio/static/icons/transactions/sell.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> VENTA' alt="Venta">
</div>

Los dos tipos de transacción más básicos: la **compra** aumenta tus posiciones y disminuye el efectivo; la **venta** hace lo contrario y materializa una plusvalía o una minusvalía.

---

## 🔑 Propiedades clave

| Propiedad | Compra | Venta |
|----------|-----|------|
| **Código** | `BUY` | `SELL` |
| **Efecto en el efectivo** | ⬇️ Disminuye | ⬆️ Aumenta |
| **Efecto en el activo** | ⬆️ Aumenta las posiciones | ⬇️ Disminuye las posiciones |
| **Evento fiscal** | No | Sí (realiza plusvalía/minusvalía) |

---

## 📊 Cómo funciona

### 🛒 Compra

Cuando compras un activo, se crea un **lote** con:

- **Fecha**: Cuándo ocurrió la compra
- **Cantidad**: Número de acciones/unidades compradas
- **Precio unitario**: El precio del lote, el importe de la operación dividido entre su cantidad (las comisiones no están incluidas)

Una COMPRA almacena solo una **cantidad** y un **importe**; el precio unitario es solo una forma cómoda de introducir el importe. Ambos siguen una sola convención, la de la cotización de mercado:

$$
\text{importe} = \frac{\text{cantidad}}{\text{cantidad base de la cotización}} \times \text{precio unitario}
$$

Por lo tanto, un bono cotizado por 100 no es simplemente `quantity × unit_price`. El valor calculado se redondea al par más cercano según la escala de la columna que lo conserva (6 decimales para el importe, 12 para el precio).

Las **comisiones** no forman parte de la compra ni del lote. Una comisión es una transacción `FEE` separada: puedes vincularla a la operación; de lo contrario, LibreFolio la empareja (operaciones del mismo día, luego operaciones del día anterior, luego posiciones; si no, queda huérfana). El motor FIFO la asigna entonces a los lotes como *comisiones asignadas*, que se presentan por separado del precio del lote.

### 💰 Venta

Cuando vendes, LibreFolio empareja la venta con los lotes existentes usando **FIFO** (First In, First Out) para determinar:

$$
\text{P}\&\text{L realizado} = Q_{matched} \times (P_{sell} - P_{buy})
$$

Las comisiones **no** se restan en esta cifra: se asignan a los lotes y se informan por separado. Para una posición corta, el signo se invierte, y cuando las divisas de compra y venta difieren, el P&L realizado no se calcula (está vacío).

<div id="fifo-matching"></div>

!!! info "Emparejamiento FIFO"

    LibreFolio calcula el emparejamiento de lotes en **tiempo de ejecución** — no se persiste en la base de datos. Esto permite un análisis flexible de escenarios hipotéticos y un posible soporte futuro para otros métodos de emparejamiento (LIFO, identificación específica).

---

## 🔗 Relacionados

- 📊 **[Precio medio de compra (PMC)](../../technical-analysis/performance-metrics/weighted-average-cost.md)** — Precio medio por unidad en varias compras
- 🔬 **[Análisis de lotes FIFO](../../technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis/index.md)** — Desglose por lote del emparejamiento FIFO presentado anteriormente
- 💰 **[Fiscalidad](../../fundamentals/taxation.md)** — Plusvalías, métodos de emparejamiento, arrastre de pérdidas
- 📈 **[Rentabilidad](../../fundamentals/returns.md)** — Medición del rendimiento de la inversión

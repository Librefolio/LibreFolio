# 📅 Eventos de activos

Los eventos de activos representan **acciones corporativas o acontecimientos financieros programados** que afectan a un activo de forma global, independientemente de la cartera de cualquier inversor individual. Son distintos de las [transacciones](../transaction-types/index.md), que registran lo que ocurre a nivel de cartera (por ejemplo, la compra o venta de acciones por parte de un usuario).

Comprender los eventos de activos es esencial para un análisis preciso de precios, el cálculo del rendimiento total y la interpretación de gráficos históricos.

---

## 📊 Resumen de tipos de eventos

| Tipo | Emoji | Impacto en el precio | Activos típicos | Detalles |
|------|-------|----------------|----------------|---------|
| **Dividendo** | 💰 | El precio baja por el importe del dividendo (fecha ex-dividendo) | Acciones, ETFs | [📖](dividend.md) |
| **Interés** | 📈 | El devengo reduce el rendimiento restante | Bonos, préstamos, renta fija | [📖](interest.md) |
| **Desdoblamiento** | ✂️ | El precio se divide, la cantidad se multiplica | Acciones, ETFs | [📖](split.md) |
| **Ajuste de precio** | 📊 | Cambio algebraico (+/−) al valor razonable | Bonos, activos ilíquidos | [📖](price-adjustment.md) |
| **Liquidación al vencimiento** | 🏁 | Devolución final del capital, sin más actualizaciones de precio | Bonos, depósitos a plazo | [📖](maturity-settlement.md) |

---

## 🔄 Eventos vs transacciones

| Concepto | Eventos | Transacciones |
|---------|--------|-------------|
| **Alcance** | Global — afecta al propio activo | Personal — afecta a la cartera de un usuario |
| **Ejemplo** | "Apple declaró un dividendo de $0.25 el 2024-05-10" | "Recibí $12.50 de mis 50 acciones de AAPL" |
| **Efecto en el gráfico** | Marcador en el gráfico de precios | No visible en el gráfico de precios |
| **Quién los crea** | Proveedor (automático) o usuario (manual) | Importación desde informes del bróker (BRIM) |

---

## ⚙️ Fuentes de eventos

### 🤖 Generados por el proveedor (automáticos)

Algunos proveedores generan eventos durante la sincronización de datos:

- **Inversión programada**: genera eventos `INTEREST` y `MATURITY_SETTLEMENT` a partir del calendario de intereses configurado (`PRICE_ADJUSTMENT` sigue siendo un evento manual: el plugin solo lo lee para incorporarlo al valor acumulado)
- **Yahoo Finance**: puede producir eventos `DIVIDEND` a partir de datos históricos y eventos `SPLIT` a partir de coeficientes de desdoblamiento
- **justETF**: produce eventos `DIVIDEND` a partir de los datos del gráfico (historial de distribuciones del ETF)

Los eventos generados por el proveedor tienen un `provider_assignment_id` y se actualizan automáticamente durante la sincronización: las filas almacenadas del mismo activo y de la misma asignación de proveedor se emparejan por `date + type` y se actualizan, se añaden o se eliminan (cuando el proveedor envía menos) para coincidir con la lista entrante. No hay unicidad en `asset_id + date + type`, por lo que un evento manual y uno automático pueden coexistir en la misma fecha y tipo.

### ✏️ Creados por el usuario (manuales)

Los eventos se pueden añadir manualmente mediante el **Editor de datos** o la **Importación CSV**. Los eventos manuales no tienen `provider_assignment_id` y nunca se eliminan automáticamente durante la sincronización.

---

## 📈 Marcadores de eventos en el gráfico

<div class="screenshot-container" style="max-width: 900px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-events" alt="Gráfico de detalle del activo con los marcadores de eventos">
</div>

Los eventos aparecen como **marcadores de color** en el gráfico interactivo de precios. Cada tipo de evento tiene un color y una forma distintivos: rombo para interés, triángulo para dividendo, rectángulo para ajuste de precio, rectángulo redondeado para liquidación al vencimiento, flecha para desdoblamiento. Pasa el cursor sobre un marcador para ver todos los detalles (fecha, tipo, valor, divisa, notas).

Al hacer doble clic en un marcador de evento con el editor de datos abierto, se **desplazará directamente a la fila de ese evento** en la pestaña Eventos.

---

## 🔗 Relacionado

- 📈 **[Gráfico interactivo](../../../user/assets/detail/chart.md)** — Marcadores de eventos en el gráfico
- ✏️ **[Editor de datos](../../../user/assets/detail/data-editor.md)** — Gestión manual de eventos
- 💸 **[Tipos de transacción](../transaction-types/index.md)** — Operaciones a nivel de cartera

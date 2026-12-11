# 🔬 Análisis de lotes (FIFO / LIFO) {: #fifo-lots-analysis }

¿Qué compras componen una posición, dónde se mantienen y cómo ha ido cada una? El **Análisis de lotes** responde lote a lote: cada compra abre un *lote* y cada venta cierra lotes abiertos en el orden del método que elijas en la cabecera del panel:

- **FIFO** (primero en entrar, primero en salir): primero el lote abierto **más antiguo**. El panel se abre en FIFO.
- **LIFO** (último en entrar, primero en salir): primero el lote abierto **más reciente** —el método que la ley italiana denomina para el régimen fiscal autodeclarado (véase [Fiscalidad](../../../financial-theory/fundamentals/taxation.md#italy))—.

El cambio es instantáneo y no se guarda: la próxima vez, el panel se abre en FIFO. Los lotes son los mismos en ambos métodos, así que los lotes que elegiste siguen elegidos; lo que cambia es qué lote cerró cada venta y las cifras que se derivan de ello: cantidad abierta, P&L realizado, valor y rentabilidad. Dentro de un mismo día, las compras cuentan antes que las ventas, en ambos métodos.

Cuando la posición tiene [**Recompensas**](../../../financial-theory/instruments/transaction-types/reward.md) (staking, airdrops), cada una abre un lote propio por su valor en el momento de la recepción, y la cabecera del panel muestra un selector, **Recompensas por separado** / **Recompensas en lotes**: solo aparece cuando el ámbito del panel contiene al menos una Recompensa. **Recompensas en lotes** lee las mismas transacciones de otra manera: las unidades de cada recompensa se unen, en proporción, a los lotes mantenidos el día anterior, sin coste y sin registrar ingresos, de modo que cada lote muestra lo que realmente te costaron sus unidades contando las recompensas que produjeron. Una recompensa sin lote al que unirse conserva el suyo, con un coste cero y una nota informativa. El selector funciona igual con FIFO y LIFO, no se guarda y vuelve a **Recompensas por separado** cuando abres otro activo o cambias los brókeres.

Elige **Analizar lotes** en una posición y el panel se abre, para los brókeres de la página: tu filtro de brókeres en el panel o el propio bróker en su página. Tanto en el panel como en la página de un bróker, se abre **debajo de las posiciones**: la tabla de posiciones y el gráfico de rentabilidad permanecen en pantalla. **Ver activo** (↗) abre el activo; **✕** cierra el panel, y el botón Atrás del navegador también.

<div class="lf-screenshot-carousel" data-carousel="carousel-fifo-lots-analysis" data-carousel-interval="6000" data-show-titles="true" style="margin: 1.5rem 0 2.5rem 0;">
  <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="dashboard" data-name="fifo-lots-panel" data-title="🔍 Resumen" alt="Resumen del análisis de lotes FIFO">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="fifo-lots-wac-chart" data-title="📈 PMC / Precio de mercado" alt="Gráfico de PMC y precio de mercado">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="fifo-lots-gantt-chart" data-title="🕒 Vida y custodia del lote" alt="Gráfico de Gantt de vida y custodia del lote">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="fifo-lots-table" data-title="📋 Tabla unificada de lotes" alt="Tabla unificada de lotes">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="fifo-lots-comparison-chart" data-title="💰 Comparación de valor" alt="Gráfico de comparación de valor">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="fifo-lots-comparison-chart-return" data-title="📊 Comparación de rentabilidad" alt="Gráfico de comparación de rentabilidad">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="fifo-lots-custody-modal" data-title="🧾 Modal de detalle del lote" alt="Modal de detalle del lote">
</div>

**Cómo funcionan juntos los bloques**

- **Una sola selección**: haz clic en burbujas, barras o filas de la tabla para elegir lotes; si no hay ninguno elegido, cuentan todos los lotes visibles. **Abiertos / Cerrados**, en la línea de tiempo, filtra todos los bloques. La selección se mantiene al cambiar entre **FIFO** y **LIFO**, incluso para un lote que el filtro oculta en un método.
- **Doble clic para saltar**: desde un marcador del gráfico a los lotes de esa transacción, desde una barra de la línea de tiempo a su fila de la tabla, y viceversa.
- **Importes completos del bróker**: en un bróker del que eres copropietario, aquí no se aplica tu parte, a diferencia de las tarjetas KPI y Posiciones.

🔗 **Teoría**: [Motor FIFO](../../../financial-theory/technical-analysis/performance-metrics/fifo-engine/index.md) · [Análisis de lotes FIFO](../../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis/index.md) · [Emparejamiento FIFO](../../../financial-theory/instruments/transaction-types/buy-sell.md#fifo-matching) · [Fiscalidad](../../../financial-theory/fundamentals/taxation.md)

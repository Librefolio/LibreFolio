# 🔬 Análisis de Lotes (FIFO / LIFO) {: #fifo-lots-analysis }

¿Qué compras componen una posición, dónde están custodiadas y cómo ha ido cada una? El **Análisis de Lotes** responde
lote a lote: cada compra abre un *lote*, y cada venta cierra los lotes abiertos en el orden del método que elijas.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="fifo-lots-panel" alt="El panel de Análisis de Lotes de un activo: sus advertencias plegadas en la parte superior, el gráfico de PMC / Precio de mercado con una burbuja por lote, y las barras de Vida y custodia del lote debajo" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🚪 Abrir el panel

1. En una posición, elige **Analizar Lotes** (el menú **⋮**, o con clic derecho).
2. El panel se abre debajo de las posiciones, para los brókers de la página: tu filtro de bróker en el panel, el
   propio bróker en su propia página. La tabla de posiciones y su gráfico permanecen en pantalla.
3. **Ver Activo** (↗) abre el activo; **✕** cierra el panel, y también lo hace el botón de retroceso del navegador.

El panel tiene [cinco bloques](lot-blocks.md): el gráfico de precios, la línea temporal de lotes, la tabla de lotes, la
comparación de valor y el detalle de un lote.

## ⚖️ FIFO o LIFO

Elige el método en la cabecera del panel:

- **FIFO** (First-In, First-Out): una venta cierra primero el lote abierto **más antiguo**. El panel se abre en FIFO.
- **LIFO** (Last-In, First-Out): primero el lote abierto **más reciente**, el método que la ley italiana nombra para el
  régimen fiscal autodeclarado ([Fiscalidad](../../../financial-theory/fundamentals/taxation.md#italy)).

Los lotes son los mismos en ambos métodos, así que los lotes que hayas seleccionado siguen seleccionados. Lo que cambia es qué lote
cerró cada venta, y las cifras que se derivan de ello. Dentro de un mismo día, las compras cuentan antes que las ventas.
La elección no se guarda.

!!! example "Una venta, dos métodos"

    Compras 10 acciones en enero a 100 € y 10 en junio a 120 €, y luego vendes 10 en septiembre a 130 €. En FIFO la
    venta cierra el lote de enero: +300 €. En LIFO cierra el lote de junio: +100 €.

## 🎁 Recompensas en los lotes

Cuando la posición tiene [**Recompensas**](../../../financial-theory/instruments/transaction-types/reward.md) (staking,
airdrops), la cabecera muestra **Recompensas aparte** / **Recompensas en los lotes**:

- **Recompensas aparte**: cada recompensa abre un lote propio, a su valor en el momento de recepción.
- **Recompensas en los lotes**: las unidades de cada recompensa se unen, en proporción, a los lotes mantenidos el día
  anterior, sin coste. Cada lote muestra entonces lo que realmente te costaron sus unidades, contando las recompensas
  que produjeron.

Una recompensa sin lote al que unirse conserva su propio lote, con un coste de cero y una nota. La elección no se guarda y
vuelve a **Recompensas aparte** cuando abres otro activo o cambias los brókers.

---

## 🔗 Cómo funcionan juntos los bloques

- **Una sola selección**: haz clic en burbujas, barras o filas de la tabla para elegir lotes; si no hay ninguno seleccionado,
  cuentan todos los lotes visibles. **Abiertos / Cerrados**, en la línea temporal, filtra todos los bloques.
- **Doble clic para saltar**: de un marcador del gráfico a los lotes de esa transacción, de una barra de la línea
  temporal a su fila de la tabla, y viceversa.
- **Importes completos del bróker**: en un bróker que compartes, aquí no se aplica tu parte, a diferencia de las tarjetas
  KPI y la vista Cartera.

🔗 **Teoría**: [Motor FIFO](../../../financial-theory/technical-analysis/performance-metrics/fifo-engine/index.md) ·
[Análisis de Lotes FIFO](../../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis/index.md) ·
[Emparejamiento FIFO](../../../financial-theory/instruments/transaction-types/buy-sell.md#fifo-matching) ·
[Fiscalidad](../../../financial-theory/fundamentals/taxation.md)

---

## ⚠️ Cuando el panel te avisa

- **Un banner plegado** enumera lo que falta (un tipo de cambio, un precio, un coste de compra), con un chip por cada
  lote afectado que encuentra su burbuja. Para un tipo de cambio tiene los botones del panel: **Añadir par** o
  **Sincronizar tipos de cambio**. También enumera ingresos y costes que ningún lote pudo asumir, como un dividendo pagado después
  de vender todos los lotes.
- **Un mensaje en rojo** significa que las cantidades o las transferencias de algunas transacciones no cuadran, por lo
  que los lotes no se pueden reconstruir. Enumera cada transacción a corregir, con **Ir a la transacción**. Mientras
  tanto, el panel oculta los lotes y conserva solo las líneas de **PMC** y el **Precio de mercado**.
- **Valorados a coste**: antes del primer precio del activo, sus lotes se valoran a lo que costaron, sin ganancia ni
  pérdida de mercado, y el banner menciona esos días.

Cada método tiene su propio banner: con lotes en dos divisas, puede faltar un tipo de cambio en un método y no en el
otro. Corrige lo que falta como se indica para el [banner de calidad de datos](../index.md#data-quality-banner).

---

## 🔗 Relacionado

- 🧩 **[Los cinco bloques](lot-blocks.md)** — cada gráfico y tabla del panel
- 📋 **[Posiciones](holdings.md)** — las posiciones desde las que se abre el panel

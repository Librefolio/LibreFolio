# 🧩 Análisis de lotes — los cinco bloques

## 💹 1. PMC / Precio de mercado

¿Cómo se compara el precio con lo que pagaste y en qué punto está cada lote?

**Métricas mostradas**

- **Precio de mercado** — discontinuo donde LibreFolio lo estima a partir de tu última operación → [Cadena de precios de valoración](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/nav.md#valuation-price-chain)
- **PMC** — una línea por bróker y una línea **Combinada** discontinua cuando el activo está en varios → [Precio medio de compra (PMC)](../../../financial-theory/technical-analysis/performance-metrics/weighted-average-cost.md)
- **Burbujas** — una por lote largo, en su rentabilidad total, entre los marcadores de tus transacciones y pagos → [Análisis de lotes FIFO](../../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis/index.md)

**Cómo leerlo**

- **Abs / %** muestra los precios o su variación desde el primer punto; **Auto / Desde 0** establece dónde empieza el eje.
- **El color de la burbuja** es el del bróker de apertura; su **tamaño**, la cantidad del lote (**Abs**) o su valor de apertura (**%**); un **borde discontinuo** significa valorado a coste.
- **Un hueco en una línea de PMC** es un día cuyo precio medio de compra se desconoce: no se dibuja un promedio erróneo.
- **La línea de Precio de mercado** cubre todo el periodo, incluidos los días sin ningún lote abierto: después de que vendas todo, continúa hasta la fecha final.

## 🕒 2. Vida y custodia del lote

¿Cuándo estuvo abierto cada lote y qué bróker lo mantenía?

**Métricas mostradas**

- **Barras** — una por lote, coloreada según el bróker que lo mantiene y con el grosor de la cantidad mantenida; violeta discontinua mientras está en tránsito, con un carril por bróker tras una transferencia → [Motor FIFO](../../../financial-theory/technical-analysis/performance-metrics/fifo-engine/index.md)

**Cómo leerlo**

- **Abiertos / Cerrados** conserva solo los lotes abiertos, solo los cerrados o ambos.
- **Una barra más fina** perdió parte de su cantidad, por ejemplo por una venta parcial.
- **Haz clic** en una barra para seleccionar su lote; **haz doble clic** para encontrar su fila en la tabla.
- **Los marcadores de una barra** son los eventos del lote: ▲ compra, ▼ venta, ◆ transferencia, **+** ajuste de entrada, **×** ajuste de salida y │ desdoblamiento. Pasa el cursor sobre un marcador, tócalo o accede a él con el teclado para ver qué ocurrió, la fecha, la cantidad (oculta como ••• en modo privacidad) y el bróker: una transferencia entre tus brókeres muestra **Desde** y **Hasta**, una con un bróker fuera del panel solo nombra el bróker que estás viendo, y un punto donde varios eventos coinciden el mismo día los lista todos. Haz clic o doble clic en un marcador igual que en su barra.

## 📋 3. Tabla de lotes

Todos los lotes con sus cifras, siguiendo el filtro y la selección del panel.

**Métricas mostradas**

- **Fecha de apertura**, **P&L total**, **Rentabilidad total**, **Anualizada**, **Valor actual**, **Cantidad abierta** y **Custodia**, con una fila de **Totales** → [Análisis de lotes FIFO](../../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis/index.md)
- **Ingresos** cuando un lote recibió alguno, y **Comisiones**, **Impuestos**, **P&L neto** y **Rentabilidad neta** cuando un lote soporta costes → [Costes y métricas netas](../../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis/costs.md#costs-and-net-metrics)

**Cómo leerlo**

- **Haz clic** en una fila para seleccionarla; **haz doble clic** para encontrarla en la línea de tiempo; el color de la fila es el del bróker de apertura.
- **El menú ⋮** ofrece **Ver detalle del lote**, **Ir al lote en Gantt**, **Ir a la transacción de apertura** y **Copiar identificador del lote** —una referencia estable, útil para soporte—.
- **Más columnas**, como **Valor de apertura**, esperan detrás del icono del ojo.
- **Recompensas** agrupadas en una fila: cuando dos o más lotes de un bróker se abrieron por [Recompensas](../../../financial-theory/instruments/transaction-types/reward.md), se muestran como una sola fila, **N recompensas**, con la primera y la última fecha y las sumas de sus cifras; su rentabilidad es la suma de su P&L sobre la suma de su coste. Haz clic para abrirla o cerrarla: abierta, sus lotes siguen uno a uno, justo debajo, sea cual sea la ordenación. Su casilla de selección marca todos sus lotes para los gráficos y muestra un estado mixto cuando solo algunos están seleccionados. Con **Recompensas en lotes** solo se agrupan las recompensas que conservaron un lote propio. Cada lote que abrió una Recompensa, agrupado o solo, muestra una etiqueta **Recompensa** junto a su fecha. Con **Recompensas en lotes**, un lote que recibió recompensas indica cuántas bajo su fecha: haz clic para listarlas, cada una con su día, su etiqueta y las unidades que tomó el lote.

## 💰 4. Comparación de valor / rentabilidad

¿Cuánto valen los lotes seleccionados y cuánto han ganado desde su apertura? Si no hay ninguno seleccionado, el gráfico abarca todos los lotes visibles.

**Métricas mostradas**

- **Valor** — **Valor residual**, **Ingresos por venta** e **Ingresos acumulados** apilados hasta el **Valor integral**, frente al **Valor de apertura** → [Análisis de lotes FIFO](../../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis/index.md)
- **Rentabilidad** — el resultado desde la apertura, en dinero (**Abs**) o en porcentaje (**%**): una **Rentabilidad agregada**, más una línea por lote cuando comparas varios

**Cómo leerlo**

- **Valor integral por encima del Valor de apertura**: los lotes ganaron, incluidas ventas e ingresos.
- **Una línea discontinua** en **Valor** significa que el valor actual de un lote se estima a coste: su activo no tiene precio alguno —ni precio de mercado, ni compra o venta, ni una transferencia cuyo coste cuente como su precio hasta la fecha final—.
- **Un inicio plano**: hasta el primer precio del activo —precio de mercado, compra o venta, o el coste de una transferencia que lo introdujo antes que cualquier otra cosa—, un lote, por ejemplo uno que recibiste mediante un ajuste, se valora a lo que te costó, sin ganancia ni pérdida. En cambio, se omite un día cuyo precio no tenga tipo de cambio.

## 🧾 5. Detalle del lote

Toda la historia de un lote. Ábrelo con **Ver detalle del lote** (⋮) o haciendo clic en su celda **Custodia**.

**Métricas mostradas**

- **Resumen** — valor de apertura y actual, producto de la venta, **P&L FIFO**, **P&L total**, **Rentabilidad total** y **Rendimiento en efectivo** cuando el lote recibió ingresos → [Análisis de lotes FIFO](../../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis/index.md)
- **Desglose neto** — el P&L total menos las comisiones e impuestos asignados al lote → [Costes y métricas netas](../../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis/costs.md#costs-and-net-metrics)
- **Custodia actual** e **Historial** — dónde está el lote ahora y todos los eventos desde su apertura. Una transferencia entre dos de tus brókeres se muestra como dos filas, *A → En tránsito* y *En tránsito → B*, incluso cuando las unidades salen y llegan el mismo día

**Cómo leerlo**

- **Las cantidades son las posiciones completas del bróker**, como indica el ⓘ que hay al lado.
- **Una transferencia con un bróker fuera del panel** cuenta como unidades que entran o salen. Las unidades recibidas abren un nuevo lote el día en que llegan, al coste que arrastra la transferencia. Las unidades enviadas cierran sus lotes el día en que salen, al precio de mercado de ese día, así que la ganancia que generaron en este bróker cuenta como realizada aquí. El Historial del lote etiqueta estos movimientos como **TRANSFERENCIA+** y **TRANSFERENCIA-**, y los gráficos los marcan como transferencias —◆ en Vida y custodia del lote, **Entrada por transferencia** y **Salida por transferencia** en los marcadores de PMC / Precio de mercado— sin nombrar el otro bróker. Para seguir los lotes originales a través del movimiento, abre el panel con ambos brókeres (sin filtro de brókeres en el panel). Una transferencia que aún está en curso el último día del panel muestra sus unidades como en tránsito.
- **Ir a la transacción** abre la transacción de la fila del Historial que elegiste; de forma predeterminada, la de apertura.

??? warning "⚠️ Cuando el panel te avisa"

    - **Un banner plegado** lista lo que falta —un tipo de cambio, un precio, un coste de compra— con un chip por cada lote afectado que localiza su burbuja. Corrígelo como en el [banner de calidad de datos](../index.md#data-quality-banner): para un tipo de cambio, el banner del panel tiene los mismos botones que el del panel principal — **Añadir par FX** cuando el par FX no está configurado, **Sincronizar tipos** cuando faltan sus tipos de cambio o son antiguos—, y tanto el panel como el panel principal se actualizan una vez que los tipos de cambio están disponibles. Cada método tiene su propio banner: con lotes en dos divisas, puede faltar un tipo de cambio en un método y no en el otro. El banner plegado también lista ingresos y costes que ningún lote pudo asumir —un dividendo pagado después de vender todos los lotes, por ejemplo—, cada uno con su importe y su fecha.
    - **Un mensaje rojo** significa que las cantidades o transferencias de algunas transacciones del activo no cuadran, así que sus lotes no se pueden reconstruir. Lista cada transacción que hay que corregir con su día, su bróker, qué está mal y un botón **Ir a la transacción**. Mientras tanto, el panel oculta los lotes, su línea de tiempo y la comparación, y el primer gráfico conserva solo sus líneas de **PMC** y el **Precio de mercado**. Corrige esas transacciones y los lotes vuelven.
    - **Valorado a coste**: en los días anteriores al primer precio del activo —sin precio de mercado, sin compra ni venta, sin una transferencia cuyo coste cuente como su precio—, sus lotes se valoran a lo que costaron, sin ganancia ni pérdida de mercado, y el banner nombra esos días. Si no hay ningún precio hasta la fecha final, la burbuja del lote tiene un borde discontinuo.

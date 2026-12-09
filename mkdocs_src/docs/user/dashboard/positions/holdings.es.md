# 📋 Posiciones — lo que posees {: #holdings }

¿Qué posees en la fecha final y cómo va cada posición? **Cartera** lista una fila por activo y bróker, empezando por el mayor valor. Al final, en cursiva, aparecen las posiciones que **vendiste por completo dentro del periodo**: no tienen valor, peso ni rendimiento, pero puedes marcarlas para dibujar su línea en el [gráfico](return-chart.md), y tienen las acciones de fila habituales.

**Columnas mostradas**

| Columna | Qué muestra |
|:---|:---|
| **Activo** | El activo, con su icono de tipo |
| **Δ1** / **Δ1%** | Variación de hoy del P&L no realizado con la cantidad de hoy, en dinero y en % del valor de ayer |
| **P&L no realizado** / **P&L %** | Valor actual menos lo que costó la posición abierta, en dinero y en % de ese coste → [Valor contable](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/book-value.md) |
| **Anualizada** | Rentabilidad compuesta anual desde la primera transacción, incluidos ingresos y comisiones → [Rentabilidad anualizada neta](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/net-annualized-return.md) |
| **YOC** | Los dividendos e intereses del último año por unidad, frente a su precio medio → [Rendimiento sobre coste](#yield-on-cost-yoc) |
| **Valor** / **Peso** | Cuánto vale la posición y su parte de tu patrimonio neto, incluido el efectivo |
| **Cant.** | Acciones, unidades o monedas en posesión |
| **Precio** *(oculta)* | El precio unitario utilizado: el precio de mercado, o el precio de tu última compra o venta cuando no hay cotización; `—` para un activo valorado a lo que te costó, que no tiene precio alguno → [Resolución de precios](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/price-resolution.md) |
| **PMC** *(oculta)* | Precio medio de compra por unidad, cada compra al tipo de cambio de su propia fecha → [Precio medio de compra (PMC)](../../../financial-theory/technical-analysis/performance-metrics/weighted-average-cost.md) |
| **Lote abierto más antiguo** *(oculta)* | Fecha de apertura del lote más antiguo aún abierto en este bróker; un desdoblamiento conserva las fechas |
| **Brókeres** | El bróker que mantiene la posición |

**Cómo leerlo**

- **El peso incluye el efectivo**, así que las filas suman menos del 100 % cuando tienes efectivo.
- **El peso muestra `—` cuando tu patrimonio neto es cero o negativo**, por ejemplo cuando has pedido prestado más efectivo de lo que valen tus posiciones: una parte de él no significaría nada.
- **El PMC conserva el tipo de cambio de cada compra**, mientras que el valor usa el de la fecha final: el P&L no realizado incluye lo que ha hecho el tipo desde entonces.
- **Δ1 compara dos precios con dos tipos de cambio**: el precio de hoy, el que se usa para valorar la posición, al tipo de hoy, frente al último precio de mercado hasta ayer al tipo de ayer. Para un activo cotizado en otra moneda cuyo precio no se movió, Δ1 es solo lo que hizo el tipo de cambio en un día, y `0` cuando el tipo tampoco se movió.
- **En el Mapa**, los mosaicos se agrupan por bróker y tipo de activo; el tamaño es el valor y el color, el P&L %. Desplázate para hacer zoom, arrastra para moverte y **Restablecer zoom** (↺) vuelve a mostrarlo todo.

??? info "➖ Celdas vacías — cuando falta un valor"

    - **`—` en P&L no realizado, P&L % o PMC**: parte de lo que pagaste es desconocida —falta un tipo de cambio en una fecha de compra, o hay una transferencia o un ajuste sin coste base—, o, solo para P&L no realizado y P&L %, el precio no se puede convertir porque falta el tipo de cambio de la fecha final. El [banner de calidad de datos](../index.md#data-quality-banner) indica qué corregir.
    - **`—` en Precio, con un P&L no realizado de `0`**: el activo no tiene precio alguno —ni precio de mercado ni compra o venta, como cuando lo recibiste mediante un ajuste o una transferencia—, así que su Valor es lo que te costó.
    - **Δ1** y **Δ1%** necesitan un precio de mercado hoy y otro de ayer o anterior; en el primer día de tu cartera no hay día anterior, así que quedan vacíos. **Anualizada** necesita una posición lo bastante antigua como para que una tasa anual signifique algo.

## 💸 Rendimiento sobre coste (YOC) {: #yield-on-cost-yoc }

¿Cuántos ingresos te paga cada unidad en comparación con lo que costó? **YOC** compara los dividendos e intereses que recibió cada unidad durante los **últimos 365 días** con su precio medio de compra.

**Cómo leerlo**

- **Un valor por activo y bróker**, sobre el año que termina en la fecha final: mover la fecha de inicio no lo cambia.
- **Bruto, no después de impuestos**: las transacciones separadas de impuestos y comisiones no se restan.
- **Pasa el cursor sobre un valor** para ver los ingresos por unidad, el periodo y los tipos de cambio utilizados —cada pago al tipo de su propia fecha—.
- **Pasa el cursor sobre el título YOC** (en un teléfono, manténlo pulsado) para ver qué mide; **Guía ↗** al final de la burbuja abre la página de teoría. Un clic en el título ordena la columna.
- **`0.00%`** significa ingresos registrados a cero, o correcciones que los anulan exactamente; un simple **`-`** significa que no hubo ingresos en el último año.

🔗 **Teoría**: [Rendimiento sobre coste](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/yield-on-cost.md) — las reglas exactas y en qué se diferencia el YOC de la rentabilidad por dividendo o del CAGR

??? info "🚦 Un guion con un icono ⓘ — cuando el YOC no está disponible"

    LibreFolio no muestra un YOC parcial. Cuando falla una entrada, pasa el cursor sobre el ⓘ ámbar para ver el motivo: menos de un año de historial en este bróker y aún sin ingresos, un pago sin unidades en posesión el día anterior, un historial de compras, ventas, transferencias o desdoblamientos que no cuadra, un tipo de cambio faltante o un precio medio desconocido. Una vez corregido, el YOC se vuelve a calcular. También aparece un guion cuando las correcciones registradas en el último año —filas antiguas de dividendos o intereses negativos— suman más que los propios ingresos: entonces el ⓘ dice *Las correcciones superan los ingresos del último año.*

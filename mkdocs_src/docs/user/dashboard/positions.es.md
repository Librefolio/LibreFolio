# 🔍 Posiciones y análisis

La pestaña **Posiciones** muestra lo que tienes, lo que ha ganado cada posición en el periodo y, a un clic, los lotes que hay detrás de cualquier posición, en FIFO o LIFO. La página de cada bróker tiene la misma pestaña solo para ese bróker, con la misma configuración de tabla.

- 📋 **[Posiciones](#holdings)** — lo que posees en la fecha final
- 📈 **[Periodo](#performance)** — lo que ha ganado cada posición en el periodo
- 🔬 **[Análisis de lotes](#fifo-lots-analysis)** — los lotes que hay detrás de una posición, en FIFO o LIFO

<div class="lf-screenshot-carousel" data-carousel="carousel-positions-views" data-carousel-interval="6000" data-show-titles="true" style="margin: 1.5rem 0 2.5rem 0;">
  <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="dashboard" data-name="positions-holdings-table" data-title="📋 Cartera (Tabla)" alt="Vista de tabla de cartera">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="positions-holdings-map" data-title="🗺️ Cartera (Mapa / Treemap)" alt="Vista de mapa de cartera">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="positions-performance-table" data-title="📈 Periodo (Tabla)" alt="Vista de tabla del periodo">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="positions-performance-map" data-title="📊 Periodo (Mapa / Gráfico)" alt="Vista de mapa del periodo">
</div>

---

## 🎛️ Elegir una vista

- **[Cartera](#holdings) / [Periodo](#performance)** alterna entre lo que posees y lo que ha ganado cada posición; **[Global / Bróker](#global-or-broker)** (el globo y el maletín) entre una fila por activo y una fila por activo y bróker; **Tabla / Mapa** (los dos iconos) entre una tabla y un gráfico. En un teléfono, los tres ocupan una línea propia, bajo el título.
- **El icono del ojo** (en Tabla) muestra, oculta o reordena las columnas; **Restablecer diseño** las restaura. La insignia **Ver todo** abre la página de Activos.
- **Para profundizar en una posición**, abre su menú **⋮** en una tabla, o haz clic derecho sobre ella en cualquier vista (en un teléfono, mantén pulsada su fila en una tabla): **Analizar lotes** abre el [Análisis de lotes](#fifo-lots-analysis) debajo de las posiciones (tanto en el panel como en la página de un bróker), **Ver activo**, la página del activo.

LibreFolio recuerda tus elecciones.

### 🌐 Global o Bróker {: #global-or-broker }

Cuando el mismo activo está en dos brókeres o más, **Bróker** (la opción predeterminada) muestra una fila por cada bróker, y **Global**, una fila para el activo. El conmutador solo aparece cuando el panel muestra dos brókeres o más; la página de un bróker nunca lo tiene, ya que allí las dos vistas son la misma.

Una fila **Global** es la **suma de sus brókeres**, nunca un recálculo como si todo estuviera en un solo bróker: cada bróker conserva su propio coste de compra, sus lotes y sus ventas.

- **La cantidad, el valor, el P&L, Δ1, los ingresos y los costes** se suman.
- **Los porcentajes se calculan a partir de las sumas**, nunca se promedian. Una posición +10 % sobre 1 000 € en un bróker y −10 % sobre 9 000 € en otro es **−8 %** en Global (−800 € sobre 10 000 €), no 0 %.
- **PMC** es el coste total sobre la cantidad total; **Rendimiento sobre coste**, los ingresos de los brókeres sobre el coste total (`—` cuando un bróker no tiene ninguno que aportar); la rentabilidad **anualizada** también se calcula sobre las sumas.
- **La columna Bróker** muestra los iconos de los brókeres que tienen el activo; pasa el cursor sobre ellos para ver sus nombres.
- **En Periodo**, una venta conserva el coste del bróker que vendió: comprar 10 a 100 € en un bróker y 10 a 200 € en otro, y luego vender 5 a 250 € en el segundo, genera +250 €, no los +750 € que inventaría una única cola. Una transferencia entre dos brókeres que ves no saca nada del activo. Los **Otros efectos del periodo** del mismo tipo también se suman, con los iconos de sus brókeres.
- **El gráfico de Rentabilidad de las posiciones** dibuja una línea por activo, la suma de sus brókeres, en lugar de una línea sólida y otra discontinua superpuestas. Tus selecciones cambian con el conmutador.

LibreFolio recuerda la elección en este dispositivo, igual que las columnas.

---

## 📋 Posiciones — lo que posees {: #holdings }

¿Qué posees en la fecha final y cómo va cada posición? **Cartera** lista una fila por activo y bróker, empezando por el mayor valor. Al final, en cursiva, aparecen las posiciones que **vendiste por completo dentro del periodo**: no tienen valor, peso ni rendimiento, pero puedes marcarlas para dibujar su línea en el [gráfico](#return-of-the-positions), y tienen las acciones de fila habituales.

**Columnas mostradas**

| Columna | Qué muestra |
|:---|:---|
| **Activo** | El activo, con su icono de tipo |
| **Δ1** / **Δ1%** | Variación de hoy del P&L no realizado con la cantidad de hoy, en dinero y en % del valor de ayer |
| **P&L no realizado** / **P&L %** | Valor actual menos lo que costó la posición abierta, en dinero y en % de ese coste → [Valor contable](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/book-value.md) |
| **Anualizada** | Rentabilidad compuesta anual desde la primera transacción, incluidos ingresos y comisiones → [Rentabilidad anualizada neta](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/net-annualized-return.md) |
| **YOC** | Los dividendos e intereses del último año por unidad, frente a su precio medio → [Rendimiento sobre coste](#yield-on-cost-yoc) |
| **Valor** / **Peso** | Cuánto vale la posición y su parte de tu patrimonio neto, incluido el efectivo |
| **Cant.** | Acciones, unidades o monedas en posesión |
| **Precio** *(oculta)* | El precio unitario utilizado: el precio de mercado, o el precio de tu última compra o venta cuando no hay cotización; `—` para un activo valorado a lo que te costó, que no tiene precio alguno → [Resolución de precios](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/price-resolution.md) |
| **PMC** *(oculta)* | Precio medio de compra por unidad, cada compra al tipo de cambio de su propia fecha → [Precio medio de compra (PMC)](../../financial-theory/technical-analysis/performance-metrics/weighted-average-cost.md) |
| **Lote abierto más antiguo** *(oculta)* | Fecha de apertura del lote más antiguo aún abierto en este bróker; un desdoblamiento conserva las fechas |
| **Brókeres** | El bróker que mantiene la posición |

**Cómo leerlo**

- **El peso incluye el efectivo**, así que las filas suman menos del 100 % cuando tienes efectivo.
- **El peso muestra `—` cuando tu patrimonio neto es cero o negativo**, por ejemplo cuando has pedido prestado más efectivo de lo que valen tus posiciones: una parte de él no significaría nada.
- **El PMC conserva el tipo de cambio de cada compra**, mientras que el valor usa el de la fecha final: el P&L no realizado incluye lo que ha hecho el tipo desde entonces.
- **Δ1 compara dos precios con dos tipos de cambio**: el precio de hoy, el que se usa para valorar la posición, al tipo de hoy, frente al último precio de mercado hasta ayer al tipo de ayer. Para un activo cotizado en otra moneda cuyo precio no se movió, Δ1 es solo lo que hizo el tipo de cambio en un día, y `0` cuando el tipo tampoco se movió.
- **En el Mapa**, los mosaicos se agrupan por bróker y tipo de activo; el tamaño es el valor y el color, el P&L %. Desplázate para hacer zoom, arrastra para moverte y **Restablecer zoom** (↺) vuelve a mostrarlo todo.

??? info "➖ Celdas vacías — cuando falta un valor"

    - **`—` en P&L no realizado, P&L % o PMC**: parte de lo que pagaste es desconocida —falta un tipo de cambio en una fecha de compra, o hay una transferencia o un ajuste sin coste base—, o, solo para P&L no realizado y P&L %, el precio no se puede convertir porque falta el tipo de cambio de la fecha final. El [banner de calidad de datos](index.md#data-quality-banner) indica qué corregir.
    - **`—` en Precio, con un P&L no realizado de `0`**: el activo no tiene precio alguno —ni precio de mercado ni compra o venta, como cuando lo recibiste mediante un ajuste o una transferencia—, así que su Valor es lo que te costó.
    - **Δ1** y **Δ1%** necesitan un precio de mercado hoy y otro de ayer o anterior; en el primer día de tu cartera no hay día anterior, así que quedan vacíos. **Anualizada** necesita una posición lo bastante antigua como para que una tasa anual signifique algo.

### 📉 Rentabilidad de las posiciones {: #return-of-the-positions }

¿Cuáles de tus posiciones lo hicieron mejor que la cartera, y cuáles peor? En el panel, la vista **Tabla** de **Cartera** y de **Periodo** pone una casilla de selección en cada fila y, bajo la tabla, un gráfico de **Rentabilidad de las posiciones**. Se sitúa junto a la asignación por activo —el gráfico circular de hoy y el área histórica, con dos botones, cuya insignia **Analizar** abre la pestaña [Asignación](allocation.md) en la dimensión **Activo**—, aproximadamente a 3/5 y 2/5 de la fila, como el gráfico de Crecimiento y la Asignación del Resumen. La vista **Mapa** no tiene gráfico.

- **Nada marcado**: el gráfico solo muestra la línea de la cartera. **Marca una fila**, en cualquiera de las dos tablas, para añadir una línea de esa posición, y marca más para compararlas.
- **La leyenda** bajo el título tiene un botón por línea, con el nombre del activo (un nombre demasiado largo para su botón se desplaza solo): haz clic en él para activar o desactivar la línea. Una **bandera** marca una posición cerrada, y una **marca de advertencia**, una con un precio o un tipo de cambio faltante, cuya línea omite esos días.
- **Abs / % / Móvil** cambian la vista; los botones están en el gráfico, arriba a la derecha, dibujados como los dibuja la lista de Activos: el icono de **gráfico de líneas** para **Abs**, **%** para el porcentaje y el icono de **calendario con flechas** para **Móvil** (pasa el cursor sobre un botón para leer su nombre). **Abs** es la ganancia o pérdida de la posición en dinero, desde el inicio del periodo. **%** es su rentabilidad en *base 100*: cada línea empieza en 100 el primer día del periodo, así que 112 significa +12 %. **Móvil** se describe más abajo. LibreFolio recuerda la vista.
- **Los colores** son los del activo: una línea lleva el color que su activo tiene en el gráfico circular de asignación y el histórico que hay al lado, marques lo que marques y en el orden que sea. Cuando dos brókeres tienen el mismo activo, sus líneas comparten el color y difieren en el patrón: la primera es sólida y la otra discontinua (luego punteada y luego de raya y punto); en [Global](#global-or-broker), el activo tiene una sola línea.
- **El cuadro que sigue al cursor** lista todas las líneas dibujadas ese día; un nombre demasiado largo para el cuadro se desplaza solo.
- **La línea de una posición cerrada termina el día en que se cerró**; pasa el cursor sobre el botón de la leyenda para ver la fecha.
- **Se pueden dibujar hasta 50 posiciones** a la vez.

**Móvil — comparar activos entre sí.** Para cada posición marcada, la línea muestra el porcentaje que se movió el **precio** del activo en una ventana móvil que avanza a lo largo del periodo, de modo que los activos comprados en días distintos puedan compararse en igualdad de condiciones. La ventana móvil es la mayor entre 1 semana, 1 mes, 3 meses y 1 año que encaje en el periodo, hasta que elijas otra: la fila **Ventana** encima del gráfico ofrece esas cuatro y **Personalizado**, una duración propia en semanas, meses o años. Tu elección se mantiene mientras cambias el periodo y vuelve a la ventana automática cuando sales de la página. Es **por activo**: dos brókeres que tienen el mismo activo comparten una línea. En esta vista **no hay línea de cartera**, ya que la cartera no tiene precio.

??? info "📐 Por qué la línea de la cartera puede diferir de las posiciones"

    La línea de la cartera es la rentabilidad que mide el panel, la [rentabilidad ponderada por tiempo](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md), no el beneficio de tus posiciones sobre el capital que emplearon. Por tanto, las dos pueden diferir, incluso cuando todas las posiciones están marcadas; una frase bajo el gráfico lo indica. En los días en que tu cartera vale cero o menos no hay rentabilidad ponderada por tiempo, así que la línea de la cartera tiene un hueco en **%** ([Cuándo no se muestra la TWRR](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md#when-no-twrr)).

### 💸 Rendimiento sobre coste (YOC) {: #yield-on-cost-yoc }

¿Cuántos ingresos te paga cada unidad en comparación con lo que costó? **YOC** compara los dividendos e intereses que recibió cada unidad durante los **últimos 365 días** con su precio medio de compra.

**Cómo leerlo**

- **Un valor por activo y bróker**, sobre el año que termina en la fecha final: mover la fecha de inicio no lo cambia.
- **Bruto, no después de impuestos**: las transacciones separadas de impuestos y comisiones no se restan.
- **Pasa el cursor sobre un valor** para ver los ingresos por unidad, el periodo y los tipos de cambio utilizados —cada pago al tipo de su propia fecha—.
- **Pasa el cursor sobre el título YOC** (en un teléfono, manténlo pulsado) para ver qué mide; **Guía ↗** al final de la burbuja abre la página de teoría. Un clic en el título ordena la columna.
- **`0.00%`** significa ingresos registrados a cero, o correcciones que los anulan exactamente; un simple **`-`** significa que no hubo ingresos en el último año.

🔗 **Teoría**: [Rendimiento sobre coste](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/yield-on-cost.md) — las reglas exactas y en qué se diferencia el YOC de la rentabilidad por dividendo o del CAGR

??? info "🚦 Un guion con un icono ⓘ — cuando el YOC no está disponible"

    LibreFolio no muestra un YOC parcial. Cuando falla una entrada, pasa el cursor sobre el ⓘ ámbar para ver el motivo: menos de un año de historial en este bróker y aún sin ingresos, un pago sin unidades en posesión el día anterior, un historial de compras, ventas, transferencias o desdoblamientos que no cuadra, un tipo de cambio faltante o un precio medio desconocido. Una vez corregido, el YOC se vuelve a calcular. También aparece un guion cuando las correcciones registradas en el último año —filas antiguas de dividendos o intereses negativos— suman más que los propios ingresos: entonces el ⓘ dice *Las correcciones superan los ingresos del último año.*

---

## 📈 Periodo — lo que ha ganado cada posición {: #performance }

¿Qué posiciones ganaron o perdieron dinero en el periodo, y cómo? **Periodo** lista todas las posiciones del periodo, abiertas o cerradas desde entonces, empezando por las que más se movieron. LibreFolio lo calcula la primera vez que lo abres, así que puede tardar un momento.

**Métricas mostradas**

- **P&L período**, desglosado como en la [tarjeta de P&L período](kpi-cards.md#card-1-period-pl) en **Variación no realizada**, **Ventas**, **Ingresos** y **Costes** → [P&L período](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl.md)
- **Anualizada** — el resultado del periodo como tasa anual, durante el tiempo que la posición se mantuvo en el periodo; `—` para una posición cerrada en el periodo tras menos de 30 días de tenencia en él, un plazo demasiado corto para que una tasa anual signifique algo → [Rentabilidad anualizada neta](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/net-annualized-return.md)
- **Δ1** / **Δ1%** para posiciones abiertas y, ocultas por defecto, **Valor inicial**, **Valor final**, **Lote abierto más antiguo** y **Estado**
- **Otros efectos del periodo** — lo que no pertenece a ninguna posición: **Ingresos no asignados** y **Costes no asignados**, registrados sin un activo; **Efecto del tipo de cambio sobre el efectivo**, lo que hicieron los tipos de cambio en el periodo con el efectivo que tienes en otra moneda, con una fila solo para un bróker cuyo efectivo se movió; **Transferencias a valor de mercado**, cuando solo miras algunos de tus brókeres, la ganancia que generaron los valores transferidos hacia o desde un bróker fuera de tu selección antes de cruzar el límite, una fila por bróker ([Transferencias a valor de mercado](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl.md#transfers-at-market-value)); y el **Residuo de otros / conciliación**, lo que queda —una divisa cambiada con un coste, el movimiento del tipo de cambio del efectivo en su camino entre dos de tus brókeres, valores en su camino entre ellos el primer o último día del periodo, una venta excluida de **Ventas** porque falta un tipo de cambio o un coste de compra, o el coste de compra de un pequeño resto —0.00001 unidades o menos, que puede dejar una venta de casi todas las unidades y que no cuenta como posición— → [Efecto del tipo de cambio sobre el efectivo](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl.md#fx-on-cash)

**Cómo leerlo**

- **Las posiciones cerradas** están en cursiva o llevan una insignia **Cerrada** en el gráfico; para listar solo un tipo, muestra **Estado** y fíltralo.
- **En el Mapa**, las ganancias se apilan a la derecha del cero y las pérdidas a la izquierda, y el resultado neto cierra la fila; cada porcentaje se compara con el valor inicial de la posición.
- **El P&L período de una posición** puede diferir de su ganancia acumulada: solo cuenta el periodo.
- **El valor inicial** y **el valor final** se calculan como el **Valor** en **Cartera** —mismos precios, un activo sin precio a lo que te costó, el tipo de cambio de cada día—, de modo que las filas más los **Otros efectos del periodo** cuadran con la [tarjeta de P&L período](kpi-cards.md#card-1-period-pl). Un **`—`** en **Variación no realizada** significa que no se pudo calcular un valor, como un tipo de cambio o un coste de compra faltante: no es un cero.
- **Los valores movidos entre dos de tus brókeres** durante el periodo reparten su resultado: la fila del bróker emisor conserva lo que hicieron hasta que llegaron y la del bróker receptor, lo que hicieron después; el total no cambia.

??? tip "🙈 Ocultar importes — lo que el gráfico sigue mostrando"

    Con **Ocultar importes** activado (el botón del ojo en la barra superior), los importes y el eje del gráfico se convierten en `•••`, como en `+€•••`. Los signos, las monedas, los porcentajes, las longitudes de las barras y los colores se mantienen, así que sigues viendo quién ganó o perdió y cuánto en comparación con los demás. Consulta [Modo privacidad](../settings/preferences.md#privacy-mode).

---

## 🔬 Análisis de lotes (FIFO / LIFO) {: #fifo-lots-analysis }

¿Qué compras componen una posición, dónde se mantienen y cómo ha ido cada una? El **Análisis de lotes** responde lote a lote: cada compra abre un *lote* y cada venta cierra lotes abiertos en el orden del método que elijas en la cabecera del panel:

- **FIFO** (primero en entrar, primero en salir): primero el lote abierto **más antiguo**. El panel se abre en FIFO.
- **LIFO** (último en entrar, primero en salir): primero el lote abierto **más reciente** —el método que la ley italiana denomina para el régimen fiscal autodeclarado (véase [Fiscalidad](../../financial-theory/fundamentals/taxation.md#italy))—.

El cambio es instantáneo y no se guarda: la próxima vez, el panel se abre en FIFO. Los lotes son los mismos en ambos métodos, así que los lotes que elegiste siguen elegidos; lo que cambia es qué lote cerró cada venta y las cifras que se derivan de ello: cantidad abierta, P&L realizado, valor y rentabilidad. Dentro de un mismo día, las compras cuentan antes que las ventas, en ambos métodos.

Cuando la posición tiene [**Recompensas**](../../financial-theory/instruments/transaction-types/reward.md) (staking, airdrops), cada una abre un lote propio por su valor en el momento de la recepción, y la cabecera del panel muestra un selector, **Recompensas por separado** / **Recompensas en lotes**: solo aparece cuando el ámbito del panel contiene al menos una Recompensa. **Recompensas en lotes** lee las mismas transacciones de otra manera: las unidades de cada recompensa se unen, en proporción, a los lotes mantenidos el día anterior, sin coste y sin registrar ingresos, de modo que cada lote muestra lo que realmente te costaron sus unidades contando las recompensas que produjeron. Una recompensa sin lote al que unirse conserva el suyo, con un coste cero y una nota informativa. El selector funciona igual con FIFO y LIFO, no se guarda y vuelve a **Recompensas por separado** cuando abres otro activo o cambias los brókeres.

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

🔗 **Teoría**: [Motor FIFO](../../financial-theory/technical-analysis/performance-metrics/fifo-engine/index.md) · [Análisis de lotes FIFO](../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis.md) · [Emparejamiento FIFO](../../financial-theory/instruments/transaction-types/buy-sell.md#fifo-matching) · [Fiscalidad](../../financial-theory/fundamentals/taxation.md)

### 💹 1. PMC / Precio de mercado

¿Cómo se compara el precio con lo que pagaste y en qué punto está cada lote?

**Métricas mostradas**

- **Precio de mercado** — discontinuo donde LibreFolio lo estima a partir de tu última operación → [Cadena de precios de valoración](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/nav.md#valuation-price-chain)
- **PMC** — una línea por bróker y una línea **Combinada** discontinua cuando el activo está en varios → [Precio medio de compra (PMC)](../../financial-theory/technical-analysis/performance-metrics/weighted-average-cost.md)
- **Burbujas** — una por lote largo, en su rentabilidad total, entre los marcadores de tus transacciones y pagos → [Análisis de lotes FIFO](../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis.md)

**Cómo leerlo**

- **Abs / %** muestra los precios o su variación desde el primer punto; **Auto / Desde 0** establece dónde empieza el eje.
- **El color de la burbuja** es el del bróker de apertura; su **tamaño**, la cantidad del lote (**Abs**) o su valor de apertura (**%**); un **borde discontinuo** significa valorado a coste.
- **Un hueco en una línea de PMC** es un día cuyo precio medio de compra se desconoce: no se dibuja un promedio erróneo.
- **La línea de Precio de mercado** cubre todo el periodo, incluidos los días sin ningún lote abierto: después de que vendas todo, continúa hasta la fecha final.

### 🕒 2. Vida y custodia del lote

¿Cuándo estuvo abierto cada lote y qué bróker lo mantenía?

**Métricas mostradas**

- **Barras** — una por lote, coloreada según el bróker que lo mantiene y con el grosor de la cantidad mantenida; violeta discontinua mientras está en tránsito, con un carril por bróker tras una transferencia → [Motor FIFO](../../financial-theory/technical-analysis/performance-metrics/fifo-engine/index.md)

**Cómo leerlo**

- **Abiertos / Cerrados** conserva solo los lotes abiertos, solo los cerrados o ambos.
- **Una barra más fina** perdió parte de su cantidad, por ejemplo por una venta parcial.
- **Haz clic** en una barra para seleccionar su lote; **haz doble clic** para encontrar su fila en la tabla.
- **Los marcadores de una barra** son los eventos del lote: ▲ compra, ▼ venta, ◆ transferencia, **+** ajuste de entrada, **×** ajuste de salida y │ desdoblamiento. Pasa el cursor sobre un marcador, tócalo o accede a él con el teclado para ver qué ocurrió, la fecha, la cantidad (oculta como ••• en modo privacidad) y el bróker: una transferencia entre tus brókeres muestra **Desde** y **Hasta**, una con un bróker fuera del panel solo nombra el bróker que estás viendo, y un punto donde varios eventos coinciden el mismo día los lista todos. Haz clic o doble clic en un marcador igual que en su barra.

### 📋 3. Tabla de lotes

Todos los lotes con sus cifras, siguiendo el filtro y la selección del panel.

**Métricas mostradas**

- **Fecha de apertura**, **P&L total**, **Rentabilidad total**, **Anualizada**, **Valor actual**, **Cantidad abierta** y **Custodia**, con una fila de **Totales** → [Análisis de lotes FIFO](../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis.md)
- **Ingresos** cuando un lote recibió alguno, y **Comisiones**, **Impuestos**, **P&L neto** y **Rentabilidad neta** cuando un lote soporta costes → [Costes y métricas netas](../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis.md#costs-and-net-metrics)

**Cómo leerlo**

- **Haz clic** en una fila para seleccionarla; **haz doble clic** para encontrarla en la línea de tiempo; el color de la fila es el del bróker de apertura.
- **El menú ⋮** ofrece **Ver detalle del lote**, **Ir al lote en Gantt**, **Ir a la transacción de apertura** y **Copiar identificador del lote** —una referencia estable, útil para soporte—.
- **Más columnas**, como **Valor de apertura**, esperan detrás del icono del ojo.
- **Recompensas** agrupadas en una fila: cuando dos o más lotes de un bróker se abrieron por [Recompensas](../../financial-theory/instruments/transaction-types/reward.md), se muestran como una sola fila, **N recompensas**, con la primera y la última fecha y las sumas de sus cifras; su rentabilidad es la suma de su P&L sobre la suma de su coste. Haz clic para abrirla o cerrarla: abierta, sus lotes siguen uno a uno, justo debajo, sea cual sea la ordenación. Su casilla de selección marca todos sus lotes para los gráficos y muestra un estado mixto cuando solo algunos están seleccionados. Con **Recompensas en lotes** solo se agrupan las recompensas que conservaron un lote propio. Cada lote que abrió una Recompensa, agrupado o solo, muestra una etiqueta **Recompensa** junto a su fecha. Con **Recompensas en lotes**, un lote que recibió recompensas indica cuántas bajo su fecha: haz clic para listarlas, cada una con su día, su etiqueta y las unidades que tomó el lote.

### 💰 4. Comparación de valor / rentabilidad

¿Cuánto valen los lotes seleccionados y cuánto han ganado desde su apertura? Si no hay ninguno seleccionado, el gráfico abarca todos los lotes visibles.

**Métricas mostradas**

- **Valor** — **Valor residual**, **Ingresos por venta** e **Ingresos acumulados** apilados hasta el **Valor integral**, frente al **Valor de apertura** → [Análisis de lotes FIFO](../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis.md)
- **Rentabilidad** — el resultado desde la apertura, en dinero (**Abs**) o en porcentaje (**%**): una **Rentabilidad agregada**, más una línea por lote cuando comparas varios

**Cómo leerlo**

- **Valor integral por encima del Valor de apertura**: los lotes ganaron, incluidas ventas e ingresos.
- **Una línea discontinua** en **Valor** significa que el valor actual de un lote se estima a coste: su activo no tiene precio alguno —ni precio de mercado, ni compra o venta, ni una transferencia cuyo coste cuente como su precio hasta la fecha final—.
- **Un inicio plano**: hasta el primer precio del activo —precio de mercado, compra o venta, o el coste de una transferencia que lo introdujo antes que cualquier otra cosa—, un lote, por ejemplo uno que recibiste mediante un ajuste, se valora a lo que te costó, sin ganancia ni pérdida. En cambio, se omite un día cuyo precio no tenga tipo de cambio.

### 🧾 5. Detalle del lote

Toda la historia de un lote. Ábrelo con **Ver detalle del lote** (⋮) o haciendo clic en su celda **Custodia**.

**Métricas mostradas**

- **Resumen** — valor de apertura y actual, producto de la venta, **P&L FIFO**, **P&L total**, **Rentabilidad total** y **Rendimiento en efectivo** cuando el lote recibió ingresos → [Análisis de lotes FIFO](../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis.md)
- **Desglose neto** — el P&L total menos las comisiones e impuestos asignados al lote → [Costes y métricas netas](../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis.md#costs-and-net-metrics)
- **Custodia actual** e **Historial** — dónde está el lote ahora y todos los eventos desde su apertura. Una transferencia entre dos de tus brókeres se muestra como dos filas, *A → En tránsito* y *En tránsito → B*, incluso cuando las unidades salen y llegan el mismo día

**Cómo leerlo**

- **Las cantidades son las posiciones completas del bróker**, como indica el ⓘ que hay al lado.
- **Una transferencia con un bróker fuera del panel** cuenta como unidades que entran o salen. Las unidades recibidas abren un nuevo lote el día en que llegan, al coste que arrastra la transferencia. Las unidades enviadas cierran sus lotes el día en que salen, al precio de mercado de ese día, así que la ganancia que generaron en este bróker cuenta como realizada aquí. El Historial del lote etiqueta estos movimientos como **TRANSFERENCIA+** y **TRANSFERENCIA-**, y los gráficos los marcan como transferencias —◆ en Vida y custodia del lote, **Entrada por transferencia** y **Salida por transferencia** en los marcadores de PMC / Precio de mercado— sin nombrar el otro bróker. Para seguir los lotes originales a través del movimiento, abre el panel con ambos brókeres (sin filtro de brókeres en el panel). Una transferencia que aún está en curso el último día del panel muestra sus unidades como en tránsito.
- **Ir a la transacción** abre la transacción de la fila del Historial que elegiste; de forma predeterminada, la de apertura.

??? warning "⚠️ Cuando el panel te avisa"

    - **Un banner plegado** lista lo que falta —un tipo de cambio, un precio, un coste de compra— con un chip por cada lote afectado que localiza su burbuja. Corrígelo como en el [banner de calidad de datos](index.md#data-quality-banner): para un tipo de cambio, el banner del panel tiene los mismos botones que el del panel principal — **Añadir par FX** cuando el par FX no está configurado, **Sincronizar tipos** cuando faltan sus tipos de cambio o son antiguos—, y tanto el panel como el panel principal se actualizan una vez que los tipos de cambio están disponibles. Cada método tiene su propio banner: con lotes en dos divisas, puede faltar un tipo de cambio en un método y no en el otro. El banner plegado también lista ingresos y costes que ningún lote pudo asumir —un dividendo pagado después de vender todos los lotes, por ejemplo—, cada uno con su importe y su fecha.
    - **Un mensaje rojo** significa que las cantidades o transferencias de algunas transacciones del activo no cuadran, así que sus lotes no se pueden reconstruir. Lista cada transacción que hay que corregir con su día, su bróker, qué está mal y un botón **Ir a la transacción**. Mientras tanto, el panel oculta los lotes, su línea de tiempo y la comparación, y el primer gráfico conserva solo sus líneas de **PMC** y el **Precio de mercado**. Corrige esas transacciones y los lotes vuelven.
    - **Valorado a coste**: en los días anteriores al primer precio del activo —sin precio de mercado, sin compra ni venta, sin una transferencia cuyo coste cuente como su precio—, sus lotes se valoran a lo que costaron, sin ganancia ni pérdida de mercado, y el banner nombra esos días. Si no hay ningún precio hasta la fecha final, la burbuja del lote tiene un borde discontinuo.

---

## 🔗 Relacionado

- 💰 **[Tarjetas KPI](kpi-cards.md)** — los mismos resultados para toda la cartera
- 💸 **[Transacciones](../transactions/index.md)** — la pestaña **Transacciones** del panel lista las operaciones del rango y los brókeres seleccionados
- 🛠️ **[Detalles técnicos](../../developer/frontend/pages/index.md#dashboard)** — para desarrolladores: cómo funcionan por dentro la pestaña Posiciones y el panel de lotes

---

*[⬅️ Volver al Resumen del panel](index.md)*

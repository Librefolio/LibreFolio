# 📋 Posiciones — lo que posees {: #holdings }

¿Qué posees en la fecha final y cómo va cada posición? **Cartera** muestra una fila por activo y bróker,
con las filas ordenadas de mayor a menor valor.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="positions-holdings-table" alt="La pestaña Posiciones en Cartera, vista de tabla: una fila por activo y bróker con sus columnas de valor, peso, P&L y rendimiento" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Al final, en cursiva, aparecen las posiciones que **vendiste por completo dentro del periodo**. No tienen valor, peso ni
rendimiento, pero puedes marcarlas para dibujar su línea en el [gráfico](return-chart.md), y tienen las acciones de fila habituales.

---

## 📊 Columnas

| Columna | Qué muestra |
|:---|:---|
| **Activo** | El activo, con su icono de tipo |
| **Δ1** / **Δ1%** | La variación de hoy del P&L no realizado con la cantidad de hoy, en importe y en % del valor de ayer |
| **P&L no realizado** / **P&L %** | Valor actual menos lo que costó la posición abierta, en importe y en % de ese coste → [Valor contable](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/book-value.md) |
| **Anualizado** | Rentabilidad compuesta anual desde la primera transacción, incluidos ingresos y comisiones → [Rentabilidad anualizada neta](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/net-annualized-return.md) |
| **YOC** | Los dividendos e intereses por unidad del último año, frente a su precio medio → [Rendimiento sobre coste](#yield-on-cost-yoc) |
| **Valor** / **Peso** | Lo que vale la posición y su parte de tu patrimonio neto, incluido el efectivo |
| **Cant.** | Acciones, participaciones o monedas en posesión |
| **Precio** *(oculto)* | El precio unitario utilizado: el precio de mercado, o el precio de tu última compra o venta cuando no hay cotización → [Resolución de precios](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/price-resolution.md) |
| **PMC** *(oculto)* | Precio medio de compra por unidad, cada compra al tipo de cambio de su propia fecha → [Precio medio de compra (PMC)](../../../financial-theory/technical-analysis/performance-metrics/weighted-average-cost.md) |
| **Lote abierto más antiguo** *(oculto)* | Fecha de apertura del lote más antiguo que sigue abierto en este bróker; un desdoblamiento de acciones conserva las fechas |
| **Brókeres** | El bróker que mantiene la posición |

## 👁️ Cómo leerlo

- **El peso incluye el efectivo**, así que las filas suman menos del 100 % cuando tienes efectivo. El peso muestra `—` cuando tu patrimonio neto
  es cero o inferior.
- **El PMC conserva el tipo de cambio de cada compra**, mientras que Valor usa el de la fecha final: el P&L no realizado incluye
  la variación del tipo desde entonces.
- **Δ1 compara dos precios con dos tipos de cambio**: el precio de hoy al tipo de hoy frente al último precio de mercado hasta
  ayer al tipo de ayer.
- **En el Mapa**, los mosaicos se agrupan por bróker y tipo de activo (solo por tipo de activo en [Global](index.md#global-or-broker)); el tamaño es el valor y el color, el P&L %. Desplázate para hacer zoom,
  arrastra para moverte y **Restablecer zoom** (↺) vuelve a mostrarlo todo.

!!! note "Cuentas sujetas a impuestos en Canadá"

    Posiciones muestra el coste de cada posición por bróker. Si tienes la misma inversión en dos brókeres, consulta este [ejemplo canadiense de coste de adquisición agrupado](https://mycostbase.ca/blog/pooled-adjusted-cost-base-multiple-brokerages/) (en inglés).

!!! example "Δ1 de un fondo cotizado en dólares"

    Un fondo cotizado en USD no se movió hoy, pero el dólar ganó un 1 % frente al euro. En una cartera en euros, su Δ1% es
    +1 %: solo se movió el tipo de cambio.

??? info "➖ Celdas vacías — cuando falta un valor"

    - **`—` en P&L no realizado, P&L % o PMC**: parte de lo que pagaste es desconocida (un tipo de cambio que falta en una
      fecha de compra, o una transferencia o un ajuste sin coste base), o falta el tipo de cambio de la fecha final.
      El [banner de calidad de datos](../index.md#data-quality-banner) indica qué corregir.
    - **`—` en Precio, con un P&L no realizado de `0`**: el activo no tiene ningún precio, como cuando lo recibiste mediante
      un ajuste o una transferencia, así que su Valor es lo que te costó.
    - **Δ1** y **Δ1%** necesitan un precio de mercado de hoy y otro de ayer o de una fecha anterior: en el primer día de tu cartera se
      quedan vacíos. **Anualizado** necesita una posición lo bastante antigua como para que una tasa anual signifique algo.

---

## 💸 Rendimiento sobre coste (YOC) {: #yield-on-cost-yoc }

¿Qué ingresos te paga cada unidad en comparación con lo que costó? **YOC** compara los dividendos e intereses que recibió cada
unidad durante los **últimos 365 días** con su precio medio de compra.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="positions-yoc" alt="La tabla de Cartera con la columna YOC junto a Valor: un rendimiento para las posiciones que pagaron ingresos en los últimos 365 días, un guion para las demás" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

!!! example "Un rendimiento sobre coste del 5 %"

    Compraste acciones a un precio medio de 20,00 €. Durante el último año, cada acción pagó 1,00 € en dividendos: el YOC es del 5 %,
    sea cual sea el precio de hoy.

- **Un valor por activo y bróker**, durante el año que termina en la fecha final: mover la fecha de inicio no lo cambia.
- **Bruto, no después de impuestos**: las transacciones separadas de impuestos y comisiones no se restan.
- **Pasa el cursor por un valor** para ver los ingresos por unidad, el periodo y los tipos de cambio utilizados, cada pago al tipo de su propia fecha.
- **Pasa el cursor por el título YOC** (en un teléfono, mantén pulsado) para ver qué mide; **Guía ↗** abre la página de teoría.
- **`0.00%`** significa ingresos registrados a cero, o correcciones que los anulan; un **`-`** simple significa que no hubo ingresos en el
  último año.

🔗 **Teoría**: [Rendimiento sobre coste](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/yield-on-cost.md)
— las reglas exactas y en qué se diferencia el YOC de la rentabilidad por dividendo o del CAGR

??? info "🚦 Un guion con un icono ⓘ — cuando el YOC no está disponible"

    LibreFolio no muestra un YOC parcial. Pasa el cursor por el icono ⓘ ámbar para ver el motivo:

    - menos de un año de historial en este bróker y aún sin ingresos;
    - un pago sin unidades en posesión el día anterior;
    - un historial de compras, ventas, transferencias o desdoblamientos que no cuadra;
    - un tipo de cambio que falta, o un precio medio desconocido;
    - correcciones del último año (filas antiguas de dividendos o intereses negativos) mayores que los propios ingresos.

    Una vez corregido, el YOC se vuelve a calcular.

---

## 🔗 Relacionado

- 📉 **[Rentabilidad de las posiciones](return-chart.md)** — el gráfico bajo la tabla
- 📈 **[Periodo](period.md)** — lo que ganó cada posición en el periodo

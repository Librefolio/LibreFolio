# 📊 Señales

Las señales son líneas dibujadas sobre el gráfico de precios: **indicadores técnicos** que LibreFolio calcula a partir de los precios almacenados, **otro activo o un par de divisas** con el que comparar, y **curvas de referencia** como un crecimiento constante. Úsalas para leer de un vistazo la tendencia, el impulso, la volatilidad y el riesgo.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-signals" alt="Panel de señales del activo" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🛠️ Añadir una señal

1. Abre el panel **Señales** sobre el gráfico.
2. Elige una señal de uno de sus tres menús: **Indicadores técnicos**, **Comparación de datos** o **Benchmarks sintéticos**. En el menú de indicadores, escribe para buscar por nombre, descripción o los datos que usa un indicador.
3. Configura sus parámetros en la tarjeta que aparece; el gráfico se actualiza.
4. Arrastra una tarjeta desde su control de arrastre (flechas en un teléfono) para cambiar el orden, o elimínala con 🗑️.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-signals-tree" alt="Búsqueda agrupada de indicadores en el panel de señales del activo">
</div>

Cada línea de una tarjeta, y cada zona de indicadores como el RSI, tiene su propio color y estilo de línea. Tus señales se recuerdan para este activo, en este navegador.

---

## 📉 Indicadores técnicos {: #technical-indicators }

**24 indicadores**, agrupados por lo que miden. Cada nombre enlaza a su página de teoría; el **?** de una tarjeta abre la misma página.

### 📈 Tendencia

- [SMA](../../../financial-theory/technical-analysis/indicators/sma.md) — media simple de los precios de cierre
- [EMA](../../../financial-theory/technical-analysis/indicators/ema.md) — media que da más peso a los precios recientes
- [KAMA](../../../financial-theory/technical-analysis/indicators/kama.md) — media que se adapta al ruido del mercado
- [ADX](../../../financial-theory/technical-analysis/indicators/adx.md) — fuerza de la tendencia, con +DI y −DI para su dirección
- [Aroon](../../../financial-theory/technical-analysis/indicators/aroon.md) — cuán recientes son los últimos máximos y mínimos

### ⚡ Impulso

- [RSI](../../../financial-theory/technical-analysis/indicators/rsi.md) — presión compradora y vendedora, con zonas de sobrecompra y sobreventa
- [MACD](../../../financial-theory/technical-analysis/indicators/macd.md) — impulso entre dos medias móviles, con una línea de señal y un histograma
- [PPO](../../../financial-theory/technical-analysis/indicators/ppo.md) — el mismo impulso, en porcentaje
- [ROC](../../../financial-theory/technical-analysis/indicators/roc.md) — velocidad del cambio de precio
- [RSI estocástico](../../../financial-theory/technical-analysis/indicators/stochastic-rsi.md) — dónde se sitúa el RSI dentro de su rango reciente
- [CCI](../../../financial-theory/technical-analysis/indicators/cci.md) — distancia respecto al precio medio

### 🌊 Volatilidad

- [Bandas de Bollinger](../../../financial-theory/technical-analysis/indicators/bollinger-bands.md) — una banda alrededor de una media móvil que se ensancha con la volatilidad
- [ATR](../../../financial-theory/technical-analysis/indicators/atr.md) — volatilidad en unidades de precio
- [NATR](../../../financial-theory/technical-analysis/indicators/natr.md) — volatilidad en porcentaje del precio
- [Canales de Donchian](../../../financial-theory/technical-analysis/indicators/donchian-channels.md) — el máximo más alto y el mínimo más bajo del período

### 📊 Volumen

- [OBV](../../../financial-theory/technical-analysis/indicators/obv.md) — presión del volumen detrás de los movimientos del precio
- [MFI](../../../financial-theory/technical-analysis/indicators/mfi.md) — impulso ponderado por volumen

### ⚠️ Riesgo

- [Caída bajo el pico](../../../financial-theory/technical-analysis/risk-metrics/current-drawdown.md) — cuánto está el precio por debajo de su máximo acumulado ([historial completo](#drawdown-full-history))
- [Rentabilidad móvil](../../../financial-theory/fundamentals/returns.md#rolling-return-calendar) — rentabilidad solo de precio frente al cierre de un número elegido de días naturales antes, la misma medida que el modo [Rentabilidad móvil](chart.md#rolling-return) del gráfico
- [Volatilidad móvil](../../../financial-theory/technical-analysis/risk-metrics/volatility.md) — volatilidad anualizada en una ventana móvil
- [Ratio de Sharpe móvil](../../../financial-theory/technical-analysis/risk-metrics/sharpe-ratio.md) — rentabilidad en exceso por unidad de volatilidad en una ventana móvil
- [Semidesviación móvil](../../../financial-theory/technical-analysis/risk-metrics/sortino-ratio.md#downside-deviation) — la volatilidad de los días por debajo de una rentabilidad objetivo, en el mismo eje que la Volatilidad móvil: cuando las caídas y las subidas son similares, se sitúa en torno al 70 % de la volatilidad; muy por debajo de eso, las caídas fueron más suaves que las subidas, y por encima, más fuertes
- [Ganancias / Pérdidas móviles (Omega)](../../../financial-theory/technical-analysis/risk-metrics/omega-ratio.md#rolling-signal) — en una ventana móvil, las ganancias por encima de un objetivo divididas por las pérdidas por debajo de él: por encima de la línea de 1×, la ventana ganó más de lo que perdió; una ventana sin pérdidas no tiene valor. Con una ventana corta y muchos días sin movimiento, pueden aparecer picos poco frecuentes: son reales; para observar la zona alrededor de 1, ajusta a mano la escala del eje en los ajustes del gráfico
- [Beta móvil](../../../financial-theory/technical-analysis/risk-metrics/beta-active-return.md) — con qué fuerza sigue el activo a un activo de comparación que elijas

El Ratio de Sharpe móvil, la Semidesviación móvil y las Ganancias / Pérdidas móviles usan **tu tasa libre de riesgo**, la que estableces en el campo de tasa de una [pestaña Riesgo](../../dashboard/risk/index.md#risk-free-rate): el gráfico la muestra en lugar de un campo, de modo que un gráfico y una pestaña Riesgo nunca usan dos tasas distintas. Cuando cambias la tasa en la pestaña Riesgo del propio activo, o en la pestaña [Correlación](../correlation/index.md) de la lista de activos, estas líneas se recalculan con la nueva tasa, en el gráfico y en las tarjetas del activo. En el activo de comparación de la Beta móvil, el activo que muestra el gráfico aparece listado aparte y no se puede elegir.

Los períodos cuentan **sesiones**, los días en que el activo cotizó: una SMA 200 abarca 200 sesiones, unos 290 días naturales ([por qué](../../../financial-theory/technical-analysis/indicators/index.md)). La **Ventana** de Volatilidad móvil, Ratio de Sharpe móvil, Semidesviación móvil, Ganancias / Pérdidas móviles y Beta móvil cuenta **observaciones**: una rentabilidad por cada día en que cotizó el activo — para Beta móvil, por cada día en que cotizó cualquiera de los dos activos, contando el otro a su último precio. La **Ventana** de Rentabilidad móvil cuenta **días naturales**, como en el modo [Rentabilidad móvil](chart.md#rolling-return) del gráfico.

!!! info "No todos los indicadores pueden ejecutarse en todos los activos"

    ADX, Aroon, ATR, NATR, CCI, Canales de Donchian y MFI necesitan precios **máximos** y **mínimos**; OBV y MFI necesitan el **volumen**. Sin ellos, la tarjeta te indica qué datos faltan.

### 📉 Caída a lo largo de todo el historial {: #drawdown-full-history }

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-signals-drawdown" alt="Tarjeta de señal de caída con el interruptor de historial completo">
</div>

La tarjeta **Caída bajo el pico** tiene una casilla **Historial completo**, activada por defecto: la caída se mide desde el precio más alto de todo el historial del activo, incluso años antes de las fechas en pantalla. Desmárcala para obtener una vista más rápida, medida desde el precio más alto dentro de las fechas en pantalla.

---

## 💱 Comparar con un activo o un par de divisas {: #data-comparison }

El menú **Comparación de datos** añade:

- **Comparación de activos** — otro activo en el mismo gráfico, como una acción frente a su ETF de índice. En la vista **%**, ambas líneas comienzan en 0 %. El activo se elige en el mismo panel que el de la comparación de riesgo: un cuadro de búsqueda, filtros **Tipo** y **Divisa**, los índices de referencia listados primero, un clic para elegir. El propio activo del gráfico aparece atenuado; uno que ya use otra comparación lleva una marca de advertencia, pero todavía se puede elegir.
- **Par FX** — el tipo de cambio de uno de tus pares de divisas.

Con **Todo** seleccionado, el gráfico comienza en la más antigua de las dos series. Si el activo comparado tiene precios desde 1985 y el propio activo del gráfico desde 2010, el gráfico se dibuja desde 1985, con la línea propia del gráfico vacía hasta 2010, y la fecha **Desde** muestra 1985. En la vista **%**, cada línea comienza en 0 % en su propio primer precio. Si el activo comparado empieza después que el propio del gráfico, el gráfico se mantiene como estaba y la línea de comparación comienza en su propio primer día. Las demás señales (indicadores y benchmarks sintéticos) siguen los días propios del gráfico, por lo que están vacías antes de su primer día.

**Sincronizar** (🔄) en una tarjeta de Comparación de activos descarga los precios de ese activo para las fechas del gráfico, junto con los tipos de cambio que lo convierten, para los pares que existan. Cuando falta el par, un ⚠️ ámbar en la tarjeta lo crea; cuando faltan sus tipos de cambio, un 🔄 ámbar los sincroniza.

En el modo [Rentabilidad móvil](chart.md#rolling-return) solo permanecen la Comparación de activos y la comparación de Par FX: cada activo comparado o par FX se convierte en una rentabilidad móvil, con la misma ventana y divisa. Los indicadores y las demás señales se ocultan, no se eliminan, y vuelven en el modo **Precios**.

---

## 📐 Benchmarks sintéticos

Curvas de referencia dibujadas solo a partir de sus parámetros, sin datos de mercado:

- [Crecimiento lineal](../../../financial-theory/technical-analysis/synthetic-benchmarks/linear.md) — $y(t) = y_0\,(1 + r\,t)$
- [Crecimiento compuesto](../../../financial-theory/technical-analysis/synthetic-benchmarks/compound.md) — $y(t) = y_0\,(1 + r)^t$
- [Onda sinusoidal](../../../financial-theory/technical-analysis/synthetic-benchmarks/sine-wave.md) — $y(t) = A \sin(2\pi t / T) + y_0$

---

## 🩺 Leer una tarjeta de señal

- Un **spinner** gira mientras se calcula la señal.
- **📈 N** es el número de puntos de precio cargados.
- Un **ℹ** gris — calculado, con una advertencia menor: un hueco corto o un calentamiento casi completo. Pasa el cursor sobre el icono para ver los detalles.
- Un **⚠** ámbar — calculado, con una advertencia que conviene revisar: huecos mayores, un calentamiento incompleto o datos que empiezan después de la primera fecha en pantalla. La tarjeta también se vuelve ámbar.
- Un **⚠** rojo — no calculado: falta un campo de precio, hay muy poco historial para los parámetros, no hay ningún dato o se produjo un error de cálculo. La tarjeta se vuelve roja.

??? note "🧩 Historial de precios irregular — cuando una señal es parcial"

    ADX, Aroon, ATR, NATR, CCI, Canales de Donchian, MFI y OBV pueden ejecutarse sobre un historial irregular: usan el tramo más reciente sin huecos que sea lo bastante largo, y la información emergente indica ese tramo y cuántos puntos quedaron fuera. Los demás indicadores necesitan un historial sin huecos y explican por qué no pueden ejecutarse en lugar de dibujar una línea engañosa. Un fin de semana o un día festivo del mercado no es un hueco.

---

## 🔗 Relacionados

- 📚 **[Indicadores técnicos](../../../financial-theory/technical-analysis/indicators/index.md)** — La fórmula de cada indicador y cómo leerlo
- ⚠️ **[Métricas de riesgo](../../../financial-theory/technical-analysis/risk-metrics/index.md)** — Las métricas que hay detrás de las señales de riesgo
- 🧠 **[Exportación IA del activo](../../ai-export/asset.md)** — Indicadores técnicos calculados por el mismo backend, exportados para un asistente de IA
- 🛠️ **[Guía del plugin de señales](../../../developer/architecture/patterns/signal_plugin_guide/index.md)** — Para desarrolladores: cómo se calculan, se verifican y se añaden los indicadores

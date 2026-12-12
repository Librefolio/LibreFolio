# 📉 Indicadores técnicos

LibreFolio expone **24 indicadores técnicos calculados en el backend**, agrupados por la propiedad de mercado que miden. Los mismos contratos matemáticos alimentan los gráficos de activos, los gráficos FX compatibles, las anotaciones y los consumidores analíticos como la exportación IA.

Los indicadores cuentan **sesiones**, no días naturales: una sesión es un día en el que la serie tiene una cotización propia — un precio para un activo, un tipo de cambio publicado para un par FX. Un día que la serie rellena con el último valor conocido — un fin de semana, un festivo de mercado, cualquier día sin cotización — no es una sesión, y tampoco lo es un precio almacenado con fecha de fin de semana o festivo de mercado que solo repite el cierre anterior (un [arrastre almacenado](../risk-metrics/data-quality/freshness.md#stored-carries)). Los periodos, el periodo de calentamiento y el historial mínimo cuentan sesiones, por lo que la SMA 200 promedia las últimas 200 sesiones, unos 290 días naturales. El gráfico conserva sus fechas de calendario: un indicador tiene valores solo en sesiones, y su línea salva los días cerrados intermedios. La familia Riesgo cuenta sus ventanas de otra forma. Volatilidad móvil, ratio de Sharpe móvil, semidesviación móvil, ganancias / pérdidas móviles y beta móvil cuentan **observaciones de retorno** de la serie preparada de retornos del activo: un retorno por sesión, medido desde la sesión anterior — para beta móvil, por fecha del [calendario conjunto](../risk-metrics/data-quality/alignment.md#alignment-what-missing-data-actually-costs) de los dos activos —, de modo que una ventana de $w$ toma $w$ retornos a partir de $w + 1$ precios. **Retorno móvil** cuenta **días naturales**: compara cada fecha con el cierre resuelto exactamente $N$ días naturales antes ([Retorno móvil](../../fundamentals/returns.md#rolling-return-calendar)), el mismo cálculo que el [modo Retorno móvil](../../../user/assets/detail/chart.md#primary-modes) del gráfico.

!!! info "Los campos de precio importan"

    No todos los indicadores pueden ejecutarse en todas las series. **10 de los 24** son indicadores de solo cierre
    y funcionan tanto en activos como en tipos de cambio FX (EMA, SMA, KAMA, MACD, RSI,
    ROC, PPO, RSI estocástico, Bandas de Bollinger, Retorno móvil). Los indicadores que requieren máximo, mínimo o
    volumen son exclusivos de activos y se muestran como no disponibles cuando esos campos
    no existen. La familia **Riesgo** también es exclusiva de activos, excepto
    Retorno móvil, que también se genera para pares FX.

---

## 📈 Tendencia

Los indicadores de tendencia suavizan el precio o miden si se ha establecido un movimiento direccional.

| Indicador | Pregunta principal | Datos | Detalles |
|---|---|---|---|
| **EMA** | ¿Dónde está la tendencia ponderada reciente? | Cierre | [📖](ema.md) |
| **SMA** | ¿Cuál es el precio medio de igual ponderación? | Cierre | [📖](sma.md) |
| **KAMA** | ¿Cómo debe adaptarse el suavizado al ruido? | Cierre | [📖](kama.md) |
| **ADX** | ¿Qué tan fuerte es la tendencia? | Máximo, Mínimo, Cierre | [📖](adx.md) |
| **Aroon** | ¿Hace cuánto se produjeron nuevos extremos? | Máximo, Mínimo | [📖](aroon.md) |

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-signals-ema" alt="Gráfico del activo con una superposición de EMA"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

➡️ [Resumen del grupo de tendencia](trend.md)

---

## ⚡ Momentum

Los indicadores de momentum miden la velocidad, la presión direccional y la aceleración.

| Indicador | Pregunta principal | Datos | Detalles |
|---|---|---|---|
| **RSI** | ¿Dominan los compradores o los vendedores? | Cierre | [📖](rsi.md) |
| **MACD** | ¿Está acelerando el momentum de la tendencia? | Cierre | [📖](macd.md) |
| **ROC** | ¿A qué velocidad ha cambiado el precio? | Cierre | [📖](roc.md) |
| **RSI estocástico** | ¿Dónde se sitúa el RSI dentro de su rango reciente? | Cierre | [📖](stochastic-rsi.md) |
| **PPO** | ¿Cuál es el momentum de la media móvil en términos porcentuales? | Cierre | [📖](ppo.md) |
| **CCI** | ¿Qué tan lejos está el precio de su media estadística reciente? | Máximo, Mínimo, Cierre | [📖](cci.md) |

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-signals-macd" alt="Gráfico del activo con el MACD, su línea de señal y su histograma"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

➡️ [Resumen del grupo Momentum](momentum.md)

---

## 🌊 Volatilidad

Los indicadores de volatilidad miden el rango, la dispersión y la amplitud del canal en lugar de la dirección.

| Indicador | Pregunta principal | Datos | Detalles |
|---|---|---|---|
| **Bandas de Bollinger** | ¿Qué tan amplia es la envolvente estadística del precio? | Cierre | [📖](bollinger-bands.md) |
| **ATR** | ¿Qué tan grande es el rango verdadero típico? | Máximo, Mínimo, Cierre | [📖](atr.md) |
| **NATR** | ¿Qué tan grande es la volatilidad en relación con el precio? | Máximo, Mínimo, Cierre | [📖](natr.md) |
| **Canales de Donchian** | ¿Cuáles son el máximo más alto y el mínimo más bajo del periodo? | Máximo, Mínimo | [📖](donchian-channels.md) |

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-signals-bollinger" alt="Gráfico del activo con las Bandas de Bollinger"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

➡️ [Resumen del grupo de volatilidad](volatility.md)

---

## 📊 Volumen

Los indicadores de volumen combinan la dirección del precio con la actividad de negociación.

| Indicador | Pregunta principal | Datos | Detalles |
|---|---|---|---|
| **OBV** | ¿El volumen con signo se está acumulando o distribuyendo? | Cierre, Volumen | [📖](obv.md) |
| **MFI** | ¿El flujo de dinero es presión de compra o de venta? | Máximo, Mínimo, Cierre, Volumen | [📖](mfi.md) |

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-signals-obv" alt="Un gráfico de activo con la línea OBV en su propio panel"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

➡️ [Resumen del grupo de volumen](volume.md)

---

## ⚠️ Riesgo

Los indicadores de riesgo convierten la propia serie de precios en una lectura de riesgo móvil. Son **exclusivos de activos** — los pares FX no los generan — excepto **Retorno móvil**, que también se ejecuta sobre series de tipos de cambio FX.

| Indicador | Pregunta principal | Datos | Detalles |
|---|---|---|---|
| **Caída bajo el pico** | ¿A qué distancia por debajo del pico móvil está el precio? | Cierre | [📖](../risk-metrics/current-drawdown.md) |
| **Retorno móvil** | ¿Cuánto se movió el precio durante los últimos $N$ días naturales? | Cierre | [📖](../../fundamentals/returns.md#rolling-return) |
| **Volatilidad móvil** | ¿Qué tan dispersos están los retornos recientes? | Cierre | [📖](../risk-metrics/volatility.md) |
| **Ratio de Sharpe móvil** | ¿El exceso de retorno compensa su riesgo? | Cierre | [📖](../risk-metrics/sharpe-ratio.md) |
| **Semidesviación móvil** | ¿Qué tan grandes son las caídas recientes por debajo de un objetivo? | Cierre | [📖](../risk-metrics/sortino-ratio.md#downside-deviation) |
| **Ganancias / Pérdidas móviles (Omega)** | ¿Las ganancias recientes superaron a las pérdidas recientes? | Cierre | [📖](../risk-metrics/omega-ratio.md#rolling-signal) |
| **Beta móvil** | ¿Qué tan sensible es el activo a un activo de comparación? | Cierre + activo de comparación | [📖](../risk-metrics/beta-active-return.md) |

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-signals-drawdown" alt="Gráfico del activo con la línea de caída bajo el pico"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

➡️ [Resumen de métricas de riesgo](../risk-metrics/index.md)

---

## 🔗 Relacionados

- 🎯 **[Benchmarks sintéticos](../synthetic-benchmarks/index.md)** — Curvas de referencia matemáticas
- 📈 **[Gráfico interactivo](../../../user/assets/detail/chart.md)** — Dónde se muestran los indicadores
- 📊 **[Señales](../../../user/assets/detail/signals.md)** — Cómo configurar superposiciones en LibreFolio

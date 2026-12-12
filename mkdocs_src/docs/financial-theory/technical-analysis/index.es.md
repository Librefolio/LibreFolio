# 📊 Análisis técnico

El análisis técnico estudia **los patrones de precios y la dinámica del mercado** para identificar tendencias, impulso y volatilidad. A diferencia del análisis fundamental (que evalúa el valor intrínseco de una empresa), el análisis técnico se centra exclusivamente en datos históricos de precios y volumen.

---

## 📖 Qué encontrarás

### 📉 [Indicadores](indicators/index.md)

Superposiciones de gráfico que extraen información de tendencia, impulso, volatilidad, volumen o riesgo a partir de los datos de mercado. LibreFolio implementa **24 indicadores del backend**, cada uno explicado tanto desde una perspectiva **financiera** como de **procesamiento de señales**:

- 📈 **[Tendencia](indicators/trend.md)** — EMA, SMA, KAMA, ADX, Aroon
- ⚡ **[Impulso](indicators/momentum.md)** — RSI, MACD, ROC, RSI estocástico, PPO, CCI
- 🌊 **[Volatilidad](indicators/volatility.md)** — Bandas de Bollinger, ATR, NATR, Canales de Donchian
- 📊 **[Volumen](indicators/volume.md)** — OBV, MFI
- ⚠️ **Riesgo** — caída bajo el pico, rentabilidad móvil, volatilidad móvil, ratio de Sharpe móvil, semidesviación móvil, ganancias / pérdidas móviles (Omega), beta móvil (solo para activos; los conceptos en [Métricas de riesgo](risk-metrics/index.md) y los de rentabilidad móvil en [Rentabilidades](../fundamentals/returns.md#rolling-return))

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-signals-tree" alt="El buscador de indicadores del gráfico del activo, agrupados por familia"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 🎯 [Benchmarks sintéticos](synthetic-benchmarks/index.md)

Curvas de referencia matemáticas superpuestas en los gráficos con fines comparativos. A diferencia de los indicadores (calculados *a partir de* los datos de mercado), los benchmarks sintéticos se generan únicamente a partir de parámetros:

- **[Crecimiento lineal](synthetic-benchmarks/linear.md)** — Modelo de interés simple
- **[Crecimiento compuesto](synthetic-benchmarks/compound.md)** — Modelo de interés compuesto
- **[Onda senoidal](synthetic-benchmarks/sine-wave.md)** — Referencia cíclica para la estacionalidad

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-chart-synthetic-benchmark" alt="Un gráfico de activo con un benchmark Crecimiento Compuesto dibujado sobre el precio"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## ⚡ La intuición de «rápido» frente a «lento»

En finanzas, *rápido* y *lento* se refieren a la **constante de tiempo** ($\tau$) del filtro subyacente.

| Propiedad | Rápido ($N$ pequeño) | Lento ($N$ grande) |
|---|---|---|
| Frecuencia de corte $f_c$ | Mayor | Menor |
| Rechazo de ruido | Deficiente — deja pasar HF | Bueno — suavizado intenso |
| Retardo de fase | Pequeño — reacciona rápido | Grande — retardo significativo |
| $N$ típico | 9, 12, 14 | 26, 50, 200 |

---

## 🔗 Secciones relacionadas

- 🏦 **[Instrumentos](../instruments/index.md)** — Los activos que analizan estos indicadores
- 📐 **[Fundamentos](../fundamentals/index.md)** — Rentabilidades, convenciones de recuento de días
- 📈 **[Teoría de carteras](../portfolio-theory/index.md)** — Métricas de riesgo y asignación

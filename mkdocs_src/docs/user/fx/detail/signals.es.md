# 📈 Señales

El panel **Señales** dibuja indicadores técnicos, series de comparación y curvas de referencia en el
gráfico FX. LibreFolio calcula los indicadores a partir de los tipos de cambio almacenados del par.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="fx" data-name="detail-signals" alt="Panel de señales FX" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🛠️ Añadir una señal

1. Haz clic en la barra **Señales** situada sobre el gráfico para desplegar el panel.
2. Elige una señal de uno de los tres menús desplegables: **Indicadores técnicos**, **Comparación de datos** o
   **Benchmarks sintéticos**.
3. Ajusta sus parámetros en su tarjeta: el gráfico se actualiza.
4. Arrastra las tarjetas para reordenarlas; 🗑️ elimina una.

Las señales que añadas se guardan con los [ajustes del gráfico](../chart-settings.md) de este par.

En el modo [Rendimiento móvil](chart.md#rolling-return) del gráfico, el panel ofrece solo las señales
**Par FX** y **Comparación de activos**, y cada una dibuja su propio rendimiento móvil; tus demás
señales permanecen guardadas y vuelven con **Precios**.

---

## 🧮 Indicadores técnicos — 10 para FX

Diez indicadores se aplican a los tipos de cambio FX. Sigue los enlaces de abajo, o haz clic en 📖 en una tarjeta,
para ver las matemáticas que hay detrás de cada uno.

| Familia | Indicadores |
|---|---|
| 📈 **Tendencia** (3) | [EMA](../../../financial-theory/technical-analysis/indicators/ema.md) · [SMA](../../../financial-theory/technical-analysis/indicators/sma.md) · [KAMA](../../../financial-theory/technical-analysis/indicators/kama.md) |
| ⚡ **Momento** (5) | [RSI](../../../financial-theory/technical-analysis/indicators/rsi.md) · [MACD](../../../financial-theory/technical-analysis/indicators/macd.md) · [ROC](../../../financial-theory/technical-analysis/indicators/roc.md) · [RSI estocástico](../../../financial-theory/technical-analysis/indicators/stochastic-rsi.md) · [PPO](../../../financial-theory/technical-analysis/indicators/ppo.md) |
| 🌊 **Volatilidad** (1) | [Bandas de Bollinger](../../../financial-theory/technical-analysis/indicators/bollinger-bands.md) |
| ⚠️ **Riesgo** (1) | [Rentabilidad móvil](../../../financial-theory/fundamentals/returns.md#rolling-return-calendar), la misma medida que el modo [Rentabilidad móvil](chart.md#rolling-return) del gráfico |

??? info "🤔 ¿Por qué solo 10? — los demás indicadores necesitan más que un tipo de cambio diario"

    Los tipos de cambio FX tienen un valor por día, sin máximo, mínimo ni volumen. Los demás indicadores
    necesitan esos campos, o miden el riesgo al estilo de una cartera, por lo que solo están
    disponibles en los [gráficos de activos](../../assets/detail/signals.md). La lista completa está en
    [Indicadores técnicos — Teoría financiera](../../../financial-theory/technical-analysis/indicators/index.md).

### 🔍 Encontrar un indicador

El menú desplegable **Indicadores técnicos** es un árbol agrupado por familia (tendencia, momento,
volatilidad), con un cuadro de búsqueda encima: escribe para filtrar todas las familias a la vez. Las
teclas de flecha y `Enter` también funcionan.

*Captura de pantalla próximamente: el árbol de indicadores agrupado abierto en el panel Señales FX.*

---

## 💱 Comparación de datos {: #data-comparison }

- 💱 **Par FX** — otro de tus pares, p. ej. GBP/USD junto a EUR/USD. En la lista, 👑 marca el par de
  esta página y 📌 un par ya usado por otra señal.
- ↔️ **Comparación de activos** — el precio de un activo junto al tipo de cambio, elegido en el mismo panel que el de la comparación de riesgo (búsqueda, filtros **Tipo** y **Divisa**, primero los índices de referencia). Si ya lo usa otra comparación, lleva una marca de advertencia, pero se puede elegir igualmente.

Una tarjeta de comparación tiene botones para sincronizar el par o el activo comparado y para abrir su
página. En la vista en % ambas curvas empiezan en 0 %, por lo que sus movimientos se comparan
directamente.

## 📐 Benchmarks sintéticos

Curvas de referencia construidas solo a partir de parámetros, sin datos de mercado:
[Crecimiento lineal](../../../financial-theory/technical-analysis/synthetic-benchmarks/linear.md),
[Crecimiento compuesto](../../../financial-theory/technical-analysis/synthetic-benchmarks/compound.md) y
[Onda sinusoidal](../../../financial-theory/technical-analysis/synthetic-benchmarks/sine-wave.md).

---

## 🎛️ Leer una tarjeta de señal

- 📖 abre la página de teoría del indicador; pasa el cursor sobre un parámetro para ver la ayuda.
- Una insignia muestra el número de puntos de datos cargados para la señal.
- Un indicador de carga gira mientras se calcula la señal. Después, un icono puede informar de un
  problema: pasa el cursor sobre él para ver los detalles:
    - gris ℹ️ — una salvedad menor;
    - ámbar ⚠️ — calculada con salvedades, como huecos, un periodo de calentamiento corto o datos que empiezan
      después del periodo;
    - rojo ⚠️ — no calculada, por ejemplo porque el historial es demasiado corto.

Si una tarjeta informa de que faltan datos, sincronizar el par suele rellenar el hueco.

---

## 📚 En profundidad: teoría financiera

La fórmula de cada indicador, su visión desde el procesamiento de señales (la EMA como filtro IIR, la
SMA como filtro FIR) y cómo interpretar sus cruces:

:material-book-open-variant: **[Indicadores técnicos — Teoría financiera](../../../financial-theory/technical-analysis/indicators/index.md)**

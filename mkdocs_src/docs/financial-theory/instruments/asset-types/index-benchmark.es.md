# ![](../../../static/icons/asset-types/index.png){: width="32" style="vertical-align: middle;" } Índice e índice de referencia

Un **índice** es una medida estadística de un segmento del mercado financiero. Realiza un seguimiento del rendimiento de un grupo de activos y sirve como **índice de referencia** con el que los inversores miden el rendimiento de su propia cartera.

---

## 🔑 Características clave

| Propiedad | Detalle |
|----------|--------|
| **¿Negociable?** | No directamente — pero los ETFs y los futuros siguen a los índices |
| **Ejemplos** | S&P 500, MSCI World, FTSE 100, DAX, Nikkei 225 |
| **Uso en LibreFolio** | Índice de referencia de solo lectura para la señal [Comparación de activos](../../../user/assets/detail/signals.md); no se permiten transacciones |
| **Cálculo del precio** | Se calcula a partir de las ponderaciones de los componentes; no se negocia en una bolsa |

---

## 📊 Cómo se construyen los índices

### 📈 Métodos de ponderación

| Método | Fórmula | Ejemplo |
|--------|---------|---------|
| **Ponderado por capitalización bursátil** | Peso ∝ capitalización bursátil de la empresa | S&P 500, MSCI World |
| **Ponderado por precio** | Peso ∝ precio de la acción | Dow Jones, Nikkei 225 |
| **Equiponderado** | Todos los componentes tienen el mismo peso | S&P 500 Equal Weight |

### 🔄 Rebalanceo

Los índices se rebalancean periódicamente: se añaden, eliminan o reponderan componentes. Esto suele ocurrir trimestralmente. Los ETFs que siguen al índice deben ajustar sus posiciones en consecuencia.

---

## 📐 Uso de índices de referencia en LibreFolio

LibreFolio ofrece dos tipos de índices de referencia:

### 📊 Índices de referencia reales (Comparación de activos)

Compara el gráfico de tu activo con el de otro activo real (por ejemplo, compara tu acción con el ETF del S&P 500). Esto utiliza la superposición de la señal **Comparación de activos**.

Cualquier activo puede marcarse como **índice de referencia de comparación** con un indicador separado (`is_benchmark`, compartido entre usuarios). El indicador no depende del tipo de activo: un índice no se marca automáticamente y un activo que no sea un índice sí puede marcarse. Los activos marcados aparecen primero en los selectores de comparación (los selectores de riesgo y de gráfico).

### 🎯 Benchmarks sintéticos

Curvas de referencia matemáticas que responden a la pregunta «¿qué habría pasado si mi activo hubiera crecido a un X % anual?»:

- **[Crecimiento lineal](../../technical-analysis/synthetic-benchmarks/linear.md)** — Modelo de interés simple
- **[Crecimiento compuesto](../../technical-analysis/synthetic-benchmarks/compound.md)** — Modelo de interés compuesto
- **[Onda senoidal](../../technical-analysis/synthetic-benchmarks/sine-wave.md)** — Referencia cíclica para la estacionalidad

---

## 🔗 Temas relacionados

- 📊 **[ETFs](etfs.md)** — Instrumentos que siguen a los índices
- 🎯 **[Benchmarks sintéticos](../../technical-analysis/synthetic-benchmarks/index.md)** — Curvas de referencia matemáticas
- 📈 **[Rentabilidades y tasas de crecimiento](../../fundamentals/returns.md)** — Medición del rendimiento frente al índice de referencia

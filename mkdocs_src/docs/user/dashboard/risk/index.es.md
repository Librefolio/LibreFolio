# 🛡️ Pestaña Riesgo

La pestaña **Riesgo** del [Panel](../index.md) muestra cuán arriesgada es tu cartera mediante preguntas sencillas: desde lo que realmente ocurrió hasta lo que podría ocurrir. Se sitúa entre **Asignación** y **Transacciones**, y la página de cada bróker tiene la misma pestaña, solo para ese bróker.

La pestaña es una columna de bloques, cada uno con una pregunta. Cada bloque de abajo tiene su propia página, con sus herramientas y cómo leerlas.

En una pantalla estrecha la pestaña muestra una pregunta cada vez: las flechas pasan a la siguiente y el menú las enumera todas, cada una con sus cifras principales. En una pantalla ancha todas las preguntas están en la página, y una barra con sus nombres te acompaña mientras te desplazas.

---

## 📉 ¿Cuánto puede doler? {: #how-much-can-it-hurt }

Las pérdidas por las que pasó realmente tu cartera: un mal día, un mal mes, la peor caída.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-hurt" alt="El bloque ¿Cuánto puede doler?: las tarjetas Un mal día, Treinta malos días y La peor caída, cada una con su importe, y sus líneas de detalle (el peor día y cuándo, los peores 30 días y cuándo, las fechas de la peor caída y cuánto duró, recuperación necesaria, Caída en riesgo, Promedio más allá del umbral, Índice de Ulcer); después Tiempo pasado por debajo del máximo, y la Distribución de rentabilidades diarias con el umbral VaR" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Sus tarjetas, el tiempo pasado por debajo del máximo y la distribución de rentabilidades diarias: [¿Cuánto puede doler?](hurt.md)

---

## 📈 ¿Cómo se mueve? {: #how-does-it-move }

El gemelo positivo del primero: los mejores momentos del periodo y cómo fueron los días.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-move" alt="El bloque ¿Cómo se mueve?: las tarjetas El mejor día con su fecha y el día promedio al alza y a la baja, Treinta buenos días con sus fechas, El mayor repunte con sus fechas, su duración y la racha positiva, y Cómo fueron los días con ganancias frente a pérdidas, días positivos, semidesviación, por debajo del máximo en promedio y días extremos" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Sus tarjetas y cómo leerlas: [¿Cómo se mueve?](move.md)

---

## 🧩 ¿Estoy tan diversificado como creo? {: #diversification }

Qué posiciones concentran el riesgo y cuáles se mueven juntas.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-diversification" alt="El bloque ¿Estoy tan diversificado como creo?: la frase bajo el título; las tarjetas ¿Cuántas apuestas independientes tengo realmente?, ¿Sirvió de algo repartir el dinero? y ¿Cuánto de mí no se mide aquí?; las posiciones con peso, contribución al riesgo y la barra de dos caras; y ¿Cuáles de estas son la misma apuesta?, con su matriz, Las más parecidas y Las que se compensan" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Las apuestas independientes, la contribución al riesgo y la matriz: [¿Estoy tan diversificado como creo?](diversification.md)

---

## ⚖️ ¿Me pagan por este riesgo? {: #being-paid }

Rentabilidad frente al riesgo, posición por posición y frente a un índice de referencia.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-paid" alt="El bloque ¿Me pagan por este riesgo?, comparado con el índice MSCI World: la tabla abierta por las filas Cartera e índice de referencia, con Peso, Volatilidad, Rent. anual, Sortino, Sharpe, Beta y Correlación; el gráfico riesgo/rentabilidad con los puntos de las posiciones y de la cartera dimensionados por peso, el rombo del índice de referencia y la línea discontinua desde la tasa libre de riesgo; y las notas bajo el gráfico" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

La tabla, el gráfico riesgo/rentabilidad y el índice de referencia: [¿Me pagan por este riesgo?](paid.md)

---

## 🔮 ¿Y si…? {: #what-if }

Una crisis pasada, un choque que elijas o una simulación.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-whatif" alt="El bloque ¿Y si…? abierto: la Repetición histórica: aviso Parcial, Añadir: Choque hipotético y Simulación, y la caja de Repetición histórica tras Ejecutar repetición, con el preajuste Crisis financiera global y su periodo, la caja del activo excluido, la frase del total y la tabla con Peso, Rentabilidad, Contribución, Impacto y Efecto" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Las tres herramientas y cómo leer sus resultados: [¿Y si…?](what-if.md)

---

## 🚩 Avisos y datos faltantes {: #notices }

Una cifra de riesgo es tan buena como los precios que la respaldan. Cuando faltan datos o son antiguos, la pestaña lo indica, y qué cambió a causa de ello.

**Herramientas mostradas**

- **Calidad de datos** — precios y tipos de cambio que faltan o están desactualizados, y las posiciones que quedan fuera por ello → [Calidad de datos](../../../financial-theory/technical-analysis/risk-metrics/data-quality/index.md)

**Cómo leerlo**

- **El banner superior** enumera los precios y tipos de cambio que faltan o están desactualizados: corrígelos con sus botones o con **Sincronizar** en la esquina superior derecha.
- **Un par de divisas sin ruta de tipo de cambio** recibe su propio botón **Añadir par FX** en el banner. Abre la ventana **Añadir nuevo par de divisas** ya rellenada con ese par; una vez guardado el par y descargados sus tipos de cambio, la pestaña se recalcula sola → [Añadir un par de divisas](../../fx/add-pair.md)
- **El aviso encima de los bloques** indica qué resultados son parciales y por qué.
- **Un banner dentro de un bloque** nombra una cifra que no se pudo calcular, con el motivo.
- **Un guion (—)** significa que una cifra no se pudo medir: nunca significa cero.
- **Para volver a intentarlo**, pulsa **Actualizar** o vuelve a ejecutar la herramienta ¿Y si…?

---

## 🔎 Conviene saber {: #good-to-know }

- **La pestaña del Panel cubre tu cartera** —todos los brókeres en los que tienes una participación superior al 0 %, con tu porcentaje— durante el rango de fechas y la moneda del Panel. Un filtro de bróker la acota igual que acota las demás pestañas: entonces el riesgo es el de los brókeres que conserva el filtro, y un subtítulo lo indica.
- **En la página de un bróker**, la pestaña muestra los mismos bloques solo para ese bróker.
- **Pasado y presente.** Las pérdidas, los movimientos y la fila Cartera de **¿Me pagan por este riesgo?** siguen la cartera que tuviste de verdad. La contribución al riesgo y **¿Y si…?** trabajan con las posiciones que tienes hoy.
- **Cambiar el periodo o la moneda** recalcula todos los bloques y borra los resultados de ¿Y si…?: vuelve a ejecutar las herramientas.
- La sección **Detalles del cálculo**, plegada al final de cada bloque, muestra en cuántos datos se basan las cifras.

---

## 📐 Tasa libre de riesgo {: #risk-free-rate }

**La tasa libre de riesgo** es lo que podrías ganar sin asumir riesgo: 0 % hasta que la establezcas, un único valor para todas las páginas de riesgo. Establécela junto a **Comparado con** en [¿Me pagan por este riesgo?](paid.md) (en la pestaña de un único activo, bajo la línea con el periodo y la moneda); se aplica al pulsar Intro o al salir del campo.

Sharpe y Sortino cuentan la rentabilidad por encima de ella; **Ganancias / pérdidas** y la semidesviación cuentan a partir de ella, y sus frases nombran la tasa utilizada. El ⓘ que aparece junto a ella sugiere dónde consultar una: el último rendimiento de una letra del Tesoro a corto plazo → [ratio de Sharpe](../../../financial-theory/technical-analysis/risk-metrics/sharpe-ratio.md)

---

## 🔗 Relacionado {: #related }

- 🧪 **[Pestaña Correlación](../../assets/correlation/index.md)** — las mismas preguntas, aplicadas a una selección de activos que elijas
- 📚 **[Métricas de riesgo](../../../financial-theory/technical-analysis/risk-metrics/index.md)** — la teoría detrás de cada cifra; el icono de libro de cada bloque la abre
- 📊 **[Panel](../index.md)** — las otras pestañas, el rango de fechas, la moneda y el filtro de brókeres
- 🏦 **[Brókeres](../../brokers/index.md)** — la página de cada bróker, con su propia pestaña Riesgo
- 🛠️ **[Detalles técnicos](../../../developer/frontend/components/features/risk-lab/dashboard-risk-tab.md#dashboard-risk-tab)** — para desarrolladores: cómo funciona esta pestaña por dentro

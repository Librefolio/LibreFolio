# 🛡️ Pestaña Riesgo

La pestaña **Riesgo** del [Panel](index.md) muestra cuán arriesgada es tu cartera mediante preguntas sencillas: desde lo que realmente ocurrió hasta lo que podría ocurrir. Se sitúa entre **Asignación** y **Transacciones**, y la página de cada bróker tiene la misma pestaña, solo para ese bróker.

Cada bloque de abajo sigue un mismo patrón: qué responde, una captura de pantalla, sus herramientas y cómo leerlas.

- 📉 **[¿Cuánto puede doler?](#how-much-can-it-hurt)** — las pérdidas por las que pasó realmente tu cartera
- 📈 **[¿Cómo se mueve?](#how-does-it-move)** — el gemelo positivo del primero: los mejores momentos del periodo y cómo fueron los días
- 🧩 **[¿Estoy tan diversificado como creo?](#diversification)** — qué posiciones concentran el riesgo y cuáles se mueven juntas
- ⚖️ **[¿Me pagan por este riesgo?](#being-paid)** — rentabilidad frente al riesgo, posición por posición y frente a un índice de referencia
- 🔮 **[¿Y si…?](#what-if)** — una crisis pasada, un choque que elijas o una simulación
- 🚩 **[Avisos y datos faltantes](#notices)** — qué faltaba en los datos y qué hacer al respecto

---

## 📉 ¿Cuánto puede doler? {: #how-much-can-it-hurt }

¿Cuánto podrías perder y qué tan mal ha ido hasta ahora? Cada cifra de esta sección es algo que tu cartera vivió realmente en el periodo; los depósitos y retiros no cuentan como ganancias ni pérdidas.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-hurt" alt="El bloque ¿Cuánto puede doler?: las tarjetas Un mal día, Treinta malos días y La peor caída, cada una con su importe, y sus líneas de detalle (el peor día y cuándo, los peores 30 días y cuándo, las fechas de la peor caída y cuánto duró, recuperación necesaria, Caída en riesgo, Promedio más allá del umbral, Índice de Ulcer); después Tiempo pasado por debajo del máximo, y la Distribución de rentabilidades diarias con el umbral VaR" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Herramientas mostradas**

- **Un mal día**, **Treinta malos días** — tu pérdida media en el peor 5 % de los días, o en el peor 5 % de los tramos de 30 días → [VaR condicional](../../financial-theory/technical-analysis/risk-metrics/conditional-value-at-risk.md)
- **Umbral VaR** — en *Distribución de rentabilidades diarias*: la pérdida diaria que solo el peor 5 % de los días llegó a superar; una línea discontinua lo marca en el gráfico, y al pasar el cursor sobre una barra se indica cuántos días cayeron en ella y si queda más allá del umbral; la rueda del ratón o dos dedos hacen zoom en el gráfico, y con muchas barras aparece un control deslizante debajo → [Valor en riesgo](../../financial-theory/technical-analysis/risk-metrics/value-at-risk/index.md)
- **Los mejores días** — en el mismo gráfico, la cola derecha en verde: la ganancia que solo el mejor 5 % de los días llegó a superar, el espejo del umbral VaR; la línea bajo el gráfico indica dónde empieza, y al pasar el cursor sobre una barra verde se indica que está entre los mejores días
- **El peor día** — bajo *Un mal día*: el peor día del periodo, y cuándo fue → [Peor realización](../../financial-theory/technical-analysis/risk-metrics/worst-realization.md)
- **Los peores 30 días** — bajo *Treinta malos días*: el peor tramo de 30 días por el que pasó realmente la cartera, y cuándo fue. *Treinta malos días* en sí es un promedio del peor 5 %, que ningún tramo concreto llegó a registrar
- **La peor caída** — la caída más profunda desde un máximo hasta un mínimo posterior, cuándo empezó y terminó, y cuánto duró → [Caída máxima](../../financial-theory/technical-analysis/risk-metrics/max-drawdown.md)
- **Caída en riesgo** — cuánto por debajo de su máximo se encontraba la cartera, dejando aparte su peor 5 % de días → [Caída en riesgo](../../financial-theory/technical-analysis/risk-metrics/drawdown-at-risk.md)
- **Promedio más allá del umbral** — cuánto por debajo de su máximo se encontraba, en promedio, en esos peores días → [Caída en riesgo condicional](../../financial-theory/technical-analysis/risk-metrics/conditional-drawdown-at-risk.md)
- **Por debajo del máximo, hoy** — cuánto por debajo de su último máximo se encuentra hoy la cartera → [Caída actual](../../financial-theory/technical-analysis/risk-metrics/current-drawdown.md)
- **Índice de Ulcer** — bajo *La peor caída*, junto a Caída en riesgo: cuán profundas y cuán largas fueron las caídas; cuanto más bajo, más tranquilo → [Índice de Ulcer](../../financial-theory/technical-analysis/risk-metrics/ulcer-index.md)

**Cómo leerlo**

- **Horizontes distintos**: las tarjetas van de un día a un mes hasta la peor caída, así que nunca las sumes.
- **El importe** junto a cada porcentaje es esa pérdida aplicada a tu patrimonio neto.
- **Todas las tarjetas tienen la misma estructura**: un título y un subtítulo, el porcentaje con su importe y, después, filas de detalle con el nombre a la izquierda y la cifra a la derecha. Una fecha se escribe tal como la escribe tu idioma.
- **Por debajo del máximo, hoy** aparece solo mientras tu cartera esté por debajo de su último máximo.
- **Los iconos ? y ⓘ** junto a una cifra abren su página de teoría.

---

## 📈 ¿Cómo se mueve? {: #how-does-it-move }

El otro lado de *¿Cuánto puede doler?*: los mejores momentos del periodo y cómo fueron los días. Cada tarjeta es el gemelo verde de una tarjeta roja de arriba, medida en los mismos días.

**Herramientas mostradas**

- **El mejor día** — el mejor día del periodo y cuándo fue; debajo, el **Día promedio**: el promedio de los días al alza y el promedio de los días a la baja → [Mejor día](../../financial-theory/technical-analysis/risk-metrics/return-shape.md#best-day), [Día promedio](../../financial-theory/technical-analysis/risk-metrics/return-shape.md#average-day)
- **Treinta buenos días** — el mejor tramo de 30 días por el que pasó realmente la cartera, de un día a otro, y cuándo: el gemelo de *Los peores 30 días*. Puede ser negativo: una cartera que solo cayó sigue teniendo su mejor tramo → [Mejores 30 días](../../financial-theory/technical-analysis/risk-metrics/return-shape.md#best-30-days)
- **El mayor repunte** — la mayor subida desde un mínimo hasta un máximo posterior, cuándo empezó y terminó, y cuánto duró: el gemelo de *La peor caída*. Debajo, la **Racha positiva**: la racha más larga de días consecutivos con ganancia → [Mayor repunte](../../financial-theory/technical-analysis/risk-metrics/return-shape.md#largest-rally), [Racha positiva](../../financial-theory/technical-analysis/risk-metrics/return-shape.md#positive-streak)
- **Cómo fueron los días** — **ganancias frente a pérdidas** (Omega): por cada 1 perdido en los días malos, cuántos se ganaron en los buenos (*1,25×* significa 1,25 ganados por cada 1 perdido; un día malo es uno por debajo de tu tasa libre de riesgo, 0 % hasta que establezcas una) → [Ganancias frente a pérdidas (Omega)](../../financial-theory/technical-analysis/risk-metrics/omega-ratio.md). Debajo:
    - **Días positivos** — la proporción de días con ganancia; un día exactamente en cero no cuenta → [Días positivos](../../financial-theory/technical-analysis/risk-metrics/return-shape.md#positive-days)
    - **Semidesviación** — cuánto oscila la cartera en las bajadas, en términos anuales, escrita junto a la oscilación total de la que forma parte: *9,8 % a la baja · de una oscilación del 13,9 % en el periodo* significa que las caídas pesan menos que las subidas. Ambas proceden de los mismos días que las tarjetas → [Desviación a la baja](../../financial-theory/technical-analysis/risk-metrics/sortino-ratio.md#downside-deviation)
    - **Por debajo del máximo, en promedio** — cuánto por debajo de su nivel más alto se encontraba la cartera en un día promedio: todo el tiempo pasado por debajo de un máximo, no solo la peor caída → [Por debajo del máximo, en promedio](../../financial-theory/technical-analysis/risk-metrics/return-shape.md#average-drawdown)
    - **Días extremos** — cuánto más frecuentes fueron los días muy grandes, al alza o a la baja, de lo que daría una curva de campana: *1×* es la curva de campana; por encima, las colas son más gruesas → [Días extremos](../../financial-theory/technical-analysis/risk-metrics/return-shape.md#extreme-days)

**Cómo leerlo**

- **El importe** junto al mejor día, los treinta buenos días y el mayor repunte es esa ganancia aplicada a tu patrimonio neto hoy; el mayor repunte lo indica, igual que la peor caída.
- **Un guion indica por qué**: un periodo sin ningún día con ganancia no tiene mejor día, ni promedio de días al alza, ni racha; uno sin ningún día con pérdida no tiene promedio de días a la baja; uno sin ningún día por debajo de tu tasa libre de riesgo no tiene ganancias frente a pérdidas; la línea bajo la cifra da la razón.
- **Un repunte del 0,0 %**, sin fechas, significa que la cartera nunca subió desde un mínimo en el periodo: un cero medido, no una cifra faltante.
- **Volatilidad, rentabilidad anual, Sharpe y Sortino** no se repiten aquí: están en la tabla de *¿Me pagan por este riesgo?*, medidas sobre la cartera tal como la tienes hoy, mientras que este bloque lee el periodo tal como lo viviste; por tanto, la oscilación junto a la semidesviación puede diferir de la volatilidad de esa tabla, y la información emergente de la semidesviación lo indica. En la página de un activo, ambas son la misma serie.

---

## 🧩 ¿Estoy tan diversificado como creo? {: #diversification }

Tener muchas posiciones no es lo mismo que estar diversificado. Este bloque muestra qué posiciones soportan realmente tu riesgo y cuáles se mueven tan juntas que son la misma apuesta.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-diversification" alt="El bloque ¿Estoy tan diversificado como creo?: la frase bajo el título; las tarjetas ¿Cuántas apuestas independientes tengo realmente?, ¿Sirvió de algo repartir el dinero? y ¿Cuánto de mí no se mide aquí?; las posiciones con peso, contribución al riesgo y la barra de dos caras; y ¿Cuáles de estas son la misma apuesta?, con su matriz, Las más parecidas y Las que se compensan" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Herramientas mostradas**

- **¿Cuántas apuestas independientes tengo realmente?** — el número efectivo de posiciones: cuán uniformemente se reparte tu dinero entre las posiciones que tienen precio; el efectivo y las posiciones sin precio quedan fuera, así que nunca supera el número de las que tienen precio → [Concentración](../../financial-theory/technical-analysis/risk-metrics/concentration.md)
- **¿Sirvió de algo repartir el dinero?** — cuánto se amortiguan entre sí tus posiciones: 1 significa que no hay beneficio, un valor más alto significa más, hasta aproximadamente √N para N posiciones → [Concentración](../../financial-theory/technical-analysis/risk-metrics/concentration.md)
- **¿Cuánto de mí no se mide aquí?** — efectivo, más las posiciones sin precios utilizables → [Calidad de datos](../../financial-theory/technical-analysis/risk-metrics/data-quality/exclusions.md#excluded-weight)
- **Peso** y **contribución al riesgo** — la parte de tu dinero y de tu riesgo que corresponde a cada posición → [Contribución al riesgo](../../financial-theory/technical-analysis/risk-metrics/risk-contribution.md)
- **¿Cuáles de estas son la misma apuesta?** — cuán estrechamente se mueve cada par de posiciones → [Correlación](../../financial-theory/technical-analysis/risk-metrics/correlation.md)

**Cómo leerlo**

- **Una barra roja larga** a la derecha marca una posición que concentra más riesgo del que sugiere su peso; cuando alguna destaca, la frase bajo el título la nombra.
- **En la matriz**, los pares azules se mueven juntos, así que tener ambos aporta poco; los pares rojos se mueven en direcciones opuestas y se amortiguan entre sí. Sus cinco botones de ordenación —por similitud, tipo, sector, región y nombre— están siempre ahí; aquel para el que tus posiciones no tienen datos aparece atenuado y, al tocarlo, explica por qué.
- **Pasa el cursor por un cuadrado** para ver su valor en palabras. Las listas *Las más parecidas* y *Las que se compensan* destacan los pares que vale la pena revisar.

---

## ⚖️ ¿Me pagan por este riesgo? {: #being-paid }

Solo merece la pena asumir riesgo si compensa. Este bloque contrasta la rentabilidad de tu cartera y de cada posición con sus oscilaciones —en una tabla y en un gráfico— y, si eliges uno, con un índice de referencia.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-paid" alt="El bloque ¿Me pagan por este riesgo?, comparado con el índice MSCI World: la tabla abierta por las filas Cartera e índice de referencia, con Peso, Volatilidad, Rent. anual, Sortino, Sharpe, Beta y Correlación; el gráfico riesgo/rentabilidad con los puntos de las posiciones y de la cartera dimensionados por peso, el rombo del índice de referencia y la línea discontinua desde la tasa libre de riesgo; y las notas bajo el gráfico" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Herramientas mostradas**

- **Volatilidad** — cuánto oscilan las rentabilidades a lo largo de un año → [Volatilidad](../../financial-theory/technical-analysis/risk-metrics/volatility.md)
- **Rent. anual** — la rentabilidad media, anualizada → [Anualización observada](../../financial-theory/technical-analysis/risk-metrics/observed-annualization.md)
- **Sortino** — la rentabilidad obtenida por cada unidad de oscilación a la baja → [ratio de Sortino](../../financial-theory/technical-analysis/risk-metrics/sortino-ratio.md)
- **Sharpe** — la rentabilidad obtenida por cada unidad de oscilación, al alza o a la baja → [ratio de Sharpe](../../financial-theory/technical-analysis/risk-metrics/sharpe-ratio.md)
- **Beta** — cuánto se mueve una posición cuando se mueve el índice de referencia → [Beta y rendimiento activo](../../financial-theory/technical-analysis/risk-metrics/beta-active-return.md)
- **Correlación** — cuán estrechamente se mueve una posición con el índice de referencia → [Correlación](../../financial-theory/technical-analysis/risk-metrics/correlation.md)
- **En comparación con** y la línea discontinua — tu índice de referencia y la línea entre una mejor y una peor retribución → [Selección del índice de referencia](../../financial-theory/technical-analysis/risk-metrics/benchmark-selection.md#the-risk-return-line)

**Cómo leerlo**

- **Elige un índice de referencia** en **En comparación con**: un fondo de seguimiento de un índice mundial amplio es lo más significativo. Se aplica a todas las páginas de Riesgo y añade las columnas **Beta** y **Correlación**.
- **Por encima de la línea discontinua**, un punto estaba mejor remunerado por su riesgo que el índice de referencia o, si no hay ninguno, que tu cartera.
- **Haz clic** en el título de una columna para ordenar la tabla, o en una fila para encontrar su punto en el gráfico. Pasa el cursor por un título (en un teléfono, mantén pulsado) para ver qué mide.
- **La fila Cartera** (*Cartera, posiciones de hoy*) reproduce las posiciones de hoy, con los pesos de hoy, durante el periodo —el título dice *sobre la composición actual*—, así que no es el historial de tus operaciones. Por ahora, las rentabilidades proceden solo de los precios, sin dividendos ni cupones.

---

## 🔮 ¿Y si…? {: #what-if }

¿Qué le haría a la cartera que tienes hoy una crisis pasada, o un choque que imagines, y qué podría venir después? El bloque empieza cerrado: haz clic en su título para abrirlo.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-whatif" alt="El bloque ¿Y si…? abierto: la Repetición histórica: aviso Parcial, Añadir: Choque hipotético y Simulación, y la caja de Repetición histórica tras Ejecutar repetición, con el preajuste Crisis financiera global y su periodo, la caja del activo excluido, la frase del total y la tabla con Peso, Rentabilidad, Contribución, Impacto y Efecto" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Herramientas mostradas**

- **Repetición histórica** — un periodo real del pasado, aplicado a tu cartera tal como es hoy → [Repetición histórica](../../financial-theory/technical-analysis/risk-metrics/historical-replay/index.md)
- **Choque hipotético** — una caída o una subida que supones para cada clase de activo, sector o geografía → [Choque hipotético](../../financial-theory/technical-analysis/risk-metrics/hypothetical-shock.md)
- **Simulación** — un abanico de futuros posibles, construido a partir de tu propio historial → [Modos de simulación](../../financial-theory/technical-analysis/risk-metrics/simulation-modes/index.md)

**Cómo leerlo**

- **Añade una herramienta** con los botones **Añadir:**; su **×** la cierra y descarta su resultado. Las herramientas que dejes abiertas volverán la próxima vez, en este navegador.
- **Repetición histórica**: elige una crisis en **Preajuste**, o tu propio **Periodo**, y después **Ejecutar repetición**. Las posiciones sin precios para ese periodo quedan fuera, y puede que un botón ofrezca un periodo en el que todas tengan precios.
- **Choque hipotético**: haz clic en un escenario, como *Desplome bursátil*, para ejecutarlo; **Mostrar el choque por grupo de exposición** te permite cambiar sus supuestos.
- **Simulación**: elige un modo —*Historial remezclado* es el recomendado— y un horizonte, en días o como años, meses y días (`2y3m5d`), y después **Simular**. Lee el cono como un abanico de posibilidades, no como una previsión.

!!! note "La simulación depende del historial que lee"

    No lee el periodo de la página: de forma predeterminada usa todo el historial que comparten tus posiciones, hasta hoy, y el resultado indica qué fechas y cuántas observaciones. En **Días extraídos de** puedes elegir **Un periodo que yo elija** en su lugar: un tramo más tranquilo o más agitado de ese historial compartido, nunca anterior a él ni posterior a hoy; un inicio demasiado temprano se desplaza hasta donde empieza el historial compartido, y el resultado lo indica. Una posición con menos historial que el horizonte queda fuera —su peso cuenta como efectivo y el resultado la nombra—, a menos que ninguna de ellas llegue al horizonte: entonces todas participan, y cuando su historial compartido es más corto que el horizonte, una línea ámbar lo indica —véase [Cuánto historial lee la simulación](../../financial-theory/technical-analysis/risk-metrics/simulation-modes/index.md#why-beta).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="whatif-simulation" alt="La caja de Simulación de ¿Y si…?: el aviso del modelo, los cinco modos con Historial remezclado recomendado, horizonte, trayectorias y semilla, y tras Simular las cifras terminales, el cono y Qué supuso esta simulación" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🚩 Avisos y datos faltantes {: #notices }

Una cifra de riesgo es tan buena como los precios que la respaldan. Cuando faltan datos o son antiguos, la pestaña lo indica, y qué cambió a causa de ello.

**Herramientas mostradas**

- **Calidad de datos** — precios y tipos de cambio que faltan o están desactualizados, y las posiciones que quedan fuera por ello → [Calidad de datos](../../financial-theory/technical-analysis/risk-metrics/data-quality/index.md)

**Cómo leerlo**

- **El banner superior** enumera los precios y tipos de cambio que faltan o están desactualizados: corrígelos con sus botones o con **Sincronizar** en la esquina superior derecha.
- **Un par de divisas sin ruta de tipo de cambio** recibe su propio botón en el banner, uno por par (información emergente **Añadir par FX**): abre la ventana **Añadir nuevo par de divisas** allí mismo, ya rellenada con ese par, y la pestaña se recalcula sola una vez guardado el par y descargados sus tipos de cambio → [Añadir un par de divisas](../fx/add-pair.md)
- **El aviso encima de los bloques** indica qué resultados son parciales y por qué.
- **Un banner dentro de un bloque** nombra una cifra que no se pudo calcular, con el motivo.
- **Un guion (—)** significa que una cifra no se pudo medir: nunca significa cero.
- **Para volver a intentarlo**, pulsa **Actualizar** o vuelve a ejecutar la herramienta ¿Y si…?

---

## 🔎 Conviene saber {: #good-to-know }

- **La pestaña del Panel cubre tu cartera** —todos los brókeres en los que tienes una participación superior al 0 %, con tu porcentaje— durante el rango de fechas y la moneda del Panel. Un filtro de bróker la acota igual que acota las demás pestañas: entonces el riesgo es el de los brókeres que conserva el filtro, y un subtítulo lo indica.
- **En la página de un bróker**, la pestaña muestra los mismos bloques solo para ese bróker.
- **Cambiar el periodo o la moneda** recalcula todos los bloques y borra los resultados de ¿Y si…?: vuelve a ejecutar las herramientas.
- **La tasa libre de riesgo**, junto a **Comparado con** en el bloque *¿Me pagan por este riesgo?* (en la pestaña de un único activo, bajo la línea con el periodo y la moneda), es lo que podrías ganar sin asumir riesgo: 0 % hasta que la establezcas, y se aplica al pulsar Intro o al salir del campo. Sharpe y Sortino cuentan la rentabilidad por encima de ella; **Ganancias / pérdidas** y la semidesviación cuentan a partir de ella, y sus frases nombran la tasa utilizada. Es un único valor para todas las páginas de riesgo. El ⓘ que aparece junto a ella sugiere dónde consultar una: el último rendimiento de una letra del Tesoro a corto plazo → [ratio de Sharpe](../../financial-theory/technical-analysis/risk-metrics/sharpe-ratio.md)
- **La sección **Detalles del cálculo**, plegada al final de cada bloque, muestra en cuántos datos se basan las cifras.

---

## 🔗 Relacionado {: #related }

- 🧪 **[Pestaña Correlación](../assets/correlation.md)** — las mismas preguntas, aplicadas a una selección de activos que elijas
- 📚 **[Métricas de riesgo](../../financial-theory/technical-analysis/risk-metrics/index.md)** — la teoría detrás de cada cifra; el icono de libro de cada bloque la abre
- 📊 **[Panel](index.md)** — las otras pestañas, el rango de fechas, la moneda y el filtro de brókeres
- 🏦 **[Brókeres](../brokers/index.md)** — la página de cada bróker, con su propia pestaña Riesgo
- 🛠️ **[Detalles técnicos](../../developer/frontend/components/features/risk-lab/dashboard-risk-tab.md#dashboard-risk-tab)** — para desarrolladores: cómo funciona esta pestaña por dentro
